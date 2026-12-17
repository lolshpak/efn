# Expiry-date check for grocery shelves

- **Team members:** Nikolaev Aleksei
- **Communication:** My Head
- **Project direction:** to help grocery store staff use phone photos of packaged products to find items that are expired or close to expiry, so they can be discounted or removed from the shelf in time.

## Status (summary)
- **Task:** read the expiry date from a phone photo of a product and say remove now / sell soon / ok, or ask a person to check by hand.
- **Baseline (Lab 02):** Tesseract OCR on tight date crops, 28.9% full date exact on 128 held-out images.
- **Service (Lab 06):** FastAPI with input validation, a decision rule and a request log; run locally and on a Yandex Cloud VM (`reports/service_predictions_vm.jsonl`).
- **Real photos:** on 20 own photos the best free tools read about 4 of 12 expiry dates; most failures are "no date found" (goes to a person), one misread as later was seen once. Details: `docs/experiments.md`.
- **Limits:** small test set with draft labels, assumed 7-day rule, plain-HTTP demo VM. Not production-ready.

See `docs/project_brief.md` (user, input, output, next actions) and `docs/project_decisions.md` (acceptance decisions).

## Guided walkthrough

`notebooks/project_guide.ipynb` runs everything below step by step (setup check, baseline, error analysis, traces, tests, the service, your own photo, VM checklist). Open the `efn` folder in VS Code or Jupyter and run the cells top to bottom.

## Setup

- Python 3.10+ and the Tesseract binary (`sudo apt install tesseract-ocr`, `brew install tesseract`, or the Windows installer from UB Mannheim).
- `pip install -r requirements.txt`
- Data: see `data/README.md`

## Lab 02 - baseline

Pretrained Tesseract OCR reads the date from a cropped date image; fixed rules turn the text into year / month / day.

```
python3 src/baseline_pipeline.py        # Windows PowerShell: py src/baseline_pipeline.py
```
Creates `reports/baseline_metrics.json` (held-out full-date exact match 0.289).
`python3 src/error_analysis.py` creates `reports/error_analysis.json` (Lab 03 evidence).

## Lab 04 + 05 - inference path and input validation

```
python3 src/inference_demo.py
python3 -m unittest tests/test_input_validation.py tests/test_app.py
```
Creates `reports/inference_demo.jsonl` (one normal and one simulated-unavailable attempt) and
`reports/validation_demo.jsonl` (one pass, one error, one warning case; only the pass reaches prediction).
Contract: `config/input_contract.json`. Diagram: `docs/inference_architecture.drawio`.

## Lab 06 - service

```
python3 -m uvicorn src.app:app --host 0.0.0.0 --port 8000
```
- `GET /health`, `GET /docs`, `POST /predict` (multipart: `file`, optional `request_id`, `source_id`).
- Valid photo -> 200 with status. Not an image / too small -> **400** `reject_input`, model not called.
  Blurry photo -> 200 `route_for_review`, model not called.
- Every request is appended to `reports/service_predictions.jsonl` (checks, action, `prediction_called`, prediction).
  The committed `reports/service_predictions.jsonl` was produced by a **local** run (ids `req-local-*`). `reports/service_predictions_vm.jsonl` is the trace from the VM (ids `req-vm-*`; its first three lines are the local trace that was copied to the VM with the project, and the demo requests were sent twice).

Example:
```
curl -F file=@samples/good_date.jpg -F request_id=req-001 http://localhost:8000/predict
```

### Running it on a Yandex Cloud VM
Step-by-step guide: `docs/deploy_yandex_cloud.md`. Short version, on a fresh Ubuntu 24.04 VM (2 vCPU, 4 GB RAM) with the repository copied to `~/efn`:
```
cd efn && bash deploy/setup_vm.sh            # installs, tests, starts the service (systemd)
bash deploy/smoke_test.sh http://<public-ip>:8000   # from any computer: valid / rejected / review requests
```
The service uses plain HTTP: upload only non-sensitive test images. Never commit `.env` or SSH keys.

## Own photos pilot
20 phone photos of real packaging with DRAFT labels (`docs/own_photos.md`). `python3 src/eval_own_photos.py` runs whole-photo OCR on them
and writes `reports/own_photos_baseline.json` (3 of 12 expiry dates read exactly, 9 sent to "check by hand", 0 read as a later date).

## Own boxes and fine-tuning
`data/Own-Photos/labels_yolo/` holds hand-drawn date boxes for the 20 photos. `finetune_cv_colab.ipynb` fine-tunes the locator on them with 5-fold
cross-validation (needs a Colab GPU; untested until run). The final test must still be NEW photos that nobody tuned on.

See `docs/experiments.md` for every experiment and result in one table.

## Not yet done / honest limits
- The service was deployed and tested on one Yandex Cloud VM (Ubuntu 24.04, 2 vCPU, 4 GB RAM) on 2026-12-11 with all 3 demo requests behaving as expected (`reports/service_predictions_vm.jsonl`). It is a demo over plain HTTP, not a production setup; stop or delete the VM when finished.
- Main data is cropped date regions. An extra package-photo dataset (date-area detection) is described in `docs/extra_dataset.md` but not used yet.
- Store removal rule is assumed (sell soon = within 7 days), not confirmed.
- Sharpness threshold (250) and the 1% unsafe-misread threshold are placeholders.
- Work was done by one person; no teammate has reproduced the runs.

## Date locator (Colab)
`src/locator_pipeline.py` finds the date area with a YOLOv8 detector, crops it from the full-size photo and runs OCR on the crop.
Training and the test on the own photos are in `date_locator_training_colab.ipynb` (needs a Colab GPU). After training,
`python3 src/eval_own_photos.py --weights models/date_locator.pt [--gray]` writes `reports/own_photos_locator_*.json`.
The detector was trained in Colab (weights: `models/date_locator.pt`). On the Roboflow validation photos: precision 0.84, recall 0.93, mAP50 0.90 (20 photos, optimistic).
On our own photos the chain read **0 of 12** expiry dates (whole-photo Tesseract: 3 of 12): the locator has not seen grocery packaging, and Tesseract is weak on phone photos
(first run: `reports/colab_run1/`). `diagnostic_colab.ipynb` measures the parts separately (EasyOCR, larger input size). Next: draw boxes on our own photos, fine-tune, and test on NEW photos.
