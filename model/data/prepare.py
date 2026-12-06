"""Map every source to classes.json, drop duplicates and write leak-free splits.

  python data/prepare.py [--raw data/raw] [--out data/processed]

Splits
  PlantDoc          : 50% train, 20% dev_plantdoc (tuning), 30% test_plantdoc (strictest test)
  test_lab          : 15% of PlantVillage
  test_field_seen   : 10% of every other field source (optimistic: same source as training)
  val               : 10% of every training source
  train             : the rest
Near-duplicates (perceptual hash, flips and 90-degree turns included) are removed before
splitting, so a copy can never sit in two splits.
"""

import argparse
import csv
import hashlib
import io
import json
import random
import re
import shutil
import sys
import zipfile
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import IMAGE_SIZE, load_classes  # noqa: E402

IMAGE_TYPES = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
MAX_PER_SOURCE_CLASS = 1500
NEAR_DISTANCE = 4  # differing bits out of 64

# source -> (domain, {normalised folder name: class id}). Order = which copy of a duplicate wins.
SOURCES = {
    "plantdoc": (
        "field",
        {
            "tomato early blight leaf": "tomato_early_blight",
            "tomato leaf late blight": "tomato_late_blight",
            "tomato leaf yellow virus": "tomato_leaf_curl_virus",
            "tomato leaf": "tomato_healthy",
            "potato leaf early blight": "potato_early_blight",
            "potato leaf late blight": "potato_late_blight",
        },
    ),
    "tomato_diu": (
        "field",
        {
            "early blight": "tomato_early_blight",
            "late blight": "tomato_late_blight",
            "tomato leaf curl virus": "tomato_leaf_curl_virus",
            "healthy": "tomato_healthy",
        },
    ),
    # Raw photos only: the same archive also holds augmented copies, which would leak.
    "tomato_pakistan": (
        "field",
        {
            "tomato early blight leaf": "tomato_early_blight",
            "tomato leaf late blight": "tomato_late_blight",
            "tomato leaf yellow curl virus": "tomato_leaf_curl_virus",
            "tomato healthy leaf": "tomato_healthy",
        },
    ),
    "tomato_netrokona": (
        "field",
        {
            "early blight leaf": "tomato_early_blight",
            "late blight leaf": "tomato_late_blight",
            "leaf curl virus": "tomato_leaf_curl_virus",
            "healthy leaf": "tomato_healthy",
        },
    ),
    "rice_bd": (
        "field",
        {
            "bacterial leaf blight": "paddy_bacterial_leaf_blight",
            "brown spot": "paddy_brown_spot",
            "healthy leaf": "paddy_healthy",
        },
    ),
    "rice_ricey": (
        "field",
        {
            "bacterial leaf blight": "paddy_bacterial_leaf_blight",
            "brown spot": "paddy_brown_spot",
            "healthy rice leaf": "paddy_healthy",
            "healthy leaf": "paddy_healthy",
            "healthy": "paddy_healthy",
            "leaf blast": "paddy_blast",
            "rice blast": "paddy_blast",
            "blast": "paddy_blast",
        },
    ),
    "rice_sethy": (
        "field",
        {
            "bacterialblight": "paddy_bacterial_leaf_blight",
            "brownspot": "paddy_brown_spot",
            "blast": "paddy_blast",
        },
    ),
    "plantvillage": (
        "lab",
        {
            "tomato early blight": "tomato_early_blight",
            "tomato late blight": "tomato_late_blight",
            "tomato tomato yellow leaf curl virus": "tomato_leaf_curl_virus",
            "tomato healthy": "tomato_healthy",
            "potato early blight": "potato_early_blight",
            "potato late blight": "potato_late_blight",
            "potato healthy": "potato_healthy",
        },
    ),
}


def normalise(folder):
    return re.sub(r"[_\s]+", " ", folder).strip().lower()


def members(source_dir, source):
    """Yield (archive or '', member or file path, folder name) for every image of a source."""
    for archive in sorted(source_dir.rglob("*.7z")):
        import py7zr

        target = archive.parent / "extracted"
        if not target.exists():
            print(f"extracting {archive.name}", flush=True)
            with py7zr.SevenZipFile(archive) as fh:
                fh.extractall(target)
    for path in sorted(source_dir.rglob("*")):
        suffix = path.suffix.lower()
        if suffix == ".zip":
            with zipfile.ZipFile(path) as zf:
                for name in zf.namelist():
                    parts = name.split("/")
                    if Path(name).suffix.lower() not in IMAGE_TYPES or len(parts) < 2:
                        continue
                    if source == "tomato_pakistan" and "Dataset (raw)" not in parts:
                        continue
                    if any(p.lower().startswith("augmented") for p in parts[:-1]):
                        continue
                    yield str(path), name, parts[-2]
        elif suffix in IMAGE_TYPES:
            yield "", str(path), path.parent.name


def dct_matrix(n=32):
    k = np.arange(n)[:, None]
    return np.cos(np.pi * (2 * np.arange(n) + 1) * k / (2 * n))


DCT = dct_matrix()


def phash_variants(image):
    """64-bit perceptual hash of the picture and of its 7 flips/rotations."""
    small = np.asarray(image.convert("L").resize((32, 32), Image.LANCZOS), dtype=np.float64)
    hashes = []
    for base in (small, small.T):
        for view in (base, base[::-1], base[:, ::-1], base[::-1, ::-1]):
            low = (DCT @ view @ DCT.T)[:8, :8].ravel()
            bits = low > np.median(low[1:])
            hashes.append(int.from_bytes(np.packbits(bits).tobytes(), "big"))
    return hashes


_zips = {}


def process(item):
    """Decode one image, hash it and keep a 256px copy in a scratch folder."""
    i, source, label, archive, member, scratch = item
    try:
        if archive:
            zf = _zips.get(archive) or _zips.setdefault(archive, zipfile.ZipFile(archive))
            data = zf.read(member)
        else:
            data = Path(member).read_bytes()
        image = ImageOps.exif_transpose(Image.open(io.BytesIO(data))).convert("RGB")
        if min(image.size) < 64:
            return None
        evaluation = image.resize((IMAGE_SIZE, IMAGE_SIZE), Image.BILINEAR)  # as preprocess()
        evaluation.save(Path(scratch) / f"{i}.png", compress_level=1)
        image.resize((256, 256), Image.BILINEAR).save(Path(scratch) / f"{i}.jpg", quality=94)
        return i, hashlib.md5(data).hexdigest(), phash_variants(image)
    except Exception as exc:
        print(f"skipped unreadable image {member}: {exc}", flush=True)
        return None


def deduplicate(items, results):
    """Keep one image per duplicate group; drop groups whose labels disagree."""
    parent = list(range(len(results)))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    hashes = np.array([r[2] for r in results], dtype=np.uint64)  # (n, 8)
    first_md5 = {}
    for a, (_, digest, _) in enumerate(results):
        parent[find(a)] = find(first_md5.setdefault(digest, a))
    for a in range(len(results) - 1):
        distance = np.bitwise_count(hashes[a + 1 :] ^ hashes[a, 0]).min(axis=1)
        for b in np.nonzero(distance <= NEAR_DISTANCE)[0]:
            parent[find(a + 1 + int(b))] = find(a)

    groups = defaultdict(list)
    for a in range(len(results)):
        groups[find(a)].append(a)
    kept, stats = [], Counter()
    for group in groups.values():
        entries = [items[results[a][0]] for a in group]
        if len({e[2] for e in entries}) > 1:
            stats.update(f"conflicting labels: {e[1]}" for e in entries)
            continue
        # items are listed in SOURCES order, so the first one is from the preferred source
        kept.append(min(group))
        stats.update(f"duplicate: {items[results[a][0]][1]}" for a in sorted(group)[1:])
    return [items[results[a][0]] for a in sorted(kept)], stats


def main():
    here = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser()
    parser.add_argument("--raw", default=str(here / "raw"))
    parser.add_argument("--out", default=str(here / "processed"))
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--workers", type=int, default=10)
    args = parser.parse_args()

    classes = load_classes()
    raw, out = Path(args.raw), Path(args.out)
    scratch = out / "_scratch"
    if out.exists():
        shutil.rmtree(out)
    scratch.mkdir(parents=True)

    items = []
    for source, (_, mapping) in SOURCES.items():
        found, ignored = Counter(), Counter()
        for archive, member, folder in members(raw / source, source):
            label = mapping.get(normalise(folder))
            if label:
                found[label] += 1
                items.append((len(items), source, label, archive, member, str(scratch)))
            else:
                ignored[folder] += 1
        print(f"[{source}] used {dict(found)}")
        print(f"[{source}] ignored folders: {sorted(ignored)}", flush=True)
        if not found:
            raise SystemExit(f"{source}: no images matched; check the folder names")

    with ProcessPoolExecutor(args.workers) as pool:
        results = [r for r in pool.map(process, items, chunksize=32) if r]
    kept, stats = deduplicate(items, results)
    print(f"\n{len(results)} images read, {len(kept)} kept after de-duplication")
    for reason, n in sorted(stats.items()):
        print(f"  removed {n:6d}  {reason}")

    by_group = defaultdict(list)
    for item in kept:
        by_group[item[1], item[2]].append(item)
    rng = random.Random(args.seed)
    rows = []
    for (source, label), group in sorted(by_group.items()):
        domain = SOURCES[source][0]
        rng.shuffle(group)
        if source != "plantdoc":
            group = group[:MAX_PER_SOURCE_CLASS]
        n = len(group)
        n_test = round(n * (0.15 if domain == "lab" else 0.10))
        n_val = round(n * 0.10)
        for position, item in enumerate(group):
            if source == "plantdoc":
                share = position / n
                split = (
                    "train" if share < 0.5 else "dev_plantdoc" if share < 0.7 else "test_plantdoc"
                )
            elif position < n_test:
                split = "test_lab" if domain == "lab" else "test_field_seen"
            elif position < n_test + n_val:
                split = "val"
            else:
                split = "train"
            suffix = "jpg" if split == "train" else "png"
            relative = f"{split}/{label}/{source}_{item[0]}.{suffix}"
            (out / relative).parent.mkdir(parents=True, exist_ok=True)
            shutil.move(scratch / f"{item[0]}.{suffix}", out / relative)
            rows.append(dict(path=relative, label=label, source=source, domain=domain, split=split))
    shutil.rmtree(scratch)

    with open(out / "splits.csv", "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=["path", "label", "source", "domain", "split"])
        writer.writeheader()
        writer.writerows(rows)

    splits = ["train", "val", "test_lab", "test_field_seen", "dev_plantdoc", "test_plantdoc"]
    counts = Counter((r["label"], r["split"]) for r in rows)
    print("\n" + f"{'class':30s}" + "".join(f"{s:>19s}" for s in splits))
    for label in classes:
        print(f"{label:30s}" + "".join(f"{counts[label, s]:19d}" for s in splits))
    short = [c for c in classes if counts[c, "train"] < 100]
    if short:
        print(f"\nWARNING: under 100 training images: {short}")
    summary = {
        "counts": {c: {s: counts[c, s] for s in splits} for c in classes},
        "train_images_by_source": dict(
            Counter(f"{r['label']}|{r['source']}" for r in rows if r["split"] == "train")
        ),
        "removed": dict(stats),
    }
    runs = here.parent / "runs"
    runs.mkdir(exist_ok=True)
    (runs / "summary_data.json").write_text(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
