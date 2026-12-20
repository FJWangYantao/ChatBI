#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Callable

from benchmark_utils import (
    DEFAULT_API_KEY,
    DEFAULT_BACKEND_BASE_URL,
    DEFAULT_BASE_URL,
    DEFAULT_MODEL,
    DEFAULT_PROVIDER,
    build_llm_headers,
    load_jsonl,
    make_executor,
)


DEFAULT_QUESTIONS = Path("tests/benchmark/questions_main.jsonl")
DEFAULT_OUTPUT = Path("tests/benchmark/ground_truth_validation.json")


def validate_questions(
    rows: list[dict[str, Any]],
    executor: Callable[[str], dict[str, Any]],
) -> dict[str, Any]:
    results: list[dict[str, Any]] = []
    failed: list[dict[str, Any]] = []

    for row in rows:
        sql = str(row.get("ground_truth_sql") or "").strip()
        if not sql:
            item = {
                "id": row.get("id", ""),
                "question": row.get("question", ""),
                "success": False,
                "error": "missing ground_truth_sql",
                "ground_truth_sql": sql,
            }
            results.append(item)
            failed.append(item)
            continue

        execution = executor(sql)
        item = {
            "id": row.get("id", ""),
            "category": row.get("category", ""),
            "difficulty": row.get("difficulty", ""),
            "question": row.get("question", ""),
            "ground_truth_sql": sql,
            "success": bool(execution.get("success")),
            "execution": execution,
            "error": execution.get("error", ""),
        }
        results.append(item)
        if not item["success"]:
            failed.append(item)

    return {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "summary": {
            "total": len(results),
            "success": sum(1 for item in results if item.get("success")),
            "failed": len(failed),
            "success_rate": round(
                sum(1 for item in results if item.get("success")) / len(results), 4
            ) if results else 0,
        },
        "failed": failed,
        "results": results,
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Validate that all benchmark ground_truth_sql statements execute successfully.")
    parser.add_argument("--questions", type=Path, default=DEFAULT_QUESTIONS)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--backend-base-url", default=DEFAULT_BACKEND_BASE_URL)
    parser.add_argument("--provider", default=DEFAULT_PROVIDER)
    parser.add_argument("--api-key", default=DEFAULT_API_KEY)
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--llm-base-url", default=DEFAULT_BASE_URL)
    parser.add_argument("--timeout", type=int, default=240)
    parser.add_argument("--fail-fast", action="store_true")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if not args.questions.exists():
        print(f"[ERROR] 找不到问题文件: {args.questions}", file=sys.stderr)
        return 1
    if not args.api_key:
        print("[WARN] 未设置 API Key。execute-sql 接口当前也需要 LLM 请求头，可设置 DEEPSEEK_API_KEY 或 --api-key。")

    headers = build_llm_headers(
        provider=args.provider,
        model=args.model,
        llm_base_url=args.llm_base_url,
        api_key=args.api_key,
    )
    rows = load_jsonl(args.questions)
    executor = make_executor(args.backend_base_url, headers, args.timeout)

    print(f"[INFO] validating {len(rows)} ground truth SQL statements")
    report = validate_questions(rows, executor)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8", newline="\n") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    summary = report["summary"]
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    print(f"[OK] wrote {args.output}")
    if summary["failed"]:
        if args.fail_fast:
            return 1
        print("[WARN] 有 ground truth SQL 未通过，请先修正后再跑正式实验。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
