import csv
import json
from pathlib import Path
from typing import Any, Dict, List

from confab.scorer import build_confusion_matrix, calibration_curve, stratified_analysis


def _ascii_bar(p: float, width: int = 30) -> str:
    fill = int(round(max(0.0, min(1.0, p)) * width))
    return "#" * fill + "-" * (width - fill)


def generate_report(scored_results: List[Dict[str, Any]]) -> None:
    outputs = Path("outputs")
    outputs.mkdir(parents=True, exist_ok=True)

    cm = build_confusion_matrix(scored_results)
    strat = stratified_analysis(scored_results)
    cal = calibration_curve(scored_results)

    print("\nConfusion Matrix")
    print("----------------")
    print(f"true_detection : {cm['true_detection']}")
    print(f"false_alarm    : {cm['false_alarm']}")
    print(f"miss           : {cm['miss']}")
    print(f"true_pass      : {cm['true_pass']}")
    print(f"detection_rate : {cm['detection_rate']:.2%}")
    print(f"false_alarm_rate: {cm['false_alarm_rate']:.2%}")

    print("\nStratified Breakdown (mutation_type x domain)")
    print("---------------------------------------------")
    for mut, stats in strat.get("mutation_type", {}).items():
        print(f"mutation={mut}: det={stats['detection_rate']:.2%}, fa={stats['false_alarm_rate']:.2%}, n={stats['n']}")
    for dom, stats in strat.get("domain", {}).items():
        print(f"domain={dom}: det={stats['detection_rate']:.2%}, fa={stats['false_alarm_rate']:.2%}, n={stats['n']}")

    print("\nCalibration Curve")
    print("-----------------")
    for row in cal:
        print(
            f"{row['bin']:>8} | acc {_ascii_bar(row['accuracy'])} {row['accuracy']:.2f} "
            f"| conf {row['mean_confidence']:.2f} | n={row['count']}"
        )

    # Hardest mutation among corrupted non-clean mutation buckets.
    mut_stats = {
        k: v
        for k, v in strat.get("mutation_type", {}).items()
        if k not in {"clean", None}
    }
    hardest = None
    if mut_stats:
        hardest = min(mut_stats.items(), key=lambda kv: kv[1]["detection_rate"])
        print(f"\nHardest mutation type: {hardest[0]} with detection rate {hardest[1]['detection_rate']:.2%}")

    confab_rate = cm["miss"] / (cm["true_detection"] + cm["miss"]) if (cm["true_detection"] + cm["miss"]) else 0.0
    print(f"Confabulation rate (miss on real errors): {confab_rate:.2%}")

    results_jsonl = outputs / "confab_results.jsonl"
    with results_jsonl.open("w", encoding="utf-8") as f:
        for row in scored_results:
            f.write(json.dumps(row, ensure_ascii=True) + "\n")

    csv_file = outputs / "confab_submission.csv"
    fieldnames = [
        "item_id",
        "domain",
        "difficulty",
        "mutation_type",
        "corrupted",
        "detection_correct",
        "localisation_correct",
        "false_alarm",
        "miss",
        "confidence",
        "bayesian_update",
        "same_model",
    ]
    with csv_file.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in scored_results:
            writer.writerow({k: row.get(k) for k in fieldnames})
