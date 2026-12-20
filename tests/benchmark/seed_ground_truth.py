#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Generate candidate SQL and execution samples for benchmark questions.

This script does not fill ground_truth_sql automatically. It writes a reviewed
candidate file that humans can inspect before copying correct SQL into
tests/benchmark/questions.jsonl.

Typical usage:
  python tests/benchmark/seed_ground_truth.py --workers 3
  python tests/benchmark/seed_ground_truth.py --limit 5 --serial
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path
from typing import Any

import requests
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter


os.environ.setdefault("NO_PROXY", "localhost,127.0.0.1")
os.environ.setdefault("no_proxy", "localhost,127.0.0.1")

DEFAULT_QUESTIONS = Path("tests/benchmark/questions.jsonl")
DEFAULT_OUTPUT = Path("tests/benchmark/ground_truth_candidates.jsonl")
DEFAULT_SUMMARY = Path("tests/benchmark/ground_truth_candidates_summary.json")
DEFAULT_EXCEL = Path("tests/benchmark/ground_truth_candidates.xlsx")
DEFAULT_BACKEND_BASE_URL = "http://localhost:8080/api"

DEFAULT_PROVIDER = os.environ.get("CHATBI_BENCH_PROVIDER", "deepseek")
DEFAULT_MODEL = os.environ.get("CHATBI_BENCH_MODEL", "deepseek-v4-flash")
DEFAULT_BASE_URL = os.environ.get("CHATBI_BENCH_BASE_URL", "https://api.deepseek.com")
DEFAULT_API_KEY = os.environ.get("DEEPSEEK_API_KEY", "")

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
            if elapsed < self.delay_sec:
                time.sleep(self.delay_sec - elapsed)
            self.last_request_at = time.time()


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    with path.open("r", encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")


def load_existing_by_id(path: Path) -> dict[str, dict[str, Any]]:
    if not path.exists():
        return {}
    rows = load_jsonl(path)
    return {row["id"]: row for row in rows if row.get("id")}


def llm_headers(args: argparse.Namespace) -> dict[str, str]:
    headers = {
        "Content-Type": "application/json",
        "X-LLM-Provider": args.provider,
        "X-LLM-Model": args.model,
        "X-LLM-Base-URL": args.llm_base_url,
    }
    if args.api_key:
        headers["X-LLM-API-Key"] = args.api_key
    if args.thinking:
        headers["X-LLM-Thinking"] = "enabled"
    return headers


def parse_sse_sql(response: requests.Response) -> dict[str, Any]:
    current_event = ""
    sql = ""
    intent = ""
    events: list[dict[str, Any]] = []
    errors: list[str] = []

    for line in response.iter_lines(decode_unicode=True):
        if not line:
            continue
        if line.startswith("event:"):
            current_event = line[6:].strip()
            continue
        if not line.startswith("data:"):
            continue

        data_str = line[5:].strip()
        if not data_str or data_str == "[DONE]":
            continue

        try:
            data = json.loads(data_str)
        except json.JSONDecodeError:
            continue

        events.append({"event": current_event, "data": data})

        if current_event == "intent":
            intent = data.get("category", "") or intent
        elif current_event == "tag_end":
            tag = data.get("tag", {})
            tag_type = tag.get("type", "")
            content = tag.get("content", "")
            if tag_type in {"sql", "sql_editable"}:
                sql = content.get("sql", "") if isinstance(content, dict) else str(content)
        elif current_event == "error":
            message = data.get("message") if isinstance(data, dict) else None
            errors.append(message or str(data))
        elif current_event == "done":
            break

    return {
        "sql": clean_sql(sql),
        "intent": intent,
        "event_count": len(events),
        "stream_errors": errors,
    }


def clean_sql(sql: str) -> str:
    sql = (sql or "").strip()
    sql = re.sub(r"^```sql\s*", "", sql, flags=re.IGNORECASE)
    sql = re.sub(r"^```\s*", "", sql)
    sql = re.sub(r"\s*```$", "", sql)
    return sql.strip()


def generate_candidate_sql(item: dict[str, Any], args: argparse.Namespace, limiter: RateLimiter) -> dict[str, Any]:
    limiter.wait()
    started = time.time()
    url = f"{args.backend_base_url.rstrip('/')}/chat/stream"
    response = requests.post(
        url,
        json={"message": item["question"], "agentType": "QUERY_MODE"},
        headers=llm_headers(args),
        timeout=args.timeout,
        stream=True,
    )
    elapsed = round(time.time() - started, 3)

    if response.status_code != 200:
        return {
            "success": False,
            "candidate_sql": "",
            "intent": "",
            "elapsed_sec": elapsed,
            "event_count": 0,
            "error": f"chat stream HTTP {response.status_code}: {response.text[:500]}",
        }

    parsed = parse_sse_sql(response)
    return {
        "success": bool(parsed["sql"]) and not parsed["stream_errors"],
        "candidate_sql": parsed["sql"],
        "intent": parsed["intent"],
        "elapsed_sec": elapsed,
        "event_count": parsed["event_count"],
        "error": "; ".join(parsed["stream_errors"]) if parsed["stream_errors"] else ("" if parsed["sql"] else "未生成 SQL"),
    }


def extract_execution_result(payload: dict[str, Any], sample_rows: int) -> dict[str, Any]:
    tables = []
    errors = []

    for tag in payload.get("tags", []) or []:
        tag_type = tag.get("type")
        content = tag.get("content")
        if tag_type == "table" and isinstance(content, dict):
            rows = content.get("rows") or []
            tables.append(
                {
                    "success": bool(content.get("success", True)),
                    "columns": content.get("columns") or [],
                    "total_rows": content.get("totalRows", content.get("total_rows")),
                    "sample_rows": rows[:sample_rows],
                    "data_ref_id": content.get("dataRefId", content.get("data_ref_id")),
                }
            )
        elif tag_type == "error":
            if isinstance(content, dict):
                errors.append(content.get("error") or json.dumps(content, ensure_ascii=False))
            else:
                errors.append(str(content))

    if tables:
        return {
            "success": all(table["success"] for table in tables),
            "tables": tables,
            "error": "; ".join(errors),
        }

    return {
        "success": False,
        "tables": [],
        "error": "; ".join(errors) if errors else "未返回 table 标签",
    }


def execute_candidate_sql(sql: str, args: argparse.Namespace, limiter: RateLimiter) -> dict[str, Any]:
    if not sql:
        return {"success": False, "tables": [], "error": "候选 SQL 为空"}

    limiter.wait()
    started = time.time()
    url = f"{args.backend_base_url.rstrip('/')}/chat/execute-sql"
    response = requests.post(
        url,
        json={"sql": sql},
        headers=llm_headers(args),
        timeout=args.timeout,
    )
    elapsed = round(time.time() - started, 3)

    if response.status_code != 200:
        return {
            "success": False,
            "tables": [],
            "elapsed_sec": elapsed,
            "error": f"execute-sql HTTP {response.status_code}: {response.text[:500]}",
        }

    try:
        payload = response.json()
    except json.JSONDecodeError as exc:
        return {
            "success": False,
            "tables": [],
            "elapsed_sec": elapsed,
            "error": f"execute-sql 返回非 JSON: {exc}",
        }

    result = extract_execution_result(payload, args.sample_rows)
    result["elapsed_sec"] = elapsed
    return result


def build_candidate_row(item: dict[str, Any], args: argparse.Namespace, limiter: RateLimiter) -> dict[str, Any]:
    candidate = generate_candidate_sql(item, args, limiter)
    execution = execute_candidate_sql(candidate["candidate_sql"], args, limiter) if candidate["candidate_sql"] else {
        "success": False,
        "tables": [],
        "elapsed_sec": 0,
        "error": "跳过执行：未生成 SQL",
    }

    return {
        **item,
        "candidate_sql": candidate["candidate_sql"],
        "candidate_generation": {
            "success": candidate["success"],
            "intent": candidate["intent"],
            "elapsed_sec": candidate["elapsed_sec"],
            "event_count": candidate["event_count"],
            "error": candidate["error"],
        },
        "candidate_execution": execution,
        "review_status": "pending",
        "review_action": "",
    }


def summarize(rows: list[dict[str, Any]], args: argparse.Namespace) -> dict[str, Any]:
    generated = [row for row in rows if row.get("candidate_sql")]
    executed = [row for row in rows if row.get("candidate_execution", {}).get("success")]
    failed = [
        {
            "id": row["id"],
            "question": row["question"],
            "generation_error": row.get("candidate_generation", {}).get("error", ""),
            "execution_error": row.get("candidate_execution", {}).get("error", ""),
        }
        for row in rows
        if not row.get("candidate_sql") or not row.get("candidate_execution", {}).get("success")
    ]

    return {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "backend_base_url": args.backend_base_url,
        "model": args.model,
        "provider": args.provider,
        "thinking": args.thinking,
        "total_questions": len(rows),
        "sql_generated": len(generated),
        "sql_executed_success": len(executed),
        "sql_generation_rate": round(len(generated) / len(rows), 4) if rows else 0,
        "sql_execution_success_rate": round(len(executed) / len(rows), 4) if rows else 0,
        "failed": failed,
    }


def safe_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, default=str)


def first_table(row: dict[str, Any]) -> dict[str, Any]:
    tables = row.get("candidate_execution", {}).get("tables", []) or []
    return tables[0] if tables else {}


def collect_sample_columns(rows: list[dict[str, Any]]) -> list[str]:
    columns: list[str] = []
    seen: set[str] = set()
    for row in rows:
        for table in row.get("candidate_execution", {}).get("tables", []) or []:
            for sample in table.get("sample_rows", []) or []:
                if isinstance(sample, dict):
                    for key in sample.keys():
                        if key not in seen:
                            seen.add(key)
                            columns.append(key)
    return columns


def autosize_columns(ws, max_width: int = 80) -> None:
    for column_cells in ws.columns:
        letter = get_column_letter(column_cells[0].column)
        width = 10
        for cell in column_cells:
            value = "" if cell.value is None else str(cell.value)
            width = max(width, min(max_width, len(value) + 2))
        ws.column_dimensions[letter].width = width


def style_header(ws) -> None:
    fill = PatternFill("solid", fgColor="D9EAF7")
    for cell in ws[1]:
        cell.font = Font(bold=True)
        cell.fill = fill
        cell.alignment = Alignment(vertical="center", wrap_text=True)
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions


def write_excel(path: Path, rows: list[dict[str, Any]], summary: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    wb = Workbook()

    overview = wb.active
    overview.title = "候选SQL总览"
    overview_headers = [
        "id",
        "category",
        "difficulty",
        "question",
        "candidate_sql",
        "生成成功",
        "执行成功",
        "总行数",
        "返回列",
        "样例行JSON",
        "生成耗时秒",
        "执行耗时秒",
        "生成错误",
        "执行错误",
        "review_status",
        "review_action",
        "ground_truth_sql",
        "notes",
    ]
    overview.append(overview_headers)
    for row in rows:
        table = first_table(row)
        sample_rows = table.get("sample_rows", []) or []
        overview.append([
            row.get("id", ""),
            row.get("category", ""),
            row.get("difficulty", ""),
            row.get("question", ""),
            row.get("candidate_sql", ""),
            row.get("candidate_generation", {}).get("success", False),
            row.get("candidate_execution", {}).get("success", False),
            table.get("total_rows", ""),
            ", ".join(str(c) for c in table.get("columns", []) or []),
            safe_json(sample_rows),
            row.get("candidate_generation", {}).get("elapsed_sec", ""),
            row.get("candidate_execution", {}).get("elapsed_sec", ""),
            row.get("candidate_generation", {}).get("error", ""),
            row.get("candidate_execution", {}).get("error", ""),
            row.get("review_status", ""),
            row.get("review_action", ""),
            row.get("ground_truth_sql", ""),
            row.get("notes", ""),
        ])
    style_header(overview)
    for row_cells in overview.iter_rows(min_row=2):
        for cell in row_cells:
            cell.alignment = Alignment(vertical="top", wrap_text=True)
    overview.column_dimensions["D"].width = 42
    overview.column_dimensions["E"].width = 80
    overview.column_dimensions["J"].width = 80
    overview.column_dimensions["Q"].width = 80

    sample_cols = collect_sample_columns(rows)
    samples = wb.create_sheet("样例行展开")
    sample_headers = [
        "id",
        "category",
        "difficulty",
        "question",
        "table_index",
        "sample_row_index",
        "total_rows",
        *sample_cols,
    ]
    samples.append(sample_headers)
    for row in rows:
        tables = row.get("candidate_execution", {}).get("tables", []) or []
        for table_idx, table in enumerate(tables, start=1):
            for sample_idx, sample in enumerate(table.get("sample_rows", []) or [], start=1):
                sample = sample if isinstance(sample, dict) else {"value": sample}
                samples.append([
                    row.get("id", ""),
                    row.get("category", ""),
                    row.get("difficulty", ""),
                    row.get("question", ""),
                    table_idx,
                    sample_idx,
                    table.get("total_rows", ""),
                    *[sample.get(col, "") for col in sample_cols],
                ])
    style_header(samples)
    for row_cells in samples.iter_rows(min_row=2):
        for cell in row_cells:
            cell.alignment = Alignment(vertical="top", wrap_text=True)
    autosize_columns(samples, max_width=50)
    samples.column_dimensions["D"].width = 42

    failures = wb.create_sheet("失败项")
    failures.append(["id", "question", "generation_error", "execution_error"])
    for item in summary.get("failed", []):
        failures.append([
            item.get("id", ""),
            item.get("question", ""),
            item.get("generation_error", ""),
            item.get("execution_error", ""),
        ])
    style_header(failures)
    autosize_columns(failures, max_width=80)

    summary_sheet = wb.create_sheet("汇总")
    summary_sheet.append(["key", "value"])
    for key, value in summary.items():
        summary_sheet.append([key, safe_json(value) if isinstance(value, (dict, list)) else value])
    style_header(summary_sheet)
    autosize_columns(summary_sheet, max_width=100)

    wb.save(path)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate candidate SQL and execution samples for benchmark ground truth review.")
    parser.add_argument("--questions", type=Path, default=DEFAULT_QUESTIONS)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--summary", type=Path, default=DEFAULT_SUMMARY)
    parser.add_argument("--excel", type=Path, default=DEFAULT_EXCEL)
    parser.add_argument("--no-excel", action="store_true")
    parser.add_argument("--backend-base-url", default=DEFAULT_BACKEND_BASE_URL)
    parser.add_argument("--provider", default=DEFAULT_PROVIDER)
    parser.add_argument("--api-key", default=DEFAULT_API_KEY)
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--llm-base-url", default=DEFAULT_BASE_URL)
    parser.add_argument("--workers", type=int, default=3)
    parser.add_argument("--serial", action="store_true")
    parser.add_argument("--limit", type=int, default=0, help="只处理前 N 题，0 表示全部")
    parser.add_argument("--timeout", type=int, default=240)
    parser.add_argument("--sample-rows", type=int, default=5)
    parser.add_argument("--thinking", action="store_true", help="Enable provider thinking/reasoning for candidate SQL generation.")
    parser.add_argument("--resume", action="store_true", help="跳过 output 中已有 candidate_sql 的题目")
    parser.add_argument("--fail-fast", action="store_true")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if not args.questions.exists():
        print(f"[ERROR] 找不到问题文件: {args.questions}", file=sys.stderr)
        return 1
    if not args.api_key:
        print("[WARN] 未设置 API Key。可设置 DEEPSEEK_API_KEY，或用 --api-key 传入。")

    questions = load_jsonl(args.questions)
    if args.limit > 0:
        questions = questions[: args.limit]

    existing = load_existing_by_id(args.output) if args.resume else {}
    pending = [
        item for item in questions
        if not (args.resume and existing.get(item["id"], {}).get("candidate_sql"))
    ]

    print(f"[INFO] questions={len(questions)} pending={len(pending)} output={args.output}")
    limiter = RateLimiter(REQUEST_DELAY_SEC)
    results_by_id = dict(existing)

    if args.serial or args.workers <= 1:
        for index, item in enumerate(pending, start=1):
            print(f"[{index}/{len(pending)}] {item['id']} {item['question'][:60]}")
            try:
                results_by_id[item["id"]] = build_candidate_row(item, args, limiter)
            except Exception as exc:
                if args.fail_fast:
                    raise
                results_by_id[item["id"]] = {
                    **item,
                    "candidate_sql": "",
                    "candidate_generation": {"success": False, "error": str(exc)},
                    "candidate_execution": {"success": False, "tables": [], "error": "未执行"},
                    "review_status": "pending",
                    "review_action": "",
                }
            write_jsonl(args.output, [results_by_id[item["id"]] for item in questions if item["id"] in results_by_id])
    else:
        with ThreadPoolExecutor(max_workers=args.workers) as executor:
            future_map = {
                executor.submit(build_candidate_row, item, args, limiter): item
                for item in pending
            }
            done_count = 0
            for future in as_completed(future_map):
                item = future_map[future]
                done_count += 1
                try:
                    row = future.result()
                except Exception as exc:
                    if args.fail_fast:
                        raise
                    row = {
                        **item,
                        "candidate_sql": "",
                        "candidate_generation": {"success": False, "error": str(exc)},
                        "candidate_execution": {"success": False, "tables": [], "error": "未执行"},
                        "review_status": "pending",
                        "review_action": "",
                    }
                results_by_id[item["id"]] = row
                status = "OK" if row.get("candidate_execution", {}).get("success") else "FAIL"
                print(f"[{done_count}/{len(pending)}] {status} {item['id']} {item['question'][:60]}")
                write_jsonl(args.output, [results_by_id[q["id"]] for q in questions if q["id"] in results_by_id])

    ordered_rows = [results_by_id[item["id"]] for item in questions if item["id"] in results_by_id]
    write_jsonl(args.output, ordered_rows)

    summary = summarize(ordered_rows, args)
    args.summary.parent.mkdir(parents=True, exist_ok=True)
    with args.summary.open("w", encoding="utf-8", newline="\n") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    if not args.no_excel:
        write_excel(args.excel, ordered_rows, summary)
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    print(f"[OK] wrote {args.output}")
    print(f"[OK] wrote {args.summary}")
    if not args.no_excel:
        print(f"[OK] wrote {args.excel}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
