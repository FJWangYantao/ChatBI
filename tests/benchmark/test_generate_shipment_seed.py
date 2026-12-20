import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPT = REPO_ROOT / "scripts" / "generate_shipment_seed.py"


class GenerateShipmentSeedTest(unittest.TestCase):
    def test_writes_lifecycle_dimension_sql_json_audit_and_requires_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            seed_sql = tmp_path / "seed.sql"
            lifecycle_json = tmp_path / "lifecycle.json"

            base_cmd = [
                sys.executable,
                str(SCRIPT),
                "--rows",
                "1",
                "--output",
                str(seed_sql),
                "--lifecycle-output",
                str(lifecycle_json),
            ]

            first = subprocess.run(base_cmd, cwd=REPO_ROOT, text=True, capture_output=True)
            self.assertEqual(first.returncode, 0, first.stderr + first.stdout)
            self.assertTrue(seed_sql.exists())
            self.assertTrue(lifecycle_json.exists())
            sql_text = seed_sql.read_text(encoding="utf-8")
            self.assertIn("CREATE TABLE IF NOT EXISTS `dim_product_lifecycle`", sql_text)
            self.assertIn("INSERT INTO `dim_product_lifecycle`", sql_text)
            self.assertIn("INDEX `idx_lifecycle_pn` (`PN`)", sql_text)
            self.assertIn("CREATE INDEX `idx_shipment_product_fym`", sql_text)
            self.assertIn("DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci", sql_text)

            payload = json.loads(lifecycle_json.read_text(encoding="utf-8"))
            self.assertEqual(payload["visibility"], "database_dimension_table_audit_mirror")
            self.assertEqual(payload["dimension_table"], "dim_product_lifecycle")
            self.assertEqual(payload["seed_config"]["seed"], 20260507)
            self.assertEqual(payload["seed_config"]["rows"], 1)
            self.assertEqual(payload["seed_config"]["start_id"], 90000000)
            self.assertEqual(len(payload["products"]), 30)

            ips5 = next(p for p in payload["products"] if p["PRODUCT_NAME"] == "IPS5 16IRL8")
            self.assertEqual(ips5["PN"], "PN1001")
            self.assertEqual(ips5["SS_FiscalMonthSerial"], 2023 * 12 + 1)
            self.assertEqual(ips5["EOL_FiscalMonthSerial"], 2024 * 12 + 2)

            second = subprocess.run(base_cmd, cwd=REPO_ROOT, text=True, capture_output=True)
            self.assertNotEqual(second.returncode, 0)
            self.assertIn("--overwrite", second.stderr + second.stdout)

            overwrite = subprocess.run(
                base_cmd + ["--overwrite"],
                cwd=REPO_ROOT,
                text=True,
                capture_output=True,
            )
            self.assertEqual(overwrite.returncode, 0, overwrite.stderr + overwrite.stdout)


if __name__ == "__main__":
    unittest.main()
