from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from src.app import create_app

SAMPLES = Path(__file__).resolve().parents[1] / "samples"


class AppTests(unittest.TestCase):
    def setUp(self) -> None:
        self.calls = 0
        self.tmp = tempfile.TemporaryDirectory()
        self.trace = Path(self.tmp.name) / "trace.jsonl"

        def stub(_: str) -> dict:
            self.calls += 1
            return {"result": {"product_status": "stub"}, "needs_review": False}

        self.client = TestClient(create_app(self.trace, stub))

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def post(self, name: str, content_type: str):
        with (SAMPLES / name).open("rb") as handle:
            return self.client.post("/predict", files={"file": (name, handle, content_type)})

    def test_valid_image_reaches_prediction(self) -> None:
        response = self.post("good_date.jpg", "image/jpeg")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["prediction_called"])
        self.assertEqual(self.calls, 1)

    def test_text_file_is_rejected_before_prediction(self) -> None:
        response = self.post("not_an_image.txt", "text/plain")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["action"], "reject_input")
        self.assertEqual(self.calls, 0)

    def test_blurry_image_goes_to_review_without_prediction(self) -> None:
        response = self.post("blurry_date.jpg", "image/jpeg")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["action"], "route_for_review")
        self.assertEqual(self.calls, 0)

    def test_every_request_is_traced(self) -> None:
        self.post("good_date.jpg", "image/jpeg")
        self.post("not_an_image.txt", "text/plain")
        lines = self.trace.read_text().strip().splitlines()
        self.assertEqual([json.loads(x)["prediction_called"] for x in lines], [True, False])


if __name__ == "__main__":
    unittest.main()
