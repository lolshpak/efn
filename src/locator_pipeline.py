"""Date locator + OCR chain: whole photo -> detector finds date boxes -> crop from the ORIGINAL photo -> OCR -> dates.

The detector (YOLOv8, trained in the Colab notebook) only has to FIND the date area. It sees a shrunk copy
(640 px), but the crop is cut from the full-resolution photo, so OCR keeps all the detail.
Any callable `detect(image_bgr) -> [(x1, y1, x2, y2, conf), ...]` can be used, which keeps this testable.
"""
from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import Callable

import cv2
import numpy as np
import pytesseract

try:
    from .eval_own_photos import CFG, parse_dates
except ImportError:
    from eval_own_photos import CFG, parse_dates

Box = tuple[float, float, float, float, float]


class YoloDetector:
    """Thin wrapper around an ultralytics YOLO model (imported only when used)."""

    def __init__(self, weights: str | Path, imgsz: int = 640, conf: float = 0.15,
                 max_boxes: int = 3, grayscale_input: bool = False) -> None:
        from ultralytics import YOLO
        self.model, self.imgsz, self.conf = YOLO(str(weights)), imgsz, conf
        self.max_boxes, self.grayscale_input = max_boxes, grayscale_input

    def __call__(self, image_bgr: np.ndarray) -> list[Box]:
        img = image_bgr
        if self.grayscale_input:  # the Roboflow training photos are grayscale
            img = cv2.cvtColor(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), cv2.COLOR_GRAY2BGR)
        result = self.model.predict(img, imgsz=self.imgsz, conf=self.conf, verbose=False)[0]
        boxes = [(*b.xyxy[0].tolist(), float(b.conf[0])) for b in result.boxes]
        return sorted(boxes, key=lambda b: -b[4])[: self.max_boxes]


def crop_box(image: np.ndarray, box: Box, margin: float = 0.15) -> np.ndarray:
    h, w = image.shape[:2]
    x1, y1, x2, y2, _ = box
    bw, bh = x2 - x1, y2 - y1
    x1, x2 = max(0, int(x1 - margin * bw)), min(w, int(x2 + margin * bw))
    y1, y2 = max(0, int(y1 - margin * bh)), min(h, int(y2 + margin * bh))
    return image[y1:y2, x1:x2]


def read_dates_from_crop(crop: np.ndarray) -> set[date]:
    """OCR one crop with three preprocessing variants and two page modes; union of all dates found."""
    if crop.size == 0:
        return set()
    gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY)
    scale = min(4.0, max(1.0, 160 / gray.shape[0]))
    gray = cv2.resize(gray, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
    otsu = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[1]
    clahe = cv2.createCLAHE(2.0, (8, 8)).apply(gray)
    clahe_otsu = cv2.threshold(clahe, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[1]
    found: set[date] = set()
    for variant in (gray, otsu, clahe_otsu):
        for psm in (6, 11):
            cfg = CFG.replace("--psm 11", f"--psm {psm}")
            found |= parse_dates(pytesseract.image_to_string(variant, config=cfg))
    return found


class LocatorFinder:
    """Callable finder: image path -> set of dates. Keeps the last boxes for inspection."""

    def __init__(self, detect: Callable[[np.ndarray], list[Box]]) -> None:
        self.detect = detect
        self.last: list[dict] = []

    def __call__(self, image_path: Path) -> set[date]:
        image = cv2.imread(str(image_path))
        dates: set[date] = set()
        self.last = []
        for box in self.detect(image):
            found = read_dates_from_crop(crop_box(image, box))
            dates |= found
            self.last.append({"box": [round(v, 1) for v in box[:4]], "conf": round(box[4], 3),
                              "dates": sorted(d.isoformat() for d in found)})
        return dates
