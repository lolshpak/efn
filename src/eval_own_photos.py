"""Pilot test on our own whole-package photos (data/Own-Photos).

Chain tested here: whole photo -> OCR -> every dd.mm.yy(yy) found -> expiry = the LATEST date found.
There is no date locator yet, so Tesseract reads the entire photo. Replace `find_dates` with
"locator -> crop -> OCR" later and re-run to compare.

Run from the repository root:  python3 src/eval_own_photos.py
Creates reports/own_photos_baseline.json
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import shutil
import sys
from datetime import date
from pathlib import Path

import cv2
import pytesseract

ROOT = Path(__file__).resolve().parents[1]
if not shutil.which("tesseract"):
    for c in (r"C:\Program Files\Tesseract-OCR\tesseract.exe", r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe"):
        if Path(c).exists():
            pytesseract.pytesseract.tesseract_cmd = c
            break

DATE_RE = re.compile(r"(?<!\d)(\d{2})[./](\d{2})[./](\d{4}|\d{2})(?!\d)")
CFG = "--psm 11 -c tessedit_char_whitelist=0123456789./:"


def parse_dates(text: str) -> set[date]:
    found = set()
    for d, m, y in DATE_RE.findall(text):
        y = int(y) + (2000 if len(y) == 2 else 0)
        try:
            found.add(date(y, int(m), int(d)))
        except ValueError:
            pass
    return {d for d in found if 2015 <= d.year <= 2040}


def find_dates(image_path: Path) -> set[date]:
    """Baseline finder: OCR the whole photo at two scales."""
    gray = cv2.imread(str(image_path), cv2.IMREAD_GRAYSCALE)
    found: set[date] = set()
    for scale in (1.0, 2.0):
        img = cv2.resize(gray, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC) if scale != 1 else gray
        found |= parse_dates(pytesseract.image_to_string(img, config=CFG))
    return found


def parse_label(s: str) -> date | None:
    """Full dates only. Month-only labels (2027-02) cannot be scored exactly and are skipped."""
    return date.fromisoformat(s) if re.fullmatch(r"\d{4}-\d{2}-\d{2}", s or "") else None


def evaluate(find, experiment: str, method: str, out_name: str, boxes_of=None) -> dict:
    rows = list(csv.DictReader((ROOT / "data/Own-Photos/labels.csv").open(encoding="utf-8")))
    outcome = {"correct": 0, "no date found (check by hand)": 0, "read LATER than truth (unsafe)": 0,
               "read EARLIER than truth": 0}
    per_photo, scored = [], 0
    for r in rows:
        truth = parse_label(r["expiry_date"])
        if truth is None:
            continue
        scored += 1
        dates = find(ROOT / "data/Own-Photos/images" / r["file"])
        guess = max(dates) if dates else None
        key = ("no date found (check by hand)" if guess is None else "correct" if guess == truth else
               "read LATER than truth (unsafe)" if guess > truth else "read EARLIER than truth")
        outcome[key] += 1
        item = {"file": r["file"], "truth": truth.isoformat(), "guess": guess.isoformat() if guess else None,
                "dates_found": sorted(d.isoformat() for d in dates), "outcome": key}
        if boxes_of:
            item["boxes"] = boxes_of()
        per_photo.append(item)
    result = {
        "experiment": experiment,
        "photos_scored": scored,
        "labels_status": "DRAFT labels (not yet verified by the photographer)",
        "method": method,
        "outcomes": outcome,
        "exact_match": round(outcome["correct"] / scored, 3),
        "unsafe_rate": round(outcome["read LATER than truth (unsafe)"] / scored, 3),
        "per_photo": per_photo,
        "limitation": f"only {scored} photos: one photo moves a rate by {100 / scored:.0f} points; photos come from one person/place",
    }
    out = ROOT / "reports" / out_name
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({k: v for k, v in result.items() if k != "per_photo"}, indent=2, ensure_ascii=False))
    for p in per_photo:
        print(p["file"], "truth", p["truth"], "| guess", p["guess"], "| found", p["dates_found"], "->", p["outcome"])
    return result


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--weights", help="trained YOLO date locator (.pt); without it the whole photo is read")
    ap.add_argument("--gray", action="store_true", help="feed the locator a grayscale copy of the photo")
    args = ap.parse_args()
    if not args.weights:
        evaluate(find_dates, "own_photos_whole_image_ocr_v1",
                 "Tesseract on the whole photo at 1x and 2x, every dd.mm.yy(yy) found, expiry = latest date found",
                 "own_photos_baseline.json")
        return
    try:
        from .locator_pipeline import LocatorFinder, YoloDetector
    except ImportError:
        from locator_pipeline import LocatorFinder, YoloDetector
    finder = LocatorFinder(YoloDetector(args.weights, grayscale_input=args.gray))
    suffix = "_gray" if args.gray else "_color"
    evaluate(finder, f"own_photos_locator_ocr_v1{suffix}",
             f"YOLO date locator ({'grayscale' if args.gray else 'colour'} input) -> crop from full photo -> Tesseract; "
             "expiry = latest date found",
             f"own_photos_locator{suffix}.json", boxes_of=lambda: finder.last)


if __name__ == "__main__":
    sys.exit(main())
