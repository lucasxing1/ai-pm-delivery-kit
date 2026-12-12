"""Regression cases for repeats, permutation and malformed data."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from tools.reconcile_orders import reconcile, render_markdown

HEADER = "sku,item_name,qty,unit_price,line_total\n"
A = "K1,Keyboard,10,100,1000\n"
B = "K1,Keyboard,2,100,200\n"


class DuplicateReviewTests(unittest.TestCase):
    def run_report(self, left, right):
        with TemporaryDirectory() as folder:
            files = [Path(folder) / n for n in ("left.csv", "right.csv")]
            for path, body in zip(files, (left, right)):
                path.write_text(HEADER + body, encoding="utf-8-sig")
            return reconcile(*files)

    def test_permutation(self):
        report = self.run_report(A, A + B)
        self.assertEqual(report, self.run_report(A, B + A))
        self.assertEqual(report["rows"][0]["status"], "DUPLICATE_SKU")
        self.assertIsNone(report["summary"]["net_variance"])
        self.assertIn("Pending duplicate review", render_markdown(report))

    def test_duplicate_on_both_sides_counts_once(self):
        report = self.run_report(A + A, B + B + B)["summary"]
        self.assertEqual(report["counts_by_status"]["DUPLICATE_SKU"], 1)
        self.assertEqual(report["discrepancies"], 1)
        self.assertEqual(report["matched"], 0)

    def test_also_check_hidden_arithmetic(self):
        row = self.run_report(A + B.replace(",200", ",20"), A)["rows"][0]
        self.assertIn("math error", row["notes"])

    def test_invalid_second_line(self):
        for invalid in ["NaN", "Infinity", "not-a-number", "1e999999"]:
            with self.assertRaises(ValueError):
                self.run_report(A, A + B.replace(",200", "," + invalid))

    def test_one_sided_duplicate(self):
        row = self.run_report(A + B, "")["rows"][0]
        self.assertIn("Missing from Reservation", row["notes"])

    def test_malformed_columns(self):
        with self.assertRaisesRegex(ValueError, "field count"):
            self.run_report(A, B.rstrip() + ",extra\n")
        with self.assertRaisesRegex(ValueError, "field count"):
            self.run_report(A, "K,Keyboard,10,5\n")

    def test_repeated_column_name(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "bad.csv"
            path.write_text(HEADER.rstrip() + ",sku\n" + A.rstrip() + ",other\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "repeated column"):
                reconcile(path, path)

    def test_prices_preserve_precision(self):
        left = "K1,Keyboard,1,1.001,1.00\n"
        right = "K1,Keyboard,1,1.002,1.00\n"
        row = self.run_report(left, right)["rows"][0]
        self.assertEqual(row["status"], "PRICE_MISMATCH")
        self.assertEqual(row["po_unit_price"], "1.001")
        self.assertEqual(row["res_unit_price"], "1.002")

    def test_subcent_total_and_unbounded_exponent(self):
        for invalid in ("200.0001", "1e10000000"):
            with self.assertRaises(ValueError):
                self.run_report(A, A + B.replace(",200", "," + invalid))

    def test_markdown_keeps_product_name_in_one_cell(self):
        product = 'K1,"Item|A\n<img> [link](example)",10,100,1000\n'
        md = render_markdown(self.run_report(product, product))
        self.assertIn(r"Item\|A &lt;img&gt; \[link\]", md)
        self.assertNotIn("<img>", md)
