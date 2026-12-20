#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from __future__ import annotations

import argparse
import re
from pathlib import Path
from typing import Any

from benchmark_utils import load_jsonl, write_jsonl


DEFAULT_INPUT = Path("tests/benchmark/questions.jsonl")
DEFAULT_OUTPUT = Path("tests/benchmark/questions_main.jsonl")
DEFAULT_EXCEL = Path("tests/benchmark/ground_truth_candidates.xlsx")


def question_number(question_id: str) -> int | None:
    match = re.fullmatch(r"Q(\d+)", question_id or "")
    return int(match.group(1)) if match else None


def load_ground_truth_from_excel(path: Path) -> dict[str, str]:
    from openpyxl import load_workbook

    wb = load_workbook(path, read_only=True, data_only=True)
    try:
        ws = wb[wb.sheetnames[0]]
        header_row = next(ws.iter_rows(min_row=1, max_row=1, values_only=True))
        headers = [str(value or "").strip() for value in header_row]
        if "id" not in headers or "ground_truth_sql" not in headers:
            raise ValueError(f"Excel must contain id and ground_truth_sql columns: {path}")

        id_index = headers.index("id")
        sql_index = headers.index("ground_truth_sql")
        mapping: dict[str, str] = {}
        for row in ws.iter_rows(min_row=2, values_only=True):
            question_id = str(row[id_index] or "").strip()
            sql = str(row[sql_index] or "").strip()
            if question_id and sql:
                mapping[question_id] = sql
        return mapping
    finally:
        wb.close()


def normalize_ground_truth_sql(sql: str) -> str:
    # Backend supports multiple statements with this explicit separator, not raw semicolon batching.
    return re.sub(r";\s*\n\s*(?=--)", "\n###SQL_SEPARATOR###\n", sql.strip())


def build_main_questions(
    input_path: Path = DEFAULT_INPUT,
    output_path: Path = DEFAULT_OUTPUT,
    max_question_number: int = 104,
    allow_missing_ground_truth: bool = False,
    ground_truth_excel: Path | None = None,
) -> list[dict[str, Any]]:
    rows = load_jsonl(input_path)
    excel_ground_truth = load_ground_truth_from_excel(ground_truth_excel) if ground_truth_excel else {}
    selected: list[dict[str, Any]] = []
    missing: list[str] = []

    for row in rows:
        number = question_number(row.get("id", ""))
        if number is None or number > max_question_number:
            continue
        row = dict(row)
        if not str(row.get("ground_truth_sql") or "").strip() and row.get("id") in excel_ground_truth:
            row["ground_truth_sql"] = excel_ground_truth[row["id"]]
        if str(row.get("ground_truth_sql") or "").strip():
            row["ground_truth_sql"] = normalize_ground_truth_sql(str(row["ground_truth_sql"]))
        if not str(row.get("ground_truth_sql") or "").strip():
            missing.append(row.get("id", ""))
        selected.append(row)

    if missing and not allow_missing_ground_truth:
        raise ValueError(f"missing ground_truth_sql: {', '.join(missing)}")
    if not selected:
        raise ValueError(f"no questions selected from {input_path}")

    write_jsonl(output_path, selected)
    return selected


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Create the main Text2SQL benchmark set by keeping Q001-Q104.")
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--max-id", type=int, default=104)
    parser.add_argument("--ground-truth-excel", type=Path, default=None)
    parser.add_argument("--allow-missing-ground-truth", action="store_true")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    rows = build_main_questions(
        input_path=args.input,
        output_path=args.output,
        max_question_number=args.max_id,
        allow_missing_ground_truth=args.allow_missing_ground_truth,
        ground_truth_excel=args.ground_truth_excel,
    )
    print(f"[OK] wrote {len(rows)} questions to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
