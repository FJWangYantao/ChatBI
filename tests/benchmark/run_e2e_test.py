#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
端到端系统性能测试脚本
记录指标：首字延迟、端到端响应时间、SQL执行成功率、Token消耗（估算）
输出：results/e2e_test_<timestamp>.json
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Any

import requests

from benchmark_utils import (
    DEFAULT_API_KEY,
    DEFAULT_BACKEND_BASE_URL,
    DEFAULT_BASE_URL,
    DEFAULT_MODEL,
    DEFAULT_PROVIDER,
    build_llm_headers,
    load_jsonl,
)

DEFAULT_QUESTIONS = Path(__file__).parent / "questions_main.jsonl"
DEFAULT_RESULTS_DIR = Path(__file__).parent / "results"
DEFAULT_LIMIT = 10


def stream_chat_with_metrics(
    question: str,
    backend_base_url: str,
    headers: dict[str, str],
    timeout: int = 300,
) -> dict[str, Any]:
    """
    端到端测试：走完整 PlanningAgent 流程
    意图识别 → 知识增强 → SQL生成 → SQL执行 → 结果返回
    记录：token消耗、缓存命中、首字延迟、端到端耗时、SQL执行成功率
    """
    metrics = {
        "question": question,
        "start_time": datetime.now().isoformat(),
        "first_token_ms": None,
        "total_duration_ms": None,
        "sql_generated": False,
        "sql_execution_success": None,
        "generated_sql": "",
        "intent": "",
        "error": "",
        "prompt_tokens": None,
        "completion_tokens": None,
        "total_tokens": None,
        "cache_hit_tokens": None,
        "cache_miss_tokens": None,
        "event_count": 0,
        "steps": [],
    }

    started = time.time()
    first_content_time = None

    try:
        response = requests.post(
            f"{backend_base_url.rstrip('/')}/chat/stream",
            json={"message": question},
            headers=headers,
            timeout=(10, timeout),
            stream=True,
        )
        if response.status_code != 200:
            metrics["error"] = f"HTTP {response.status_code}"
            metrics["total_duration_ms"] = round((time.time() - started) * 1000)
            return metrics

        current_event = ""
        sql_content = ""
        text_content = ""
        sql_exec_success = None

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

            metrics["event_count"] += 1
            now = time.time()

            # 首字延迟：第一个有实质内容的事件
            if first_content_time is None and current_event in (
                "text_delta", "tag_start", "tag_delta", "reasoning"
            ):
                first_content_time = now
                metrics["first_token_ms"] = round((now - started) * 1000)

            if current_event == "intent":
                metrics["intent"] = data.get("category", "")

            elif current_event == "tag_end":
                tag = data.get("tag", {})
                tag_type = tag.get("type", "")
                content = tag.get("content", "")
                if tag_type in ("sql", "sql_editable"):
                    sql_content = content.get("sql", "") if isinstance(content, dict) else str(content)
                elif tag_type == "table":
                    if isinstance(content, dict):
                        sql_exec_success = content.get("success", False)

            elif current_event == "tag":
                tag_type = data.get("type", "")
                content = data.get("content", "")
                if tag_type == "table":
                    if isinstance(content, dict):
                        sql_exec_success = content.get("success", False)

            elif current_event == "text_delta":
                delta_text = data.get("text", "") if isinstance(data, dict) else str(data)
                text_content += delta_text

            elif current_event == "step_result":
                step_info = {
                    "name": data.get("name", ""),
                    "duration_ms": data.get("durationMs", 0),
                    "status": data.get("status", ""),
                }
                metrics["steps"].append(step_info)

            elif current_event == "error":
                msg = data.get("message", "") if isinstance(data, dict) else str(data)
                metrics["error"] = msg

            elif current_event == "done":
                server_duration = data.get("totalDuration")
                if server_duration:
                    metrics["total_duration_ms"] = int(server_duration)
                # 解析 token usage
                usage = data.get("usage")
                if isinstance(usage, dict):
                    metrics["prompt_tokens"] = usage.get("prompt_tokens")
                    metrics["completion_tokens"] = usage.get("completion_tokens")
                    metrics["total_tokens"] = usage.get("total_tokens")
                    metrics["cache_hit_tokens"] = usage.get("prompt_cache_hit_tokens")
                    metrics["cache_miss_tokens"] = usage.get("prompt_cache_miss_tokens")
                break

    except requests.exceptions.Timeout:
        metrics["error"] = "请求超时"
    except Exception as e:
        metrics["error"] = str(e)

    # 兜底计算总耗时
    if metrics["total_duration_ms"] is None:
        metrics["total_duration_ms"] = round((time.time() - started) * 1000)

    metrics["generated_sql"] = sql_content
    metrics["sql_generated"] = bool(sql_content)
    metrics["sql_execution_success"] = sql_exec_success

    return metrics


def run_e2e_test(
    rows: list[dict[str, Any]],
    backend_base_url: str,
    headers: dict[str, str],
    timeout: int,
    delay: float = 1.0,
) -> list[dict[str, Any]]:
    """逐个执行测试用例，收集指标。"""
    results = []
    total = len(rows)

    for i, row in enumerate(rows, 1):
        qid = row.get("id", f"Q{i:03d}")
        question = row.get("question", "")

        print(f"[{i}/{total}] {qid} {question[:50]}...")

        metrics = stream_chat_with_metrics(question, backend_base_url, headers, timeout)
        metrics["id"] = qid

        status = "OK" if metrics["sql_execution_success"] else "FAIL"
        duration = metrics["total_duration_ms"] or 0
        first_token = metrics["first_token_ms"] or 0
        tokens = metrics["total_tokens"] or "-"
        cache = metrics["cache_hit_tokens"] or "-"
        print(f"       {status} | 首字:{first_token}ms | 总耗时:{duration}ms | tokens:{tokens} | 缓存:{cache}")

        results.append(metrics)

        if i < total:
            time.sleep(delay)

    return results


def print_summary(results: list[dict[str, Any]]) -> None:
    """打印论文可用的表格格式。"""
    total = len(results)
    if total == 0:
        print("无测试结果")
        return

    print("\n" + "=" * 90)
    print(f"{'编号':<6}{'问题':<26}{'首字延迟':<10}{'总耗时':<10}{'Tokens':<10}{'缓存命中':<10}{'SQL执行':<8}")
    print("-" * 90)
    for r in results:
        qid = r.get("id", "")
        q = r["question"][:24]
        ft = f"{r['first_token_ms']}ms" if r["first_token_ms"] else "N/A"
        dur = f"{r['total_duration_ms']}ms" if r["total_duration_ms"] else "N/A"
        tokens = str(r["total_tokens"]) if r["total_tokens"] else "N/A"
        cache_hit = str(r["cache_hit_tokens"]) if r["cache_hit_tokens"] else "0"
        sql_ok = "成功" if r["sql_execution_success"] is True else "失败"
        print(f"{qid:<6}{q:<26}{ft:<10}{dur:<10}{tokens:<10}{cache_hit:<10}{sql_ok:<8}")

    print("=" * 90)
    sql_success = sum(1 for r in results if r["sql_execution_success"] is True)
    durations = [r["total_duration_ms"] for r in results if r["total_duration_ms"]]
    first_tokens = [r["first_token_ms"] for r in results if r["first_token_ms"]]
    all_tokens = [r["total_tokens"] for r in results if r["total_tokens"]]
    all_cache = [r["cache_hit_tokens"] for r in results if r["cache_hit_tokens"]]

    print(f"SQL执行成功率: {sql_success}/{total} ({sql_success/total*100:.1f}%)")
    if durations:
        print(f"平均端到端响应时间: {sum(durations)/len(durations):.0f}ms")
    if first_tokens:
        print(f"平均首字延迟: {sum(first_tokens)/len(first_tokens):.0f}ms")
    if all_tokens:
        print(f"平均Token消耗: {sum(all_tokens)/len(all_tokens):.0f}")
    if all_cache:
        total_prompt = sum(r["prompt_tokens"] for r in results if r["prompt_tokens"])
        total_cache = sum(all_cache)
        if total_prompt > 0:
            print(f"缓存命中率: {total_cache/total_prompt*100:.1f}% ({total_cache}/{total_prompt})")


def main():
    parser = argparse.ArgumentParser(description="ChatBI 端到端系统性能测试")
    parser.add_argument("--questions", type=Path, default=DEFAULT_QUESTIONS)
    parser.add_argument("--backend", default=DEFAULT_BACKEND_BASE_URL)
    parser.add_argument("--provider", default=DEFAULT_PROVIDER)
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL)
    parser.add_argument("--api-key", default=DEFAULT_API_KEY)
    parser.add_argument("--thinking", action="store_true")
    parser.add_argument("--timeout", type=int, default=300)
    parser.add_argument("--delay", type=float, default=1.0, help="请求间隔(秒)")
    parser.add_argument("--limit", type=int, default=DEFAULT_LIMIT, help="限制测试数量(默认10)")
    parser.add_argument("--ids", default="", help="指定测试ID，逗号分隔")
    parser.add_argument("--output", type=Path, default=None)
    args = parser.parse_args()

    rows = load_jsonl(args.questions)
    if args.ids:
        wanted = {s.strip() for s in args.ids.split(",") if s.strip()}
        rows = [r for r in rows if r.get("id") in wanted]
    if args.limit > 0:
        rows = rows[:args.limit]

    if not rows:
        print("无测试用例")
        sys.exit(1)

    headers = build_llm_headers(
        provider=args.provider,
        model=args.model,
        llm_base_url=args.base_url,
        api_key=args.api_key,
        thinking=args.thinking,
    )

    print(f"ChatBI 端到端性能测试")
    print(f"后端: {args.backend}")
    print(f"模型: {args.provider}/{args.model}")
    print(f"测试用例: {len(rows)} 个")
    print(f"Thinking: {'启用' if args.thinking else '关闭'}")
    print("-" * 60)

    results = run_e2e_test(rows, args.backend, headers, args.timeout, args.delay)
    print_summary(results)

    # 保存结果
    output_dir = DEFAULT_RESULTS_DIR
    output_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_file = args.output or (output_dir / f"e2e_test_{timestamp}.json")

    report = {
        "test_time": datetime.now().isoformat(),
        "config": {
            "backend": args.backend,
            "provider": args.provider,
            "model": args.model,
            "thinking": args.thinking,
        },
        "results": [
            {
                "id": r.get("id"),
                "question": r["question"],
                "first_token_ms": r["first_token_ms"],
                "total_duration_ms": r["total_duration_ms"],
                "sql_execution_success": r["sql_execution_success"],
                "generated_sql": r["generated_sql"],
                "prompt_tokens": r["prompt_tokens"],
                "completion_tokens": r["completion_tokens"],
                "total_tokens": r["total_tokens"],
                "cache_hit_tokens": r["cache_hit_tokens"],
                "cache_miss_tokens": r["cache_miss_tokens"],
                "error": r["error"],
            }
            for r in results
        ],
    }

    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    print(f"\n结果已保存: {output_file}")


if __name__ == "__main__":
    main()
