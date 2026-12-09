"""Comprehensive unit tests for ai-pm-delivery-kit CLI tools."""

from __future__ import annotations

import json
from pathlib import Path
import sys
import tempfile
import unittest

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "tools"))

import eval_agent_runs  # noqa: E402
import privacy_guard  # noqa: E402
import reconcile_orders  # noqa: E402
import validate_skills  # noqa: E402


class ReconcileOrdersTests(unittest.TestCase):
    def test_sample_fixtures_reconcile(self) -> None:
        report = reconcile_orders.reconcile(
            REPO_ROOT / "examples" / "sample_po.csv",
            REPO_ROOT / "examples" / "sample_reservation.csv",
        )
        summary = report["summary"]
        self.assertEqual(summary["total_skus"], 7)
        self.assertEqual(summary["matched"], 2)
        self.assertEqual(summary["discrepancies"], 5)
        self.assertEqual(summary["po_grand_total"], "1228.88")
        self.assertEqual(summary["reservation_grand_total"], "1083.95")
        self.assertEqual(summary["net_variance"], "-144.93")

        by_sku = {row["sku"]: row for row in report["rows"]}
        self.assertEqual(by_sku["SKU-1001"]["status"], "MATCHED")
        self.assertEqual(by_sku["SKU-1002"]["status"], "QTY_MISMATCH")
        self.assertEqual(by_sku["SKU-1003"]["status"], "PRICE_MISMATCH")
        self.assertEqual(by_sku["SKU-1004"]["status"], "ARITHMETIC_ERROR")
        self.assertEqual(by_sku["SKU-1005"]["status"], "PO_ONLY")
        self.assertEqual(by_sku["SKU-1006"]["status"], "RESERVATION_ONLY")
        self.assertEqual(by_sku["SKU-1007"]["status"], "MATCHED")

    def test_decimal_precision_prevents_float_drift(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            po = tmp_dir / "po.csv"
            res = tmp_dir / "res.csv"
            csv_body = "sku,item_name,qty,unit_price,line_total\nSKU-A,Classic Item,3,0.10,0.30\n"
            po.write_text(csv_body, encoding="utf-8")
            res.write_text(csv_body, encoding="utf-8")

            report = reconcile_orders.reconcile(po, res)
            self.assertEqual(report["summary"]["matched"], 1)
            self.assertEqual(report["summary"]["po_grand_total"], "0.30")
            self.assertEqual(report["rows"][0]["status"], "MATCHED")

    def test_cli_json_and_out_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out_file = Path(tmp) / "out.json"
            exit_code = reconcile_orders.main(
                [
                    "--po",
                    str(REPO_ROOT / "examples" / "sample_po.csv"),
                    "--reservation",
                    str(REPO_ROOT / "examples" / "sample_reservation.csv"),
                    "--format",
                    "json",
                    "--out",
                    str(out_file),
                ]
            )
            self.assertEqual(exit_code, 0)
            payload = json.loads(out_file.read_text(encoding="utf-8"))
            self.assertEqual(payload["summary"]["total_skus"], 7)

    def test_missing_columns_returns_error_exit(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            bad = tmp_dir / "bad.csv"
            good = tmp_dir / "good.csv"
            bad.write_text("sku,qty\nSKU-1,2\n", encoding="utf-8")
            good.write_text(
                "sku,item_name,qty,unit_price,line_total\nSKU-1,Item,2,1.00,2.00\n",
                encoding="utf-8",
            )
            exit_code = reconcile_orders.main(["--po", str(bad), "--reservation", str(good)])
            self.assertEqual(exit_code, 2)


class EvalAgentRunsTests(unittest.TestCase):
    def test_sample_runs_pass_default_gates(self) -> None:
        exit_code = eval_agent_runs.main(
            [
                "--input",
                str(REPO_ROOT / "examples" / "sample_agent_runs.jsonl"),
                "--min-pass-rate",
                "0.80",
                "--max-p95-ms",
                "3500",
                "--max-avg-cost",
                "0.05",
            ]
        )
        self.assertEqual(exit_code, 0)

    def test_strict_gate_triggers_fail_exit_code(self) -> None:
        exit_code = eval_agent_runs.main(
            [
                "--input",
                str(REPO_ROOT / "examples" / "sample_agent_runs.jsonl"),
                "--min-pass-rate",
                "0.95",
            ]
        )
        self.assertEqual(exit_code, 1)

    def test_latency_and_cost_gate_failures(self) -> None:
        runs = eval_agent_runs.load_runs(REPO_ROOT / "examples" / "sample_agent_runs.jsonl")
        summary = eval_agent_runs.evaluate_runs(
            runs, min_pass_rate=0.80, max_p95_ms=1000.0, max_avg_cost=0.01
        )
        self.assertEqual(summary["verdict"], "FAIL")
        self.assertFalse(summary["gates"]["p95_latency_ms"]["passed"])
        self.assertFalse(summary["gates"]["avg_cost_usd"]["passed"])


class PrivacyGuardTests(unittest.TestCase):
    def test_repo_root_is_clean(self) -> None:
        result = privacy_guard.scan_repository(REPO_ROOT)
        self.assertEqual(result["violation_count"], 0, msg=str(result["findings"]))
        self.assertEqual(result["status"], "CLEAN")

    def test_detects_secrets_pii_paths_and_blocklist(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            # Construct synthetic violations dynamically so this test file stays clean.
            fake_key = "sk" + "-" + "AbCdEfGhIjKlMnOpQrStUvWxYz1234"
            fake_email = "person" + "@synthetic-domain.invalid"
            fake_phone = "138" + "0013" + "8000"
            fake_path = "/" + "Users/" + "alice/secret.txt"
            fake_term = "InternalProjectAlpha"

            (tmp_dir / "leak.txt").write_text(
                "\n".join([fake_key, fake_email, fake_phone, fake_path, fake_term]),
                encoding="utf-8",
            )
            (tmp_dir / "binary.bin").write_bytes(b"\x00\x01\x02\xff")

            result = privacy_guard.scan_repository(tmp_dir, blocklist_terms=[fake_term])
            rules_hit = {item["rule"] for item in result["findings"]}
            self.assertIn("secret:api_key", rules_hit)
            self.assertIn("pii:email", rules_hit)
            self.assertIn("pii:cn_mobile", rules_hit)
            self.assertIn("pii:local_path", rules_hit)
            self.assertIn(f"blocklist:{fake_term}", rules_hit)
            self.assertEqual(result["files_scanned"], 1)


class ValidateSkillsTests(unittest.TestCase):
    def test_repo_skills_pass_validation(self) -> None:
        errors, count = validate_skills.validate_skills(REPO_ROOT)
        self.assertEqual(count, 5)
        self.assertEqual(errors, [])

    def test_broken_link_and_line_budget_caught(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            skill_dir = tmp_dir / "skills" / "demo-skill"
            skill_dir.mkdir(parents=True)
            lines = [
                "---",
                "name: wrong-name",
                "description: Demo skill",
                "---",
                "See [missing](references/does-not-exist.md).",
            ] + ["filler"] * 185
            (skill_dir / "SKILL.md").write_text("\n".join(lines), encoding="utf-8")

            errors, count = validate_skills.validate_skills(tmp_dir, max_lines=180)
            self.assertEqual(count, 1)
            joined = "\n".join(errors)
            self.assertIn("does not match folder", joined)
            self.assertIn("exceeds max 180", joined)
            self.assertIn("broken relative link", joined)


if __name__ == "__main__":
    unittest.main()
