"""Pictures to show the work: result charts and preprocessing outputs, as PNGs and one PDF.

  python report.py [--model krishinetra.onnx] [--calibration calibration.json]
                   [--label "Model v2"] [--previous runs/F_finetune/model.onnx] [--out runs/report]

Reads data/processed and the run summaries; changes nothing. Test numbers are computed
from the ONNX file given, so the charts always describe that model.
"""

import argparse
import csv
import json
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import onnxruntime as ort  # noqa: E402
import torch  # noqa: E402
from PIL import Image, ImageOps  # noqa: E402
from torchvision.transforms import v2  # noqa: E402

from common import IMAGE_SIZE, MEAN, MODEL_DIR, STD, build_model, load_classes, preprocess  # noqa: E402
from evaluate import crop_filtered, logits_for  # noqa: E402
from train import Leaves, replace_background  # noqa: E402

sys.path.insert(0, str(MODEL_DIR / "data"))
from prepare import NEAR_DISTANCE, phash_variants  # noqa: E402

BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
INK, MUTED, GRID = "#191919", "#666666", "#e4e4e4"
NEW_SOURCES = {"potato_indonesia", "rice_dhan", "potato_irish", "potato_ethiopia", "tomato_bd2025"}
TESTS = [
    ("test_lab", "Lab photos (PlantVillage)"),
    ("test_field_seen", "Field photos, same collections as training"),
    ("test_plantdoc", "Web field photos (PlantDoc)"),
    ("test_new_field", "Potato farm never seen (Indonesia)"),
    ("test_rice_field", "Whole-plant paddy field photos"),
]
RUNS = [
    ("small_v2", "Small, basic\naugmentation"),
    ("B_strong", "Small, strong\naugmentation"),
    ("C_strong_pd", "Small + half of\nPlantDoc"),
    ("D_large_pd", "Large + half of\nPlantDoc"),
    ("F_finetune", "Large,\nfine-tuned (v1)"),
    ("G_farm_warm", "More farm\nphotos (v2)"),
]

plt.rcParams.update(
    {
        "font.family": ["Segoe UI", "DejaVu Sans"],
        "font.size": 11,
        "text.color": INK,
        "axes.edgecolor": GRID,
        "axes.labelcolor": MUTED,
        "xtick.color": MUTED,
        "ytick.color": INK,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.titlelocation": "left",
        "axes.titleweight": "bold",
        "legend.frameon": False,
    }
)


def short(name):
    return name.replace("_", " ").replace("bacterial leaf blight", "bact. blight")


class Report:
    def __init__(self, out):
        self.out = out
        self.pages = []
        out.mkdir(parents=True, exist_ok=True)

    def save(self, fig, name, note=""):
        if note:
            fig.text(
                0.01,
                min(-0.01, self.floor(fig)),
                note,
                ha="left",
                va="top",
                fontsize=9.5,
                color=MUTED,
            )
        path = self.out / f"{name}.png"
        fig.savefig(path, dpi=150, bbox_inches="tight", facecolor="white", pad_inches=0.25)
        plt.close(fig)
        self.pages.append(path)
        print("wrote", path.name, flush=True)

    @staticmethod
    def floor(fig):
        """Lowest point any label reaches, as a fraction of the figure height."""
        fig.canvas.draw()
        box = fig.get_tightbbox(fig.canvas.get_renderer())
        return box.y0 / fig.get_figheight() - 0.02

    def pdf(self, name):
        """Every picture on its own landscape page."""
        pages = []
        for path in self.pages:
            page = Image.new("RGB", (1754, 1240), "white")
            picture = ImageOps.contain(Image.open(path).convert("RGB"), (1674, 1160))
            page.paste(picture, ((1754 - picture.width) // 2, (1240 - picture.height) // 2))
            pages.append(page)
        pages[0].save(self.out / name, save_all=True, append_images=pages[1:], resolution=150)
        print("wrote", name)


def bar_ends(ax, bars, values, fmt="{:.0%}"):
    for bar, value in zip(bars, values):
        ax.text(
            bar.get_width() + 0.01,
            bar.get_y() + bar.get_height() / 2,
            fmt.format(value),
            va="center",
            fontsize=10,
        )


def percent_axis(ax, which="x"):
    axis = ax.xaxis if which == "x" else ax.yaxis
    axis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0, decimals=0))
    ax.grid(axis=which, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


class Scores:
    """Predictions of one ONNX model on every test split."""

    def __init__(self, model, rows, data, classes):
        session = ort.InferenceSession(str(model), providers=["CPUExecutionProvider"])
        self.classes, self.parts = classes, {}
        for split, _ in TESTS:
            part = [r for r in rows if r["split"] == split]
            if part:
                truth = np.array([classes.index(r["label"]) for r in part])
                logits = logits_for(session, [data / r["path"] for r in part])
                self.parts[split] = (truth, logits)

    def accuracy(self, split, crop_known):
        truth, logits = self.parts[split]
        preds = crop_filtered(logits, truth, self.classes) if crop_known else logits.argmax(1)
        return float((preds == truth).mean()), len(truth)


def chart_before_after(report, scores, previous):
    names = [(s, t) for s, t in TESTS if s in scores.parts]
    fig, ax = plt.subplots(figsize=(10, 1.1 * len(names) + 1.4))
    y = np.arange(len(names))
    for offset, model, color, text in [
        (-0.19, previous, ORANGE, "v1, before the new farm photos"),
        (0.19, scores, BLUE, "v2, after"),
    ]:
        values = [model.accuracy(s, True)[0] for s, _ in names]
        bars = ax.barh(y + offset, values, 0.36, color=color, label=text)
        bar_ends(ax, bars, values)
    ax.set_yticks(y, [f"{t}\n{scores.accuracy(s, True)[1]} photos" for s, t in names])
    ax.invert_yaxis()
    ax.set_xlim(0, 1.12)
    percent_axis(ax)
    ax.legend(loc="lower center", bbox_to_anchor=(0.4, 1.0), ncol=2)
    ax.set_title("What adding farm photos changed (crop chosen)", pad=30)
    report.save(
        fig,
        "00_before_after_farm_photos",
        "v2 trained on the other half of the whole-plant paddy set, so that gain is not proof "
        "for new farms.",
    )


def chart_test_sets(report, scores, label):
    names = [(s, t) for s, t in TESTS if s in scores.parts]
    fig, ax = plt.subplots(figsize=(10, 1.1 * len(names) + 1.4))
    y = np.arange(len(names))
    for offset, known, color, text in [
        (-0.19, True, BLUE, "Crop chosen by the user"),
        (0.19, False, ORANGE, "All 11 classes open"),
    ]:
        values = [scores.accuracy(s, known)[0] for s, _ in names]
        bars = ax.barh(y + offset, values, 0.36, color=color, label=text)
        bar_ends(ax, bars, values)
    ax.set_yticks(y, [f"{t}\n{scores.accuracy(s, True)[1]} photos" for s, t in names])
    ax.invert_yaxis()
    ax.set_xlim(0, 1.12)
    percent_axis(ax)
    ax.legend(loc="lower center", bbox_to_anchor=(0.4, 1.0), ncol=2)
    ax.set_title(f"{label}: share of test photos answered correctly", pad=30)
    report.save(
        fig,
        "01_accuracy_by_test_set",
        "None of these exact photos were trained on. The model did train on the other half of the "
        "whole-plant paddy set.",
    )


def chart_per_class(report, scores, label):
    truth, logits = scores.parts["test_plantdoc"]
    classes = scores.classes
    preds = crop_filtered(logits, truth, classes)
    present = sorted(set(truth.tolist()))
    recall = [float((preds[truth == c] == c).mean()) for c in present]
    counts = [int((truth == c).sum()) for c in present]
    fig, ax = plt.subplots(figsize=(9, 0.55 * len(present) + 1.2))
    bars = ax.barh(
        [f"{short(classes[c])} ({n})" for c, n in zip(present, counts)], recall, 0.6, color=BLUE
    )
    bar_ends(ax, bars, recall)
    ax.invert_yaxis()
    ax.set_xlim(0, 1.1)
    percent_axis(ax)
    ax.set_title(f"{label}: share of each disease found, web field photos (crop chosen)")
    report.save(
        fig,
        "02_per_disease_field",
        "Number of test photos in brackets. Small counts: expect swings of several points.",
    )

    columns = sorted({int(p) for p in preds} | set(present))
    matrix = np.array(
        [[int(((truth == t) & (preds == p)).sum()) for p in columns] for t in present]
    )
    share = matrix / matrix.sum(1, keepdims=True)
    fig, ax = plt.subplots(figsize=(9, 6))
    ramp = matplotlib.colors.LinearSegmentedColormap.from_list("blue", ["#f4f8fe", BLUE, "#0b3a75"])
    ax.imshow(share, cmap=ramp, vmin=0, vmax=1)
    ax.set_xticks(
        range(len(columns)), [short(classes[c]) for c in columns], rotation=35, ha="right"
    )
    ax.set_yticks(range(len(present)), [short(classes[c]) for c in present])
    for (r, c), n in np.ndenumerate(matrix):
        if n:
            ax.text(c, r, n, ha="center", va="center", color="white" if share[r, c] > 0.45 else INK)
    ax.set_xlabel("model said")
    ax.set_ylabel("photo was labelled")
    fig.tight_layout()
    ax.set_title(f"{label}: what gets confused with what (web field photos)")
    report.save(
        fig,
        "03_confusion_field",
        "The dark diagonal is correct answers; anything off it is a mix-up.",
    )


def chart_threshold(report, scores, calibration, label):
    truth, logits = scores.parts["test_plantdoc"]
    classes = scores.classes
    crops = np.array([c.split("_")[0] for c in classes])
    masked = np.where(crops[None, :] == crops[truth][:, None], logits, -np.inf)
    z = masked / calibration["temperature"]
    probs = np.exp(z - z.max(1, keepdims=True))
    probs /= probs.sum(1, keepdims=True)
    confidence, right = probs.max(1), probs.argmax(1) == truth
    cuts = np.linspace(0.3, 0.95, 66)
    answered = [(confidence >= c).mean() for c in cuts]
    accuracy = [right[confidence >= c].mean() if (confidence >= c).any() else np.nan for c in cuts]
    chosen = calibration["confidence_threshold"]
    fig, ax = plt.subplots(figsize=(9, 4.6))
    for values, color, text in [
        (accuracy, BLUE, "Correct, among answered photos"),
        (answered, ORANGE, "Photos answered"),
    ]:
        ax.plot(cuts, values, color=color, linewidth=2, label=text)
        at = float(np.interp(chosen, cuts, values))
        ax.plot(
            chosen, at, "o", markersize=8, color=color, markeredgecolor="white", markeredgewidth=2
        )
        ax.annotate(f"{at:.0%}", (chosen, at), textcoords="offset points", xytext=(8, 4))
    ax.axvline(chosen, color=MUTED, linewidth=1)
    ax.text(chosen, 0.04, f" threshold {chosen:.2f}", color=MUTED)
    ax.set_ylim(0, 1.05)
    ax.set_xlabel("confidence needed before answering")
    percent_axis(ax, "y")
    ax.legend(loc="lower left", bbox_to_anchor=(0, 0.12))
    ax.set_title(f"{label}: why unsure photos are sent back for a retake")
    report.save(
        fig,
        "04_retake_threshold",
        "Web field test photos, crop chosen. The threshold was set on separate tuning photos.",
    )


@torch.no_grad()
def chart_runs(report, rows, data, classes):
    dev = [r for r in rows if r["split"] == "dev_plantdoc"]
    batch = torch.from_numpy(np.stack([preprocess(data / r["path"]) for r in dev]))
    truth = np.array([classes.index(r["label"]) for r in dev])
    names, free, known = [], [], []
    for run, text in RUNS:
        weights = MODEL_DIR / "runs" / run / "best.pt"
        if not weights.is_file():
            continue
        checkpoint = torch.load(weights, map_location="cpu", weights_only=True)
        model = build_model(len(classes), checkpoint["arch"])
        model.load_state_dict(checkpoint["model"])
        logits = model.eval()(batch).numpy()
        names.append(text)
        free.append(float((logits.argmax(1) == truth).mean()))
        known.append(float((crop_filtered(logits, truth, classes) == truth).mean()))
    fig, ax = plt.subplots(figsize=(10, 4.8))
    x = np.arange(len(names))
    for offset, values, color, text in [
        (-0.19, known, BLUE, "Crop chosen"),
        (0.19, free, ORANGE, "All classes open"),
    ]:
        bars = ax.bar(x + offset, values, 0.36, color=color, label=text)
        for bar, value in zip(bars, values):
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                value + 0.012,
                f"{value:.0%}",
                ha="center",
                fontsize=10,
            )
    ax.set_xticks(x, names)
    ax.set_ylim(0, 1)
    percent_axis(ax, "y")
    ax.legend(loc="upper left", ncol=2)
    ax.set_title("Comparison of the training runs")
    report.save(
        fig,
        "05_model_comparison",
        f"{len(dev)} tuning photos from one source (PlantDoc). A few points here is only a few "
        "photos.",
    )


def chart_training(report):
    runs = []
    for name, text in [
        ("D_large_pd", "Main training"),
        ("F_finetune", "Fine-tuning"),
        ("G_farm_warm", "Farm photo round"),
    ]:
        path = MODEL_DIR / "runs" / f"summary_{name}.json"
        if path.is_file():
            runs.append((text, json.loads(path.read_text())["history"]))
    fig, axes = plt.subplots(
        2,
        len(runs),
        figsize=(11, 6),
        sharey="row",
        squeeze=False,
        gridspec_kw={"width_ratios": [len(h) for _, h in runs]},
    )
    for column, (text, history) in enumerate(runs):
        epochs = [h["epoch"] for h in history]
        axes[0][column].plot(epochs, [h["train_loss"] for h in history], color=BLUE, linewidth=2)
        axes[1][column].plot(epochs, [h["val_score"] for h in history], color=BLUE, linewidth=2)
        axes[0][column].set_title(f"{text}: {len(history)} epochs")
        axes[1][column].set_xlabel("epoch")
        for row in (0, 1):
            axes[row][column].xaxis.set_major_locator(matplotlib.ticker.MaxNLocator(integer=True))
        for row in (0, 1):
            axes[row][column].grid(axis="y", color=GRID)
    axes[0][0].set_ylabel("training loss (lower is better)")
    axes[1][0].set_ylabel("validation score (higher is better)")
    fig.tight_layout()
    report.save(
        fig,
        "06_training_curves",
        "Validation photos come from the training collections, so these scores are far higher "
        "than field accuracy. The set grew in the last round.",
    )


def chart_data(report, rows, classes):
    train = Counter((r["label"], r["source"] in NEW_SOURCES) for r in rows if r["split"] == "train")
    fig, ax = plt.subplots(figsize=(10, 6))
    first = [train[c, False] for c in classes]
    added = [train[c, True] for c in classes]
    names = [short(c) for c in classes]
    ax.barh(names, first, 0.65, color=BLUE, label="First round (model v1)")
    ax.barh(
        names,
        added,
        0.65,
        left=first,
        color=ORANGE,
        edgecolor="white",
        linewidth=1.5,
        label="Added in the second round (model v2)",
    )
    for i, (a, b) in enumerate(zip(first, added)):
        ax.text(a + b + 15, i, f"{a + b}" + (f"  (+{b})" if b else ""), va="center", fontsize=10)
    ax.invert_yaxis()
    ax.set_xlim(0, max(a + b for a, b in zip(first, added)) * 1.18)
    ax.grid(axis="x", color=GRID)
    ax.set_axisbelow(True)
    ax.legend(loc="lower right")
    ax.set_title("Training photos per class")
    report.save(
        fig,
        "07_training_photos_per_class",
        "Counts after removing duplicates. Test and validation photos are not included.",
    )


def chart_removed(report):
    removed = Counter()
    for name in ("summary_data.json", "summary_data_farm.json"):
        path = MODEL_DIR / "runs" / name
        if path.is_file():
            for reason, count in json.loads(path.read_text())["removed"].items():
                removed[reason.split(": ")[-1].split(" ")[0]] += count
    items = removed.most_common()
    fig, ax = plt.subplots(figsize=(9, 0.42 * len(items) + 1.4))
    bars = ax.barh([k.replace("_", " ") for k, _ in items], [v for _, v in items], 0.65, color=BLUE)
    for bar, (_, value) in zip(bars, items):
        ax.text(value, bar.get_y() + bar.get_height() / 2, f" {value:,}", va="center", fontsize=10)
    ax.invert_yaxis()
    ax.grid(axis="x", color=GRID)
    ax.set_axisbelow(True)
    ax.set_title(f"Preprocessing: {sum(removed.values()):,} copied or conflicting photos removed")
    report.save(
        fig,
        "13_duplicates_removed",
        "By source. Copies are removed before splitting, "
        "so a test photo cannot also be a training photo.",
    )


def tensor_to_image(tensor):
    pixels = tensor.numpy().transpose(1, 2, 0) * np.array(STD) + np.array(MEAN)
    return np.clip(pixels, 0, 1)


def grid(images, titles, columns, heading, size=2.6):
    rows = (len(images) + columns - 1) // columns
    fig, axes = plt.subplots(
        rows, columns, figsize=(size * columns, (size + 0.4) * rows + 0.5), squeeze=False
    )
    for i, ax in enumerate(axes.flat):
        ax.axis("off")
        if i < len(images):
            ax.imshow(images[i])
            ax.set_title(titles[i], fontsize=10, fontweight="normal", loc="center")
    fig.suptitle(heading, x=0.01, ha="left", fontweight="bold")
    fig.tight_layout(h_pad=1.5)
    return fig


def show_preprocessing(report, photo):
    original = ImageOps.exif_transpose(Image.open(photo)).convert("RGB")
    squeezed = original.resize((IMAGE_SIZE, IMAGE_SIZE), Image.BILINEAR)
    array = preprocess(original)
    fig, axes = plt.subplots(1, 5, figsize=(16, 3.9))
    for ax in axes:
        ax.axis("off")
    axes[0].imshow(original)
    axes[0].set_title(
        f"1. Photo, upright, RGB\n{original.width} x {original.height}", loc="center", fontsize=11
    )
    axes[1].imshow(squeezed)
    axes[1].set_title(f"2. Resized\n{IMAGE_SIZE} x {IMAGE_SIZE}", loc="center", fontsize=11)
    for ax, channel, name in zip(axes[2:], array, ("red", "green", "blue")):
        ax.imshow(channel, cmap="gray")
        ax.set_title(
            f"3. Normalised {name}\n{channel.min():.2f} to {channel.max():.2f}",
            loc="center",
            fontsize=11,
        )
    fig.suptitle(
        "Preprocessing: what happens to every photo before the model sees it",
        x=0.01,
        ha="left",
        fontweight="bold",
    )
    fig.tight_layout()
    report.save(
        fig,
        "08_preprocessing_steps",
        f"Output given to the model: array of shape 1 x 3 x {IMAGE_SIZE} x {IMAGE_SIZE}. "
        f"Normalisation: scale to 0-1, subtract {MEAN}, divide by {STD}.",
    )


def show_augmentation(report, rows, data, classes):
    train = [r for r in rows if r["split"] == "train" and r["source"] not in NEW_SOURCES]
    # a PlantVillage leaf fills most of the frame, so the random crops still contain leaf
    full = [r for r in train if r["label"] == "tomato_early_blight" and r["domain"] == "lab"]
    one = random.Random(3).choice(full)
    torch.manual_seed(5)
    random.seed(5)
    dataset = Leaves([one], data, classes, True, True)
    dataset.backgrounds = []
    variants = [tensor_to_image(dataset[0][0]) for _ in range(11)]
    original = Image.open(data / one["path"]).convert("RGB")
    fig = grid(
        [original, *variants],
        ["original", *[f"variant {i}" for i in range(1, 12)]],
        6,
        "Augmentation: one training photo, as the model meets it in different epochs",
    )
    report.save(
        fig,
        "09_augmentation",
        "Random crops, flips, angles, colour changes, blur, compression and hidden patches. "
        "Training photos only. Now and then one comes out extreme, like variant 8.",
    )

    lab = [r for r in train if r["domain"] == "lab"]
    backs = [r["path"] for r in train if r["domain"] == "field"]
    pick = random.Random(11)
    images, titles = [], []
    random.seed(11)
    for r in pick.sample(lab, 40):
        before = Image.open(data / r["path"]).convert("RGB")
        after = replace_background(
            before.copy(), Image.open(data / pick.choice(backs)).convert("RGB")
        )
        if np.array_equal(np.array(before), np.array(after)):
            continue
        images += [before, after]
        titles += ["lab photo", "new background"]
        if len(images) == 12:
            break
    fig = grid(images, titles, 6, "Augmentation: plain lab backgrounds swapped for farm pictures")
    report.save(
        fig,
        "10_background_replacement",
        "So the model cannot learn that a grey table means a disease. "
        "A simple colour rule cuts the leaf out, so edges are sometimes rough.",
    )

    chosen = random.Random(2).sample(train, 8)
    torch.manual_seed(2)
    plain = Leaves(chosen, data, classes, False)
    squares = []
    for r in chosen:
        picture = Image.open(data / r["path"]).convert("RGB").resize((IMAGE_SIZE, IMAGE_SIZE))
        squares.append(plain.transform(picture))
    batch = torch.stack(squares)
    labels = torch.tensor([classes.index(r["label"]) for r in chosen])
    mixed, _ = v2.MixUp(num_classes=len(classes), alpha=1.0)(batch, labels)
    cut, _ = v2.CutMix(num_classes=len(classes))(batch, labels)
    images = [tensor_to_image(t) for t in [*mixed[:4], *cut[:4]]]
    fig = grid(
        images,
        ["MixUp"] * 4 + ["CutMix"] * 4,
        4,
        "Augmentation: two photos blended (MixUp) or patched together (CutMix)",
    )
    report.save(
        fig,
        "11_mixup_cutmix",
        "The answer the model is trained towards is shared between the two diseases "
        "in the same proportion.",
    )


def show_duplicates(report, raw):
    """Find real groups of copies in the paddy set that ships rotated and mirrored images."""
    folder = raw / "rice_sethy"
    files = sorted(p for p in folder.rglob("*") if p.suffix.lower() in {".jpg", ".jpeg", ".png"})
    if not files:
        print("skipped duplicates picture: data/raw/rice_sethy not extracted")
        return
    files = random.Random(0).sample(files, min(1500, len(files)))
    hashes = np.array(
        [phash_variants(Image.open(p).convert("RGB")) for p in files], dtype=np.uint64
    )
    groups, used = [], set()
    for a in range(len(files)):
        if a in used:
            continue
        near = np.nonzero(np.bitwise_count(hashes ^ hashes[a, 0]).min(axis=1) <= NEAR_DISTANCE)[0]
        used.update(near.tolist())
        if len(near) >= 5:
            groups.append(near[:6].tolist())
        if len(groups) == 3:
            break
    images, titles = [], []
    for group in groups:
        for position in range(6):
            if position < len(group):
                images.append(Image.open(files[group[position]]).convert("RGB").resize((220, 220)))
                titles.append("kept" if position == 0 else "removed")
            else:
                images.append(np.ones((220, 220, 3)))
                titles.append("")
    fig = grid(
        images,
        titles,
        6,
        "Preprocessing: copies found by perceptual hash (turned or mirrored versions included)",
        2.2,
    )
    report.save(
        fig,
        "12_duplicate_examples",
        "Real groups from one paddy collection. Only the first of each group is kept.",
    )


@torch.no_grad()
def predict_one(session, photo, crop, classes, temperature):
    logits = session.run(["logits"], {"input": preprocess(photo)[None]})[0][0]
    allowed = [i for i, c in enumerate(classes) if c.startswith(crop + "_")]
    z = logits[allowed] / temperature
    probs = np.exp(z - z.max())
    probs /= probs.sum()
    best = int(probs.argmax())
    return allowed[best], float(probs[best])


def show_gradcam(report, model, checkpoint, samples, calibration, classes, label):
    if not (Path(checkpoint).is_file() and Path(samples).is_dir()):
        return
    from explain import Explainer

    session = ort.InferenceSession(str(model), providers=["CPUExecutionProvider"])
    explainer = Explainer(checkpoint)
    right, wrong = [], []
    for path in sorted(Path(samples).rglob("*.jpg")):
        crop = path.parent.name
        truth = next(
            (
                c
                for c in classes
                if c.startswith(crop) and path.name.startswith(c[len(crop) + 1 :] + "_")
            ),
            None,
        )
        index, confidence = predict_one(session, path, crop, classes, calibration["temperature"])
        (right if classes[index] == truth else wrong).append((path, truth, index, confidence))

    def spread(items, count):
        """Take turns between the crops, in a fixed random order."""
        shuffled = random.Random(1).sample(items, len(items))
        by_crop = defaultdict(list)
        for item in shuffled:
            by_crop[item[0].parent.name].append(item)
        pools, chosen = list(by_crop.values()), []
        while len(chosen) < count and any(pools):
            for pool in pools:
                if pool and len(chosen) < count:
                    chosen.append(pool.pop())
        return chosen

    picked = spread(right, 4) + spread(wrong, 2)
    fig, axes = plt.subplots(2, len(picked), figsize=(2.8 * len(picked), 6.2), squeeze=False)
    for column, (path, truth, index, confidence) in enumerate(picked):
        image = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
        view = image.resize((360, 360))
        cam = explainer.run(preprocess(image), index)[0]
        heat = (
            np.array(
                Image.fromarray((cam * 255).astype(np.uint8)).resize((360, 360), Image.BICUBIC)
            )
            / 255
        )
        axes[0][column].imshow(view)
        axes[1][column].imshow(view)
        axes[1][column].imshow(heat, cmap="jet", alpha=0.45, vmin=0, vmax=1)
        mark = "correct" if classes[index] == truth else "WRONG"
        axes[0][column].set_title(
            f"{mark}: {short(classes[index])} {confidence:.0%}\nlabelled {short(truth)}",
            fontsize=9,
            loc="center",
        )
        for row in (0, 1):
            axes[row][column].axis("off")
    fig.suptitle(
        f"{label}: Grad-CAM, where the model looked (red = most influence)",
        x=0.01,
        ha="left",
        fontweight="bold",
    )
    fig.tight_layout()
    report.save(
        fig,
        "14_gradcam_examples",
        "Held-out sample photos: four it got right and two it got wrong, picked at random. "
        "Shown resized to a square.",
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default=str(MODEL_DIR / "krishinetra.onnx"))
    parser.add_argument("--calibration", default=str(MODEL_DIR / "calibration.json"))
    parser.add_argument("--checkpoint", default=str(MODEL_DIR / "krishinetra.pt"))
    parser.add_argument("--data", default=str(MODEL_DIR / "data" / "processed"))
    parser.add_argument("--raw", default=str(MODEL_DIR / "data" / "raw"))
    parser.add_argument("--samples", default=str(MODEL_DIR / "demo_samples"))
    parser.add_argument("--label", default="Model v2")
    parser.add_argument("--previous", default=str(MODEL_DIR / "runs" / "F_finetune" / "model.onnx"))
    parser.add_argument("--out", default=str(MODEL_DIR / "runs" / "report"))
    args = parser.parse_args()

    classes = load_classes()
    data = Path(args.data)
    with open(data / "splits.csv", newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    calibration = json.loads(Path(args.calibration).read_text(encoding="utf-8"))
    report = Report(Path(args.out))
    for old in report.out.glob("*.png"):
        old.unlink()

    scores = Scores(args.model, rows, data, classes)
    if Path(args.previous).is_file():
        chart_before_after(report, scores, Scores(args.previous, rows, data, classes))
    chart_test_sets(report, scores, args.label)
    chart_per_class(report, scores, args.label)
    chart_threshold(report, scores, calibration, args.label)
    chart_runs(report, rows, data, classes)
    chart_training(report)
    chart_data(report, rows, classes)
    photo = sorted(Path(args.samples, "tomato").glob("late_blight_*plantdoc.jpg"))
    by_source = defaultdict(list)
    for r in rows:
        by_source[r["split"]].append(r)
    show_preprocessing(report, photo[0] if photo else data / by_source["test_plantdoc"][0]["path"])
    show_augmentation(report, rows, data, classes)
    show_duplicates(report, Path(args.raw))
    chart_removed(report)
    show_gradcam(
        report, args.model, args.checkpoint, args.samples, calibration, classes, args.label
    )
    report.pdf("KrishiNetra_results.pdf")


if __name__ == "__main__":
    main()
