#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from __future__ import annotations

import json
import os
import re
import threading
import time
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any, Callable

import requests


DEFAULT_BACKEND_BASE_URL = "http://localhost:8080/api"
DEFAULT_PROVIDER = os.environ.get("CHATBI_BENCH_PROVIDER", "deepseek")
DEFAULT_MODEL = os.environ.get("CHATBI_BENCH_MODEL", "deepseek-v4-flash")
DEFAULT_BASE_URL = os.environ.get("CHATBI_BENCH_BASE_URL", "https://api.deepseek.com")
DEFAULT_API_KEY = os.environ.get("DEEPSEEK_API_KEY", "")

_thread_local = threading.local()


def _get_session() -> requests.Session:
    """每个线程独立的 Session，避免连接池竞争。"""
    session = getattr(_thread_local, "session", None)
    if session is None:
        session = requests.Session()
        session.trust_env = False
        _thread_local.session = session
    return session


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    with path.open("r", encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")


def clean_sql(sql: str) -> str:
    sql = (sql or "").strip()
    sql = re.sub(r"^```sql\s*", "", sql, flags=re.IGNORECASE)
    sql = re.sub(r"^```\s*", "", sql)
    sql = re.sub(r"\s*```$", "", sql)
    return sql.strip()


def build_llm_headers(
    provider: str = DEFAULT_PROVIDER,
    model: str = DEFAULT_MODEL,
    llm_base_url: str = DEFAULT_BASE_URL,
    api_key: str = DEFAULT_API_KEY,
    thinking: bool = False,
) -> dict[str, str]:
    headers = {
        "Content-Type": "application/json",
        "X-LLM-Provider": provider,
        "X-LLM-Model": model,
        "X-LLM-Base-URL": llm_base_url,
    }
    if api_key:
        headers["X-LLM-API-Key"] = api_key
    if thinking:
        headers["X-LLM-Thinking"] = "enabled"
    return headers


def parse_sse_sql(response: requests.Response) -> dict[str, Any]:
    current_event = ""
    sql = ""
    intent = ""
    event_count = 0
    errors: list[str] = []

    try:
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

            event_count += 1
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
    except requests.exceptions.ReadTimeout:
        errors.append("SSE stream timed out waiting for data")

    return {
        "sql": clean_sql(sql),
        "intent": intent,
        "event_count": event_count,
        "errors": errors,
    }


def generate_sql(
    question: str,
    backend_base_url: str,
    headers: dict[str, str],
    timeout: int = 240,
) -> dict[str, Any]:
    started = time.time()
    response = _get_session().post(
        f"{backend_base_url.rstrip('/')}/chat/stream",
        json={"message": question, "agentType": "QUERY_MODE"},
        headers=headers,
        timeout=(10, timeout),
        stream=True,
    )
    elapsed = round(time.time() - started, 3)
    if response.status_code != 200:
        return {
            "success": False,
            "sql": "",
            "intent": "",
            "elapsed_sec": elapsed,
            "event_count": 0,
            "error": f"chat stream HTTP {response.status_code}: {response.text[:500]}",
        }

    parsed = parse_sse_sql(response)
    return {
        "success": bool(parsed["sql"]) and not parsed["errors"],
        "sql": parsed["sql"],
        "intent": parsed["intent"],
        "elapsed_sec": elapsed,
        "event_count": parsed["event_count"],
        "error": "; ".join(parsed["errors"]) if parsed["errors"] else ("" if parsed["sql"] else "未生成 SQL"),
    }


def _fetch_full_rows(
    backend_base_url: str,
    data_ref_id: str,
    total_rows: int | None,
    timeout: int,
) -> list[dict[str, Any]] | None:
    if not data_ref_id:
        return None
    limit = total_rows if total_rows and total_rows > 0 else 100000
    response = _get_session().get(
        f"{backend_base_url.rstrip('/')}/chat/data/{data_ref_id}",
        params={"offset": 0, "limit": limit},
        timeout=(10, timeout),
    )
    if response.status_code != 200:
        return None
    payload = response.json()
    rows = payload.get("rows") or payload.get("data") or payload.get("items")
    return rows if isinstance(rows, list) else None


def extract_execution_result(
    payload: dict[str, Any],
    backend_base_url: str | None = None,
    timeout: int = 240,
) -> dict[str, Any]:
    tables: list[dict[str, Any]] = []
    errors: list[str] = []

    for tag in payload.get("tags", []) or []:
        tag_type = tag.get("type")
        content = tag.get("content")
        if tag_type == "table" and isinstance(content, dict):
            rows = content.get("rows") or []
            total_rows = content.get("totalRows", content.get("total_rows"))
            data_ref_id = content.get("dataRefId", content.get("data_ref_id"))
            if backend_base_url and data_ref_id:
                full_rows = _fetch_full_rows(backend_base_url, data_ref_id, total_rows, timeout)
                if full_rows is not None:
                    rows = full_rows
            tables.append(
                {
                    "success": bool(content.get("success", True)),
                    "columns": content.get("columns") or [],
                    "total_rows": total_rows,
                    "sample_rows": rows,
                    "data_ref_id": data_ref_id,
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


def execute_sql(
    sql: str,
    backend_base_url: str,
    headers: dict[str, str],
    timeout: int = 240,
) -> dict[str, Any]:
    if not sql:
        return {"success": False, "tables": [], "elapsed_sec": 0, "error": "SQL 为空"}

    started = time.time()
    response = _get_session().post(
        f"{backend_base_url.rstrip('/')}/chat/execute-sql",
        json={"sql": sql},
        headers=headers,
        timeout=(10, timeout),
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

    result = extract_execution_result(payload, backend_base_url=backend_base_url, timeout=timeout)
    result["elapsed_sec"] = elapsed
    return result


NUMERIC_TOLERANCE = Decimal("0.01")


def _normalize_scalar(value: Any) -> Any:
    if value is None:
        return None
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float, Decimal)):
        return _normalize_decimal(str(value))
    if isinstance(value, str):
        stripped = value.strip()
        normalized_number = _normalize_decimal(stripped)
        return normalized_number if normalized_number is not None else stripped
    return json.dumps(value, ensure_ascii=False, sort_keys=True, default=str)


def _normalize_decimal(value: str) -> str | None:
    try:
        decimal = Decimal(value)
    except (InvalidOperation, ValueError):
        return None
    if not decimal.is_finite():
        return value
    normalized = decimal.normalize()
    return format(normalized, "f")


def _row_values(row: Any) -> tuple[Any, ...]:
    if isinstance(row, dict):
        return tuple(_normalize_scalar(value) for value in row.values())
    if isinstance(row, (list, tuple)):
        return tuple(_normalize_scalar(value) for value in row)
    return (_normalize_scalar(row),)


def _normalized_table(table: dict[str, Any], order_sensitive: bool) -> list[tuple[Any, ...]]:
    rows = table.get("sample_rows") or table.get("rows") or []
    normalized = [_row_values(row) for row in rows]
    if not order_sensitive:
        normalized = sorted(normalized, key=lambda item: json.dumps(item, ensure_ascii=False, default=str))
    return normalized


def _to_decimal(value: Any) -> Decimal | None:
    if isinstance(value, bool) or value is None:
        return None
    try:
        decimal = Decimal(str(value))
    except (InvalidOperation, ValueError):
        return None
    return decimal if decimal.is_finite() else None


def _notes_contain(metadata: dict[str, Any] | None, token: str) -> bool:
    if not metadata:
        return False
    notes = str(metadata.get("notes") or "")
    return token in notes


def _ratio_equivalent_enabled(metadata: dict[str, Any] | None) -> bool:
    if not metadata:
        return False
    return metadata.get("category") == "占比/Mix/分布/贡献" or _notes_contain(metadata, "ratio_equivalent=true")


def _compare_options(metadata: dict[str, Any] | None) -> dict[str, bool]:
    return {
        "ratio_equivalent": _ratio_equivalent_enabled(metadata),
        "normalize_period_label": _notes_contain(metadata, "normalize_period_label=true"),
        "case_insensitive_dimension": _notes_contain(metadata, "case_insensitive_dimension=true"),
        "allow_omitted_constant_time_col": _notes_contain(metadata, "allow_omitted_constant_time_col=true"),
        "allow_extra_derived_metric_cols": _notes_contain(metadata, "allow_extra_derived_metric_cols=true"),
    }


def _normalize_compare_string(value: Any, options: dict[str, bool]) -> Any:
    if not isinstance(value, str):
        return value

    normalized = value
    if options.get("normalize_period_label"):
        normalized = re.sub(r"^FY20(\d{2})Q([1-4])$", r"FY\1Q\2", normalized, flags=re.IGNORECASE)
    if options.get("case_insensitive_dimension"):
        normalized = normalized.lower()
    return normalized


def _numeric_cells_equal(
    actual: Decimal,
    expected: Decimal,
    ratio_equivalent: bool,
) -> bool:
    if abs(actual - expected) <= NUMERIC_TOLERANCE:
        return True
    if not ratio_equivalent:
        return False

    actual_abs = abs(actual)
    expected_abs = abs(expected)
    if min(actual_abs, expected_abs) > 1 or max(actual_abs, expected_abs) > 100:
        return False
    return (
        abs(actual - expected * Decimal("100")) <= NUMERIC_TOLERANCE
        or abs(actual * Decimal("100") - expected) <= NUMERIC_TOLERANCE
    )


def _cells_equal(actual: Any, expected: Any, options: dict[str, bool]) -> bool:
    actual_decimal = _to_decimal(actual)
    expected_decimal = _to_decimal(expected)
    if actual_decimal is not None and expected_decimal is not None:
        return _numeric_cells_equal(actual_decimal, expected_decimal, options["ratio_equivalent"])
    return _normalize_compare_string(actual, options) == _normalize_compare_string(expected, options)


def _rows_equal(actual: tuple[Any, ...], expected: tuple[Any, ...], options: dict[str, bool]) -> bool:
    if options.get("allow_extra_derived_metric_cols") and len(actual) > len(expected):
        actual = actual[:len(expected)]
    if len(actual) != len(expected):
        return False
    return all(_cells_equal(actual_cell, expected_cell, options) for actual_cell, expected_cell in zip(actual, expected))


def _drop_constant_first_column(rows: list[tuple[Any, ...]]) -> list[tuple[Any, ...]] | None:
    if not rows or any(len(row) < 2 for row in rows):
        return None
    if len({row[0] for row in rows}) != 1:
        return None
    return [row[1:] for row in rows]


def _tables_equal(
    actual_rows: list[tuple[Any, ...]],
    expected_rows: list[tuple[Any, ...]],
    order_sensitive: bool,
    options: dict[str, bool],
) -> bool:
    if len(actual_rows) != len(expected_rows):
        return False
    if options.get("allow_omitted_constant_time_col"):
        stripped_expected = _drop_constant_first_column(expected_rows)
        if stripped_expected is not None:
            strict_options = {**options, "allow_omitted_constant_time_col": False}
            if _tables_equal(actual_rows, stripped_expected, order_sensitive, strict_options):
                return True
    if order_sensitive:
        return all(_rows_equal(actual_row, expected_row, options) for actual_row, expected_row in zip(actual_rows, expected_rows))

    unmatched_expected = list(expected_rows)
    for actual_row in actual_rows:
        match_index = next(
            (
                index
                for index, expected_row in enumerate(unmatched_expected)
                if _rows_equal(actual_row, expected_row, options)
            ),
            None,
        )
        if match_index is None:
            return False
        unmatched_expected.pop(match_index)
    return True


# ---------------------------------------------------------------------------
# Tier 3: 同义词归一（Y/N/Yes/No/True/False/是/否 → 规范形式）
# ---------------------------------------------------------------------------

_BOOLEAN_SYNONYMS: dict[str, str] = {
    # True 系列
    "y": "Y", "yes": "Y", "true": "Y", "是": "Y", "1": "Y",
    # False 系列
    "n": "N", "no": "N", "false": "N", "否": "N", "0": "N",
}


def _normalize_boolean_synonym(value: Any) -> Any:
    """如果 value 是布尔同义词则归一为 Y/N，否则原样返回。"""
    if not isinstance(value, str):
        return value
    return _BOOLEAN_SYNONYMS.get(value.strip().lower(), value)


# ---------------------------------------------------------------------------
# Tier 2: 列值对齐 — 贪心配对 + 100% 行匹配
# ---------------------------------------------------------------------------

def _extract_column(rows: list[tuple[Any, ...]], col_index: int) -> list[Any]:
    """从行列表中提取指定列索引的值列表。"""
    return [row[col_index] for row in rows]


def _multiset_overlap(
    col_a: list[Any],
    col_b: list[Any],
    options: dict[str, bool],
) -> int:
    """计算两列值的多重集重叠数（贪心匹配，不依赖行顺序）。

    把 col_b 视为可消费列表，逐个 col_a 元素去找匹配。
    返回非 NULL 匹配的总数。
    """
    remaining_b: list[Any] = list(col_b)
    match_count = 0
    for a_val in col_a:
        if a_val is None:
            continue
        for i, b_val in enumerate(remaining_b):
            if b_val is not None and _cells_equal(a_val, b_val, options):
                match_count += 1
                remaining_b.pop(i)
                break
    return match_count


def _greedy_column_alignment(
    actual_rows: list[tuple[Any, ...]],
    expected_rows: list[tuple[Any, ...]],
    options: dict[str, bool],
) -> list[tuple[int, int]] | None:
    """
    贪心列配对。返回 [(actual_col_idx, expected_col_idx), ...] 或 None（配对失败）。

    规则：
    - GT 每列必须有且仅有一个 actual 列配对
    - actual 可以有未被配对的列（多出的列忽略）
    - 配对评分：多重集重叠数（与行顺序无关）
    - 平局时按 actual 原始列序取第一个
    """
    if not actual_rows or not expected_rows:
        return None

    n_actual_cols = len(actual_rows[0])
    n_expected_cols = len(expected_rows[0])

    if n_actual_cols < n_expected_cols:
        return None

    # 预计算每对 (actual_col, expected_col) 的多重集匹配分数
    scores: list[tuple[int, int, int]] = []
    for a_idx in range(n_actual_cols):
        col_a = _extract_column(actual_rows, a_idx)
        for e_idx in range(n_expected_cols):
            col_e = _extract_column(expected_rows, e_idx)
            score = _multiset_overlap(col_a, col_e, options)
            scores.append((a_idx, e_idx, score))

    # 按 (expected_col_idx, score DESC, actual_col_idx ASC) 排序
    scores.sort(key=lambda s: (s[1], -s[2], s[0]))

    pairing: list[tuple[int, int]] = []
    used_actual: set[int] = set()

    prev_e_idx = -1
    for a_idx, e_idx, _score in scores:
        if e_idx != prev_e_idx:
            if a_idx in used_actual:
                return None
            pairing.append((a_idx, e_idx))
            used_actual.add(a_idx)
            prev_e_idx = e_idx

    if len(pairing) != n_expected_cols:
        return None

    return pairing


def _realign_rows(
    rows: list[tuple[Any, ...]],
    pairing: list[tuple[int, int]],
    target_side: str,
) -> list[tuple[Any, ...]]:
    """
    根据 pairing 重排列顺序。
    target_side='actual' → 把 actual 列重排到与 expected 同序
    """
    if target_side == "actual":
        # pairing: [(actual_idx, expected_idx), ...]
        # 按 expected_idx 排序，然后取 actual_idx
        sorted_by_expected = sorted(pairing, key=lambda p: p[1])
        actual_col_order = [p[0] for p in sorted_by_expected]
        return [tuple(row[i] for i in actual_col_order) for row in rows]
    return rows


def _tables_equal_tier2(
    actual_rows: list[tuple[Any, ...]],
    expected_rows: list[tuple[Any, ...]],
    order_sensitive: bool,
    options: dict[str, bool],
) -> bool:
    """Tier 2：列值对齐。先贪心配对列，再 100% 行匹配。"""
    if len(actual_rows) != len(expected_rows):
        return False

    pairing = _greedy_column_alignment(actual_rows, expected_rows, options)
    if pairing is None:
        return False

    # 按 GT 列序重排 actual
    realigned = _realign_rows(actual_rows, pairing, "actual")

    # 复用 Tier 1 的严格行匹配（100%）
    return _tables_equal(realigned, expected_rows, order_sensitive, options)


# ---------------------------------------------------------------------------
# Tier 3 行匹配：在 Tier 2 基础上增加同义词归一
# ---------------------------------------------------------------------------

def _normalize_row_booleans(row: tuple[Any, ...]) -> tuple[Any, ...]:
    """对行的每个值做布尔同义词归一。"""
    return tuple(_normalize_boolean_synonym(v) for v in row)


def _tables_equal_tier3(
    actual_rows: list[tuple[Any, ...]],
    expected_rows: list[tuple[Any, ...]],
    order_sensitive: bool,
    options: dict[str, bool],
) -> bool:
    """Tier 3：先做同义词归一，再走 Tier 2 的列对齐 + 严格匹配。"""
    if len(actual_rows) != len(expected_rows):
        return False

    norm_actual = [_normalize_row_booleans(row) for row in actual_rows]
    norm_expected = [_normalize_row_booleans(row) for row in expected_rows]

    return _tables_equal_tier2(norm_actual, norm_expected, order_sensitive, options)


# ---------------------------------------------------------------------------
# compare_result_sets — 分层比较入口
# ---------------------------------------------------------------------------

def compare_result_sets(
    actual: dict[str, Any],
    expected: dict[str, Any],
    order_sensitive: bool = False,
    metadata: dict[str, Any] | None = None,
) -> dict[str, Any]:
    if not actual.get("success"):
        return {"match": False, "reason": f"actual execution failed: {actual.get('error', '')}"}
    if not expected.get("success"):
        return {"match": False, "reason": f"ground truth execution failed: {expected.get('error', '')}"}

    actual_tables = actual.get("tables") or []
    expected_tables = expected.get("tables") or []
    if len(actual_tables) != len(expected_tables):
        return {
            "match": False,
            "reason": f"table count differs: actual={len(actual_tables)} expected={len(expected_tables)}",
        }

    options = _compare_options(metadata)

    # --- Tier 1: 严格按列位置 ---
    tier1_ok = True
    tier1_fail_index = 0
    tier1_actual_preview: list[Any] = []
    tier1_expected_preview: list[Any] = []
    for index, (actual_table, expected_table) in enumerate(zip(actual_tables, expected_tables), start=1):
        actual_rows = _normalized_table(actual_table, order_sensitive)
        expected_rows = _normalized_table(expected_table, order_sensitive)
        if not _tables_equal(actual_rows, expected_rows, order_sensitive, options):
            tier1_ok = False
            tier1_fail_index = index
            tier1_actual_preview = actual_rows[:5]
            tier1_expected_preview = expected_rows[:5]
            break

    if tier1_ok:
        return {"match": True, "reason": "", "match_tier": 1}

    # --- Tier 2: 列值对齐（贪心配对） ---
    tier2_ok = True
    for index, (actual_table, expected_table) in enumerate(zip(actual_tables, expected_tables), start=1):
        actual_rows = _normalized_table(actual_table, order_sensitive)
        expected_rows = _normalized_table(expected_table, order_sensitive)
        if not _tables_equal_tier2(actual_rows, expected_rows, order_sensitive, options):
            tier2_ok = False
            break

    if tier2_ok:
        return {"match": True, "reason": "", "match_tier": 2}

    # --- Tier 3: 同义词归一 + 列值对齐 ---
    tier3_ok = True
    for index, (actual_table, expected_table) in enumerate(zip(actual_tables, expected_tables), start=1):
        actual_rows = _normalized_table(actual_table, order_sensitive)
        expected_rows = _normalized_table(expected_table, order_sensitive)
        if not _tables_equal_tier3(actual_rows, expected_rows, order_sensitive, options):
            tier3_ok = False
            break

    if tier3_ok:
        return {"match": True, "reason": "", "match_tier": 3}

    # 全部失败
    return {
        "match": False,
        "reason": f"table {tier1_fail_index} rows differ",
        "actual_preview": tier1_actual_preview,
        "expected_preview": tier1_expected_preview,
        "match_tier": 0,
    }


def summarize_accuracy(rows: list[dict[str, Any]]) -> dict[str, Any]:
    total = len(rows)
    correct = sum(1 for row in rows if row.get("ex_match"))
    by_difficulty: dict[str, dict[str, int]] = {}
    by_category: dict[str, dict[str, int]] = {}

    def add(bucket: dict[str, dict[str, int]], key: str, is_correct: bool) -> None:
        item = bucket.setdefault(key or "unknown", {"total": 0, "correct": 0})
        item["total"] += 1
        item["correct"] += 1 if is_correct else 0

    for row in rows:
        is_correct = bool(row.get("ex_match"))
        add(by_difficulty, row.get("difficulty", ""), is_correct)
        add(by_category, row.get("category", ""), is_correct)

    for bucket in (by_difficulty, by_category):
        for item in bucket.values():
            item["accuracy"] = round(item["correct"] / item["total"], 4) if item["total"] else 0

    return {
        "total": total,
        "correct": correct,
        "execution_accuracy": round(correct / total, 4) if total else 0,
        "by_difficulty": by_difficulty,
        "by_category": by_category,
    }


def make_executor(
    backend_base_url: str,
    headers: dict[str, str],
    timeout: int,
) -> Callable[[str], dict[str, Any]]:
    return lambda sql: execute_sql(sql, backend_base_url=backend_base_url, headers=headers, timeout=timeout)
