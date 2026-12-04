"""Add the farm photos from download_farm.py to the data prepare.py already wrote.

  python data/prepare_extra.py [--raw data/raw] [--out data/processed]

Existing rows and files are never changed, so the earlier test sets stay comparable.
New photos that are near-duplicates of an existing one are dropped. How each source is
split is set in SOURCES below. Running it again first removes what it added before.
"""

import argparse
import csv
import json
import random
import shutil
import sys
import zipfile
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
from common import load_classes  # noqa: E402
from prepare import (  # noqa: E402
    IMAGE_TYPES,
    MAX_PER_SOURCE_CLASS,
    NEAR_DISTANCE,
    normalise,
    phash_variants,
    process,
)

# source -> (use, {normalised folder name: class id}). Use is "test" (never trained on, split
# test_new_field), "half" (half train, half test_rice_field) or "train" (90% train, 10% val).
# Test sources come first, so a photo that appears in two sources stays in the test set.
SOURCES = {
    "potato_indonesia": (
        "test",
        {"healthy": "potato_healthy", "phytopthora": "potato_late_blight"},
    ),
    # the only whole-plant paddy field photos found, so half of them have to teach the model
    "rice_dhan": ("half", {"browon spot": "paddy_brown_spot", "rice blast": "paddy_blast"}),
    # this set's late blight sample looked doubtful by eye and was small, so it is left out
    "potato_irish": (
        "train",
        {"healthy": "potato_healthy", "early blight": "potato_early_blight"},
    ),
    "potato_ethiopia": (
        "train",
        {"healthy": "potato_healthy", "late blight": "potato_late_blight"},
    ),
    "tomato_bd2025": (
        "train",
        {
            "early blight": "tomato_early_blight",
            "late blight": "tomato_late_blight",
            "healthy": "tomato_healthy",
            "yellow leaf curl virus": "tomato_leaf_curl_virus",
        },
    ),
}


def split_for(use, position, count):
    """Split of the photo at `position` in a shuffled (source, class) group."""
    if use == "test":
        return "test_new_field"
    if use == "half":
        return "train" if position < count // 2 else "test_rice_field"
    return "val" if position < round(count * 0.10) else "train"


def members(source_dir):
    """Yield (archive or '', member or file path, folder name) for every image of a source."""
    for path in sorted(source_dir.rglob("*")):
        suffix = path.suffix.lower()
        if suffix == ".zip":
            with zipfile.ZipFile(path) as archive:
                for name in archive.namelist():
                    parts = name.split("/")
                    if Path(name).suffix.lower() not in IMAGE_TYPES or len(parts) < 2:
                        continue
                    if any(p.lower().startswith("augment") for p in parts[:-1]):
                        continue
                    yield str(path), name, parts[-2]
        elif suffix in IMAGE_TYPES:
            yield "", str(path), path.parent.name


def hash_file(path):
    with Image.open(path) as image:
        return phash_variants(image.convert("RGB"))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--raw", default=str(HERE / "raw"))
    parser.add_argument("--out", default=str(HERE / "processed"))
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--workers", type=int, default=10)
    args = parser.parse_args()
    raw, out = Path(args.raw), Path(args.out)

    with open(out / "splits.csv", newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    for row in [r for r in rows if r["source"] in SOURCES]:
        (out / row["path"]).unlink(missing_ok=True)
    rows = [r for r in rows if r["source"] not in SOURCES]

    scratch = out / "_scratch"
    shutil.rmtree(scratch, ignore_errors=True)
    scratch.mkdir()
    items = []
    for source, (_, mapping) in SOURCES.items():
        found, ignored = Counter(), Counter()
        for archive, member, folder in members(raw / source):
            label = mapping.get(normalise(folder))
            if label:
                found[label] += 1
                items.append((len(items), source, label, archive, member, str(scratch)))
            else:
                ignored[folder] += 1
        print(f"[{source}] used {dict(found)}")
        if ignored:
            print(f"[{source}] ignored folders: {dict(ignored)}", flush=True)

    with ProcessPoolExecutor(args.workers) as pool:
        old = list(pool.map(hash_file, [out / r["path"] for r in rows], chunksize=64))
        results = [r for r in pool.map(process, items, chunksize=16) if r]

    old = np.array(old, dtype=np.uint64)[:, 0]
    labels_of_old = [r["label"] for r in rows]
    new = np.array([r[2] for r in results], dtype=np.uint64)  # (n, 8)
    kept, kept_hashes, stats = [], [], Counter()
    for position, (number, _, _) in enumerate(results):
        _, source, label, *_ = items[number]
        views = new[position]
        near_old = np.nonzero(
            np.bitwise_count(old[:, None] ^ views[None, :]).min(axis=1) <= NEAR_DISTANCE
        )[0]
        if len(near_old):
            clash = any(labels_of_old[i] != label for i in near_old)
            stats[f"{'other label in' if clash else 'copy of'} existing data: {source}"] += 1
            continue
        if kept_hashes:
            gaps = np.bitwise_count(np.array(kept_hashes)[:, None] ^ views[None, :]).min(axis=1)
            if (gaps <= NEAR_DISTANCE).any():
                stats[f"copy within new data: {source}"] += 1
                continue
        kept.append(items[number])
        kept_hashes.append(views[0])
    print(f"\n{len(results)} new images read, {len(kept)} kept")
    for reason, count in sorted(stats.items()):
        print(f"  removed {count:6d}  {reason}")

    groups = defaultdict(list)
    for item in kept:
        groups[item[1], item[2]].append(item)
    rng = random.Random(args.seed)
    added = []
    for (source, label), group in sorted(groups.items()):
        rng.shuffle(group)
        use = SOURCES[source][0]
        group = group if use == "test" else group[:MAX_PER_SOURCE_CLASS]
        for position, item in enumerate(group):
            split = split_for(use, position, len(group))
            suffix = "jpg" if split == "train" else "png"
            relative = f"{split}/{label}/{source}_{item[0]}.{suffix}"
            (out / relative).parent.mkdir(parents=True, exist_ok=True)
            shutil.move(scratch / f"{item[0]}.{suffix}", out / relative)
            added.append(
                dict(path=relative, label=label, source=source, domain="field", split=split)
            )
    shutil.rmtree(scratch)

    with open(out / "splits.csv", "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=["path", "label", "source", "domain", "split"])
        writer.writeheader()
        writer.writerows(rows + added)

    counts = Counter((r["label"], r["split"]) for r in added)
    splits = ["train", "val", "test_new_field", "test_rice_field"]
    print()
    print("added per class".ljust(30) + "".join(f"{s:>17s}" for s in splits))
    for label in load_classes():
        print(f"{label:30s}" + "".join(f"{counts[label, s]:17d}" for s in splits))
    summary = {
        "added": {
            f"{s}|{la}|{sp}": c
            for (s, la, sp), c in sorted(
                Counter((r["source"], r["label"], r["split"]) for r in added).items()
            )
        },
        "removed": dict(stats),
    }
    (HERE.parent / "runs" / "summary_data_farm.json").write_text(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
