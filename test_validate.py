import os, tempfile, unittest
from datetime import date
from validate import check, check_fhir_bundle, main
class TestCheck(unittest.TestCase):
    def test_clean(self):
        self.assertTrue(check([{"patient_id":"S1","code":"A","event_date":"2026-01-01","loaded_date":"2026-01-02"}])["passed"])
    def test_duplicate_and_missing(self):
        r=check([{"patient_id":"S1","code":"","event_date":"2026-01-02","loaded_date":"2026-01-01"},{"patient_id":"S1","code":"B","event_date":"2026-01-01","loaded_date":"2026-01-01"}])
        self.assertFalse(r["passed"]); self.assertGreaterEqual(len(r["issues"]),3)
    def test_missing_id_and_bad_date(self):
        names={i["check"] for i in check([{"patient_id":" ","code":"A","event_date":"not-a-date","loaded_date":"2026-01-02"}])["issues"]}
        self.assertIn("missing_patient_id",names); self.assertIn("bad_date",names)
    def test_empty_input_fails(self): self.assertFalse(check([])["passed"])
    def test_missing_column_fails(self):
        self.assertIn("missing_column",{i["check"] for i in check([{"patient_id":"S1"}])["issues"]})
    def test_missing_date_fails(self):
        names={i["check"] for i in check([{"patient_id":"S1","code":"A","event_date":"","loaded_date":""}])["issues"]}
        self.assertIn("missing_date",names)
    def test_equal_dates_pass(self):
        self.assertTrue(check([{"patient_id":"S1","code":"A","event_date":"2026-01-01","loaded_date":"2026-01-01"}])["passed"])
    def test_header_whitespace_ok(self):
        self.assertTrue(check([{" patient_id ":"S1","code":"A","event_date":"2026-01-01","loaded_date":"2026-01-01"}])["passed"])
    def test_cli_missing_file_exit_2(self):
        self.assertEqual(main(["validate.py","nope_missing.csv"]),2)
    def test_cli_bom_file_passes(self):
        with tempfile.NamedTemporaryFile("wb",suffix=".csv",delete=False) as f:
            f.write(b"\xef\xbb\xbfpatient_id,code,event_date,loaded_date\nS1,A,2026-01-01,2026-01-02\n"); path=f.name
        try: self.assertEqual(main(["validate.py",path]),0)
        finally: os.unlink(path)

def _bundle(entries): return {"resourceType":"Bundle","type":"collection","entry":[{"resource":r} for r in entries]}
REF=date(2026,1,2)
class TestFhirBundle(unittest.TestCase):
    def test_clean_bundle_passes(self):
        r=check_fhir_bundle(_bundle([{"resourceType":"Patient","id":"S1","birthDate":"1980-01-01"},{"resourceType":"Observation","code":{"coding":[{"code":"A"}]},"subject":{"reference":"Patient/S1"},"effectiveDateTime":"2026-01-01T09:00:00Z"}]),REF)
        self.assertTrue(r["passed"]); self.assertEqual((r["patients"],r["observations"]),(1,1))
    def test_not_a_bundle_and_empty(self):
        self.assertEqual(check_fhir_bundle({"resourceType":"Patient"},REF)["issues"][0]["check"],"not_a_bundle")
        self.assertEqual(check_fhir_bundle(_bundle([]),REF)["issues"][0]["check"],"empty_bundle")
    def test_duplicate_and_missing_patient_id(self):
        names={i["check"] for i in check_fhir_bundle(_bundle([{"resourceType":"Patient","id":"S1"},{"resourceType":"Patient","id":"S1"},{"resourceType":"Patient"}]),REF)["issues"]}
        self.assertTrue({"duplicate_patient_id","missing_patient_id"}<=names)
    def test_birth_date_plausibility(self):
        names={i["check"] for i in check_fhir_bundle(_bundle([{"resourceType":"Patient","id":"S1","birthDate":"1890-01-01"},{"resourceType":"Patient","id":"S2","birthDate":"2999-01-01"},{"resourceType":"Patient","id":"S3","birthDate":"nope"}]),REF)["issues"]}
        self.assertTrue({"implausible_age","birth_date_in_future","bad_birth_date"}<=names)
    def test_observation_reference_and_code(self):
        names={i["check"] for i in check_fhir_bundle(_bundle([{"resourceType":"Patient","id":"S1"},{"resourceType":"Observation","code":{"coding":[]},"subject":{"reference":"Patient/S9"}},{"resourceType":"Observation","code":{"text":"A"}}]),REF)["issues"]}
        self.assertTrue({"missing_code","unknown_patient_reference","missing_subject_reference"}<=names)
    def test_event_before_birth(self):
        names={i["check"] for i in check_fhir_bundle(_bundle([{"resourceType":"Patient","id":"S1","birthDate":"2000-01-01"},{"resourceType":"Observation","code":{"coding":[{"code":"A"}]},"subject":{"reference":"Patient/S1"},"effectiveDateTime":"1999-01-01"}]),REF)["issues"]}
        self.assertIn("event_before_birth",names)
    def test_cli_json_bundle_and_bad_json(self):
        import json as _json
        with tempfile.NamedTemporaryFile("w",suffix=".json",delete=False) as f:
            _json.dump(_bundle([{"resourceType":"Patient","id":"S1","birthDate":"1980-01-01"}]),f); path=f.name
        try: self.assertEqual(main(["validate.py",path]),0)
        finally: os.unlink(path)
        with tempfile.NamedTemporaryFile("w",suffix=".json",delete=False) as f:
            f.write("{not json"); path=f.name
        try: self.assertEqual(main(["validate.py",path]),2)
        finally: os.unlink(path)

if __name__=="__main__": unittest.main()
