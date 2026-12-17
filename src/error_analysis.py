"""Lab 03 support: which baseline errors are unsafe? Run: python3 src/error_analysis.py
Unsafe = the OCR date is LATER than the true date (an old product would look fresher)."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import baseline_pipeline as b

ann = b.load_annotations()
_, held_out = b.split_names(list(ann))
cats = {"correct": 0, "unreadable (no year/month read)": 0, "wrong, read EARLIER (unsafe=no)": 0,
        "wrong, read LATER (unsafe)": 0, "wrong, same month/year but other day": 0}
for n in held_out:
    t = b.truth_from_annotation(ann[n])
    p = b.parse_date(b.ocr_text(b.DATA / "images" / n))
    if all(p[k] == v for k, v in t.items() if v is not None):
        cats["correct"] += 1
    elif p["year"] is None and t["year"] is not None or p["month"] is None and t["month"] is not None:
        cats["unreadable (no year/month read)"] += 1
    else:
        tk = (t["year"] or 0, t["month"] or 0)
        pk = (p["year"] or 0, p["month"] or 0)
        if pk == tk:
            cats["wrong, same month/year but other day"] += 1
        elif pk > tk:
            cats["wrong, read LATER (unsafe)"] += 1
        else:
            cats["wrong, read EARLIER (unsafe=no)"] += 1
out = {"n_held_out": len(held_out), "outcomes": cats}
Path(b.ROOT / "reports" / "error_analysis.json").write_text(json.dumps(out, indent=2))
print(json.dumps(out, indent=2))
