"""Fine-tune ImageNet MobileNetV3 on the splits written by data/prepare.py.

python train.py                         # full run
python train.py --limit 8 --epochs 1 --device cpu --no-pretrained   # smoke test
"""

import argparse
import csv
import json
import random
import time
from collections import Counter
from pathlib import Path

import cv2
import numpy as np
import torch
from PIL import Image
from sklearn.metrics import f1_score
from torch.utils.data import DataLoader, Dataset, WeightedRandomSampler
from torchvision.transforms import v2

from common import IMAGE_SIZE, MEAN, MODEL_DIR, STD, build_model, git_commit, load_classes


def read_rows(data_dir):
    with open(Path(data_dir) / "splits.csv", newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def replace_background(image, background):
    """Swap the plain lab backdrop (low saturation, touching the border) for another picture."""
    array = np.array(image)
    low = (cv2.cvtColor(array, cv2.COLOR_RGB2HSV)[:, :, 1] < 50).astype(np.uint8)
    _, labels = cv2.connectedComponents(low)
    border = np.concatenate([labels[0], labels[-1], labels[:, 0], labels[:, -1]])
    mask = np.isin(labels, np.unique(border[border > 0]))
    if not 0.05 < mask.mean() < 0.85:  # segmentation looks wrong: leave the image alone
        return image
    back = np.array(background.resize(image.size))
    back = cv2.GaussianBlur(back, (0, 0), random.uniform(1.0, 4.0))
    array[mask] = back[mask]
    return Image.fromarray(array)


class Leaves(Dataset):
    def __init__(self, rows, data_dir, classes, train, strong=False):
        self.rows, self.data_dir, self.train = rows, Path(data_dir), train
        self.swap_chance = 0.85 if strong else 0.6
        self.index = {name: i for i, name in enumerate(classes)}
        self.backgrounds = [r["path"] for r in rows if r["domain"] == "field"]
        finish = [
            v2.ToImage(),
            v2.ToDtype(torch.float32, scale=True),
            v2.Normalize(MEAN, STD),
        ]
        if train:  # make clean photos look more like farm photos
            self.transform = v2.Compose(
                [
                    v2.RandomResizedCrop(IMAGE_SIZE, scale=(0.5, 1.0), ratio=(0.75, 1.33)),
                    v2.RandomHorizontalFlip(),
                    v2.RandomVerticalFlip(),
                    v2.RandomRotation(30),
                    v2.ColorJitter(0.4, 0.4, 0.3, 0.03),
                    v2.RandomApply([v2.GaussianBlur(5, (0.1, 2.0))], p=0.3),
                    v2.RandomApply([v2.JPEG((35, 90))], p=0.3),
                    *finish[:2],
                    v2.RandomApply([v2.GaussianNoise(sigma=0.03)], p=0.3),
                    finish[2],
                    v2.RandomErasing(p=0.25, scale=(0.02, 0.15)),
                ]
            )
        else:  # val and test files are already 224x224
            self.transform = v2.Compose(finish)
        if train and strong:  # harder: far-away or cropped leaves, odd colour casts and angles
            self.transform = v2.Compose(
                [
                    v2.RandomResizedCrop(IMAGE_SIZE, scale=(0.25, 1.0), ratio=(0.6, 1.67)),
                    v2.RandomHorizontalFlip(),
                    v2.RandomVerticalFlip(),
                    v2.RandomPerspective(0.3, p=0.3),
                    v2.TrivialAugmentWide(),
                    v2.ColorJitter(0.4, 0.4, 0.4, 0.05),
                    v2.RandomGrayscale(p=0.05),
                    v2.RandomApply([v2.GaussianBlur(5, (0.1, 2.5))], p=0.3),
                    v2.RandomApply([v2.JPEG((25, 90))], p=0.4),
                    *finish,
                    v2.RandomErasing(p=0.35, scale=(0.02, 0.2)),
                ]
            )

    def __len__(self):
        return len(self.rows)

    def __getitem__(self, i):
        row = self.rows[i]
        image = Image.open(self.data_dir / row["path"]).convert("RGB")
        if (
            self.train
            and row["domain"] == "lab"
            and self.backgrounds
            and random.random() < self.swap_chance
        ):
            back = Image.open(self.data_dir / random.choice(self.backgrounds)).convert("RGB")
            image = replace_background(image, back)
        return self.transform(image), self.index[row["label"]]


def sampler_for(rows, generator, boost=None):
    """Balance classes; inside a class, soften the dominance of the biggest source."""
    per_group = Counter((r["label"], r["source"]) for r in rows)
    per_class = Counter()
    for (label, _), n in per_group.items():
        per_class[label] += n**0.5
    weights = [
        per_group[r["label"], r["source"]] ** 0.5
        / per_class[r["label"]]
        / per_group[r["label"], r["source"]]
        for r in rows
    ]
    weights = [w * (boost or {}).get(r["source"], 1.0) for w, r in zip(weights, rows)]
    return WeightedRandomSampler(weights, len(rows), replacement=True, generator=generator)


@torch.no_grad()
def predict(model, loader, device):
    model.eval()
    preds, truth = [], []
    for images, labels in loader:
        preds += model(images.to(device)).argmax(1).cpu().tolist()
        truth += labels.tolist()
    return np.array(truth), np.array(preds)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", default=str(MODEL_DIR / "data" / "processed"))
    parser.add_argument("--arch", default="small", choices=["small", "large"])
    parser.add_argument("--epochs", type=int, default=25)
    parser.add_argument("--batch", type=int, default=96)
    parser.add_argument("--lr", type=float, default=6e-4)
    parser.add_argument("--patience", type=int, default=6)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--limit", type=int, help="images per class and split (smoke test)")
    parser.add_argument("--device", default="cuda" if torch.cuda.is_available() else "cpu")
    parser.add_argument("--no-pretrained", action="store_true")
    parser.add_argument("--init", help="start from this checkpoint (fine-tuning)")
    parser.add_argument(
        "--boost-source",
        action="append",
        default=[],
        metavar="NAME=FACTOR",
        help="draw images of a source this many times more often",
    )
    parser.add_argument(
        "--save-last",
        action="store_true",
        help="keep the final epoch instead of the best validation epoch",
    )
    parser.add_argument("--strong", action="store_true", help="heavier augmentation + mixing")
    parser.add_argument("--exclude-source", action="append", default=[])
    parser.add_argument("--name", default=time.strftime("%Y%m%d_%H%M%S"))
    args = parser.parse_args()

    random.seed(args.seed)
    np.random.seed(args.seed)
    torch.manual_seed(args.seed)
    classes = load_classes()
    rows = read_rows(args.data)
    if args.limit:
        seen, kept = Counter(), []
        for r in rows:
            seen[r["label"], r["split"]] += 1
            if seen[r["label"], r["split"]] <= args.limit:
                kept.append(r)
        rows = kept
    train_rows = [
        r for r in rows if r["split"] == "train" and r["source"] not in args.exclude_source
    ]
    val_rows = [r for r in rows if r["split"] == "val"]
    missing = set(classes) - {r["label"] for r in train_rows}
    if missing:
        raise SystemExit(f"no training images for: {sorted(missing)}")

    generator = torch.Generator().manual_seed(args.seed)
    common_args = dict(num_workers=args.workers, persistent_workers=args.workers > 0)
    train_loader = DataLoader(
        Leaves(train_rows, args.data, classes, True, args.strong),
        batch_size=args.batch,
        sampler=sampler_for(
            train_rows,
            generator,
            {k: float(v) for k, v in (b.split("=") for b in args.boost_source)},
        ),
        pin_memory=args.device == "cuda",
        drop_last=len(train_rows) > args.batch,
        **common_args,
    )
    val_loader = DataLoader(
        Leaves(val_rows, args.data, classes, False), batch_size=args.batch, **common_args
    )
    val_domain = np.array([r["domain"] for r in val_rows])

    model = build_model(len(classes), args.arch, pretrained=not args.no_pretrained).to(args.device)
    if args.init:
        start_from = torch.load(args.init, map_location=args.device, weights_only=True)
        model.load_state_dict(start_from["model"])
    optimiser = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=0.02)
    schedule = torch.optim.lr_scheduler.OneCycleLR(
        optimiser,
        max_lr=args.lr,
        total_steps=args.epochs * len(train_loader),
        pct_start=min(0.15, 2 / args.epochs) if args.epochs > 2 else 0.3,
        anneal_strategy="cos",
    )
    loss_fn = torch.nn.CrossEntropyLoss(label_smoothing=0.1)
    use_amp = args.device == "cuda"
    mix = v2.RandomChoice(
        [v2.MixUp(num_classes=len(classes), alpha=0.2), v2.CutMix(num_classes=len(classes))]
    )
    scaler = torch.amp.GradScaler("cuda", enabled=use_amp)

    run_dir = MODEL_DIR / "runs" / args.name
    run_dir.mkdir(parents=True, exist_ok=True)
    history, best, bad = [], -1.0, 0
    for epoch in range(1, args.epochs + 1):
        model.train()
        start, total, count = time.time(), 0.0, 0
        for images, labels in train_loader:
            images, labels = images.to(args.device), labels.to(args.device)
            if args.strong and random.random() < 0.5:
                images, labels = mix(images, labels)
            optimiser.zero_grad(set_to_none=True)
            with torch.autocast("cuda", enabled=use_amp):
                loss = loss_fn(model(images), labels)
            scaler.scale(loss).backward()
            scaler.step(optimiser)
            scaler.update()
            schedule.step()
            total += loss.item() * len(labels)
            count += len(labels)

        truth, preds = predict(model, val_loader, args.device)
        scores = {}
        for domain in ("lab", "field"):
            m = val_domain == domain
            if m.any():
                scores[domain] = float(
                    f1_score(
                        truth[m],
                        preds[m],
                        labels=np.unique(truth[m]),
                        average="macro",
                        zero_division=0,
                    )
                )
        score = float(np.mean(list(scores.values())))
        record = dict(epoch=epoch, train_loss=total / count, val_score=score, val_f1=scores)
        record["seconds"] = round(time.time() - start, 1)
        history.append(record)
        print(
            f"epoch {epoch:2d} loss {record['train_loss']:.3f} val {score:.4f} "
            + " ".join(f"{k}={v:.4f}" for k, v in scores.items())
            + f" ({record['seconds']}s)",
            flush=True,
        )
        checkpoint = {"model": model.state_dict(), "arch": args.arch, "classes": classes}
        if score > best:
            best, bad = score, 0
            if not args.save_last:
                torch.save(checkpoint, run_dir / "best.pt")
        else:
            bad += 1
            if bad >= args.patience:
                print(f"early stop: no improvement for {args.patience} epochs")
                break

    if args.save_last:
        torch.save(checkpoint, run_dir / "best.pt")
    summary = dict(
        name=args.name,
        config=vars(args),
        git_commit=git_commit(),
        counts={"train": len(train_rows), "val": len(val_rows)},
        best_val_score=best,
        history=history,
    )
    summary["config"]["data"] = Path(args.data).name  # no absolute paths in summaries
    (MODEL_DIR / "runs" / f"summary_{args.name}.json").write_text(json.dumps(summary, indent=2))
    print(f"best val {best:.4f}  weights: runs/{args.name}/best.pt")


if __name__ == "__main__":
    main()
