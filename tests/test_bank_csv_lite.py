import io
from contextlib import redirect_stdout
from decimal import Decimal
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import bank_csv_lite as bcl


class TestBankCsvLite(unittest.TestCase):
    def test_sample_file_totals_and_rejected_row(self):
        rules = bcl.parse_rules(["grocery=Groceries", "electric=Utilities", "coffee=Dining"])
        res = bcl.summarize_csv(ROOT / "examples" / "checking-sample.csv", rules)
        self.assertEqual(res["usable"], 8)
        self.assertEqual(len(res["rejected"]), 1)
        self.assertEqual(res["rejected"][0][0], 10)
        self.assertEqual(res["monthly"]["2026-11"]["inflow"], Decimal("3200.00"))
        self.assertEqual(res["monthly"]["2026-11"]["outflow"], Decimal("373.70"))
        self.assertEqual(res["monthly"]["2026-11"]["net"], Decimal("2826.30"))
        self.assertEqual(res["monthly"]["2026-12"]["net"], Decimal("2978.10"))
        self.assertEqual(res["categories"]["Groceries"], Decimal("417.45"))
        self.assertEqual(res["categories"]["Utilities"], Decimal("98.40"))
        self.assertEqual(res["categories"]["Dining"], Decimal("14.75"))
        self.assertEqual(res["categories"]["Uncategorized"], Decimal("65.00"))

    def test_first_rule_wins_case_insensitive(self):
        rules = bcl.parse_rules(["market=Groceries", "fresh=Other"])
        self.assertEqual(bcl.classify("FRESH MARKET GROCERY", rules), "Groceries")

    def test_cli_stdout_and_output_file(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = bcl.main([str(ROOT / "examples" / "checking-sample.csv"), "--rule", "grocery=Groceries"])
        self.assertEqual(rc, 0)
        out = buf.getvalue()
        self.assertIn("| 2026-11 | 5 | 3200.00 | 373.70 | 2826.30 |", out)
        self.assertIn("| Groceries | 417.45 |", out)

        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "summary.md"
            rc2 = bcl.main([str(ROOT / "examples" / "checking-sample.csv"), "-o", str(target)])
            self.assertEqual(rc2, 0)
            self.assertIn("# Monthly Cashflow Summary", target.read_text(encoding="utf-8"))

    def test_missing_column_exits_2(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "bad.csv"
            bad.write_text("dt,memo,val\n2026-01-01,Test,-10.00\n", encoding="utf-8")
            rc = bcl.main([str(bad)])
            self.assertEqual(rc, 2)

    def test_invalid_rule_exits_2(self):
        rc = bcl.main([str(ROOT / "examples" / "checking-sample.csv"), "--rule", "broken-rule"])
        self.assertEqual(rc, 2)

    def test_all_bad_rows_exits_1(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "allbad.csv"
            bad.write_text("date,description,amount\nnot-a-date,Test,-10.00\n", encoding="utf-8")
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = bcl.main([str(bad)])
            self.assertEqual(rc, 1)
            self.assertIn("Usable rows: 0", buf.getvalue())

    def test_an_unquoted_thousands_comma_is_rejected_not_counted_as_one(self):
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / "comma.csv"
            f.write_text('date,description,amount\n2026-01-03,Rent,-1,200.00\n2026-01-04,Bus,-3.20\n2026-01-05,Pay,"1,200.00"\n2026-01-06,Tea,-2.00,\n', encoding="utf-8")
            r = bcl.summarize_csv(f, [])
            self.assertEqual([n for n, _ in r["rejected"]], [2])
            self.assertEqual(str(r["monthly"]["2026-01"]["outflow"]), "5.20")
            self.assertEqual(str(r["monthly"]["2026-01"]["inflow"]), "1200.00")

    def test_rejected_rows_carry_the_line_of_the_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / "lines.csv"
            for text, lines in (("\n2026-01-03,Pay,1,200.00\n", [3]), ('2026-01-02,"two\nlines",-1.00\n2026-01-03,Pay,1,200.00\n', [4]), (",,,1200.00\n,,,memo\n", [2, 3])):
                f.write_text("date,description,amount\n" + text, encoding="utf-8")
                self.assertEqual([n for n, _ in bcl.summarize_csv(f, [])["rejected"]], lines, text)

    def test_a_short_row_does_not_take_the_amount_of_another_column(self):
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / "twice.csv"
            for end in ("", ","):
                f.write_text("date,description,amount,amount\n2026-01-01,Pay,900,50\n2026-01-02,Tea,850" + end + "\n", encoding="utf-8")
                r = bcl.summarize_csv(f, [])
                self.assertEqual((r["usable"], [n for n, _ in r["rejected"]], str(r["monthly"]["2026-01"]["net"])), (1, [3], "50.00"))


if __name__ == "__main__":
    unittest.main()
