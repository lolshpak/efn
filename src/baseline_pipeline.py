"""Lab 02 baseline: pretrained OCR (Tesseract, no training) reads dates from shelf-label crops.

Run from the repository root:
    python3 src/baseline_pipeline.py
Creates reports/baseline_metrics.json
"""
from __future__ import annotations

import json
import random
import re
import shutil
import sys
from pathlib import Path

import cv2
import numpy as np
import pytesseract

# Windows: the Tesseract installer does not always add itself to PATH; look in its default folders.
if not shutil.which("tesseract"):
    for _candidate in (r"C:\Program Files\Tesseract-OCR\tesseract.exe",
                       r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe"):
        if Path(_candidate).exists():
            pytesseract.pytesseract.tesseract_cmd = _candidate
            break

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "Date-Real"
OUT = ROOT / "reports" / "baseline_metrics.json"

SEED = 42
EVAL_FRACTION = 0.25
MONTHS = {m: i + 1 for i, m in enumerate(
    ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"])}
WHITELIST = "0123456789ABCDEFGHIJLMNOPRSTUVY"  # digits + letters used in month abbreviations


# ---------- data ----------
def load_annotations() -> dict:
    path = DATA / "annotations.json"
    if not path.exists():
        sys.exit(f"Missing {path}. See data/README.md for placement instructions.")
    ann = json.loads(path.read_text(encoding="utf-8"))
    missing = [n for n in ann if not (DATA / "images" / n).exists()]
    if missing:
        sys.exit(f"{len(missing)} images listed in annotations.json are missing, e.g. {missing[0]}")
    return ann


def norm_year(s: str) -> int | None:
    if not s.isdigit():
        return None
    y = int(s)
    return 2000 + y if y < 100 else y


def norm_month(s: str) -> int | None:
    s = s.upper()
    if s in MONTHS:
        return MONTHS[s]
    return int(s) if s.isdigit() and 1 <= int(s) <= 12 else None


def truth_from_annotation(entry: dict) -> dict:
    t = {"year": None, "month": None, "day": None}
    for a in entry["ann"]:
        v = a["transcription"]
        if a["cls"] == "year":
            t["year"] = norm_year(v)
        elif a["cls"] == "month":
            t["month"] = norm_month(v)
        else:
            t["day"] = int(v) if v.isdigit() else None
    return t


# ---------- baseline ----------
def preprocess(path: Path) -> np.ndarray:
    img = cv2.imread(str(path), cv2.IMREAD_GRAYSCALE)
    img = cv2.resize(img, None, fx=4, fy=4, interpolation=cv2.INTER_CUBIC)
    _, bw = cv2.threshold(img, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    border = np.concatenate([bw[0], bw[-1], bw[:, 0], bw[:, -1]])
    if border.mean() < 127:  # dark background -> make text dark on white
        bw = 255 - bw
    return cv2.copyMakeBorder(bw, 20, 20, 20, 20, cv2.BORDER_CONSTANT, value=255)


def ocr_text(path: Path) -> str:
    cfg = f"--psm 7 -c tessedit_char_whitelist={WHITELIST}"
    return pytesseract.image_to_string(preprocess(path), config=cfg).strip()


def parse_date(text: str) -> dict:
    """Fixed rules (no learning): turn OCR text into year/month/day."""
    p = {"year": None, "month": None, "day": None}
    tokens = re.findall(r"[A-Z]{3}|\d+", text.upper())
    if len(tokens) == 1 and len(tokens[0]) == 8:           # 20210523
        t = tokens[0]
        tokens = [t[:4], t[4:6], t[6:]]
    month_names = [t for t in tokens if t in MONTHS]
    nums = [t for t in tokens if t.isdigit()]
    if month_names:
        p["month"] = MONTHS[month_names[0]]
    year_tok = next((t for t in nums if len(t) == 4), None)
    if year_tok:
        idx = nums.index(year_tok)
        p["year"] = int(year_tok)
        rest = nums[:idx] + nums[idx + 1:]
        if p["month"] is None:
            # year first -> Y M D ; year last -> D M Y
            order = rest if idx == 0 else rest[::-1]
            if order:
                p["month"] = norm_month(order[0])
            if len(order) > 1 and order[1].isdigit():
                p["day"] = int(order[1])
        elif rest and rest[0].isdigit():
            p["day"] = int(rest[0])
    else:
        if len(nums) >= 3 and not month_names:             # assume D M YY
            p["day"], p["month"], p["year"] = int(nums[0]), norm_month(nums[1]), norm_year(nums[2])
        elif len(nums) >= 2 and month_names:
            p["day"], p["year"] = int(nums[0]), norm_year(nums[1])
        elif len(nums) == 2:                               # M D
            p["month"], p["day"] = norm_month(nums[0]), int(nums[1])
    return p


# ---------- evaluation ----------
def split_names(names: list[str]) -> tuple[list[str], list[str]]:
    rng = random.Random(SEED)
    shuffled = sorted(names)
    rng.shuffle(shuffled)
    n_eval = round(len(shuffled) * EVAL_FRACTION)
    return shuffled[n_eval:], shuffled[:n_eval]            # (development, held-out evaluation)


def score(names: list[str], ann: dict) -> dict:
    exact = 0
    comp = {"year": [0, 0], "month": [0, 0], "day": [0, 0]}
    empty = 0
    for n in names:
        truth = truth_from_annotation(ann[n])
        text = ocr_text(DATA / "images" / n)
        pred = parse_date(text)
        empty += text == ""
        ok = True
        for k, tv in truth.items():
            if tv is None:                                  # component not printed on label
                continue
            comp[k][1] += 1
            hit = pred[k] == tv
            comp[k][0] += hit
            ok &= hit
        exact += ok
    total = len(names)
    return {
        "n": total,
        "full_date_exact_match": round(exact / total, 4),
        "component_accuracy": {k: round(a / b, 4) if b else None for k, (a, b) in comp.items()},
        "empty_ocr_output": empty,
    }


def main() -> None:
    ann = load_annotations()
    dev, held_out = split_names(list(ann))
    held_out_result = score(held_out, ann)
    dev_result = score(dev, ann)
    result = {
        "experiment": "date_ocr_baseline_v1",
        "data": f"{len(ann)} cropped expiry-date images (Date-Real) with year/month/day annotations",
        "evaluation": f"{len(held_out)} images held out (random split, seed {SEED}); "
                      f"{len(dev)} remaining images used only to sanity-check the parsing rules",
        "model": "pretrained Tesseract OCR 5 (no training), OpenCV upscale + Otsu preprocessing, "
                 "fixed rule-based date parser",
        "metric": {"name": "full-date exact match accuracy (held-out)",
                   "value": held_out_result["full_date_exact_match"]},
        "held_out": held_out_result,
        "development": dev_result,
        "limitation": "images are pre-cropped date regions, not full product photos; random split "
                      "may place photos of the same product/label in both parts; small sample; "
                      "date layout (D-M-Y vs Y-M-D) is guessed by rules",
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
