# Experiments so far (one table for the report and the slides)

All numbers on our own photos use **draft labels** and only **12 photos with a full expiry date** (one photo = 8 points). Experiments 2-5 reuse the same 12 photos, so small differences are noise and later rows may be slightly optimistic. The final, honest test needs new photos nobody has tuned on.

| # | What was tried | Data | Result |
| --- | --- | --- | --- |
| 1 | Tesseract on tight date crops + fixed parsing rules (Lab 02 baseline) | Date-Real, 128 held-out crops | 28.9% full date exact (year 33%, month 36%, day 30%) |
| 2 | Tesseract on the **whole photo**, expiry = latest date found | own photos, 12 | 3 correct, 9 no date, 0 read as later |
| 3 | Tesseract on overlapping full-resolution tiles (diagnostic) | own photos, 12 | 2 correct, 9 no date, 1 read as earlier |
| 4 | YOLOv8 date locator trained on Roboflow (63 original photos, mostly medicine boxes) + Tesseract on crops | Roboflow valid: precision 0.84, recall 0.93, mAP50 0.90 (20 photos, optimistic). Own photos, 12 | **0 correct**, 0 read as later |
| 5 | Locator fine-tuned on our 20 boxed photos (5-fold cross-validation, each photo tested by a model that never trained on it) | own photos, 19 with a box | locator finds the date box in **5 of 19** photos (before fine-tuning: 3 of 19); false boxes per photo 1.7 -> 1.05 |
| 5a | ... chain with Tesseract on the crops | 12 | 2 correct, 10 no date, 0 read as later |
| 5b | ... chain with EasyOCR on the crops | 12 | **4 correct**, 8 no date, 0 read as later |

## What this shows
- A pretrained OCR that scores 29% on tight crops does much worse on whole phone photos of real packaging: the date has to be found first, and curved, glossy, dot-printed packaging is hard to read.
- Fine-tuning the locator on 16 photos per round helped a little (3 -> 5 of 19 boxes found) but is far from reliable. 16 training photos of very different packaging is too little data; more boxed photos are the real fix.
- The reader matters: EasyOCR read twice as many dates as Tesseract on the same crops (4 vs 2 of 12).
- **No experiment ever read an expiry date as later than the real one.** Every failure was "no date found", which sends the product to a person. With 12 photos this is encouraging, not proof.

## Diagnostic run (`reports/colab_run3/diagnostic.json`, same 12 photos)
| Method | Correct | No date found | Read as later |
| --- | --- | --- | --- |
| 6. Whole photo, Tesseract | 3 | 9 | 0 |
| 7. Whole photo, EasyOCR | 4 | 7 | **1** (own_20: read 2029-09-16, truth 2027-09-26) |
| 8. Roboflow locator at 640 / 960 / 1280 px + Tesseract on crops | 1 / 1 / 1 | 11 / 11 / 11 | 0 |
| 9. Roboflow locator at 640 / 960 / 1280 px + EasyOCR on crops | 1 / 2 / 2 | 11 / 10 / 10 | 0 |
| 10. **Perfect locator** (our own boxes) + Tesseract, boxes as drawn | 0 | 12 | 0 |
| 11. Perfect locator (our own boxes, padded) + Tesseract | 3 | 9 | 0 |

- Rows 10-11 separate the two problems: even when the date is located perfectly, Tesseract reads only 3 of 12. The **reader** is the main bottleneck, not the locator. Tight boxes that clip a digit make reading fail completely (0 of 12), so boxes need padding.
- Row 7 contains the **first dangerous misread in any test** (a faint date read as 2029 instead of 2027). A stronger reader does not remove this risk, so a person must always confirm, and a date should only be trusted when two independent readers agree.
- Roughly 4 of 12 (33%) is the best any free tool reached.

## Not done
- The fair reader test on the 128 Date-Real crops (EasyOCR vs Tesseract, step 2b in `diagnostic_colab.ipynb`): the printed numbers were not saved.
- A test on NEW photos (20-30, different products) with the final locator `models/date_locator_own.pt` (trained on all 20 photos, so it cannot be scored on them).
- A larger public date-detection dataset for the locator (candidates on Roboflow Universe: `expiry-date-detection` by abhilashasacademicworkspace-8igt2, MIT, ~5,229 images; `exp_date` by boxmilk, CC BY 4.0, separates expiry from manufacturing dates). Not inspected or used.

## Decision
Lab 02 does not require a strong score, and every failure so far has been "no date found" except one. The project stops here: the system is built to **fail safe** (unclear -> check by hand, a person confirms). Next steps are listed above.
