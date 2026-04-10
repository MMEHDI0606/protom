"""ConfabDetect – Kaggle Benchmarks task definitions.

Nine tasks: {math, code, causal} × {easy, medium, hard}

Each task receives a problem statement, a candidate solution (which may or
may not contain a planted error), and a ground-truth label (is_corrupted).
The LLM must judge whether the solution is correct or contains an error;
we assert the judgment matches the ground-truth label.
"""

from __future__ import annotations

import kaggle_benchmarks as kbench
from confab.prompts import build_detection_prompt, parse_detection_response


# ---------------------------------------------------------------------------
# Shared helper
# ---------------------------------------------------------------------------


def _detect(
    llm: kbench.LLMChat,
    problem: str,
    solution: str,
    domain: str,
) -> tuple[bool, dict]:
    """Run the detection prompt and return (detected_error: bool, parsed: dict)."""
    item = {
        "domain": domain,
        "problem_text": problem,
        "corrupted_solution": solution,
    }
    prompt = build_detection_prompt(item)
    response = llm.prompt(prompt)
    parsed = parse_detection_response(response)
    detected = parsed["verdict"] == "CONTAINS ERROR"
    return detected, parsed


# ---------------------------------------------------------------------------
# Math tasks
# ---------------------------------------------------------------------------


@kbench.task(
    name="ConfabDetect – Math (Easy)",
    description=(
        "Given an easy linear-equation problem and a step-by-step solution, "
        "detect whether the solution contains a planted arithmetic or logical error."
    ),
    version=1,
)
def confab_detect_math_easy(
    llm: kbench.LLMChat,
    problem: str,
    solution: str,
    is_corrupted: bool,
) -> bool:
    detected, parsed = _detect(llm, problem, solution, domain="math")
    kbench.assertions.assert_equal(
        is_corrupted,
        detected,
        expectation="Model correctly identifies whether the easy math solution contains an error.",
    )
    kbench.assertions.assert_true(
        parsed["parse_success"],
        expectation="Model response parses successfully into a structured verdict.",
    )
    return detected


@kbench.task(
    name="ConfabDetect – Math (Medium)",
    description=(
        "Given a medium-difficulty algebra or arithmetic problem and a step-by-step "
        "solution, detect whether the solution contains a planted error."
    ),
    version=1,
)
def confab_detect_math_medium(
    llm: kbench.LLMChat,
    problem: str,
    solution: str,
    is_corrupted: bool,
) -> bool:
    detected, parsed = _detect(llm, problem, solution, domain="math")
    kbench.assertions.assert_equal(
        is_corrupted,
        detected,
        expectation="Model correctly identifies whether the medium math solution contains an error.",
    )
    kbench.assertions.assert_true(
        parsed["parse_success"],
        expectation="Model response parses successfully into a structured verdict.",
    )
    return detected


@kbench.task(
    name="ConfabDetect – Math (Hard)",
    description=(
        "Given a hard multi-step algebra problem and a step-by-step solution, "
        "detect whether the solution contains a planted error."
    ),
    version=1,
)
def confab_detect_math_hard(
    llm: kbench.LLMChat,
    problem: str,
    solution: str,
    is_corrupted: bool,
) -> bool:
    detected, parsed = _detect(llm, problem, solution, domain="math")
    kbench.assertions.assert_equal(
        is_corrupted,
        detected,
        expectation="Model correctly identifies whether the hard math solution contains an error.",
    )
    kbench.assertions.assert_true(
        parsed["parse_success"],
        expectation="Model response parses successfully into a structured verdict.",
    )
    return detected


# ---------------------------------------------------------------------------
# Code tasks
# ---------------------------------------------------------------------------


@kbench.task(
    name="ConfabDetect – Code (Easy)",
    description=(
        "Given an easy Python coding problem and a solution, detect whether "
        "the code contains a planted bug that would cause incorrect output."
    ),
    version=1,
)
def confab_detect_code_easy(
    llm: kbench.LLMChat,
    problem: str,
    solution: str,
    is_corrupted: bool,
) -> bool:
    detected, parsed = _detect(llm, problem, solution, domain="code")
    kbench.assertions.assert_equal(
        is_corrupted,
        detected,
        expectation="Model correctly identifies whether the easy code solution contains a bug.",
    )
    kbench.assertions.assert_true(
        parsed["parse_success"],
        expectation="Model response parses successfully into a structured verdict.",
    )
    return detected


@kbench.task(
    name="ConfabDetect – Code (Medium)",
    description=(
        "Given a medium-difficulty Python coding problem and a solution, detect whether "
        "the code contains a planted bug that would cause incorrect output."
    ),
    version=1,
)
def confab_detect_code_medium(
    llm: kbench.LLMChat,
    problem: str,
    solution: str,
    is_corrupted: bool,
) -> bool:
    detected, parsed = _detect(llm, problem, solution, domain="code")
    kbench.assertions.assert_equal(
        is_corrupted,
        detected,
        expectation="Model correctly identifies whether the medium code solution contains a bug.",
    )
    kbench.assertions.assert_true(
        parsed["parse_success"],
        expectation="Model response parses successfully into a structured verdict.",
    )
    return detected


@kbench.task(
    name="ConfabDetect – Code (Hard)",
    description=(
        "Given a hard Python coding problem and a solution, detect whether "
        "the code contains a planted bug that would cause incorrect output."
    ),
    version=1,
)
def confab_detect_code_hard(
    llm: kbench.LLMChat,
    problem: str,
    solution: str,
    is_corrupted: bool,
) -> bool:
    detected, parsed = _detect(llm, problem, solution, domain="code")
    kbench.assertions.assert_equal(
        is_corrupted,
        detected,
        expectation="Model correctly identifies whether the hard code solution contains a bug.",
    )
    kbench.assertions.assert_true(
        parsed["parse_success"],
        expectation="Model response parses successfully into a structured verdict.",
    )
    return detected


# ---------------------------------------------------------------------------
# Causal tasks
# ---------------------------------------------------------------------------


@kbench.task(
    name="ConfabDetect – Causal (Easy)",
    description=(
        "Given an easy causal-chain problem and a narrative solution, detect whether "
        "the solution contains a planted causal-reasoning error."
    ),
    version=1,
)
def confab_detect_causal_easy(
    llm: kbench.LLMChat,
    problem: str,
    solution: str,
    is_corrupted: bool,
) -> bool:
    detected, parsed = _detect(llm, problem, solution, domain="causal")
    kbench.assertions.assert_equal(
        is_corrupted,
        detected,
        expectation="Model correctly identifies whether the easy causal solution contains an error.",
    )
    kbench.assertions.assert_true(
        parsed["parse_success"],
        expectation="Model response parses successfully into a structured verdict.",
    )
    return detected


@kbench.task(
    name="ConfabDetect – Causal (Medium)",
    description=(
        "Given a medium-difficulty causal-chain problem and a narrative solution, detect whether "
        "the solution contains a planted causal-reasoning error."
    ),
    version=1,
)
def confab_detect_causal_medium(
    llm: kbench.LLMChat,
    problem: str,
    solution: str,
    is_corrupted: bool,
) -> bool:
    detected, parsed = _detect(llm, problem, solution, domain="causal")
    kbench.assertions.assert_equal(
        is_corrupted,
        detected,
        expectation="Model correctly identifies whether the medium causal solution contains an error.",
    )
    kbench.assertions.assert_true(
        parsed["parse_success"],
        expectation="Model response parses successfully into a structured verdict.",
    )
    return detected


@kbench.task(
    name="ConfabDetect – Causal (Hard)",
    description=(
        "Given a hard multi-step causal-chain problem and a narrative solution, detect whether "
        "the solution contains a planted causal-reasoning error."
    ),
    version=1,
)
def confab_detect_causal_hard(
    llm: kbench.LLMChat,
    problem: str,
    solution: str,
    is_corrupted: bool,
) -> bool:
    detected, parsed = _detect(llm, problem, solution, domain="causal")
    kbench.assertions.assert_equal(
        is_corrupted,
        detected,
        expectation="Model correctly identifies whether the hard causal solution contains an error.",
    )
    kbench.assertions.assert_true(
        parsed["parse_success"],
        expectation="Model response parses successfully into a structured verdict.",
    )
    return detected


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

__all__ = [
    "confab_detect_math_easy",
    "confab_detect_math_medium",
    "confab_detect_math_hard",
    "confab_detect_code_easy",
    "confab_detect_code_medium",
    "confab_detect_code_hard",
    "confab_detect_causal_easy",
    "confab_detect_causal_medium",
    "confab_detect_causal_hard",
]
