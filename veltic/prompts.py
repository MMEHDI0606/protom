"""Prompt construction and response parsing for VelticBench."""

from __future__ import annotations

from dataclasses import dataclass
import re


CANONICAL_SYMBOLS: tuple[str, ...] = ("◆", "▲", "●", "■", "◇", "◈", "▼", "⬟")
RULE_PRIORITY: tuple[str, ...] = ("R1", "R4", "R2", "R5", "R3")


@dataclass(frozen=True)
class _App:
    rule: str
    before: str
    after: str


def _replace_span(sequence: str, start: int, length: int, replacement: str) -> str:
    return sequence[:start] + replacement + sequence[start + length :]


def _apply_rule_once(sequence: str, rule: str) -> str | None:
    if rule == "R1":
        idx = sequence.find("◆◆")
        if idx >= 0:
            return _replace_span(sequence, idx, 2, "▲")
        return None

    if rule == "R2":
        idx = sequence.find("▲●")
        if idx >= 0:
            return _replace_span(sequence, idx, 2, "■")
        return None

    if rule == "R3":
        idx = sequence.find("■◇")
        if idx >= 0:
            return _replace_span(sequence, idx, 2, "◆▲")
        return None

    if rule == "R4":
        if sequence.startswith("●●"):
            return "◇" + sequence[2:]
        return None

    if rule == "R5":
        idx = sequence.find("◇▲")
        if idx >= 0:
            return _replace_span(sequence, idx, 2, "◆◆●")
        return None

    return None


def _next_app(sequence: str) -> _App | None:
    for rule in RULE_PRIORITY:
        out = _apply_rule_once(sequence, rule)
        if out is not None:
            return _App(rule=rule, before=sequence, after=out)
    return None


def _solve_with_trace(sequence: str, max_steps: int = 256) -> tuple[str, list[_App]]:
    current = sequence
    apps: list[_App] = []
    for _ in range(max_steps):
        app = _next_app(current)
        if app is None:
            return current, apps
        apps.append(app)
        current = app.after
    raise RuntimeError("Exceeded max_steps while solving sequence")


def _reverse_sites(sequence: str) -> list[tuple[str, int]]:
    sites: list[tuple[str, int]] = []

    for i, ch in enumerate(sequence):
        if ch == "▲":
            sites.append(("B1", i))
        if ch == "■":
            sites.append(("B2", i))

    start = 0
    while True:
        idx = sequence.find("◆▲", start)
        if idx < 0:
            break
        sites.append(("B3", idx))
        start = idx + 1

    if sequence.startswith("◇"):
        sites.append(("B4", 0))

    start = 0
    while True:
        idx = sequence.find("◆◆●", start)
        if idx < 0:
            break
        sites.append(("B5", idx))
        start = idx + 1

    return sites


def _apply_reverse(sequence: str, reverse_rule: str, idx: int) -> str:
    if reverse_rule == "B1":
        return _replace_span(sequence, idx, 1, "◆◆")
    if reverse_rule == "B2":
        return _replace_span(sequence, idx, 1, "▲●")
    if reverse_rule == "B3":
        return _replace_span(sequence, idx, 2, "■◇")
    if reverse_rule == "B4":
        return "●●" + sequence[1:]
    if reverse_rule == "B5":
        return _replace_span(sequence, idx, 3, "◇▲")
    raise ValueError(f"Unknown reverse rule: {reverse_rule}")


def _find_examples(depth: int, count: int, avoid_input: str) -> list[str]:
    targets: tuple[str, ...] = ("▲", "■", "◇", "◆▲", "⬟▲", "▼■")
    examples: list[str] = []
    seen: set[str] = set()

    if depth <= 0:
        return ["◆◆", "●●"][:count]

    stack: list[tuple[str, int]] = []
    for target in targets:
        stack.append((target, 0))

    while stack and len(examples) < count:
        seq, d = stack.pop(0)
        if d == depth:
            if seq == avoid_input or seq in seen:
                continue
            final, trace = _solve_with_trace(seq)
            if len(trace) == depth and final:
                seen.add(seq)
                examples.append(seq)
            continue

        for rev_rule, idx in _reverse_sites(seq):
            nxt = _apply_reverse(seq, rev_rule, idx)
            if len(nxt) > 24:
                continue
            stack.append((nxt, d + 1))

    if len(examples) < count:
        fallback = ("◆◆", "●●", "▲●", "■◇")
        for seq in fallback:
            if seq != avoid_input and seq not in seen:
                examples.append(seq)
                seen.add(seq)
            if len(examples) >= count:
                break

    return examples[:count]


def _rotate_text(text: str, mapping: dict[str, str]) -> str:
    return "".join(mapping.get(ch, ch) for ch in text)


def _rule_block(mapping: dict[str, str]) -> str:
    s1 = mapping.get("◆", "◆")
    s2 = mapping.get("▲", "▲")
    s3 = mapping.get("●", "●")
    s4 = mapping.get("■", "■")
    s5 = mapping.get("◇", "◇")

    lines = [
        "Rule Statement Block:",
        f"1) R1: Replace the leftmost [{s1}{s1}] with [{s2}].",
        f"2) R2: Replace the leftmost [{s2}{s3}] with [{s4}].",
        f"3) R3: Replace the leftmost [{s4}{s5}] with [{s1}{s2}].",
        f"4) R4: If the sequence starts with [{s3}{s3}], replace that leading pair with [{s5}].",
        f"5) R5: Replace the leftmost [{s5}{s2}] with [{s1}{s1}{s3}].",
        "6) R6: Keep applying rules using priority order R1, R4, R2, R5, R3 until no rule applies. That final sequence is the answer.",
    ]
    return "\n".join(lines)


def _format_example(index: int, canonical_input: str, mapping: dict[str, str]) -> str:
    final, trace = _solve_with_trace(canonical_input)
    mapped_input = _rotate_text(canonical_input, mapping)
    mapped_final = _rotate_text(final, mapping)

    lines = [f"Worked Example {index}", f"Input: [{mapped_input}]"]
    for i, app in enumerate(trace, start=1):
        before = _rotate_text(app.before, mapping)
        after = _rotate_text(app.after, mapping)
        lines.append(f"Step {i}: Apply {app.rule} — [{before}] → [{after}]")
    lines.append(f"Output: [{mapped_final}]")
    return "\n".join(lines)


def build_prompt(item: dict) -> str:
    """Build the Veltic in-context teaching prompt for one dataset item."""
    mapping = dict(item.get("symbol_mapping", {}))
    difficulty = int(item.get("difficulty", 1))
    test_input = str(item.get("input_sequence", ""))

    ex_depth = max(1, difficulty - 2)
    canonical_test_input = test_input
    if mapping:
        inverse_mapping = {v: k for k, v in mapping.items()}
        canonical_test_input = "".join(inverse_mapping.get(ch, ch) for ch in test_input)

    example_inputs = _find_examples(depth=ex_depth, count=2, avoid_input=canonical_test_input)

    sections = [
        "You must solve symbolic rewrite tasks exactly.",
        _rule_block(mapping),
        "",
        _format_example(1, example_inputs[0], mapping),
        "",
        _format_example(2, example_inputs[1], mapping),
        "",
        "Test Item",
        f"Input: [{test_input}]",
        "Solve by listing each intermediate step with the rule ID used.",
        "Use the exact format: Step k: Apply Rn — [before] → [after]",
        "Then provide the final extraction line exactly as:",
        "ANSWER: [final sequence]",
    ]
    return "\n".join(sections)


def extract_answer(response: str) -> str | None:
    """Extract final answer from a model response line like: ANSWER: [ ... ]."""
    if not response:
        return None

    match = re.search(r"(?im)^\s*ANSWER\s*:\s*(.+?)\s*$", response)
    if not match:
        return None

    value = match.group(1).strip()
    bracketed = re.match(r"^\[(.*)\]$", value)
    if bracketed:
        value = bracketed.group(1).strip()
    return value or None


def extract_steps(response: str) -> list[str]:
    """Extract model-stated intermediate sequence states from step lines."""
    if not response:
        return []

    extracted: list[str] = []
    for line in response.splitlines():
        if not re.search(r"(?i)^\s*step\s+\d+\s*:", line):
            continue

        arrow_match = re.search(r"(?:->|→)\s*\[?([^\]\n]+)\]?\s*$", line)
        if arrow_match:
            extracted.append(arrow_match.group(1).strip())
            continue

        bracket_match = re.search(r"\[([^\]]+)\]\s*$", line)
        if bracket_match:
            extracted.append(bracket_match.group(1).strip())

    return extracted
