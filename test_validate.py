import os, tempfile, unittest
from validate import check, main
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
if __name__=="__main__": unittest.main()
