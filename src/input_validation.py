"""Executable input checks (Lab 05) for photos of a product's date area.

Every assumption in config/input_contract.json protects something real:
- format / size: the OCR baseline was evaluated on jpg crops >= 67x22 px (smallest in Date-Real);
  the contract allows >= 60x20.
- sharpness: variance of the Laplacian. 250 is about the 1st percentile of Date-Real, so blur far
  below anything the baseline was evaluated on goes to a person. PLACEHOLDER until real phone photos exist.
- source: only known capture sources; unknown devices may differ in quality (warning, not error).
- transform: the preprocessing used at run time must be the one the baseline was evaluated with.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Callable

import cv2
from PIL import Image, UnidentifiedImageError

STATUS_RANK = {"pass": 0, "warning": 1, "error": 2}
FORMAT_NAMES = {"JPEG": "jpg", "PNG": "png"}


def load_contract(path: str | Path) -> dict[str, Any]:
    with Path(path).open("r", encoding="utf-8") as handle:
        return json.load(handle)


def inspect_image(path: str | Path) -> dict[str, Any]:
    """Measure properties from the decoded file (not declared by the caller)."""
    info: dict[str, Any] = {"format": None, "width": None, "height": None, "sharpness": None}
    try:
        with Image.open(path) as img:
            img.load()
            info["format"] = FORMAT_NAMES.get(img.format, (img.format or "").lower() or None)
            info["width"], info["height"] = img.size
        gray = cv2.imread(str(path), cv2.IMREAD_GRAYSCALE)
        if gray is not None:
            info["sharpness"] = round(float(cv2.Laplacian(gray, cv2.CV_64F).var()), 1)
    except (UnidentifiedImageError, OSError, ValueError):
        pass
    return info


def evaluate_rule(rule: str, observed: Any, passed: bool, severity: str, failure_action: str) -> dict[str, Any]:
    return {
        "rule": rule,
        "observed": observed,
        "status": "pass" if passed else severity,
        "action": "continue" if passed else failure_action,
    }


def combine_status(checks: list[dict[str, Any]]) -> str:
    """Most severe wins: error > warning > pass."""
    return max((check["status"] for check in checks), key=STATUS_RANK.__getitem__)


def validate_request(request: dict[str, Any], contract: dict[str, Any], runtime_context: dict[str, Any]) -> dict[str, Any]:
    w, h, s = request.get("width"), request.get("height"), request.get("sharpness")
    checks = [
        evaluate_rule("input_reference_present", request.get("input_ref"), bool(request.get("input_ref")),
                      "error", contract["error_action"]),
        evaluate_rule("format_allowed", request.get("format"), request.get("format") in contract["allowed_formats"],
                      "error", contract["error_action"]),
        evaluate_rule("dimensions_supported", {"width": w, "height": h},
                      isinstance(w, int) and isinstance(h, int)
                      and w >= contract["minimum_width"] and h >= contract["minimum_height"],
                      "error", contract["error_action"]),
        evaluate_rule("source_declared", request.get("source_id"), request.get("source_id") in contract["allowed_sources"],
                      "warning", contract["warning_action"]),
        evaluate_rule("image_sharp_enough", s, isinstance(s, (int, float)) and s >= contract["minimum_sharpness"],
                      "warning", contract["warning_action"]),
        evaluate_rule("deployed_transform_matches", runtime_context.get("transform_id"),
                      runtime_context.get("transform_id") == contract["transform_id"],
                      "error", contract["error_action"]),
    ]
    status = combine_status(checks)
    action = {"pass": "continue_to_prediction", "warning": contract["warning_action"],
              "error": contract["error_action"]}[status]
    return {
        "request_id": request["request_id"],
        "status": status,
        "action": action,
        "contract_version": contract["contract_version"],
        "model_package": runtime_context["model_package"],
        "transform_id": runtime_context["transform_id"],
        "checks": checks,
    }


def route_request(request: dict[str, Any], validation: dict[str, Any],
                  predict: Callable[[dict[str, Any]], dict[str, Any]]) -> dict[str, Any]:
    """Only a passing request reaches prediction."""
    prediction_called = validation["status"] == "pass"
    prediction = predict(request) if prediction_called else None
    return {**validation, "prediction_called": prediction_called, "prediction": prediction}
