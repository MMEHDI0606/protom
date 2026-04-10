"""Report generation for ProToM benchmark runs."""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

from protom.scorer import aggregate_scores


def _write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=True) + "\n")


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        path.write_text("", encoding="utf-8")
        return

    columns = [
        "id",
        "difficulty_tier",
        "trap_type",
        "gold_answer",
        "pred_answer",
        "correct",
        "confidence",
        "confidence_error",
    ]
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        for row in rows:
            writer.writerow({key: row.get(key) for key in columns})


def generate_report(results: list[dict[str, Any]], output_dir: str = "outputs") -> dict[str, Any]:
    """Write ProToM outputs and return aggregate summary."""
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    jsonl_path = out_dir / "protom_results.jsonl"
    csv_path = out_dir / "protom_submission.csv"
    summary_path = out_dir / "protom_summary.json"

    _write_jsonl(jsonl_path, results)
    _write_csv(csv_path, results)

    summary = aggregate_scores(results)
    summary_path.write_text(json.dumps(summary, indent=2, ensure_ascii=True), encoding="utf-8")
    return summary
