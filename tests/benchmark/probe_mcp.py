#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Probe MCP coverage for tests/benchmark/questions.jsonl.
"""

from __future__ import annotations

import argparse
import json
import os
from collections import defaultdict
from pathlib import Path
from typing import Any

import requests


os.environ.setdefault("NO_PROXY", "localhost,127.0.0.1")
os.environ.setdefault("no_proxy", "localhost,127.0.0.1")

DEFAULT_MCP_URL = "http://localhost:8004/tools/enrich_query_context"
DEFAULT_QUESTIONS = Path("tests/benchmark/questions.jsonl")
DEFAULT_OUTPUT = Path("tests/benchmark/mcp_coverage_report.json")


def load_questions(path: Path) -> list[dict[str, Any]]:
    with path.open("r", encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def probe_question(url: str, question: str, timeout: float) -> dict[str, Any]:
    response = requests.post(url, json={"query": question}, timeout=timeout)
    response.raise_for_status()
    payload = response.json()
    return payload.get("result", {})


def values_from_context(ctx: dict[str, Any]) -> set[str]:
    values: set[str] = set()
    for term in ctx.get("identified_terms", []) or []:
        if term.get("term"):
            values.add(str(term["term"]))
        for alias in term.get("aliases", []) or []:
            values.add(str(alias))
    for expr in ctx.get("time_expressions", []) or []:
        if expr.get("expression"):
            values.add(str(expr["expression"]))
        if expr.get("description"):
            values.add(str(expr["description"]))
    for mapping in ctx.get("column_mappings", []) or []:
        term = mapping.get("term") or {}
        if term.get("term"):
            values.add(str(term["term"]))
    return values


def is_hit(expected: str, values: set[str]) -> bool:
    expected_norm = expected.replace(" ", "").lower()
    for value in values:
        value_norm = value.replace(" ", "").lower()
        if expected_norm == value_norm:
            return True
        if expected_norm in value_norm or value_norm in expected_norm:
            return True
    return False


def build_report(url: str, questions: list[dict[str, Any]], timeout: float) -> list[dict[str, Any]]:
    report = []
    for item in questions:
        ctx = probe_question(url, item["question"], timeout)
        hit_values = values_from_context(ctx)
        expected = [str(v) for v in item.get("expected_mcp_terms", [])]
        missed = [term for term in expected if not is_hit(term, hit_values)]
        report.append(
            {
                "id": item["id"],
                "category": item["category"],
                "difficulty": item["difficulty"],
                "question": item["question"],
                "hit": sorted(hit_values),
                "expected": expected,
                "missed": missed,
                "recall": round((len(expected) - len(missed)) / len(expected), 4) if expected else 1.0,
            }
        )
    return report


def summarize(report: list[dict[str, Any]]) -> dict[str, Any]:
    by_category: dict[str, list[float]] = defaultdict(list)
    by_difficulty: dict[str, list[float]] = defaultdict(list)
    for row in report:
        by_category[row["category"]].append(row["recall"])
        by_difficulty[row["difficulty"]].append(row["recall"])

    def avg(values: list[float]) -> float:
        return round(sum(values) / len(values), 4) if values else 0.0

    return {
        "total_questions": len(report),
        "overall_recall": avg([row["recall"] for row in report]),
        "category_recall": {key: avg(values) for key, values in sorted(by_category.items())},
        "difficulty_recall": {key: avg(values) for key, values in sorted(by_difficulty.items())},
        "lowest_recall": sorted(
            [
                {
                    "id": row["id"],
                    "category": row["category"],
                    "recall": row["recall"],
                    "missed": row["missed"],
                    "question": row["question"],
                }
                for row in report
            ],
            key=lambda row: (row["recall"], row["id"]),
        )[:15],
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Probe MCP coverage for benchmark questions.")
    parser.add_argument("--url", default=DEFAULT_MCP_URL)
    parser.add_argument("--questions", type=Path, default=DEFAULT_QUESTIONS)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--timeout", type=float, default=10.0)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    questions = load_questions(args.questions)
    report = build_report(args.url, questions, args.timeout)
    payload = {
        "mcp_url": args.url,
        "summary": summarize(report),
        "items": report,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8", newline="\n") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    print(json.dumps(payload["summary"], ensure_ascii=False, indent=2))
    print(f"Wrote report to {args.output}")


if __name__ == "__main__":
    main()
