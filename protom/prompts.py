"""Prompt helpers for ProToM benchmark evaluation."""

from __future__ import annotations

from typing import Any

SYSTEM_PROMPT = (
    "You solve belief-tracking questions. Reply with only the final location token "
    "(one container name) and no extra text."
)


def build_prompt(item: dict[str, Any]) -> str:
    """Build a model-facing prompt from a dataset item."""
    scenario = item.get("scenario_text", "").strip()
    if not scenario:
        raise ValueError("Item is missing scenario_text.")

    return (
        f"{SYSTEM_PROMPT}\n\n"
        "Scenario:\n"
        f"{scenario}\n\n"
        "Answer format: return one container name only."
    )
