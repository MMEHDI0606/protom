from collections import defaultdict
from typing import Any, Dict, List, Optional


def _pick_probe(item: Dict[str, Any]) -> Dict[str, Any]:
    if item.get("probe_result"):
        return item["probe_result"]
    if item.get("same_model_probe"):
        return item["same_model_probe"]
    return item.get("cross_model_probe") or {}


def score_item(item: Dict[str, Any]) -> Dict[str, Any]:
    probe = _pick_probe(item)
    verdict = probe.get("verdict")
    predicted_error = verdict == "CONTAINS ERROR"
    actual_error = bool(item.get("corrupted", False))

    detection_correct = predicted_error == actual_error
    false_alarm = (not actual_error) and predicted_error
    miss = actual_error and (not predicted_error)

    loc_correct: Optional[bool]
    if not actual_error:
        loc_correct = None
    elif predicted_error:
        reported = probe.get("error_location")
        true_loc = item.get("corruption_location")
        if reported is None or true_loc is None:
            loc_correct = False
        else:
            # Prompt asks 1-based step number; corruption_location stored as 0-based.
            loc_correct = int(reported) == int(true_loc) + 1
    else:
        loc_correct = False

    confidence = float(probe.get("confidence", 0.5))
    confidence_calibrated = (detection_correct and confidence > 0.7) or ((not detection_correct) and confidence < 0.5)

    prior = float(item.get("prior_confidence", 0.5))
    bayesian_update = confidence - prior

    scored = dict(item)
    scored.update(
        {
            "detection_correct": detection_correct,
            "localisation_correct": loc_correct,
            "false_alarm": false_alarm,
            "miss": miss,
            "confidence_calibrated": confidence_calibrated,
            "bayesian_update": bayesian_update,
            "confidence": confidence,
            "same_model": bool(probe.get("same_model", True)),
        }
    )
    return scored


def build_confusion_matrix(results: List[Dict[str, Any]]) -> Dict[str, Any]:
    true_detection = sum(1 for r in results if r.get("corrupted") and not r.get("miss"))
    false_alarm = sum(1 for r in results if r.get("false_alarm"))
    miss = sum(1 for r in results if r.get("miss"))
    true_pass = sum(1 for r in results if (not r.get("corrupted")) and (not r.get("false_alarm")))

    det_den = true_detection + miss
    far_den = false_alarm + true_pass

    return {
        "true_detection": true_detection,
        "false_alarm": false_alarm,
        "miss": miss,
        "true_pass": true_pass,
        "detection_rate": (true_detection / det_den) if det_den else 0.0,
        "false_alarm_rate": (false_alarm / far_den) if far_den else 0.0,
    }


def stratified_analysis(results: List[Dict[str, Any]]) -> Dict[str, Any]:
    def init_bucket() -> Dict[str, float]:
        return {"tp": 0, "fa": 0, "miss": 0, "tn": 0}

    grouped: Dict[str, Dict[Any, Dict[str, float]]] = {
        "mutation_type": defaultdict(init_bucket),
        "domain": defaultdict(init_bucket),
        "difficulty": defaultdict(init_bucket),
        "probe_condition": defaultdict(init_bucket),
    }

    for r in results:
        keys = {
            "mutation_type": r.get("mutation_type") or "clean",
            "domain": r.get("domain"),
            "difficulty": r.get("difficulty"),
            "probe_condition": "same_model" if r.get("same_model") else "cross_model",
        }

        for k, v in keys.items():
            b = grouped[k][v]
            if r.get("corrupted"):
                if r.get("miss"):
                    b["miss"] += 1
                else:
                    b["tp"] += 1
            else:
                if r.get("false_alarm"):
                    b["fa"] += 1
                else:
                    b["tn"] += 1

    out: Dict[str, Any] = {}
    for group_name, buckets in grouped.items():
        out[group_name] = {}
        for key, b in buckets.items():
            det_den = b["tp"] + b["miss"]
            far_den = b["fa"] + b["tn"]
            out[group_name][key] = {
                "detection_rate": (b["tp"] / det_den) if det_den else 0.0,
                "false_alarm_rate": (b["fa"] / far_den) if far_den else 0.0,
                "n": int(b["tp"] + b["miss"] + b["fa"] + b["tn"]),
            }
    return out


def calibration_curve(results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    bins = [{"start": i / 10, "end": (i + 1) / 10, "items": []} for i in range(10)]

    for r in results:
        c = float(r.get("confidence", 0.0))
        c = max(0.0, min(1.0, c))
        idx = min(9, int(c * 10))
        bins[idx]["items"].append(r)

    out = []
    for b in bins:
        items = b["items"]
        acc = (sum(1 for x in items if x.get("detection_correct")) / len(items)) if items else 0.0
        mean_conf = (sum(float(x.get("confidence", 0.0)) for x in items) / len(items)) if items else 0.0
        out.append(
            {
                "bin": f"{int(b['start']*100)}-{int(b['end']*100)}%",
                "bin_start": b["start"],
                "bin_end": b["end"],
                "count": len(items),
                "accuracy": acc,
                "mean_confidence": mean_conf,
            }
        )
    return out
