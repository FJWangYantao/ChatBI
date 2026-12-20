#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any


RATIO_CATEGORY = "占比/Mix/分布/贡献"
FORBIDDEN_RATIO_ALIASES = (
    "Percentage",
    "MixPercent",
    "contribution_pct",
    "OLED_volume_mix",
    "JP_share_of_AP_pct",
    "LOQ_share_in_gaming_pct",
    "TotalVolume",
    "ShipmentVolume",
)


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    with path.open("r", encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def compact_sql(sql: str) -> str:
    return re.sub(r"\s+", " ", sql).strip()


def has_expression(sql: str, expression: str) -> bool:
    return expression in compact_sql(sql)


def audit_ratio_aliases(row: dict[str, Any], warnings: list[str]) -> None:
    if row.get("category") != RATIO_CATEGORY:
        return

    sql = str(row.get("ground_truth_sql") or "")
    question = str(row.get("question") or "")
    notes = str(row.get("notes") or "")
    row_id = row.get("id", "")

    for alias in FORBIDDEN_RATIO_ALIASES:
        if re.search(rf"\b{re.escape(alias)}\b", sql):
            warnings.append(f"{row_id}: ratio alias should be normalized, found {alias}")

    if "mix" in question.lower() or "volume_mix" in notes:
        if "volume_mix" not in sql:
            warnings.append(f"{row_id}: mix questions should output volume_mix")
        return

    needs_share_pct = any(token in question for token in ("占比", "比例", "分布", "贡献"))
    if needs_share_pct and "share_pct" not in sql:
        warnings.append(f"{row_id}: ratio/share/distribution questions should output share_pct")

    if "share_pct" in sql and "ROUND(" not in sql.upper():
        warnings.append(f"{row_id}: share_pct should use ROUND(..., 2)")


def audit_weekly_forecast(row: dict[str, Any], warnings: list[str]) -> None:
    combined = " ".join(
        str(row.get(key) or "")
        for key in ("question", "ground_truth_sql", "notes")
    )
    if "WeeklyForecast" not in combined:
        return

    row_id = row.get("id", "")
    sql = compact_sql(str(row.get("ground_truth_sql") or ""))
    required_patterns = (
        r"JSON_TABLE\s*\(",
        r"s\.WeeklyForecast",
        r"'\$\[\*\]'",
        r"week_index\s+FOR\s+ORDINALITY",
        r"weekly_forecast\s+INT\s+PATH\s+'\$'",
    )
    for pattern in required_patterns:
        if not re.search(pattern, sql, flags=re.IGNORECASE):
            warnings.append(f"{row_id}: WeeklyForecast should use the standard JSON_TABLE template")
            return


def audit_difference_direction(row: dict[str, Any], warnings: list[str]) -> None:
    question_notes = f"{row.get('question', '')} {row.get('notes', '')}"
    sql = compact_sql(str(row.get("ground_truth_sql") or ""))
    row_id = row.get("id", "")

    if "Forecast" in question_notes and "差异" in question_notes:
        if not has_expression(sql, "SUM(Forecast) - SUM(Volume)"):
            warnings.append(f"{row_id}: Forecast difference should be SUM(Forecast) - SUM(Volume)")

    if ("Order" in question_notes or "订单" in question_notes) and "差异" in question_notes:
        if not has_expression(sql, "SUM(OrderQty) - SUM(Volume)"):
            warnings.append(f"{row_id}: Order difference should be SUM(OrderQty) - SUM(Volume)")


def audit_fy_2324(row: dict[str, Any], warnings: list[str]) -> None:
    question = str(row.get("question") or "")
    sql = compact_sql(str(row.get("ground_truth_sql") or ""))
    if "FY23/24" in question and "FiscalYear IN (2023, 2024)" not in sql:
        warnings.append(f"{row.get('id', '')}: FY23/24 should use FiscalYear IN (2023, 2024)")


def audit(rows: list[dict[str, Any]]) -> list[str]:
    warnings: list[str] = []
    for row in rows:
        audit_ratio_aliases(row, warnings)
        audit_weekly_forecast(row, warnings)
        audit_difference_direction(row, warnings)
        audit_fy_2324(row, warnings)
    return warnings


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Audit benchmark ground truth convention drift.")
    parser.add_argument("--questions", type=Path, default=Path("tests/benchmark/questions_main.jsonl"))
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    rows = load_jsonl(args.questions)
    warnings = audit(rows)
    if warnings:
        for warning in warnings:
            print(f"[WARN] {warning}")
        return 1
    print("[OK] no convention violations")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
