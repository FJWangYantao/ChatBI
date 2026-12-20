#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from __future__ import annotations

import argparse
import json
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path
from typing import Any

from benchmark_utils import (
    DEFAULT_API_KEY,
    DEFAULT_BACKEND_BASE_URL,
    DEFAULT_BASE_URL,
    DEFAULT_MODEL,
    DEFAULT_PROVIDER,
    build_llm_headers,
    compare_result_sets,
    execute_sql,
    generate_sql,
    load_jsonl,
    summarize_accuracy,
)


DEFAULT_QUESTIONS = Path("tests/benchmark/questions_main.jsonl")
DEFAULT_RESULTS_DIR = Path("tests/benchmark/results")
REQUEST_DELAY_SEC = 0.1


class RateLimiter:
    def __init__(self, delay_sec: float) -> None:
        self.delay_sec = delay_sec
        self.lock = threading.Lock()
        self.last_request_at = 0.0

    def wait(self) -> None:
        with self.lock:
            now = time.time()
            elapsed = now - self.last_request_at
            sleep_time = max(0, self.delay_sec - elapsed)
            self.last_request_at = now + sleep_time
        if sleep_time > 0:
            time.sleep(sleep_time)


def evaluate_one(
    row: dict[str, Any],
    backend_base_url: str,
    headers: dict[str, str],
    timeout: int,
    limiter: RateLimiter,
) -> dict[str, Any]:
    question = row.get("question", "")
    ground_truth_sql = str(row.get("ground_truth_sql") or "").strip()
    order_sensitive = bool(row.get("order_sensitive", False))

    if not ground_truth_sql:
        return {
            **row,
            "model_sql": "",
            "generation": {"success": False, "error": "missing ground_truth_sql"},
            "model_execution": {"success": False, "tables": [], "error": "missing ground_truth_sql"},
            "ground_truth_execution": {"success": False, "tables": [], "error": "missing ground_truth_sql"},
            "ex_match": False,
            "compare": {"match": False, "reason": "missing ground_truth_sql"},
        }

    limiter.wait()
    generation = generate_sql(question, backend_base_url, headers, timeout=timeout)

    if generation.get("sql"):
        limiter.wait()
        model_execution = execute_sql(generation["sql"], backend_base_url, headers, timeout=timeout)
    else:
        model_execution = {"success": False, "tables": [], "elapsed_sec": 0, "error": "未生成 SQL"}

    limiter.wait()
    ground_truth_execution = execute_sql(ground_truth_sql, backend_base_url, headers, timeout=timeout)
    comparison = compare_result_sets(
        model_execution,
        ground_truth_execution,
        order_sensitive=order_sensitive,
        metadata=row,
    )

    return {
        **row,
        "model_sql": generation.get("sql", ""),
        "generation": generation,
        "model_execution": model_execution,
        "ground_truth_execution": ground_truth_execution,
        "ex_match": bool(comparison.get("match")),
        "compare": comparison,
    }


def run_experiment(
    rows: list[dict[str, Any]],
    backend_base_url: str,
    headers: dict[str, str],
    timeout: int,
    workers: int,
    serial: bool,
) -> list[dict[str, Any]]:
    limiter = RateLimiter(REQUEST_DELAY_SEC)
    results: list[dict[str, Any]] = []

    if serial or workers <= 1:
        for index, row in enumerate(rows, start=1):
            print(f"[{index}/{len(rows)}] {row.get('id')} {row.get('question', '')[:60]}")
            results.append(evaluate_one(row, backend_base_url, headers, timeout, limiter))
        return results

    results_by_id: dict[str, dict[str, Any]] = {}
    with ThreadPoolExecutor(max_workers=workers) as executor:
        future_map = {
            executor.submit(evaluate_one, row, backend_base_url, headers, timeout, limiter): row
            for row in rows
        }
        done_count = 0
        for future in as_completed(future_map):
            row = future_map[future]
            done_count += 1
            try:
                result = future.result()
            except Exception as exc:
                result = {
                    **row,
                    "model_sql": "",
                    "generation": {"success": False, "error": str(exc)},
                    "model_execution": {"success": False, "tables": [], "error": "未执行"},
                    "ground_truth_execution": {"success": False, "tables": [], "error": "未执行"},
                    "ex_match": False,
                    "compare": {"match": False, "reason": str(exc)},
                }
            results_by_id[row["id"]] = result
            status = "OK" if result.get("ex_match") else "FAIL"
            print(f"[{done_count}/{len(rows)}] {status} {row.get('id')} {row.get('question', '')[:60]}")

    return [results_by_id[row["id"]] for row in rows if row["id"] in results_by_id]


def filter_rows_by_ids(rows: list[dict[str, Any]], ids_arg: str) -> list[dict[str, Any]]:
    wanted = {item.strip() for item in ids_arg.split(",") if item.strip()}
    if not wanted:
        return rows
    return [row for row in rows if row.get("id") in wanted]


def filter_rows_by_keyword(rows: list[dict[str, Any]], keyword: str) -> list[dict[str, Any]]:
    keyword_lower = keyword.lower()
    return [
        row for row in rows
        if keyword_lower in row.get("question", "").lower()
        or keyword_lower in row.get("id", "").lower()
        or keyword_lower in row.get("category", "").lower()
    ]


def load_failed_ids(result_path: Path) -> set[str]:
    """从上次运行的结果文件中提取所有失败题目的 ID。"""
    with result_path.open("r", encoding="utf-8") as f:
        report = json.load(f)
    failed = report.get("failed") or []
    return {item["id"] for item in failed if item.get("id")}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run Text2SQL benchmark and compute execution accuracy.")
    parser.add_argument("--questions", type=Path, default=DEFAULT_QUESTIONS)
    parser.add_argument("--config", default="C6", help="Experiment config label only. Switch backend flags separately.")
    parser.add_argument("--output", type=Path, default=None)
    parser.add_argument("--backend-base-url", default=DEFAULT_BACKEND_BASE_URL)
    parser.add_argument("--provider", default=DEFAULT_PROVIDER)
    parser.add_argument("--api-key", default=DEFAULT_API_KEY)
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--llm-base-url", default=DEFAULT_BASE_URL)
    parser.add_argument("--timeout", type=int, default=240)
    parser.add_argument("--workers", type=int, default=3)
    parser.add_argument("--serial", action="store_true")
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--ids", default="", help="Comma-separated question ids to run, e.g. Q001,Q002.")
    parser.add_argument("--keyword", default="", help="Substring match against question id/text/category.")
    parser.add_argument("--failed-from", type=Path, default=None,
                        help="Re-run only failed questions from a previous result file.")
    parser.add_argument("--thinking", action="store_true")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if not args.questions.exists():
        print(f"[ERROR] 找不到问题文件: {args.questions}", file=sys.stderr)
        return 1
    if not args.api_key:
        print("[WARN] 未设置 API Key。可设置 DEEPSEEK_API_KEY，或用 --api-key 传入。")

    rows = load_jsonl(args.questions)

    if args.failed_from:
        if not args.failed_from.exists():
            print(f"[ERROR] 找不到结果文件: {args.failed_from}", file=sys.stderr)
            return 1
        failed_ids = load_failed_ids(args.failed_from)
        rows = [row for row in rows if row.get("id") in failed_ids]
        print(f"[INFO] 从 {args.failed_from} 提取到 {len(failed_ids)} 道失败题目")

    if args.ids:
        rows = filter_rows_by_ids(rows, args.ids)
    if args.keyword:
        rows = filter_rows_by_keyword(rows, args.keyword)
    if args.limit > 0:
        rows = rows[: args.limit]
    headers = build_llm_headers(
        provider=args.provider,
        model=args.model,
        llm_base_url=args.llm_base_url,
        api_key=args.api_key,
        thinking=args.thinking,
    )

    output = args.output or DEFAULT_RESULTS_DIR / f"results_{args.config}.json"
    print(f"[INFO] config={args.config} questions={len(rows)} output={output}")
    results = run_experiment(
        rows=rows,
        backend_base_url=args.backend_base_url,
        headers=headers,
        timeout=args.timeout,
        workers=args.workers,
        serial=args.serial,
    )
    summary = summarize_accuracy(results)
    report = {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "config": args.config,
        "backend_base_url": args.backend_base_url,
        "provider": args.provider,
        "model": args.model,
        "thinking": args.thinking,
        "summary": summary,
        "failed": [
            {
                "id": row.get("id", ""),
                "category": row.get("category", ""),
                "difficulty": row.get("difficulty", ""),
                "question": row.get("question", ""),
                "reason": row.get("compare", {}).get("reason", ""),
                "model_sql": row.get("model_sql", ""),
                "ground_truth_sql": row.get("ground_truth_sql", ""),
            }
            for row in results
            if not row.get("ex_match")
        ],
        "results": results,
    }

    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", encoding="utf-8", newline="\n") as f:
        json.dump(report, f, ensure_ascii=False, indent=2, default=str)

    print(json.dumps(summary, ensure_ascii=False, indent=2))
    print(f"[OK] wrote {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
