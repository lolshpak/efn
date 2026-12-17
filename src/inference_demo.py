"""Labs 04-05: one inference path for the expiry-date checker.

Run from the repository root:
    python3 src/inference_demo.py [--input-ref samples/good_date.jpg]
Creates reports/inference_demo.jsonl (Lab 04: normal + simulated unavailable)
and     reports/validation_demo.jsonl (Lab 05: pass / error / warning).
"""
from __future__ import annotations

import argparse
import json
import time
from datetime import date
from pathlib import Path
from typing import Any
from uuid import uuid4

try:  # works both as a script (python3 src/inference_demo.py) and as a package (src.inference_demo)
    from . import baseline_pipeline as bp
    from . import input_validation as iv
except ImportError:
    import baseline_pipeline as bp
    import input_validation as iv

ROOT = Path(__file__).resolve().parents[1]

MODEL_VERSION = "tesseract-baseline-v1"
RULE_VERSION = "decision-v1"
PREPROCESSING_ID = "preprocessing-v1"   # = upscale x4 + Otsu threshold + border, as in baseline_pipeline.preprocess()
RUNTIME_CONTEXT = {"model_package": "tesseract-5.3-date-baseline-v1", "transform_id": PREPROCESSING_ID}

# ASSUMPTION (store rule not yet confirmed, see project brief): "sell soon" = expires within 7 days.
SELL_SOON_DAYS = 7
PLAUSIBLE_YEARS = range(2015, 2036)

NORMAL_ACTION = "show status to staff; staff confirms, then leaves, discounts or removes the product"
REVIEW_ACTION = "ask staff to check the date by hand"
UNAVAILABLE_ACTION = "use manual date check"


def decide(parsed: dict[str, Any], raw_text: str, today: date) -> dict[str, Any]:
    """Fixed rules: compare the date read with today. No learning here."""
    y, m, d = parsed["year"], parsed["month"], parsed["day"]
    result: dict[str, Any] = {"raw_ocr": raw_text, "date_read": None, "product_status": "check_by_hand"}
    if None in (y, m, d) or y not in PLAUSIBLE_YEARS:
        return {"result": result, "needs_review": True}
    try:
        expiry = date(y, m, d)
    except ValueError:
        return {"result": result, "needs_review": True}
    days_left = (expiry - today).days
    result.update(date_read=expiry.isoformat(), days_left=days_left,
                  product_status="remove_now" if days_left < 0 else "sell_soon" if days_left <= SELL_SOON_DAYS else "ok")
    return {"result": result, "needs_review": False}


def project_predict(input_ref: str, today: date | None = None) -> dict[str, Any]:
    """Reuses the Lab 02 baseline: Tesseract OCR + date parser, then the decision rule."""
    text = bp.ocr_text(Path(input_ref))
    return decide(bp.parse_date(text), text, today or date.today())


def run_attempt(input_ref: str, *, simulate_unavailable: bool) -> dict[str, Any]:
    started = time.perf_counter()
    if simulate_unavailable:
        status, result, action = "unavailable", None, UNAVAILABLE_ACTION
    else:
        prediction = project_predict(input_ref)
        result = prediction["result"]
        status = "review" if prediction["needs_review"] else "ok"
        action = REVIEW_ACTION if prediction["needs_review"] else NORMAL_ACTION
    return {
        "request_id": str(uuid4()),
        "input_ref": input_ref,
        "status": status,
        "result": result,
        "model_version": MODEL_VERSION,
        "rule_version": RULE_VERSION,
        "latency_ms": round((time.perf_counter() - started) * 1000, 1),
        "action": action,
        "simulated": simulate_unavailable,
    }


def write_jsonl(records: list[dict[str, Any]], output: Path) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in records), encoding="utf-8")


def build_request(request_id: str, input_ref: str, source_id: str) -> dict[str, Any]:
    """Request fields are measured from the file itself, plus the declared source."""
    return {"request_id": request_id, "input_ref": input_ref, "source_id": source_id, **iv.inspect_image(ROOT / input_ref)}


def validation_demo(output: Path) -> list[dict[str, Any]]:
    contract = iv.load_contract(ROOT / "config" / "input_contract.json")
    cases = [
        build_request("req-001", "samples/good_date.jpg", "phone-app"),
        build_request("req-002", "samples/not_an_image.txt", "phone-app"),
        build_request("req-003", "samples/blurry_date.jpg", "phone-app"),
    ]

    def predict_from_request(request: dict[str, Any]) -> dict[str, Any]:
        return project_predict(str(ROOT / request["input_ref"]))

    records = [iv.route_request(c, iv.validate_request(c, contract, RUNTIME_CONTEXT), predict_from_request) for c in cases]
    write_jsonl(records, output)
    return records


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input-ref", default="samples/good_date.jpg", help="Path of one date photo (relative to repo root)")
    parser.add_argument("--output", default="reports/inference_demo.jsonl")
    args = parser.parse_args()

    records = [run_attempt(str(ROOT / args.input_ref), simulate_unavailable=False),
               run_attempt(str(ROOT / args.input_ref), simulate_unavailable=True)]
    for r in records:
        r["input_ref"] = args.input_ref  # keep the trace free of absolute local paths
    write_jsonl(records, ROOT / args.output)
    for r in records:
        print(json.dumps(r, ensure_ascii=False))
    print(f"Saved {len(records)} records to {args.output}\n")

    val = validation_demo(ROOT / "reports" / "validation_demo.jsonl")
    for r in val:
        print(r["request_id"], r["status"], r["action"], f"prediction_called={r['prediction_called']}")
    print(f"Saved {len(val)} records to reports/validation_demo.jsonl")


if __name__ == "__main__":
    main()
