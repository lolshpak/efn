from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from src.own_boxes import assign_folds, iou, localization, pad_box, read_yolo, write_fold_dataset

ROOT = Path(__file__).resolve().parents[1]


class OwnBoxesTests(unittest.TestCase):
    def test_iou_identical_and_disjoint(self) -> None:
        self.assertAlmostEqual(iou((0, 0, 10, 10), (0, 0, 10, 10)), 1.0)
        self.assertEqual(iou((0, 0, 10, 10), (20, 20, 30, 30)), 0.0)
        self.assertAlmostEqual(iou((0, 0, 10, 10), (5, 0, 15, 10)), 1 / 3)

    def test_pad_grows_box_and_stays_inside_image(self) -> None:
        cx, cy, w, h = pad_box((0.5, 0.5, 0.2, 0.05))
        self.assertGreater(w, 0.2)
        self.assertGreater(h, 0.05)
        x1, x2, y1, y2 = cx - w / 2, cx + w / 2, cy - h / 2, cy + h / 2
        self.assertTrue(0 <= x1 and x2 <= 1 and 0 <= y1 and y2 <= 1)
        _, _, w2, _ = pad_box((0.95, 0.5, 0.2, 0.05))      # near the edge: clipped, not outside
        self.assertLessEqual(0.95 + 0.1 * 1.7, 1 + w2)

    def test_every_photo_is_held_out_exactly_once(self) -> None:
        files = [f"own_{i:02d}.jpg" for i in range(1, 21)]
        folds = assign_folds(files, 5)
        self.assertEqual(sorted(folds), files)
        self.assertEqual(sorted(set(folds.values())), [0, 1, 2, 3, 4])
        self.assertTrue(all(list(folds.values()).count(k) == 4 for k in range(5)))

    def test_train_and_val_never_overlap(self) -> None:
        files = sorted(p.name for p in (ROOT / "data/Own-Photos/images").glob("*.jpg"))
        folds = assign_folds(files, 5)
        with tempfile.TemporaryDirectory() as tmp:
            for k in range(5):
                val = [f for f in files if folds[f] == k]
                train = [f for f in files if folds[f] != k]
                self.assertFalse(set(val) & set(train))
                yaml = write_fold_dataset(ROOT, Path(tmp) / f"f{k}", train, val)
                self.assertEqual(len(list((yaml.parent / "val/images").glob("*"))), len(val))
                self.assertEqual(len(list((yaml.parent / "train/images").glob("*"))), len(train))

    def test_labels_exist_for_all_photos(self) -> None:
        files = sorted(p.stem for p in (ROOT / "data/Own-Photos/images").glob("*.jpg"))
        with_boxes = [f for f in files if read_yolo(ROOT / "data/Own-Photos/labels_yolo" / f"{f}.txt")]
        self.assertEqual(len(files), 20)
        self.assertEqual(len(with_boxes), 19)               # own_19 has no box

    def test_localization_counts(self) -> None:
        r = localization([(0, 0, 10, 10), (50, 50, 60, 60)], [(1, 1, 10, 10)])
        self.assertEqual((r["hit"], r["false_boxes"], r["n_pred"]), (True, 1, 2))
        self.assertFalse(localization([], [(0, 0, 1, 1)])["hit"])


if __name__ == "__main__":
    unittest.main()
