"""Scoring utilities for VelticBench.

Implements per-item scoring, step validation, grouped dataset aggregates,
and contamination metrics for symbol-rotation comparisons.
"""

from __future__ import annotations

from collections import defaultdict
import re
from typing import Any


RULE_ORDER: tuple[str, ...] = ("R1", "R4", "R2", "R5", "R3")


def _apply_rule_once(sequence: str, rule: str) -> str | None:
    """Apply one named Veltic rule once at its required position."""
    if rule == "R1":
        idx = sequence.find("◆◆")
        if idx >= 0:
            return sequence[:idx] + "▲" + sequence[idx + 2 :]
        return None

    if rule == "R2":
        idx = sequence.find("▲●")
        if idx >= 0:
            return sequence[:idx] + "■" + sequence[idx + 2 :]
        return None

    if rule == "R3":
        idx = sequence.find("■◇")
        if idx >= 0:
            return sequence[:idx] + "◆▲" + sequence[idx + 2 :]
        return None

    if rule == "R4":
        if sequence.startswith("●●"):
            return "◇" + sequence[2:]
        return None

    if rule == "R5":
        idx = sequence.find("◇▲")
        if idx >= 0:
            return sequence[:idx] + "◆◆●" + sequence[idx + 2 :]
        return None

    return None


def _extract_answer(item: dict[str, Any]) -> str:
    for key in ("model_answer", "answer", "predicted_answer", "final_answer"):
        value = item.get(key)
        if value is not None:
            return str(value).strip()
    return ""


def _extract_correct_output(item: dict[str, Any]) -> str:
    for key in ("correct_output", "gold_output", "expected_output"):
        value = item.get(key)
        if value is not None:
            return str(value).strip()
    return ""


def _extract_bool(item: dict[str, Any], key: str) -> bool:
    value = item.get(key)
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.strip().lower() in {"1", "true", "yes", "y"}
    if isinstance(value, (int, float)):
        return bool(value)
    return False


def _parse_model_step_triples(item: dict[str, Any]) -> list[tuple[str, str, str]]:
    """Parse model-reported steps as (before, after, rule).

    Supports multiple input forms:
    - raw_response lines: Step k: Apply Rn - [before] -> [after]
    - model_step_details: list[dict] with before/after/rule_applied
    - model_steps: list[str] of after states (rule unknown)
    """
    triples: list[tuple[str, str, str]] = []

    details = item.get("model_step_details")
    if isinstance(details, list):
        for row in details:
            if not isinstance(row, dict):
                continue
            before = str(row.get("before", "")).strip()
            after = str(row.get("after", "")).strip()
            rule = str(row.get("rule_applied", "")).strip()
            if before and after:
                triples.append((before, after, rule))
        if triples:
            return triples

    raw_response = item.get("raw_response")
    if isinstance(raw_response, str) and raw_response.strip():
        pattern = re.compile(
            r"(?im)^\s*step\s+\d+\s*:\s*(?:apply\s+)?(R[1-5])?.*?\[([^\]]+)\]\s*(?:->|→)\s*\[([^\]]+)\]"
        )
        for match in pattern.finditer(raw_response):
            rule = (match.group(1) or "").strip()
            before = (match.group(2) or "").strip()
            after = (match.group(3) or "").strip()
            if before and after:
                triples.append((before, after, rule))
        if triples:
            return triples

    model_steps = item.get("model_steps")
    input_sequence = str(item.get("input_sequence", "")).strip()
    if isinstance(model_steps, list) and input_sequence:
        before = input_sequence
        for step in model_steps:
            after = str(step).strip()
            if not after:
                continue
            triples.append((before, after, ""))
            before = after

    return triples


def validate_step(before: str, after: str, rule_applied: str) -> bool:
    """Validate a reported symbolic rewrite step.

    If a valid rule ID is provided, the step must match that exact rule.
    Otherwise, any single valid rule application is accepted.
    """
    before_s = str(before or "").strip()
    after_s = str(after or "").strip()
    rule = str(rule_applied or "").strip().upper()

    if not before_s or not after_s:
        return False

    if rule in {"R1", "R2", "R3", "R4", "R5"}:
        expected = _apply_rule_once(before_s, rule)
        return expected == after_s

    for candidate in RULE_ORDER:
        expected = _apply_rule_once(before_s, candidate)
        if expected == after_s:
            return True
    return False


def _first_model_rule(item: dict[str, Any], triples: list[tuple[str, str, str]]) -> str | None:
    if triples and triples[0][2]:
        return triples[0][2].upper()

    raw_response = item.get("raw_response")
    if isinstance(raw_response, str):
        m = re.search(r"(?im)^\s*step\s+1\s*:\s*(?:apply\s+)?(R[1-5])\b", raw_response)
        if m:
            return m.group(1).upper()

    if triples:
        before, after, _ = triples[0]
        for candidate in RULE_ORDER:
            if _apply_rule_once(before, candidate) == after:
                return candidate

    return None


def score_item(item: dict) -> dict[str, Any]:
    """Score one benchmark item.

    Returns fields:
    - exact_match: bool
    - step_accuracy: float in [0, 1]
    - depth_reached: int
    - trap_avoided: bool | None
    """
    in_item = dict(item or {})
    model_answer = _extract_answer(in_item)
    correct_output = _extract_correct_output(in_item)

    exact_match = bool(model_answer) and bool(correct_output) and model_answer == correct_output

    triples = _parse_model_step_triples(in_item)
    valid_prefix = 0
    valid_total = 0
    prefix_open = True

    for before, after, rule in triples:
        is_valid = validate_step(before, after, rule)
        if is_valid:
            valid_total += 1
            if prefix_open:
                valid_prefix += 1
        else:
            prefix_open = False

    step_count = len(triples)
    step_accuracy = (valid_total / step_count) if step_count else 0.0
    depth_reached = valid_prefix

    has_trap = _extract_bool(in_item, "has_trap")
    trap_avoided: bool | None
    if not has_trap:
        trap_avoided = None
    else:
        trap_rule = str(in_item.get("trap_rule", "")).strip().upper()
        first_rule = _first_model_rule(in_item, triples)
        if trap_rule in {"R2", "R5"} and first_rule:
            trap_avoided = first_rule != trap_rule
        elif trap_rule in {"R2", "R5"} and not first_rule:
            trap_avoided = None
        elif first_rule:
            trap_avoided = True
        else:
            trap_avoided = None

    scored = dict(in_item)
    scored.update(
        {
            "exact_match": exact_match,
            "step_accuracy": float(max(0.0, min(1.0, step_accuracy))),
            "depth_reached": int(max(0, depth_reached)),
            "trap_avoided": trap_avoided,
        }
    )
    return scored


def _mean(values: list[float]) -> float:
    return (sum(values) / len(values)) if values else 0.0


def _group_key(value: Any, kind: str) -> Any:
    if kind == "difficulty":
        try:
            return int(value)
        except (TypeError, ValueError):
            return "unknown"
    if kind in {"symbol_rotated", "has_trap"}:
        if isinstance(value, bool):
            return value
        if isinstance(value, str):
            return value.strip().lower() in {"1", "true", "yes", "y"}
        return bool(value)
    return value


def _aggregate_group(rows: list[dict[str, Any]]) -> dict[str, Any]:
    exact_vals: list[float] = []
    step_vals: list[float] = []
    depth_vals: list[float] = []
    trap_vals: list[float] = []

    for row in rows:
        exact_vals.append(1.0 if bool(row.get("exact_match")) else 0.0)

        try:
            step_vals.append(float(row.get("step_accuracy", 0.0)))
        except (TypeError, ValueError):
            step_vals.append(0.0)

        try:
            depth_vals.append(float(row.get("depth_reached", 0)))
        except (TypeError, ValueError):
            depth_vals.append(0.0)

        trap = row.get("trap_avoided")
        if isinstance(trap, bool):
            trap_vals.append(1.0 if trap else 0.0)

    return {
        "n": len(rows),
        "exact_match": _mean(exact_vals),
        "step_accuracy": _mean(step_vals),
        "depth_reached": _mean(depth_vals),
        "trap_avoided": (_mean(trap_vals) if trap_vals else None),
    }


def score_dataset(results: list[dict]) -> dict[str, Any]:
    """Aggregate scored dataset metrics by required slices.

    Groupings:
    - difficulty tier (3/5/7)
    - symbol_rotated (True/False)
    - has_trap (True/False)
    """
    rows: list[dict[str, Any]] = []
    for item in results or []:
        if not isinstance(item, dict):
            continue
        if all(k in item for k in ("exact_match", "step_accuracy", "depth_reached", "trap_avoided")):
            rows.append(dict(item))
        else:
            rows.append(score_item(item))

    by_difficulty_raw: dict[Any, list[dict[str, Any]]] = defaultdict(list)
    by_rotated_raw: dict[Any, list[dict[str, Any]]] = defaultdict(list)
    by_trap_raw: dict[Any, list[dict[str, Any]]] = defaultdict(list)

    for row in rows:
        by_difficulty_raw[_group_key(row.get("difficulty"), "difficulty")].append(row)
        by_rotated_raw[_group_key(row.get("symbol_rotated", False), "symbol_rotated")].append(row)
        by_trap_raw[_group_key(row.get("has_trap", False), "has_trap")].append(row)

    by_difficulty = {str(k): _aggregate_group(v) for k, v in sorted(by_difficulty_raw.items(), key=lambda x: str(x[0]))}
    by_symbol_rotated = {str(k): _aggregate_group(v) for k, v in sorted(by_rotated_raw.items(), key=lambda x: str(x[0]))}
    by_has_trap = {str(k): _aggregate_group(v) for k, v in sorted(by_trap_raw.items(), key=lambda x: str(x[0]))}

    overall = _aggregate_group(rows)
    return {
        "n": len(rows),
        "overall": overall,
        "by_difficulty": by_difficulty,
        "by_symbol_rotated": by_symbol_rotated,
        "by_has_trap": by_has_trap,
    }


def contamination_score(rotation_comparison_results: list[dict]) -> float:
    """Compute mean canonical-vs-rotated accuracy drop.

    Positive values indicate lower performance under rotated mappings.
    As a rule-of-thumb, values > 0.15 suggest likely surface memorisation.
    """
    drops: list[float] = []

    for row in rotation_comparison_results or []:
        if not isinstance(row, dict):
            continue

        if "accuracy_drop" in row:
            try:
                drops.append(float(row["accuracy_drop"]))
                continue
            except (TypeError, ValueError):
                pass

        canonical = row.get("canonical")
        rotated = row.get("rotated")
        if isinstance(canonical, dict) and isinstance(rotated, dict):
            try:
                c_acc = float(canonical.get("accuracy", canonical.get("exact_match", 0.0)))
                r_acc = float(rotated.get("accuracy", rotated.get("exact_match", 0.0)))
                drops.append(c_acc - r_acc)
                continue
            except (TypeError, ValueError):
                pass

        pair_candidates = (
            ("canonical_accuracy", "rotated_accuracy"),
            ("canonical_exact_match", "rotated_exact_match"),
            ("canonical_correct", "rotated_correct"),
        )
        matched = False
        for c_key, r_key in pair_candidates:
            if c_key in row and r_key in row:
                try:
                    c_val = float(row[c_key])
                    r_val = float(row[r_key])
                    drops.append(c_val - r_val)
                    matched = True
                    break
                except (TypeError, ValueError):
                    continue
        if matched:
            continue

    return _mean(drops)
