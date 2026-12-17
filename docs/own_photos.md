# Own photos (pilot test set)

- **What:** 20 phone photos of grocery packaging, taken by the project author. Stored in `data/Own-Photos/images/` as `own_NN.jpg` (NN = original photo number), 960x1280 JPEG.
- **Labels:** `data/Own-Photos/labels.csv`. **DRAFT**: written by reading small previews of the photos, not by the photographer. The author must check every row against the photo (`label_status`) before any number from it is quoted as a result.
- **Use:** test only. Never train on these photos; they exist to measure the whole chain on realistic input.

## What the photos show (and why it matters)
- Most packages print **two dates** (production and expiry), often with a time: `11.10.26 01:15` / `13.07.27`. The rule "expiry = the later date" fits all 12 photos with a full expiry date in the draft labels; to be confirmed on more products.
- Some packages show **one date only** (`12.12.26` on a bread clip, `28.11.2026 B` on butter) or only a production date ("Дата изготовления"). The meaning is not stated, so the safe answer is `check_by_hand`.
- Formats are mostly `dd.mm.yy` and `dd.mm.yyyy`; one is month-only (`до 02.2027`); olive oil uses `dd/mm/yyyy`.
- Hard cases: curved bottles and jars, glossy film, dot-matrix and inkjet print, faint yellow print on foil, embossed can bottoms.
- Three products are already expired on 2026-12-15 (own_13, own_15, own_17 if its single date is an expiry), so they are useful `remove_now` examples.

## Pilot result (reports/own_photos_baseline.json)
Whole-photo OCR with no locator, expiry = latest date found: **3 of 12** exact, **9 no date found** (would go to a person), **0** read as a later date. Twelve photos is a pilot: one photo moves the rate by 8 points.
Run: `python3 src/eval_own_photos.py`.

## Boxes (for the locator)
- `data/Own-Photos/labels_yolo/own_NN.txt`: boxes drawn by the author in Roboflow (one class, `date`), YOLO format. The Roboflow export was a 512x512 *stretched* copy, but YOLO boxes are fractions of the image, so they apply to the full-size photos in `images/`. The stretched copies were not kept.
- 19 of 20 photos have a box (own_19 has none and is used as a negative example); own_11 has two.
- Most boxes sit on the **expiry date line** and are tight: several clip the first or last digit (for example own_02, own_10, own_16, own_18). Training pads each box by 35% of its width and 40% of its height per side (`PAD` in `src/own_boxes.py`).
- Photos to double-check: own_08 (box on the yoghurt lid text), own_11 (second small box on the QR sticker), own_19 (no box although a date is printed), own_20 (box between two faint lines).
- `src/own_boxes.py` also splits the photos into 5 folds for cross-validation (`finetune_cv_colab.ipynb`): every photo is tested by a model that did not train on it. Tests: `python3 -m unittest tests/test_own_boxes.py`.
