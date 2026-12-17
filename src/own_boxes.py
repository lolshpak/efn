"""Boxes drawn by hand on our own photos (data/Own-Photos/labels_yolo) and helpers for cross-validation.

Labels are YOLO format (class cx cy w h, all as fractions of the image), so they apply to the full-size photos even
though the Roboflow export was a stretched 512x512 copy. Raw boxes are kept as drawn; training pads them (see PAD)
because several boxes clip the first or last digit of the date.
"""
from __future__ import annotations

import random
import shutil
from pathlib import Path

PAD = (0.35, 0.40)   # extra width / height on EACH side, as a fraction of the drawn box

Box = tuple[float, float, float, float]   # cx, cy, w, h  (fractions)


def read_yolo(path: str | Path) -> list[Box]:
    path = Path(path)
    if not path.exists():
        return []
    boxes = []
    for line in path.read_text().splitlines():
        parts = line.split()
        if len(parts) >= 5:
            boxes.append(tuple(float(v) for v in parts[1:5]))
    return boxes


def pad_box(box: Box, pad: tuple[float, float] = PAD) -> Box:
    cx, cy, w, h = box
    x1, x2 = max(0.0, cx - w / 2 * (1 + 2 * pad[0])), min(1.0, cx + w / 2 * (1 + 2 * pad[0]))
    y1, y2 = max(0.0, cy - h / 2 * (1 + 2 * pad[1])), min(1.0, cy + h / 2 * (1 + 2 * pad[1]))
    return ((x1 + x2) / 2, (y1 + y2) / 2, x2 - x1, y2 - y1)


def to_xyxy(box: Box, width: int, height: int) -> tuple[float, float, float, float]:
    cx, cy, w, h = box
    return ((cx - w / 2) * width, (cy - h / 2) * height, (cx + w / 2) * width, (cy + h / 2) * height)


def iou(a: tuple[float, float, float, float], b: tuple[float, float, float, float]) -> float:
    ix = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    iy = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = ix * iy
    union = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / union if union > 0 else 0.0


def assign_folds(files: list[str], k: int = 5, seed: int = 0) -> dict[str, int]:
    """Every photo goes to exactly one fold; deterministic."""
    shuffled = sorted(files)
    random.Random(seed).shuffle(shuffled)
    return {f: i % k for i, f in enumerate(shuffled)}


def write_fold_dataset(root: Path, out_dir: Path, train_files: list[str], val_files: list[str],
                       pad: tuple[float, float] = PAD) -> Path:
    """Build an ultralytics dataset folder. Photos without a box become negative examples (empty label file)."""
    if out_dir.exists():
        shutil.rmtree(out_dir)
    for split, files in (("train", train_files), ("val", val_files)):
        (out_dir / split / "images").mkdir(parents=True)
        (out_dir / split / "labels").mkdir(parents=True)
        for f in files:
            stem = Path(f).stem
            shutil.copy(root / "data/Own-Photos/images" / f, out_dir / split / "images" / f)
            boxes = [pad_box(b, pad) for b in read_yolo(root / "data/Own-Photos/labels_yolo" / f"{stem}.txt")]
            text = "".join("0 " + " ".join(f"{v:.6f}" for v in b) + "\n" for b in boxes)
            (out_dir / split / "labels" / f"{stem}.txt").write_text(text)
    (out_dir / "data.yaml").write_text(
        f"path: {out_dir}\ntrain: train/images\nval: val/images\nnc: 1\nnames: ['date']\n")
    return out_dir / "data.yaml"


def localization(pred_xyxy: list[tuple[float, float, float, float]], true_xyxy: list[tuple[float, float, float, float]],
                 thr: float = 0.5) -> dict:
    """hit: some predicted box overlaps a true box with IoU >= thr. false_boxes: predicted boxes matching no true box."""
    matched = [any(iou(p, t) >= thr for t in true_xyxy) for p in pred_xyxy]
    return {"n_true": len(true_xyxy), "n_pred": len(pred_xyxy),
            "hit": bool(true_xyxy) and any(matched), "false_boxes": matched.count(False)}
