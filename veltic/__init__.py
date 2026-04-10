"""Public API for VelticBench."""

from veltic.generator import build_dataset
from veltic.report import generate_report
from veltic.runner import run_evaluation, run_evaluation_async
from veltic.scorer import score_dataset

__all__ = [
    "build_dataset",
    "run_evaluation",
    "run_evaluation_async",
    "score_dataset",
    "generate_report",
]
