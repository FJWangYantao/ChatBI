#!/usr/bin/env python3
"""ChatBI 消融实验自动化脚本（累积添加模式）。

从 C0（全关）开始逐步加一个开关，最后 C6 = 全开 baseline。每组跑完整
questions_main.jsonl，聚合后输出「每步边际增益」和「相对 baseline 增益」。
顺序：schema → col_mapping → terms → time → strict → sql_correction。
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request
from dataclasses import dataclass
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = REPO_ROOT / "backend"
RESULTS_DIR = REPO_ROOT / "tests" / "benchmark" / "results"
LOG_DIR = RESULTS_DIR / "logs"
RUN_EXPERIMENT = REPO_ROOT / "tests" / "benchmark" / "run_experiment.py"

FLAG_KEYS = (
    "SCHEMA_CONTEXT",
    "MCP_TERMS",
    "MCP_TIME",
    "MCP_COL_MAPPING",
    "MCP_STRICT",
    "SQL_CORRECTION",
)
FLAG_COL_LABELS = ("schema", "terms", "time", "col_map", "strict", "sql_corr")
ENV_PREFIX = "CHATBI_EXPERIMENT_ENABLE_"
HEALTH_URL_TMPL = "http://localhost:{port}/api/chat/health"


@dataclass(frozen=True)
class Row:
    tag: str
    flags: dict[str, bool]


T, F = True, False
# 累积顺序：schema → col_mapping → terms → time → strict → sql_correction → thinking。
# 前 6 步走 chatbi.experiment.* 环境变量；C7 仅在 C6 基础上打开 thinking，flags 不变。
MATRIX: list[Row] = [
    Row("C0", dict(zip(FLAG_KEYS, [F, F, F, F, F, F]))),  # 全关底线
    Row("C1", dict(zip(FLAG_KEYS, [T, F, F, F, F, F]))),  # +schema
    Row("C2", dict(zip(FLAG_KEYS, [T, F, F, T, F, F]))),  # +col_mapping
    Row("C3", dict(zip(FLAG_KEYS, [T, T, F, T, F, F]))),  # +terms
    Row("C4", dict(zip(FLAG_KEYS, [T, T, T, T, F, F]))),  # +time
    Row("C5", dict(zip(FLAG_KEYS, [T, T, T, T, T, F]))),  # +strict
    Row("C6", dict(zip(FLAG_KEYS, [T, T, T, T, T, T]))),  # +sql_correction
    Row("C7", dict(zip(FLAG_KEYS, [T, T, T, T, T, T]))),  # +thinking = 真 baseline（结果复用 full_test_03）
]
BASELINE_TAG = "C7"
STEP_LABELS = {
    "C0": "baseline off",
    "C1": "+schema",
    "C2": "+col_mapping",
    "C3": "+terms",
    "C4": "+time",
    "C5": "+strict",
    "C6": "+sql_correction",
    "C7": "+thinking",
}


def find_pid_on_port(port: int) -> int | None:
    """用 netstat -ano 按本地端口反查 PID。不依赖 LISTENING 关键字（中文 Windows 会被本地化）。"""
    try:
        out = subprocess.check_output(
            ["netstat", "-ano", "-p", "tcp"], text=True, errors="ignore"
        )
    except Exception:
        return None
    needle = f":{port}"
    for line in out.splitlines():
        parts = line.split()
        if len(parts) < 5 or parts[0].upper() != "TCP":
            continue
        if not parts[1].endswith(needle):
            continue
        try:
            return int(parts[-1])
        except ValueError:
            continue
    return None


def stop_backend(port: int) -> None:
    pid = find_pid_on_port(port)
    if not pid:
        print(f"[ablation] port {port} already idle")
        return
    print(f"[ablation] killing pid={pid} on port {port}")
    subprocess.run(["taskkill", "/F", "/PID", str(pid)], check=False)
    for _ in range(30):
        if not find_pid_on_port(port):
            return
        time.sleep(0.5)
    print(f"[ablation] WARN port {port} still busy after kill")


def build_env(flags: dict[str, bool]) -> dict[str, str]:
    env = os.environ.copy()
    for key, val in flags.items():
        env[ENV_PREFIX + key] = "true" if val else "false"
    return env


def start_backend(env: dict[str, str], log_path: Path) -> subprocess.Popen:
    log_path.parent.mkdir(parents=True, exist_ok=True)
    log_file = log_path.open("wb")
    # Windows 下 mvn 是 mvn.cmd，Popen 不扫 PATHEXT，必须 which 出完整路径。
    mvn = shutil.which("mvn")
    if not mvn:
        raise RuntimeError("找不到 mvn 可执行文件。请确认已安装 Maven 并在 PATH 中。")
    kwargs: dict = {
        "cwd": str(BACKEND_DIR),
        "env": env,
        "stdout": log_file,
        "stderr": subprocess.STDOUT,
    }
    if sys.platform == "win32":
        kwargs["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP
    return subprocess.Popen([mvn, "spring-boot:run"], **kwargs)


def wait_ready(port: int, timeout: int) -> None:
    url = HEALTH_URL_TMPL.format(port=port)
    deadline = time.time() + timeout
    last_err = ""
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=3) as resp:
                if resp.status == 200:
                    body = resp.read().decode("utf-8", "ignore")
                    if "running" in body.lower():
                        print(f"[ablation] backend ready: {url}")
                        return
        except Exception as exc:
            last_err = type(exc).__name__
        time.sleep(2)
    raise RuntimeError(f"backend at {url} not ready in {timeout}s (last={last_err})")


def run_benchmark(tag: str, limit: int, workers: int, port: int, extra: list[str]) -> Path:
    out_path = RESULTS_DIR / f"results_{tag}.json"
    cmd = [
        sys.executable, str(RUN_EXPERIMENT),
        "--config", tag,
        "--workers", str(workers),
        "--backend-base-url", f"http://localhost:{port}/api",
        "--output", str(out_path),
    ]
    if limit > 0:
        cmd += ["--limit", str(limit)]
    cmd += extra
    print(f"[ablation] running benchmark: {' '.join(cmd)}")
    rc = subprocess.run(cmd, cwd=str(REPO_ROOT)).returncode
    if rc != 0:
        raise RuntimeError(f"run_experiment.py failed for {tag} (rc={rc})")
    return out_path


def load_report(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def fmt_pct(item: dict, key: str = "accuracy") -> str:
    try:
        return f"{item[key] * 100:.1f}%"
    except Exception:
        return "-"


def aggregate(tags: list[str]) -> None:
    rows: list[tuple[Row, dict]] = []
    all_categories: set[str] = set()
    for row in MATRIX:
        if row.tag not in tags:
            continue
        path = RESULTS_DIR / f"results_{row.tag}.json"
        if not path.exists():
            print(f"[ablation] skip missing {path.name}")
            continue
        report = load_report(path)
        rows.append((row, report))
        all_categories.update((report.get("summary") or {}).get("by_category", {}).keys())
    if not rows:
        print("[ablation] no results to aggregate")
        return
    categories = sorted(all_categories)
    write_markdown(rows, categories)
    write_csv(rows, categories)


def write_markdown(rows: list[tuple[Row, dict]], categories: list[str]) -> None:
    md_path = RESULTS_DIR / "ablation_summary.md"
    baseline_acc = next(
        ((r.get("summary") or {}).get("execution_accuracy")
         for row, r in rows if row.tag == BASELINE_TAG),
        None,
    )
    header_cols = ["Config", "Step", *FLAG_COL_LABELS,
                   "Overall", "Easy", "Medium", "Hard", "Δ step"]
    lines = ["# Ablation Summary (forward-additive)", ""]
    lines.append("| " + " | ".join(header_cols) + " |")
    lines.append("|" + "|".join(["---"] * len(header_cols)) + "|")
    prev_overall: float | None = None
    for row, report in rows:
        summary = report.get("summary") or {}
        by_diff = summary.get("by_difficulty") or {}
        flag_cells = ["✓" if row.flags[k] else "✗" for k in FLAG_KEYS]
        overall = summary.get("execution_accuracy")
        if overall is None or prev_overall is None:
            delta_cell = "-"
        else:
            delta_cell = f"{(overall - prev_overall) * 100:+.1f} pp"
        cells = [
            row.tag, STEP_LABELS.get(row.tag, "-"), *flag_cells,
            fmt_pct(summary, "execution_accuracy"),
            fmt_pct(by_diff.get("easy", {}), "accuracy"),
            fmt_pct(by_diff.get("medium", {}), "accuracy"),
            fmt_pct(by_diff.get("hard", {}), "accuracy"),
            delta_cell,
        ]
        lines.append("| " + " | ".join(cells) + " |")
        if overall is not None:
            prev_overall = overall


    if categories:
        lines += ["", "## By Category", ""]
        lines.append("| Config | " + " | ".join(categories) + " |")
        lines.append("|" + "|".join(["---"] * (1 + len(categories))) + "|")
        for row, report in rows:
            by_cat = (report.get("summary") or {}).get("by_category", {})
            cells = [row.tag] + [fmt_pct(by_cat.get(c, {}), "accuracy") for c in categories]
            lines.append("| " + " | ".join(cells) + " |")

    if baseline_acc is not None:
        lines += ["", f"_Baseline ({BASELINE_TAG}) overall = {baseline_acc * 100:.1f}%._", ""]
        lines += [f"## Δ vs {BASELINE_TAG} (percentage points)", "",
                  f"| Config | Δ vs {BASELINE_TAG} |", "|---|---|"]
        for row, report in rows:
            if row.tag == BASELINE_TAG:
                continue
            acc = (report.get("summary") or {}).get("execution_accuracy", 0) or 0
            delta = (acc - baseline_acc) * 100
            lines.append(f"| {row.tag} | {delta:+.1f} pp |")

    md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"[ablation] wrote {md_path}")


def write_csv(rows: list[tuple[Row, dict]], categories: list[str]) -> None:
    csv_path = RESULTS_DIR / "ablation_summary.csv"
    with csv_path.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(
            ["config", "step", *FLAG_COL_LABELS,
             "overall", "easy", "medium", "hard", "delta_step",
             *[f"cat:{c}" for c in categories]]
        )
        prev_overall: float | None = None
        for row, report in rows:
            summary = report.get("summary") or {}
            by_diff = summary.get("by_difficulty") or {}
            by_cat = summary.get("by_category") or {}
            overall = summary.get("execution_accuracy") or 0
            delta_step = (overall - prev_overall) if prev_overall is not None else ""
            w.writerow([
                row.tag, STEP_LABELS.get(row.tag, ""),
                *[int(row.flags[k]) for k in FLAG_KEYS],
                overall,
                by_diff.get("easy", {}).get("accuracy", 0),
                by_diff.get("medium", {}).get("accuracy", 0),
                by_diff.get("hard", {}).get("accuracy", 0),
                delta_step,
                *[by_cat.get(c, {}).get("accuracy", 0) for c in categories],
            ])
            prev_overall = overall
    print(f"[ablation] wrote {csv_path}")


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="ChatBI ablation runner (forward-additive C0..C6).")
    p.add_argument("--only", default="", help="Comma-separated tags, e.g. C0,C6. Default=all.")
    p.add_argument("--limit", type=int, default=0, help="Per-group question cap (0=all).")
    p.add_argument("--workers", type=int, default=3)
    p.add_argument("--backend-port", type=int, default=8080)
    p.add_argument("--wait-timeout", type=int, default=180)
    p.add_argument("--skip-restart", action="store_true",
                   help="Assume backend already running with desired flags; skip kill/start.")
    p.add_argument("--skip-aggregate", action="store_true")
    p.add_argument("--extra", default="",
                   help="Extra args passed through to run_experiment.py, space-separated.")
    return p.parse_args()


def select_rows(only: str) -> list[Row]:
    if not only:
        return list(MATRIX)
    wanted = {t.strip() for t in only.split(",") if t.strip()}
    rows = [r for r in MATRIX if r.tag in wanted]
    unknown = wanted - {r.tag for r in rows}
    if unknown:
        raise SystemExit(f"[ablation] unknown tags: {sorted(unknown)}")
    return rows


def main() -> int:
    args = parse_args()
    rows = select_rows(args.only)
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    extra_args = args.extra.split() if args.extra else []

    completed: list[str] = []
    for row in rows:
        print(f"\n========== [{row.tag}] flags={row.flags} ==========")
        proc: subprocess.Popen | None = None
        if not args.skip_restart:
            stop_backend(args.backend_port)
            env = build_env(row.flags)
            log_path = LOG_DIR / f"backend_{row.tag}.log"
            proc = start_backend(env, log_path)
            try:
                wait_ready(args.backend_port, args.wait_timeout)
            except Exception:
                if proc:
                    proc.terminate()
                raise
        try:
            run_benchmark(row.tag, args.limit, args.workers, args.backend_port, extra_args)
            completed.append(row.tag)
        finally:
            if proc is not None:
                stop_backend(args.backend_port)
                try:
                    proc.wait(timeout=10)
                except Exception:
                    proc.kill()

    if completed and not args.skip_aggregate:
        aggregate(completed)
    print(f"\n[ablation] completed: {completed}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
