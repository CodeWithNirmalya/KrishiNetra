"""Copy original-size, held-out field photos into a folder for trying the model by hand.

  python data/make_samples.py --out SOME/FOLDER [--per-class 4] [--seed 0]

Photos are picked at random (not by how the model does on them) from test splits only,
none of which is trained on.
"""

import argparse
import csv
import io
import random
import sys
import zipfile
from pathlib import Path

from PIL import Image, ImageOps

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
from common import load_classes  # noqa: E402
from prepare import SOURCES, members, normalise  # noqa: E402
from prepare_extra import SOURCES as NEW_SOURCES  # noqa: E402
from prepare_extra import members as new_members  # noqa: E402

MAX_SIDE = 1600
# class -> where its samples come from, in order of preference
PICKS = {
    "tomato_early_blight": ["test_field_seen", "test_plantdoc"],
    "tomato_late_blight": ["test_field_seen", "test_plantdoc"],
    "tomato_leaf_curl_virus": ["test_field_seen", "test_plantdoc"],
    "tomato_healthy": ["test_field_seen", "test_plantdoc"],
    "potato_early_blight": ["test_plantdoc"],
    "potato_late_blight": ["test_new_field", "test_plantdoc"],
    "potato_healthy": ["test_new_field"],
    "paddy_blast": ["test_rice_field", "test_field_seen"],
    "paddy_brown_spot": ["test_rice_field", "test_field_seen"],
    "paddy_bacterial_leaf_blight": ["test_field_seen"],
    "paddy_healthy": ["test_field_seen"],
}


def originals(raw, processed, sources, walk):
    """(split, label) -> [(source, archive, member)] for the rows made from `sources`.

    prepare.py and prepare_extra.py name each file after its position in their list of
    source images, so the same walk over data/raw finds the original again.
    """
    items = []
    for source, (_, mapping) in sources.items():
        for archive, member, folder in walk(source):
            label = mapping.get(normalise(folder))
            if label:
                items.append((source, label, archive, member))
    found = {}
    with open(processed / "splits.csv", newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            if row["source"] not in sources or not row["split"].startswith("test"):
                continue
            source, label, archive, member = items[int(Path(row["path"]).stem.rsplit("_", 1)[1])]
            if (source, label) != (row["source"], row["label"]):
                raise SystemExit("data/raw changed since the data was prepared; prepare it again")
            found.setdefault((row["split"], label), []).append((source, archive, member))
    return found


def read(archive, member):
    if archive:
        with zipfile.ZipFile(archive) as zf:
            return zf.read(member)
    return Path(member).read_bytes()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True)
    parser.add_argument("--raw", default=str(HERE / "raw"))
    parser.add_argument("--processed", default=str(HERE / "processed"))
    parser.add_argument("--per-class", type=int, default=4)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument(
        "--skip",
        action="append",
        default=[],
        help="part of a file name or path to leave out, e.g. a watermarked stock photo",
    )
    args = parser.parse_args()
    raw, out = Path(args.raw), Path(args.out)

    processed = Path(args.processed)
    found = originals(raw, processed, SOURCES, lambda s: members(raw / s, s))
    for key, items in originals(
        raw, processed, NEW_SOURCES, lambda s: new_members(raw / s)
    ).items():
        found.setdefault(key, []).extend(items)
    for label in load_classes():
        crop, disease = label.split("_", 1)
        pools = [found.get((split, label), []) for split in PICKS[label]]
        pools = [random.Random(f"{args.seed}-{label}").sample(p, len(p)) for p in pools]
        pools = [[c for c in p if not any(k in str(c[2]) for k in args.skip)] for p in pools]
        chosen = []
        while len(chosen) < args.per_class and any(pools):  # take turns between sources
            for pool in pools:
                if pool and len(chosen) < args.per_class:
                    chosen.append(pool.pop())
        (out / crop).mkdir(parents=True, exist_ok=True)
        for number, (source, archive, member) in enumerate(chosen, 1):
            image = ImageOps.exif_transpose(Image.open(io.BytesIO(read(archive, member))))
            image = image.convert("RGB")
            image.thumbnail((MAX_SIDE, MAX_SIDE), Image.LANCZOS)
            image.save(out / crop / f"{disease}_{number}_{source}.jpg", quality=92)
        print(f"{label:30s}{len(chosen):3d}  {sorted({c[0] for c in chosen})}")


if __name__ == "__main__":
    main()
