"""Execution pipeline for ProToM benchmark."""

from __future__ import annotations

import json
from pathlib import Path
import random
from typing import Any

from protom.generator import build_dataset
from protom.paraphrase import build_paraphrase_variants
from protom.prompts import build_prompt
from protom.report import generate_report
from protom.scorer import score_item


def _load_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def _random_answer(item: dict[str, Any], rng: random.Random) -> str:
    containers = item.get("params", {}).get("containers")
    if isinstance(containers, list) and containers:
        return str(rng.choice(containers))
    return "unknown"


def run_benchmark(
    seed: int = 42,
    mode: str = "oracle",
    max_items: int | None = None,
    include_paraphrases: bool = True,
    output_dir: str = "outputs",
) -> dict[str, Any]:
    """Run ProToM benchmark with a local baseline predictor.

    Modes:
    - oracle: always returns gold answer (sanity baseline)
    - random: random container selection (lower-bound baseline)
    """
    mode = mode.lower().strip()
    if mode not in {"oracle", "random"}:
        raise ValueError("mode must be 'oracle' or 'random'.")

    data_path = Path("data") / "protom_items.jsonl"
    if not data_path.exists():
        build_dataset(seed=seed)

    dataset = _load_jsonl(data_path)

    if include_paraphrases:
        dataset = list(dataset) + build_paraphrase_variants(dataset, seed=seed + 1000)

    if max_items is not None:
        dataset = dataset[: max(0, int(max_items))]

    rng = random.Random(seed)
    scored_rows: list[dict[str, Any]] = []

    for item in dataset:
        _ = build_prompt(item)
        if mode == "oracle":
            model_answer = item.get("correct_answer", "")
        else:
            model_answer = _random_answer(item, rng)

        scored = score_item(
            {
                **item,
                "model_answer": model_answer,
                "confidence": (0.99 if mode == "oracle" else 0.34),
            }
        )
        scored_rows.append(scored)

    return generate_report(scored_rows, output_dir=output_dir)
