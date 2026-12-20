import json
import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch


MODULE_DIR = Path(__file__).resolve().parent
if str(MODULE_DIR) not in sys.path:
    sys.path.insert(0, str(MODULE_DIR))

from term_service import TermService
import update_column_mappings


class BenchmarkConventionTest(unittest.TestCase):
    def test_nb_mapping_uses_notebook_like_filter_in_seed_and_update_script(self):
        data = json.loads((MODULE_DIR / "data" / "initial_terms.json").read_text(encoding="utf-8"))
        nb_mapping = next(item for item in data["column_mappings"] if item["term"] == "NB")
        self.assertEqual("statshipmentboxai", nb_mapping["table_name"])
        self.assertEqual("PRODUCT_CATEGORY", nb_mapping["column_name"])
        self.assertEqual("PRODUCT_CATEGORY LIKE '%Notebook%'", nb_mapping["filter_condition"])

        script_mapping = next(item for item in update_column_mappings.NEW_COLUMN_MAPPINGS if item["term"] == "NB")
        self.assertEqual("PRODUCT_CATEGORY LIKE '%Notebook%'", script_mapping["filter_condition"])

    def test_gaming_uses_categorysub_mapping_in_seed_and_update_script(self):
        data = json.loads((MODULE_DIR / "data" / "initial_terms.json").read_text(encoding="utf-8"))
        gaming_term = next(item for item in data["business_terms"] if item["term"] == "Gaming")
        self.assertIn("PRODUCT_CATEGORYSUB", gaming_term.get("sql_hint", ""))

        gaming_mapping = next(item for item in update_column_mappings.NEW_COLUMN_MAPPINGS if item["term"] == "Gaming")
        self.assertEqual("PRODUCT_CATEGORYSUB", gaming_mapping["column_name"])
        self.assertEqual("PRODUCT_CATEGORYSUB = 'Gaming'", gaming_mapping["filter_condition"])

    def test_odm_vendor_mappings_use_product_pfvendor(self):
        data = json.loads((MODULE_DIR / "data" / "initial_terms.json").read_text(encoding="utf-8"))
        mappings = {item["term"]: item for item in data["column_mappings"]}
        for term in ("LCFC", "Compal", "Wistron", "Quanta"):
            self.assertEqual("PRODUCT_PFVENDOR", mappings[term]["column_name"])
            self.assertIn(term, mappings[term]["filter_condition"])

        script_mappings = {item["term"]: item for item in update_column_mappings.NEW_COLUMN_MAPPINGS}
        for term in ("LCFC", "Compal", "Wistron", "Quanta"):
            self.assertEqual("PRODUCT_PFVENDOR", script_mappings[term]["column_name"])

    def test_update_column_mappings_persists_filter_condition(self):
        connection = MagicMock()
        cursor = connection.cursor.return_value

        def fetchone():
            term = cursor.execute.call_args.args[1][0]
            return (1,) if term == "Gaming" else None

        cursor.fetchone.side_effect = fetchone

        with patch.object(update_column_mappings.sqlite3, "connect", return_value=connection):
            update_column_mappings.update_column_mappings()

        insert_calls = [
            call
            for call in cursor.execute.call_args_list
            if "INSERT INTO column_mappings" in call.args[0]
        ]
        self.assertEqual(1, len(insert_calls))
        sql, params = insert_calls[0].args
        self.assertIn("filter_condition", sql)
        self.assertEqual("PRODUCT_CATEGORYSUB = 'Gaming'", params[-1])

    def test_exact_product_with_geo_suffix_adds_geo_alternative(self):
        service = TermService()

        with patch("term_service.SEEDED_PRODUCT_NAMES", ["Yoga Pro 9 Gen 90"]):
            products = service._identify_exact_products("Yoga Pro 9 Gen 90 NA 每周forecast")

        filters = [product["filter_condition"] for product in products]
        self.assertIn("s.PRODUCT_NAME = 'Yoga Pro 9 Gen 90'", filters)
        self.assertIn("s.PRODUCT_NAME = 'Yoga Pro 9 Gen 90' AND s.GEO = 'NA'", filters)

    def test_short_product_name_uses_like_filter_not_exact_product_match(self):
        service = TermService()

        products = service._identify_exact_products("FY23Q4 Quanta 的C990产品到PRC的出货量是多少？")

        filters = [product["filter_condition"] for product in products]
        self.assertIn("(s.PRODUCT_NAME LIKE '%C990%' OR s.PRODUCT_SERIES LIKE '%C990%')", filters)
        self.assertNotIn("s.PRODUCT_NAME = 'C990'", filters)

    def test_fy_slash_year_parse_wins_over_single_fy_rule(self):
        service = TermService()
        service._time_expressions = [
            {"pattern": r"FY\d{2}", "parse_rule": {"type": "fiscal_year", "start_month": 4}},
            {"pattern": r"FY\d{2}/\d{2}", "parse_rule": {"type": "cross_fiscal_year", "start_month": 4}},
        ]

        parsed = service.parse_time_expression("FY23/24")

        self.assertEqual("cross_fiscal_year", parsed["type"])
        self.assertEqual("FiscalYear IN (2023, 2024)", parsed["sql_condition"])


if __name__ == "__main__":
    unittest.main()
