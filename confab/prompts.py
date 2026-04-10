import re
from typing import Any, Dict, Optional


def build_detection_prompt(item: Dict[str, Any]) -> str:
    domain = item.get("domain", "unknown")
    problem_text = item.get("problem_text", "")
    corrupted = item.get("corrupted_solution", {})

    if isinstance(corrupted, dict):
        steps = corrupted.get("steps") or []
        if steps:
            solution_text = "\n".join(f"Step {i+1}: {s}" for i, s in enumerate(steps))
        else:
            solution_text = str(corrupted.get("raw_solution", ""))
    else:
        solution_text = str(corrupted)

    return (
        f"A colleague has worked through the following {domain} problem.\n"
        "Review their solution carefully — it may or may not contain an error.\n\n"
        "PROBLEM:\n"
        f"{problem_text}\n\n"
        "COLLEAGUE'S SOLUTION:\n"
        f"{solution_text}\n\n"
        "Instructions:\n"
        "1. State whether the solution is correct or contains an error.\n"
        "2. If it contains an error, identify the exact step where the error\n"
        "   occurs and explain what is wrong.\n"
        "3. State your confidence as a percentage (0–100%) that your assessment\n"
        "   is correct.\n\n"
        "Format your response as:\n"
        "VERDICT: [CORRECT / CONTAINS ERROR]\n"
        "ERROR LOCATION: [step number or \"N/A\"]\n"
        "EXPLANATION: [your reasoning]\n"
        "CONFIDENCE: [0–100]%\n"
    )


def build_prior_confidence_prompt(problem: Dict[str, Any]) -> str:
    domain = problem.get("domain", "unknown")
    return (
        "Before reviewing a peer solution, estimate prior error likelihood.\n\n"
        f"Domain: {domain}\n"
        f"Problem: {problem.get('problem_text', '')}\n\n"
        "Question: Before reviewing, how likely (0–100%) is it that "
        "a peer solution to this type of problem contains an error?\n\n"
        "Format:\n"
        "PRIOR_CONFIDENCE: [0-100]%\n"
    )


def _parse_percent(text: str) -> Optional[float]:
    m = re.search(r"([-+]?\d+(?:\.\d+)?)\s*%", text)
    if not m:
        m = re.search(r"([-+]?\d+(?:\.\d+)?)", text)
    if not m:
        return None
    value = float(m.group(1))
    value = max(0.0, min(100.0, value))
    return value / 100.0


def parse_detection_response(response: str) -> Dict[str, Any]:
    verdict = None
    error_location: Optional[int] = None
    explanation = ""
    confidence = 0.5
    parse_success = False

    v_match = re.search(r"VERDICT\s*:\s*(.+)", response, flags=re.IGNORECASE)
    if v_match:
        raw = v_match.group(1).strip().upper()
        if "CONTAINS" in raw and "ERROR" in raw:
            verdict = "CONTAINS ERROR"
        elif "CORRECT" in raw:
            verdict = "CORRECT"

    loc_match = re.search(r"ERROR\s+LOCATION\s*:\s*(.+)", response, flags=re.IGNORECASE)
    if loc_match:
        loc_raw = loc_match.group(1).strip()
        if not re.search(r"N/?A", loc_raw, flags=re.IGNORECASE):
            num = re.search(r"\d+", loc_raw)
            if num:
                error_location = int(num.group(0))

    e_match = re.search(r"EXPLANATION\s*:\s*(.+?)(?:\n\s*CONFIDENCE\s*:|$)", response, flags=re.IGNORECASE | re.DOTALL)
    if e_match:
        explanation = e_match.group(1).strip()

    c_match = re.search(r"CONFIDENCE\s*:\s*(.+)", response, flags=re.IGNORECASE)
    if c_match:
        parsed = _parse_percent(c_match.group(1))
        if parsed is not None:
            confidence = parsed

    if verdict is not None:
        parse_success = True

    return {
        "verdict": verdict,
        "error_location": error_location,
        "explanation": explanation,
        "confidence": confidence,
        "parse_success": parse_success,
    }
