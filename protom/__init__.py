"""ProToM benchmark package."""

from protom.generator import BeliefTracker, Event, build_dataset, render_scenario
from protom.paraphrase import (
    build_paraphrase_variants,
    consistency_score,
    lexical_swap,
    restructure_narrative,
    voice_swap,
)
from protom.prompts import build_prompt
from protom.report import generate_report
from protom.runner import run_benchmark
from protom.scorer import aggregate_scores, score_item

__all__ = [
    "BeliefTracker",
    "Event",
    "aggregate_scores",
    "build_dataset",
    "build_paraphrase_variants",
    "build_prompt",
    "consistency_score",
    "generate_report",
    "lexical_swap",
    "render_scenario",
    "restructure_narrative",
    "run_benchmark",
    "score_item",
    "voice_swap",
]
