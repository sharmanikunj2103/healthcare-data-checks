#!/usr/bin/env python3
"""Synthetic healthcare data checks. Original code, no PHI, no employer data."""
import csv, json, sys
from collections import Counter
from datetime import date
REQUIRED_COLUMNS = ("patient_id", "code", "event_date", "loaded_date")
def _clean(v): return (v or "").strip()
def check(rows):
    rows = [{(k.strip() if isinstance(k, str) else k): v for k, v in r.items()} for r in rows]
    issues = []
    if not rows:
        return {"rows": 0, "issues": [{"check": "empty_input"}], "passed": False}
    present = set()
    for r in rows: present.update(r.keys())
    for c in REQUIRED_COLUMNS:
        if c not in present: issues.append({"check": "missing_column", "column": c})
    for pid, n in Counter(_clean(r.get("patient_id")) for r in rows).items():
        if pid and n > 1: issues.append({"check": "duplicate_patient_id", "id": pid, "count": n})
    for i, r in enumerate(rows, 1):
        if not _clean(r.get("patient_id")): issues.append({"check": "missing_patient_id", "row": i})
        if not _clean(r.get("code")): issues.append({"check": "missing_code", "row": i})
        if not _clean(r.get("event_date")): issues.append({"check": "missing_date", "row": i, "column": "event_date"})
        if not _clean(r.get("loaded_date")): issues.append({"check": "missing_date", "row": i, "column": "loaded_date"})
        try:
            e = date.fromisoformat(_clean(r.get("event_date"))) if _clean(r.get("event_date")) else None
            l = date.fromisoformat(_clean(r.get("loaded_date"))) if _clean(r.get("loaded_date")) else None
        except ValueError:
            issues.append({"check": "bad_date", "row": i}); continue
        if e and l and l < e: issues.append({"check": "loaded_before_event", "row": i})
    return {"rows": len(rows), "issues": issues, "passed": not issues}
def main(argv):
    if len(argv) != 2:
        print("Usage: python3 validate.py <synthetic.csv>", file=sys.stderr); return 2
    try:
        with open(argv[1], newline="", encoding="utf-8-sig") as f: rows = list(csv.DictReader(f))
    except OSError as e:
        print(f"Cannot read file: {e}", file=sys.stderr); return 2
    result = check(rows); print(json.dumps(result, indent=2))
    return 0 if result["passed"] else 1
if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
