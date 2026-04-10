"""Reporting utilities for VelticBench.

Generates console summary tables and writes benchmark artifacts:
- outputs/results.jsonl
- outputs/submission.csv
"""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any


def _safe_float(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _safe_int(value: Any, default: int = 0) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _mean(values: list[float]) -> float:
    return (sum(values) / len(values)) if values else 0.0


def load_human_baselines() -> dict[str, float]:
    """Load human baseline accuracies, creating a default file if missing."""
    path = Path("data") / "human_baselines.json"
    default_baselines: dict[str, float] = {
        "difficulty_3": 0.85,
        "difficulty_5": 0.62,
        "difficulty_7": 0.41,
    }

    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        path.write_text(json.dumps(default_baselines, indent=2, ensure_ascii=True), encoding="utf-8")
        return default_baselines

    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        path.write_text(json.dumps(default_baselines, indent=2, ensure_ascii=True), encoding="utf-8")
        return default_baselines

    if not isinstance(data, dict):
        path.write_text(json.dumps(default_baselines, indent=2, ensure_ascii=True), encoding="utf-8")
        return default_baselines

    merged = dict(default_baselines)
    for key in default_baselines:
        if key in data:
            merged[key] = _safe_float(data.get(key), default_baselines[key])

    if merged != data:
        path.write_text(json.dumps(merged, indent=2, ensure_ascii=True), encoding="utf-8")

    return merged


def _write_results_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=True) + "\n")


def _write_submission_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    columns = [
        "item_id",
        "model",
        "difficulty",
        "exact_match",
        "step_accuracy",
        "trap_avoided",
        "rotated_drop",
    ]

    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        for row in rows:
            out_row = {
                "item_id": row.get("item_id", row.get("id", "")),
                "model": row.get("model", ""),
                "difficulty": row.get("difficulty", ""),
                "exact_match": bool(row.get("exact_match", False)),
                "step_accuracy": _safe_float(row.get("step_accuracy", 0.0)),
                "trap_avoided": row.get("trap_avoided"),
                "rotated_drop": _safe_float(row.get("rotated_drop", 0.0)),
            }
            writer.writerow(out_row)


def _build_difficulty_table(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    grouped: dict[int, dict[str, Any]] = {}

    for row in rows:
        difficulty = _safe_int(row.get("difficulty"), -1)
        if difficulty < 0:
            continue

        bucket = grouped.setdefault(
            difficulty,
            {
                "n": 0,
                "exact_vals": [],
                "step_vals": [],
                "trap_vals": [],
                "rot_vals": [],
            },
        )
        bucket["n"] += 1
        bucket["exact_vals"].append(1.0 if bool(row.get("exact_match")) else 0.0)
        bucket["step_vals"].append(_safe_float(row.get("step_accuracy"), 0.0))

        trap = row.get("trap_avoided")
        if isinstance(trap, bool):
            bucket["trap_vals"].append(1.0 if trap else 0.0)

        bucket["rot_vals"].append(_safe_float(row.get("rotated_drop", 0.0)))

    output: list[dict[str, Any]] = []
    for difficulty in sorted(grouped):
        b = grouped[difficulty]
        output.append(
            {
                "difficulty": difficulty,
                "n": int(b["n"]),
                "exact_match": _mean(b["exact_vals"]),
                "step_acc": _mean(b["step_vals"]),
                "trap_avoided": (_mean(b["trap_vals"]) if b["trap_vals"] else None),
                "rotated_drop": _mean(b["rot_vals"]),
            }
        )
    return output


def _fmt_pct(value: float | None) -> str:
    if value is None:
        return "n/a"
    return f"{value * 100:.1f}%"


def generate_report(scored_results: list[dict]) -> None:
    """Generate console report and write required output artifacts."""
    rows = [dict(r) for r in (scored_results or []) if isinstance(r, dict)]
    baselines = load_human_baselines()

    out_dir = Path("outputs")
    out_dir.mkdir(parents=True, exist_ok=True)

    _write_results_jsonl(out_dir / "results.jsonl", rows)
    _write_submission_csv(out_dir / "submission.csv", rows)

    table_rows = _build_difficulty_table(rows)

    header = "Difficulty | N | Exact Match | Step Acc | Trap Avoided | Rotated Drop"
    print(header)
    print("-" * len(header))

    for row in table_rows:
        diff = row["difficulty"]
        exact = row["exact_match"]
        baseline = baselines.get(f"difficulty_{diff}")
        status = "n/a"
        if baseline is not None:
            status = "above" if exact >= baseline else "below"

        label = f"{diff}-step"

        line = (
            f"{label:<10} | "
            f"{row['n']:<2} | "
            f"{_fmt_pct(exact):<11} | "
            f"{_fmt_pct(row['step_acc']):<8} | "
            f"{_fmt_pct(row['trap_avoided']):<12} | "
            f"{_fmt_pct(row['rotated_drop'])}"
        )
        print(line)

        if baseline is not None:
            print(
                f"  -> Human baseline ({diff}): {_fmt_pct(baseline)} | model is {status} baseline"
            )
