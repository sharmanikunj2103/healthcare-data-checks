#!/usr/bin/env python3
"""Synthetic healthcare data checks. Original code, no PHI, no employer data."""
import csv, json, sys
from collections import Counter
from datetime import date, datetime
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
MAX_PLAUSIBLE_AGE_YEARS = 120

def _parse_date_or_datetime(value):
    """Parse an ISO date or datetime (FHIR date/dateTime). Return date or None."""
    text = _clean(value) if isinstance(value, str) else ""
    if not text:
        return None
    try:
        return date.fromisoformat(text)
    except ValueError:
        pass
    try:
        return datetime.fromisoformat(text.replace("Z", "+00:00")).date()
    except ValueError:
        return None

def check_fhir_bundle(bundle, reference_date=None):
    """Check a synthetic FHIR-like JSON Bundle. No real patient data.

    Checks: Bundle shape, Patient ids present and unique, birthDate
    plausibility (not in the future, age at most 120 years at the
    reference date), Observation code present, effective date parseable
    and not before the patient's birthDate, and Observation subject
    references that point to a Patient in the same bundle.
    reference_date defaults to today; pass it for reproducible runs.
    """
    reference = reference_date or date.today()
    issues = []
    if not isinstance(bundle, dict) or bundle.get("resourceType") != "Bundle":
        return {"resources": 0, "patients": 0, "observations": 0,
                "issues": [{"check": "not_a_bundle"}], "passed": False}
    entries = bundle.get("entry")
    if not isinstance(entries, list) or not entries:
        return {"resources": 0, "patients": 0, "observations": 0,
                "issues": [{"check": "empty_bundle"}], "passed": False}
    patients = {}
    observations = []
    resources = 0
    for i, entry in enumerate(entries, 1):
        resource = entry.get("resource") if isinstance(entry, dict) else None
        if not isinstance(resource, dict) or not _clean(resource.get("resourceType")):
            issues.append({"check": "missing_resource_type", "entry": i})
            continue
        resources += 1
        rtype = resource["resourceType"]
        if rtype == "Patient":
            pid = _clean(resource.get("id"))
            if not pid:
                issues.append({"check": "missing_patient_id", "entry": i})
                continue
            if pid in patients:
                issues.append({"check": "duplicate_patient_id", "id": pid})
            birth = None
            if resource.get("birthDate") is not None:
                birth = _parse_date_or_datetime(resource.get("birthDate"))
                if birth is None:
                    issues.append({"check": "bad_birth_date", "id": pid})
                elif birth > reference:
                    issues.append({"check": "birth_date_in_future", "id": pid})
                elif (reference - birth).days > MAX_PLAUSIBLE_AGE_YEARS * 366:
                    issues.append({"check": "implausible_age", "id": pid})
            patients[pid] = birth
        elif rtype == "Observation":
            observations.append((i, resource))
    for i, obs in observations:
        code = obs.get("code")
        codings = code.get("coding") if isinstance(code, dict) else None
        has_code = bool(codings) and any(
            isinstance(c, dict) and _clean(c.get("code")) for c in codings)
        if not has_code and not (isinstance(code, dict) and _clean(code.get("text"))):
            issues.append({"check": "missing_code", "entry": i})
        subject = obs.get("subject")
        ref = _clean(subject.get("reference")) if isinstance(subject, dict) else ""
        pid = ref.split("/", 1)[1] if ref.startswith("Patient/") else ""
        if not pid:
            issues.append({"check": "missing_subject_reference", "entry": i})
        elif pid not in patients:
            issues.append({"check": "unknown_patient_reference", "entry": i, "id": pid})
        effective_raw = obs.get("effectiveDateTime") or obs.get("effectiveDate")
        if effective_raw is not None:
            effective = _parse_date_or_datetime(effective_raw)
            if effective is None:
                issues.append({"check": "bad_date", "entry": i, "column": "effectiveDateTime"})
            elif pid in patients and patients[pid] and effective < patients[pid]:
                issues.append({"check": "event_before_birth", "entry": i, "id": pid})
    return {"resources": resources, "patients": len(patients),
            "observations": len(observations), "issues": issues,
            "passed": not issues}

def main(argv):
    if len(argv) != 2:
        print("Usage: python3 validate.py <synthetic.csv|synthetic-bundle.json>", file=sys.stderr); return 2
    try:
        if argv[1].lower().endswith(".json"):
            with open(argv[1], encoding="utf-8-sig") as f: result = check_fhir_bundle(json.load(f))
        else:
            with open(argv[1], newline="", encoding="utf-8-sig") as f: result = check(list(csv.DictReader(f)))
    except (OSError, ValueError) as e:
        print(f"Cannot read file: {e}", file=sys.stderr); return 2
    print(json.dumps(result, indent=2))
    return 0 if result["passed"] else 1
if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
