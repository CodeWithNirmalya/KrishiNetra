"""Download the second round of datasets (farm photos) into data/raw. No login needed.

Usage: python data/download_farm.py [--out data/raw]
All are CC BY 4.0; see data/README.md. The Zenodo potato set is about 35 GB, so only a
fixed sample of its images is read out of the remote zip files, and saved smaller.
"""

import argparse
import io
import os
import random
import struct
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
import zipfile
import zlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image, ImageOps

from download import API, HEADERS, fetch, get_json, safe_name

# name -> (mendeley id, folder names or None for every file at the top level, file name or None)
FARM = {
    "potato_indonesia": ("ptz377bwb8", {"Healthy", "Phytopthora"}, None),
    "potato_ethiopia": ("v4w72bsts5", None, None),
    "tomato_bd2025": (
        "jttrv2w27r",
        {"Early Blight", "Late Blight", "Healthy", "Yellow Leaf Curl Virus"},
        None,
    ),
    "rice_dhan": ("znsxdctwtt", {"Browon Spot", "Rice Blast"}, "field"),
}
ZENODO_RECORD = "https://zenodo.org/api/records/17553016"
# label folder -> {zip file: number of images to take}
ZENODO_SAMPLE = {
    "healthy": {"HEALTHY_1.zip": 150, "HEALTHY_6.zip": 150},
    "early_blight": {"EARLYBLT_9.zip": 150, "EARLYBLT_1.zip": 150},
    "late_blight": {"LATEBLT_6.zip": 67, "LATEBLT_1.zip": 150},
}
MAX_SIDE = 768


def mendeley_jobs(name, out):
    dataset, folders, only = FARM[name]
    version = get_json(f"{API}/{dataset}")["version"]
    targets = [("root", "")]
    if folders:
        listing = get_json(f"{API}/{dataset}/folders/{version}")
        byid = {f["id"]: f for f in listing}
        targets = []
        for folder in listing:
            if folder["name"].strip() not in folders:
                continue
            parent = byid.get(folder.get("parent_id"), {}).get("name", "")
            if only == "field" and not parent.lower().startswith("field"):
                continue
            targets.append((folder["id"], folder["name"].strip()))
    for folder_id, folder_name in targets:
        files = get_json(f"{API}/{dataset}/files?folder_id={folder_id}&version={version}")
        for item in files:
            details = item["content_details"]
            dest = out / name / folder_name / safe_name(item["filename"])
            yield details["download_url"], dest, details["size"]


def fetch_all(name, jobs, passes=6):
    """Mendeley sometimes answers many small requests with error pages: repeat the gaps."""

    def one(job):
        try:
            fetch(*job)
            return None
        except Exception:
            return job

    total = sum(j[2] for j in jobs) / 1e6
    left = jobs
    for attempt in range(passes):
        workers = 1 if total > 100 * len(jobs) else 6
        with ThreadPoolExecutor(workers) as pool:
            left = [j for j in pool.map(one, left) if j]
        if not left:
            return
        print(f"[{name}] {len(left)} file(s) still missing after pass {attempt + 1}", flush=True)
        time.sleep(30)
    raise RuntimeError(f"{len(left)} file(s) could not be downloaded")


def unpack_rar(folder):
    """The Ethiopia set is a .rar: the tar that ships with Windows (bsdtar) can read it."""
    windows_tar = Path(os.environ.get("SystemRoot", "")) / "System32" / "tar.exe"
    tool = str(windows_tar) if windows_tar.is_file() else "bsdtar"
    for archive in folder.glob("*.rar"):
        target = folder / "extracted"
        if not target.exists():
            target.mkdir()
            subprocess.run([tool, "-xf", str(archive), "-C", str(target)], check=True)


def ranged(url, start, end, tries=8):
    """Bytes start..end (inclusive), waiting out rate limits."""
    request = urllib.request.Request(url, headers={**HEADERS, "Range": f"bytes={start}-{end}"})
    for attempt in range(1, tries + 1):
        try:
            with urllib.request.urlopen(request, timeout=120) as response:
                data = response.read()
            if len(data) != end - start + 1:
                raise IOError(f"short read {len(data)}")
            return data
        except urllib.error.HTTPError as exc:
            if attempt == tries:
                raise
            time.sleep(int(exc.headers.get("Retry-After") or 0) or 15 * attempt)
        except Exception:
            if attempt == tries:
                raise
            time.sleep(3 * attempt)


class RemoteFile(io.RawIOBase):
    """Just enough of a seekable file for zipfile to read the central directory."""

    def __init__(self, url, size):
        self.url, self.size, self.position = url, size, 0

    def seekable(self):
        return True

    def tell(self):
        return self.position

    def seek(self, offset, whence=0):
        base = (0, self.position, self.size)[whence]
        self.position = base + offset
        return self.position

    def read(self, count=-1):
        left = self.size - self.position
        count = left if count < 0 else min(count, left)
        if count <= 0:
            return b""
        data = ranged(self.url, self.position, self.position + count - 1)
        self.position += count
        return data


def member_bytes(url, info):
    """One zip member with a single request (local header is read along with it)."""
    start = info.header_offset
    guess = 30 + len(info.filename.encode()) + 256 + info.compress_size
    blob = ranged(url, start, start + guess - 1)
    name_len, extra_len = struct.unpack("<HH", blob[26:30])
    body = blob[30 + name_len + extra_len :][: info.compress_size]
    if len(body) != info.compress_size:
        raise IOError(f"incomplete member {info.filename}")
    if info.compress_type == zipfile.ZIP_DEFLATED:
        body = zlib.decompress(body, -15)
    if zlib.crc32(body) != info.CRC:
        raise IOError(f"checksum mismatch {info.filename}")
    return body


def save_small(data, dest):
    image = ImageOps.exif_transpose(Image.open(io.BytesIO(data))).convert("RGB")
    image.thumbnail((MAX_SIDE, MAX_SIDE), Image.LANCZOS)
    dest.parent.mkdir(parents=True, exist_ok=True)
    part = dest.with_suffix(".part")
    image.save(part, "JPEG", quality=92)
    part.replace(dest)


def zenodo(out, seed=0):
    files = {f["key"]: f for f in get_json(ZENODO_RECORD)["files"]}
    jobs = []
    for label, picks in ZENODO_SAMPLE.items():
        for key, count in picks.items():
            url, size = files[key]["links"]["self"], files[key]["size"]
            archive = zipfile.ZipFile(RemoteFile(url, size))
            members = sorted(
                (i for i in archive.infolist() if i.filename.lower().endswith((".jpg", ".jpeg"))),
                key=lambda i: i.filename,
            )
            chosen = random.Random(f"{seed}-{key}").sample(members, min(count, len(members)))
            for info in chosen:
                dest = out / "potato_irish" / label / (Path(info.filename).stem + ".jpg")
                jobs.append((url, info, dest))
            print(f"[zenodo] {key}: {len(chosen)} of {len(members)} images", flush=True)
    random.Random(seed).shuffle(jobs)  # a partial download still has every class
    done, failed, lock = [0], [], threading.Lock()

    def one(job):
        url, info, dest = job
        try:
            if not dest.exists():
                save_small(member_bytes(url, info), dest)
        except Exception as exc:
            failed.append(f"{info.filename}: {exc}")
        with lock:
            done[0] += 1
            if done[0] % 50 == 0:
                print(f"[zenodo] {done[0]}/{len(jobs)}", flush=True)

    with ThreadPoolExecutor(32) as pool:
        list(pool.map(one, jobs))
    print(f"[zenodo] finished, {len(failed)} failed", flush=True)
    for line in failed[:10]:
        print("  ", line, flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default=str(Path(__file__).parent / "raw"))
    parser.add_argument("--skip-zenodo", action="store_true")
    parser.add_argument("--only-zenodo", action="store_true")
    args = parser.parse_args()
    out = Path(args.out)
    failed = []
    for name in () if args.only_zenodo else FARM:
        try:
            jobs = list(mendeley_jobs(name, out))
            total = sum(j[2] for j in jobs) / 1e6
            print(f"[{name}] {len(jobs)} file(s), {total:.0f} MB", flush=True)
            fetch_all(name, jobs)
            unpack_rar(out / name)
            print(f"[{name}] done", flush=True)
        except Exception as exc:
            print(f"[{name}] FAILED: {exc}", flush=True)
            failed.append(name)
    if not args.skip_zenodo:
        try:
            zenodo(out)
        except Exception as exc:
            print(f"[zenodo] FAILED: {exc}", flush=True)
            failed.append("zenodo")
    print("ALL DONE" if not failed else f"FAILED: {failed}", flush=True)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
