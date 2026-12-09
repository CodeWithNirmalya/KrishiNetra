"""Download the public datasets used by W1 into data/raw. None of them needs a login.

Usage: python data/download.py [--out data/raw]
Only the folders for the classes in classes.json are extracted later by prepare.py.
"""

import argparse
import json
import sys
import threading
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

API = "https://data.mendeley.com/public-api/datasets"
HEADERS = {"User-Agent": "dataset-downloader/1.0"}

# name -> (mendeley id, folder name or None for root, file name or None for all files)
MENDELEY = {
    "plantvillage": ("tywbtsjrjv", None, "Plant_leaf_diseases_dataset_without_augmentation.zip"),
    "tomato_pakistan": ("3mbnb82mxd", None, "Tomato_Leaf_Disease_Dataset_Pakistan.zip"),
    "tomato_netrokona": ("swtt5wy2pr", None, "Resize Dataset.zip"),
    "rice_sethy": ("fwcj7stb8r", None, "Rice Leaf Disease Images.7z"),
    "rice_bd": ("kx9rx8p2mz", None, "Original Images.zip"),
    "rice_ricey": ("t46kkgh2yw", "Original", None),
    "tomato_diu": ("93h9p62kg4", "*", None),
}
# DIU is thousands of single files; fetch only the folders that match our classes.
DIU_FOLDERS = {"Early Blight", "Late Blight", "Healthy", "Tomato Leaf Curl Virus"}
# PlantDoc's full archive is slow to fetch, so take only the folders we use, file by file.
PLANTDOC_TREE = (
    "https://api.github.com/repos/pratikkayal/PlantDoc-Dataset/git/trees/master?recursive=1"
)
PLANTDOC_RAW = "https://raw.githubusercontent.com/pratikkayal/PlantDoc-Dataset/master/"
PLANTDOC_FOLDERS = {
    "Tomato Early blight leaf",
    "Tomato leaf late blight",
    "Tomato leaf yellow virus",
    "Tomato leaf",
    "Potato leaf early blight",
    "Potato leaf late blight",
}


def get_json(url, tries=6):
    for attempt in range(1, tries + 1):
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=90) as resp:
                return json.load(resp)
        except Exception as exc:
            if attempt == tries:
                raise
            print(f"  retry {attempt} listing: {exc}", flush=True)
            time.sleep(3 * attempt)


CHUNK = 8 * 1024 * 1024
CONNECTIONS = 16


def read_range(url, start, end, dest, tries=6):
    """Write bytes start..end (inclusive) of url into the same offsets of dest."""
    for attempt in range(1, tries + 1):
        try:
            headers = {**HEADERS, "Range": f"bytes={start}-{end}"}
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=60) as resp, open(dest, "r+b") as fh:
                if resp.status != 206:
                    raise IOError(f"server ignored the range request ({resp.status})")
                fh.seek(start)
                got = 0
                while chunk := resp.read(1 << 16):
                    fh.write(chunk)
                    got += len(chunk)
            if got != end - start + 1:
                raise IOError(f"short read {got}")
            return
        except Exception as exc:
            if attempt == tries:
                raise
            print(f"  retry {attempt} at byte {start}: {exc}", flush=True)
            time.sleep(2 * attempt)


def fetch_chunked(url, dest, size):
    """Large file over many connections (one connection is throttled); resumes by chunk."""
    part = dest.with_name(dest.name + ".part")
    state = dest.with_name(dest.name + ".chunks")
    done = set(json.loads(state.read_text())) if state.exists() and part.exists() else set()
    if not done:
        with open(part, "wb") as fh:
            fh.truncate(size)
    lock = threading.Lock()

    def one(i):
        read_range(url, i * CHUNK, min(size, (i + 1) * CHUNK) - 1, part)
        with lock:
            done.add(i)
            state.write_text(json.dumps(sorted(done)))
            if len(done) % 20 == 0:
                print(
                    f"  {dest.name}: {len(done) * CHUNK / 1e6:.0f}/{size / 1e6:.0f} MB", flush=True
                )

    todo = [i for i in range((size + CHUNK - 1) // CHUNK) if i not in done]
    with ThreadPoolExecutor(CONNECTIONS) as pool:
        list(pool.map(one, todo))
    part.replace(dest)
    state.unlink()


def fetch(url, dest, size=None, tries=4):
    """Download url to dest; skip if already complete."""
    if dest.exists() and (size is None or dest.stat().st_size == size):
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    if size is not None and size > 2 * CHUNK:
        fetch_chunked(url, dest, size)
        return
    part = dest.with_name(dest.name + ".part")
    for attempt in range(1, tries + 1):
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=120) as resp, open(part, "wb") as fh:
                while chunk := resp.read(1 << 20):
                    fh.write(chunk)
            if size is not None and part.stat().st_size != size:
                raise IOError(f"size {part.stat().st_size} != expected {size}")
            part.replace(dest)
            return
        except Exception as exc:  # network errors: retry
            print(f"  retry {attempt} {dest.name}: {exc}", flush=True)
            time.sleep(3 * attempt)
    raise RuntimeError(f"failed to download {dest.name}")


def safe_name(name):
    return Path(name).name.replace(":", "_").replace("?", "_").replace("*", "_")


def mendeley(name, out):
    dataset, folder, wanted = MENDELEY[name]
    version = get_json(f"{API}/{dataset}")["version"]
    if folder is None:
        folders = [("root", "")]
    else:
        listing = get_json(f"{API}/{dataset}/folders/{version}")
        keep = DIU_FOLDERS if folder == "*" else {folder}
        folders = [(f["id"], f["name"]) for f in listing if f["name"] in keep]
    jobs = []
    for folder_id, folder_name in folders:
        files = get_json(f"{API}/{dataset}/files?folder_id={folder_id}&version={version}")
        for item in files:
            if wanted and item["filename"] != wanted:
                continue
            details = item["content_details"]
            dest = out / name / folder_name / safe_name(item["filename"])
            jobs.append((details["download_url"], dest, details["size"]))
    if not jobs:
        raise RuntimeError(f"{name}: nothing matched")
    total = sum(j[2] for j in jobs) / 1e6
    print(f"[{name}] {len(jobs)} file(s), {total:.0f} MB", flush=True)
    start = time.time()
    with ThreadPoolExecutor(1 if total > 100 * len(jobs) else 16) as pool:
        list(pool.map(lambda j: fetch(*j), jobs))
    print(f"[{name}] done in {time.time() - start:.0f}s", flush=True)


def plantdoc(out):
    tree = get_json(PLANTDOC_TREE)
    if tree.get("truncated"):
        raise RuntimeError("GitHub returned a truncated file list")
    paths = sorted(
        e["path"]
        for e in tree["tree"]
        if e["type"] == "blob"
        and e["path"].split("/")[0] in ("train", "test")
        and e["path"].split("/")[1] in PLANTDOC_FOLDERS
    )
    print(f"[plantdoc] {len(paths)} files", flush=True)

    def one(numbered):
        i, path = numbered
        split, folder, name = path.split("/", 2)
        suffix = Path(name).suffix.lower() or ".jpg"  # short names: originals can exceed limits
        fetch(
            PLANTDOC_RAW + urllib.parse.quote(path),
            out / "plantdoc" / split / folder / f"{i:05d}{suffix}",
        )

    with ThreadPoolExecutor(16) as pool:
        list(pool.map(one, enumerate(paths)))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default=str(Path(__file__).parent / "raw"))
    out = Path(parser.parse_args().out)
    failed = []
    for name in MENDELEY:
        try:
            mendeley(name, out)
        except Exception as exc:
            print(f"[{name}] FAILED: {exc}", flush=True)
            failed.append(name)
    try:
        start = time.time()
        plantdoc(out)
        print(f"[plantdoc] done in {time.time() - start:.0f}s", flush=True)
    except Exception as exc:
        print(f"[plantdoc] FAILED: {exc}", flush=True)
        failed.append("plantdoc")
    print("ALL DONE" if not failed else f"FAILED: {failed}", flush=True)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
