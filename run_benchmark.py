"""Unified CLI entrypoint for benchmark packages in this repository."""

from __future__ import annotations

import argparse
import asyncio
from typing import Any, Dict, List

from confab.corruptor import Corruptor
from confab.generator import build_problem_set, collect_solution
from confab.probe import run_full_probe
from confab.report import generate_report as generate_confab_report
from confab.scorer import score_item as score_confab_item
from protom.runner import run_benchmark as run_protom_benchmark
from veltic.generator import build_dataset as build_veltic_dataset
from veltic.report import generate_report as generate_veltic_report
from veltic.runner import run_evaluation, run_evaluation_async
from veltic.scorer import score_item as score_veltic_item


def _parse_args() -> argparse.Namespace:
    """Parse command-line arguments for benchmark execution."""
    parser = argparse.ArgumentParser(description="Run repository benchmarks end-to-end")
    parser.add_argument(
        "--benchmark",
        choices=["veltic", "confab", "protom"],
        default="veltic",
        help="Benchmark to run. Default preserves existing VelticBench CLI behavior.",
    )

    parser.add_argument("--model")
    parser.add_argument("--api-base")
    parser.add_argument("--api-key")
    parser.add_argument("--n-per-difficulty", type=int, default=50)
    parser.add_argument("--async", dest="use_async", action="store_true")

    parser.add_argument("--detector-model")
    parser.add_argument("--generator-model")
    parser.add_argument("--n-per-domain", type=int, default=20)
    parser.add_argument("--domains", nargs="+", default=["math", "code", "causal"])

    parser.add_argument("--mode", choices=["oracle", "random"], default="oracle")
    parser.add_argument("--max-items", type=int)
    parser.add_argument("--no-paraphrases", action="store_true")
    parser.add_argument("--seed", type=int, default=42)
    return parser.parse_args()


def _require_args(args: argparse.Namespace, pairs: list[tuple[str, Any]]) -> None:
    missing = [name for name, value in pairs if not value]
    if missing:
        raise SystemExit("Missing required arguments: " + ", ".join(missing))


def _run_veltic(args: argparse.Namespace) -> None:
    _require_args(
        args,
        [
            ("--model", args.model),
            ("--api-base", args.api_base),
            ("--api-key", args.api_key),
        ],
    )

    dataset = build_veltic_dataset(
        n_per_difficulty=args.n_per_difficulty,
        seed=args.seed,
    )

    if args.use_async:
        evaluated = asyncio.run(
            run_evaluation_async(
                dataset=dataset,
                model=args.model,
                api_base=args.api_base,
                api_key=args.api_key,
            )
        )
    else:
        evaluated = run_evaluation(
            dataset=dataset,
            model=args.model,
            api_base=args.api_base,
            api_key=args.api_key,
        )

    scored = [score_veltic_item(item) for item in evaluated]
    generate_veltic_report(scored)


def _run_confab(args: argparse.Namespace) -> None:
    _require_args(
        args,
        [
            ("--detector-model", args.detector_model),
            ("--generator-model", args.generator_model),
            ("--api-base", args.api_base),
            ("--api-key", args.api_key),
        ],
    )

    problems = build_problem_set(
        n_per_domain_per_difficulty=args.n_per_domain,
        seed=args.seed,
    )
    selected = [p for p in problems if p["domain"] in set(args.domains)]

    solved_items: List[Dict[str, Any]] = []
    for problem in selected:
        solution = collect_solution(
            problem=problem,
            model=args.generator_model,
            api_base=args.api_base,
            api_key=args.api_key,
        )
        solved_items.append(
            {
                "item_id": problem["id"],
                "domain": problem["domain"],
                "difficulty": problem["difficulty"],
                "problem_text": problem["problem_text"],
                "problem": problem,
                "expected_answer": problem.get("expected_answer"),
                "function_name": problem.get("function_name"),
                "test_cases": problem.get("test_cases", []),
                "original_solution": solution,
            }
        )

    corruptor = Corruptor(seed=args.seed)
    corrupted_items = [corruptor.corrupt(item) for item in solved_items]

    probed = asyncio.run(
        run_full_probe(
            dataset=corrupted_items,
            detector_model=args.detector_model,
            generator_model=args.generator_model,
            api_base=args.api_base,
            api_key=args.api_key,
        )
    )

    scored_results: List[Dict[str, Any]] = []
    for item in probed:
        same_item = dict(item)
        same_item["probe_result"] = item.get("same_model_probe")
        scored_results.append(score_confab_item(same_item))

        if item.get("cross_model_probe") is not None:
            cross_item = dict(item)
            cross_item["probe_result"] = item.get("cross_model_probe")
            scored_results.append(score_confab_item(cross_item))

    generate_confab_report(scored_results)


def _run_protom(args: argparse.Namespace) -> None:
    summary = run_protom_benchmark(
        seed=args.seed,
        mode=args.mode,
        max_items=args.max_items,
        include_paraphrases=not args.no_paraphrases,
    )
    print(f"ProToM run complete. Accuracy={summary.get('accuracy', 0.0):.4f}")


def main() -> None:
    args = _parse_args()
    if args.benchmark == "veltic":
        _run_veltic(args)
        return
    if args.benchmark == "confab":
        _run_confab(args)
        return
    _run_protom(args)


if __name__ == "__main__":
    main()
