"""Lab 06: expiry-date checker as an HTTP service.

Run from the repository root:
    python3 -m uvicorn src.app:app --host 0.0.0.0 --port 8000
"""
from __future__ import annotations

import json
import os
import tempfile
import time
from pathlib import Path
from typing import Any, Callable
from uuid import uuid4

from fastapi import FastAPI, File, Form, UploadFile
from fastapi.responses import JSONResponse

try:
    from . import input_validation as iv
    from . import inference_demo as demo
except ImportError:
    import input_validation as iv
    import inference_demo as demo

ROOT = Path(__file__).resolve().parents[1]


def append_jsonl(record: dict[str, Any], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, ensure_ascii=False) + "\n")


def create_app(evidence_path: Path | None = None,
               predictor: Callable[[str], dict[str, Any]] | None = None) -> FastAPI:
    contract = iv.load_contract(ROOT / "config" / "input_contract.json")
    trace_path = evidence_path or ROOT / os.getenv("EVIDENCE_PATH", "reports/service_predictions.jsonl")
    predict_path = predictor or demo.project_predict
    app = FastAPI(title="Expiry date checker", version=demo.MODEL_VERSION,
                  description="Upload a photo of a product's date area; get sell_soon / remove_now / ok / check_by_hand.")

    @app.get("/health")
    def health() -> dict[str, Any]:
        return {"status": "ok", "model_version": demo.MODEL_VERSION, "rule_version": demo.RULE_VERSION,
                "contract_version": contract["contract_version"]}

    @app.post("/predict", response_model=None)
    async def predict(file: UploadFile = File(...), request_id: str = Form(default=""),
                      source_id: str = Form(default="phone-app")) -> Any:
        started = time.perf_counter()
        rid = request_id.strip() or f"req-{uuid4().hex[:8]}"
        maximum = int(contract["maximum_upload_bytes"])
        data = await file.read(maximum + 1)
        safe_name = Path(file.filename or "upload").name

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / (safe_name or "upload")
            path.write_bytes(data[:maximum])
            request = {"request_id": rid, "input_ref": safe_name, "source_id": source_id, **iv.inspect_image(path)}
            validation = iv.validate_request(request, contract, demo.RUNTIME_CONTEXT)
            size_check = iv.evaluate_rule("upload_size_supported", len(data), 0 < len(data) <= maximum,
                                          "error", contract["error_action"])
            validation["checks"].append(size_check)
            validation["status"] = iv.combine_status(validation["checks"])
            validation["action"] = {"pass": "continue_to_prediction", "warning": contract["warning_action"],
                                    "error": contract["error_action"]}[validation["status"]]
            failure = None
            try:
                record = iv.route_request(request, validation, lambda _: predict_path(str(path)))
            except Exception as error:  # keep the API useful without leaking details
                failure = type(error).__name__
                record = {**validation, "status": "error", "action": "inference_unavailable",
                          "prediction_called": True, "prediction": None, "error_type": failure}

        record["latency_ms"] = round((time.perf_counter() - started) * 1000, 1)
        append_jsonl(record, trace_path)
        code = 503 if failure else 400 if record["status"] == "error" else 200
        return JSONResponse(status_code=code, content=record)

    return app


app = create_app()
