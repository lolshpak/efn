# Project decisions

## Lab 03 — Acceptance

### Decision after the baseline
Decision: Simplify
Reason: Based on the baseline result (28.9% full-date exact match on 128 held-out images; `reports/baseline_metrics.json`) and the limitation that the images are tight date crops, not full product photos, we decided to simplify the first version: it only reads a date from a photo of the date area and returns "check by hand" whenever the full date is not read. Finding the date on a whole package is postponed. The result is weak but not hopeless: in `reports/error_analysis.json` most failures (82 of 128) are "no usable year/month read", which falls back to a person, and only 3 of 128 were read as a *later* date than the true one.

### Required behavior
- Normal input: a clear photo of a date area where year, month and day are all read -> compare with today and the store's removal period -> show "sell soon", "remove now", or "ok"; staff member confirms before removing.
- Invalid input: not an image, unreadable file, or image too small -> reject with a reason ("not an image", "too small") and ask for a new photo; the model is not called.
- Valid input with an uncertain result: image is fine but the date is only partly read (e.g. month and year only), or no date is found -> "check by hand"; the photo and the partial reading are saved in the log.

### One quality that matters
- Usability: time per product check. Not measurable yet. We first need to time how long a manual check takes now (target of the whole project is to be faster than that) and how long a photo + result takes on a phone.

### One acceptance check
- Important failure: an expired or near-expiry product is shown as fine because its date was read as later than the real date.
- Metric that would show this failure: share of evaluated images where the read date is later than the true date ("unsafe misread rate"). The Lab 02 metric (exact match) does not show this directly, so this is an additional metric.
- Preliminary acceptance threshold: unsafe misread rate below 1% in a later evaluation. **ASSUMPTION, not evidence-based**: chosen as a round starting point, because the measured 2.3% (3 of 128) is too few events to justify any number; to be replaced once the store's tolerance and a larger real-photo set are known.
- Where will we check it? On a held-out set that later includes our own phone photos of real packages (the 128 held-out crops for now).
- Why this number for now? Measured so far: 3 of 128 held-out images (2.3%) were read as later than the true date; 4 more had the right month and year but a wrong day, and we did not check their direction. With so few events a threshold would be a guess. On our own 12 real photos, 1 misread as later was seen once (EasyOCR on the whole photo, own_20), and 0 in the other runs (`docs/experiments.md`).
- Evidence still missing: how many near-expiry items a store handles, how much a missed item costs the store, how many unsafe misreads occur on a much larger set of real photos (3 events is too few to trust), and the direction of the wrong-day cases.

### Failure cases

| Area | What could go wrong and why it matters | How would we notice it? | Planned response |
| --- | --- | --- | --- |
| Data or input | Photo is blurry, glare on a shiny package, or date is dot-matrix/embossed; the date is not read or is misread | Share of "check by hand" results rises; empty OCR output (21 of 128 now) | Ask for a retake; collect these cases as new training/evaluation images |
| Model behavior | Digits misread so an expired date looks later (e.g. 2021 read as 2027); product stays on the shelf. This is the important failure | Unsafe misread rate on held-out set; staff report an expired item marked "ok" | Never auto-approve: staff confirm; later add a confidence cutoff that sends doubtful reads to "check by hand" |
| Integration or workflow | Day/month order is guessed wrong (D-M-Y vs Y-M-D) so a date is compared incorrectly; or staff stop checking because results are mostly "check by hand" | Same photo gives different results with other date order; share of "check by hand" in the log | Store the date format in the log; show the read text to staff; revisit scope if "check by hand" stays high |

### Open points
- The "unreadable" count (82 of 128) mixes OCR failures and parser failures; we have not separated them yet.
- The store's real removal rule is still not confirmed (project brief, next action 2).
- Real-photo tests (12 photos, draft labels) show the reader is the weak part; the 1% unsafe-misread target is still a placeholder and cannot be checked with 12 photos.
