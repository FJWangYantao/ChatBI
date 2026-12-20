import json
import sys
import tempfile
import unittest
from pathlib import Path


BENCHMARK_DIR = Path(__file__).resolve().parent
if str(BENCHMARK_DIR) not in sys.path:
    sys.path.insert(0, str(BENCHMARK_DIR))


class BenchmarkWorkflowTest(unittest.TestCase):
    def test_make_main_questions_keeps_q001_to_q104_only(self):
        from make_main_questions import build_main_questions, write_jsonl

        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "questions.jsonl"
            out = Path(tmp) / "questions_main.jsonl"
            rows = [
                {"id": "Q001", "question": "a", "ground_truth_sql": "SELECT 1"},
                {"id": "Q104", "question": "b", "ground_truth_sql": "SELECT 2"},
                {"id": "Q105", "question": "c", "ground_truth_sql": "SELECT 3"},
            ]
            write_jsonl(src, rows)

            selected = build_main_questions(src, out)

            self.assertEqual(["Q001", "Q104"], [row["id"] for row in selected])
            written = [json.loads(line) for line in out.read_text(encoding="utf-8").splitlines()]
            self.assertEqual(["Q001", "Q104"], [row["id"] for row in written])

    def test_make_main_questions_rejects_missing_ground_truth(self):
        from make_main_questions import build_main_questions, write_jsonl

        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "questions.jsonl"
            out = Path(tmp) / "questions_main.jsonl"
            write_jsonl(src, [{"id": "Q001", "question": "a", "ground_truth_sql": ""}])

            with self.assertRaisesRegex(ValueError, "missing ground_truth_sql"):
                build_main_questions(src, out)

    def test_make_main_questions_can_merge_ground_truth_from_excel(self):
        from make_main_questions import build_main_questions, write_jsonl
        from openpyxl import Workbook

        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "questions.jsonl"
            out = Path(tmp) / "questions_main.jsonl"
            excel = Path(tmp) / "review.xlsx"
            write_jsonl(src, [{"id": "Q001", "question": "a", "ground_truth_sql": ""}])

            wb = Workbook()
            ws = wb.active
            ws.append(["id", "ground_truth_sql"])
            ws.append(["Q001", "SELECT 1"])
            wb.save(excel)

            selected = build_main_questions(src, out, ground_truth_excel=excel)

            self.assertEqual("SELECT 1", selected[0]["ground_truth_sql"])

    def test_make_main_questions_normalizes_multistatement_separator(self):
        from make_main_questions import build_main_questions, write_jsonl

        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "questions.jsonl"
            out = Path(tmp) / "questions_main.jsonl"
            write_jsonl(src, [{
                "id": "Q001",
                "question": "a",
                "ground_truth_sql": "SELECT 1;\n\n-- second\nSELECT 2;",
            }])

            selected = build_main_questions(src, out)

            self.assertIn("###SQL_SEPARATOR###", selected[0]["ground_truth_sql"])

    def test_http_session_ignores_env_proxy(self):
        from benchmark_utils import HTTP_SESSION

        self.assertFalse(HTTP_SESSION.trust_env)

    def test_run_experiment_filters_rows_by_ids_in_question_order(self):
        from run_experiment import filter_rows_by_ids

        rows = [{"id": "Q001"}, {"id": "Q002"}, {"id": "Q003"}]

        filtered = filter_rows_by_ids(rows, "Q003,Q001")

        self.assertEqual(["Q001", "Q003"], [row["id"] for row in filtered])

    def test_compare_result_sets_ignores_alias_and_row_order_by_default(self):
        from benchmark_utils import compare_result_sets

        actual = {
            "success": True,
            "tables": [{
                "columns": ["name", "vol"],
                "sample_rows": [
                    {"name": "B", "vol": "2.0"},
                    {"name": "A", "vol": 1},
                ],
            }]
        }
        expected = {
            "success": True,
            "tables": [{
                "columns": ["product", "total_volume"],
                "sample_rows": [
                    {"product": "A", "total_volume": 1.0},
                    {"product": "B", "total_volume": 2},
                ],
            }]
        }

        result = compare_result_sets(actual, expected, order_sensitive=False)

        self.assertTrue(result["match"], result)

    def test_compare_result_sets_allows_small_numeric_tolerance(self):
        from benchmark_utils import compare_result_sets

        actual = {
            "success": True,
            "tables": [{"columns": ["x"], "sample_rows": [{"x": "1.2300"}]}],
        }
        expected = {
            "success": True,
            "tables": [{"columns": ["x"], "sample_rows": [{"x": 1.23}]}],
        }

        result = compare_result_sets(actual, expected)

        self.assertTrue(result["match"], result)

    def test_compare_result_sets_normalizes_ratio_units_for_mix_category(self):
        from benchmark_utils import compare_result_sets

        actual = {
            "success": True,
            "tables": [{"columns": ["share"], "sample_rows": [{"share": 12.34}]}],
        }
        expected = {
            "success": True,
            "tables": [{"columns": ["share"], "sample_rows": [{"share": 0.1234}]}],
        }

        result = compare_result_sets(
            actual,
            expected,
            metadata={"category": "占比/Mix/分布/贡献"},
        )

        self.assertTrue(result["match"], result)

    def test_compare_result_sets_does_not_normalize_ratio_units_for_other_categories(self):
        from benchmark_utils import compare_result_sets

        actual = {
            "success": True,
            "tables": [{"columns": ["share"], "sample_rows": [{"share": 12.34}]}],
        }
        expected = {
            "success": True,
            "tables": [{"columns": ["share"], "sample_rows": [{"share": 0.1234}]}],
        }

        result = compare_result_sets(
            actual,
            expected,
            metadata={"category": "特殊指标/Forecast-Order/阈值"},
        )

        self.assertFalse(result["match"], result)

    def test_compare_result_sets_keeps_weekly_forecast_strict(self):
        from benchmark_utils import compare_result_sets

        actual = {
            "success": True,
            "tables": [{
                "columns": ["week_index", "weekly_forecast"],
                "sample_rows": [{"week_index": 1, "weekly_forecast": 12.34}],
            }],
        }
        expected = {
            "success": True,
            "tables": [{
                "columns": ["week_index", "weekly_forecast"],
                "sample_rows": [{"week_index": 1, "weekly_forecast": 0.1234}],
            }],
        }

        result = compare_result_sets(
            actual,
            expected,
            metadata={"category": "特殊指标/Forecast-Order/阈值", "notes": "WeeklyForecast为数字数组"},
        )

        self.assertFalse(result["match"], result)

    def test_compare_result_sets_normalizes_period_label_when_enabled(self):
        from benchmark_utils import compare_result_sets

        actual = {
            "success": True,
            "tables": [{"columns": ["period", "vol"], "sample_rows": [{"period": "FY2022Q2", "vol": 10}]}],
        }
        expected = {
            "success": True,
            "tables": [{"columns": ["period", "vol"], "sample_rows": [{"period": "FY22Q2", "vol": 10}]}],
        }

        strict_result = compare_result_sets(actual, expected)
        loose_result = compare_result_sets(actual, expected, metadata={"notes": "normalize_period_label=true"})

        self.assertFalse(strict_result["match"], strict_result)
        self.assertTrue(loose_result["match"], loose_result)

    def test_compare_result_sets_can_compare_dimension_case_insensitively(self):
        from benchmark_utils import compare_result_sets

        actual = {
            "success": True,
            "tables": [{"columns": ["cpu", "vol"], "sample_rows": [{"cpu": "i3", "vol": 10}]}],
        }
        expected = {
            "success": True,
            "tables": [{"columns": ["cpu", "vol"], "sample_rows": [{"cpu": "I3", "vol": 10}]}],
        }

        strict_result = compare_result_sets(actual, expected)
        loose_result = compare_result_sets(actual, expected, metadata={"notes": "case_insensitive_dimension=true"})

        self.assertFalse(strict_result["match"], strict_result)
        self.assertTrue(loose_result["match"], loose_result)

    def test_compare_result_sets_allows_omitted_constant_time_column_when_enabled(self):
        from benchmark_utils import compare_result_sets

        actual = {
            "success": True,
            "tables": [{"columns": ["month", "vol"], "sample_rows": [["1", "100"], ["2", "200"]]}],
        }
        expected = {
            "success": True,
            "tables": [{"columns": ["year", "month", "vol"], "sample_rows": [["2024", "1", "100"], ["2024", "2", "200"]]}],
        }

        strict_result = compare_result_sets(actual, expected)
        loose_result = compare_result_sets(actual, expected, metadata={"notes": "allow_omitted_constant_time_col=true"})

        self.assertFalse(strict_result["match"], strict_result)
        self.assertTrue(loose_result["match"], loose_result)

    def test_compare_result_sets_allows_extra_derived_metric_columns_when_enabled(self):
        from benchmark_utils import compare_result_sets

        actual = {
            "success": True,
            "tables": [{"columns": ["fy", "q", "forecast", "volume", "gap", "ratio"], "sample_rows": [[2024, 4, 18231, 18372, 141, 0.9923]]}],
        }
        expected = {
            "success": True,
            "tables": [{"columns": ["fy", "q", "forecast", "volume"], "sample_rows": [[2024, 4, 18231, 18372]]}],
        }

        strict_result = compare_result_sets(actual, expected)
        loose_result = compare_result_sets(actual, expected, metadata={"notes": "allow_extra_derived_metric_cols=true"})

        # Tier 2 自动处理多出的列，无需特殊 flag
        self.assertTrue(strict_result["match"], strict_result)
        self.assertEqual(strict_result["match_tier"], 2)
        self.assertTrue(loose_result["match"], loose_result)

    def test_validate_ground_truth_marks_success_and_failure(self):
        from validate_ground_truth import validate_questions

        rows = [
            {"id": "Q001", "question": "ok", "ground_truth_sql": "SELECT 1"},
            {"id": "Q002", "question": "missing", "ground_truth_sql": ""},
        ]

        def executor(sql):
            return {"success": True, "tables": [{"columns": ["x"], "sample_rows": [{"x": 1}]}], "error": ""}

        report = validate_questions(rows, executor)

        self.assertEqual(2, report["summary"]["total"])
        self.assertEqual(1, report["summary"]["success"])
        self.assertEqual(["Q002"], [item["id"] for item in report["failed"]])


if __name__ == "__main__":
    unittest.main()
