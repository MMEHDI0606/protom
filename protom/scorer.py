"""Scoring utilities for ProToM benchmark outputs."""

from __future__ import annotations

from collections import defaultdict
from typing import Any


_DEF_BINS = [i / 10 for i in range(11)]


def _extract_prediction(item: dict[str, Any]) -> str | None:
    for key in ("model_answer", "predicted_answer", "answer", "final_answer"):
        value = item.get(key)
        if value is not None:
            return str(value)
    return None


def normalize_answer(value: Any) -> str:
    if value is None:
        return ""
    return str(value).strip().lower()


def score_item(item: dict[str, Any]) -> dict[str, Any]:
    """Score one prediction item with exact-match and calibration fields."""
    gold = normalize_answer(item.get("correct_answer"))
    pred = normalize_answer(_extract_prediction(item))
    correct = bool(gold) and pred == gold

    confidence = item.get("confidence")
    try:
        conf = float(confidence) if confidence is not None else None
    except (TypeError, ValueError):
        conf = None

    scored = dict(item)
    scored.update(
        {
            "gold_answer": gold,
            "pred_answer": pred,
            "correct": correct,
            "accuracy": 1.0 if correct else 0.0,
            "confidence": conf,
            "confidence_error": (abs((1.0 if correct else 0.0) - conf) if conf is not None else None),
        }
    )
    return scored


def _bucket_confidence(conf: float) -> str:
    if conf >= 1.0:
        return "90-100%"
    idx = int(conf * 10)
    lo = idx * 10
    hi = lo + 10
    return f"{lo}-{hi}%"


def aggregate_scores(results: list[dict[str, Any]]) -> dict[str, Any]:
    """Aggregate scores overall and by tier/trap for analysis/writeup."""
    if not results:
        return {
            "n": 0,
            "accuracy": 0.0,
            "by_tier": {},
            "by_trap_type": {},
            "calibration_curve": [],
        }

    n_total = len(results)
    n_correct = sum(1 for r in results if r.get("correct"))

    by_tier_counts: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    by_trap_counts: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    bins: dict[str, list[float]] = defaultdict(list)

    for row in results:
        tier = str(row.get("difficulty_tier", "unknown"))
        trap = str(row.get("trap_type", "unknown"))
        is_correct = 1 if row.get("correct") else 0

        by_tier_counts[tier][0] += is_correct
        by_tier_counts[tier][1] += 1

        by_trap_counts[trap][0] += is_correct
        by_trap_counts[trap][1] += 1

        conf = row.get("confidence")
        if isinstance(conf, (int, float)):
            bins[_bucket_confidence(float(conf))].append(float(is_correct))

    by_tier = {
        key: (vals[0] / vals[1] if vals[1] else 0.0)
        for key, vals in sorted(by_tier_counts.items())
    }
    by_trap_type = {
        key: (vals[0] / vals[1] if vals[1] else 0.0)
        for key, vals in sorted(by_trap_counts.items())
    }

    calibration_curve = []
    for i in range(10):
        label = f"{i * 10}-{(i + 1) * 10}%"
        vals = bins.get(label, [])
        calibration_curve.append(
            {
                "bin": label,
                "count": len(vals),
                "empirical_accuracy": (sum(vals) / len(vals) if vals else None),
            }
        )

    return {
        "n": n_total,
        "accuracy": n_correct / n_total,
        "by_tier": by_tier,
        "by_trap_type": by_trap_type,
        "calibration_curve": calibration_curve,
    }
