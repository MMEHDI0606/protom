"""
Register the ProToM benchmark as a Kaggle AGI competition task.

Usage:
    .venv\\Scripts\\python.exe scripts\\create_kaggle_task.py
    .venv\\Scripts\\python.exe scripts\\create_kaggle_task.py --mode oracle
    .venv\\Scripts\\python.exe scripts\\create_kaggle_task.py --mode random
"""
import argparse
import sys
from pathlib import Path

# Ensure the project root is on sys.path when run from any working directory.
ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from kaggle_benchmarks.results import Dictionary
from kaggle_benchmarks.tasks import Task
from protom.runner import run_benchmark

DESCRIPTION = (
    "ProToM (Procedural Theory of Mind) evaluates false-belief reasoning across "
    "5 difficulty tiers (T1–T5) and 3 trap types (omniscience, reality_lure, standard). "
    "Each run generates 900 procedurally synthesised items that require an agent to track "
    "another agent's beliefs when those beliefs may diverge from reality. "
    "\n\n"
    "Primary metric: confidence_error = |accuracy − confidence| (lower is better). "
    "Baseline results (seed=42): "
    "oracle accuracy=1.0000, confidence_error=0.0100; "
    "random accuracy=0.3156, confidence_error=0.0244. "
    "Discriminatory spread = 0.6844 (oracle−random accuracy gap)."
)

task = Task(
    func=run_benchmark,
    name="ProToM: Procedural Theory of Mind",
    description=DESCRIPTION,
    result_type=Dictionary,
    version=1,
    store_task=True,
    store_run=True,
)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the ProToM Kaggle benchmark task.")
    parser.add_argument(
        "--mode",
        choices=["oracle", "random"],
        default="oracle",
        help="Evaluation mode (default: oracle)",
    )
    parser.add_argument("--seed", type=int, default=42, help="RNG seed (default: 42)")
    parser.add_argument(
        "--max-items", type=int, default=None, help="Limit items for quick test"
    )
    args = parser.parse_args()

    print(f"Task : {task.name}")
    print(f"Mode : {args.mode}")
    print(f"Seed : {args.seed}")
    print()

    result = task(seed=args.seed, mode=args.mode, max_items=args.max_items)

    print("--- Results summary ---")
    print(f"  n          : {result.get('n')}")
    print(f"  accuracy   : {result.get('accuracy'):.4f}")
    print(f"  by_tier    : {result.get('by_tier')}")
    print(f"  by_trap    : {result.get('by_trap_type')}")
    cal = result.get("calibration_curve", [])
    if cal:
        b = cal[0]
        conf_mid = (int(b["bin"].split("-")[0]) + int(b["bin"].split("-")[1].rstrip("%"))) / 200
        ce = abs(result["accuracy"] - conf_mid)
        print(f"  conf_error : {ce:.4f}  (|accuracy − confidence mid|)")


if __name__ == "__main__":
    main()
