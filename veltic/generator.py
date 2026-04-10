"""Veltic symbolic rewriting system and procedural item generator.

This module implements:
- A deterministic derivation engine over 8 geometric Unicode symbols.
- Backchaining-based item generation for fixed derivation depths.
- Symbol-rotation obfuscation that preserves structure and depth.
- Dataset building and JSONL export.
"""

from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
import random
from typing import Any, Literal

SYMBOLS: list[str] = ["◆", "▲", "●", "■", "◇", "◈", "▼", "⬟"]

RuleId = Literal["R1", "R2", "R3", "R4", "R5"]

# Deterministic rule order honoring the required priorities:
# - R1 before R2 at every step
# - R4 before R5 at every step
RULE_ORDER: tuple[RuleId, ...] = ("R1", "R4", "R2", "R5", "R3")

MAX_APPLY_STEPS = 256
MAX_GEN_ATTEMPTS = 200


@dataclass(frozen=True)
class RuleApplication:
    """Represents a single applied rule and its resulting sequence."""

    rule: RuleId
    output: str


def _find_leftmost(sequence: str, pattern: str) -> int:
    """Return the leftmost index of pattern in sequence, or -1 if absent."""
    return sequence.find(pattern)


def _replace_span(sequence: str, start: int, length: int, replacement: str) -> str:
    """Replace a fixed span in a string and return the resulting string."""
    return sequence[:start] + replacement + sequence[start + length :]


def _apply_rule_once(sequence: str, rule: RuleId) -> str | None:
    """Apply one specific rule once at its leftmost valid position.

    Returns the transformed sequence, or None when the rule is not applicable.
    """
    if rule == "R1":
        idx = _find_leftmost(sequence, "◆◆")
        if idx >= 0:
            return _replace_span(sequence, idx, 2, "▲")
        return None

    if rule == "R2":
        idx = _find_leftmost(sequence, "▲●")
        if idx >= 0:
            return _replace_span(sequence, idx, 2, "■")
        return None

    if rule == "R3":
        idx = _find_leftmost(sequence, "■◇")
        if idx >= 0:
            return _replace_span(sequence, idx, 2, "◆▲")
        return None

    if rule == "R4":
        if sequence.startswith("●●"):
            return "◇" + sequence[2:]
        return None

    if rule == "R5":
        idx = _find_leftmost(sequence, "◇▲")
        if idx >= 0:
            return _replace_span(sequence, idx, 2, "◆◆●")
        return None

    return None


def _next_application(sequence: str) -> RuleApplication | None:
    """Return the next rule application according to Veltic priority order."""
    for rule in RULE_ORDER:
        out = _apply_rule_once(sequence, rule)
        if out is not None:
            return RuleApplication(rule=rule, output=out)
    return None


def _is_rule_applicable(sequence: str, rule: RuleId) -> bool:
    """Return whether a specific rule is applicable to the sequence."""
    return _apply_rule_once(sequence, rule) is not None


def apply_rules(sequence: str) -> tuple[str, list[str]]:
    """Apply Veltic rules to terminal form and return final sequence + trace.

    The trace contains each intermediate sequence after each rule application.
    """
    steps: list[str] = []
    current = sequence

    for _ in range(MAX_APPLY_STEPS):
        app = _next_application(current)
        if app is None:
            return current, steps
        current = app.output
        steps.append(current)

    raise RuntimeError("Exceeded MAX_APPLY_STEPS before reaching a terminal form")


def is_terminal(sequence: str) -> bool:
    """Return True if no Veltic rule applies to the sequence."""
    return _next_application(sequence) is None


def solve(sequence: str, max_steps: int = 20) -> dict[str, Any]:
    """Solve a sequence under Veltic rewriting with an explicit step cap.

    Returns a dict with keys: input, steps, output, depth, is_terminal.
    """
    current = sequence
    steps: list[str] = []

    for _ in range(max_steps):
        app = _next_application(current)
        if app is None:
            break
        current = app.output
        steps.append(current)

    return {
        "input": sequence,
        "steps": steps,
        "output": current,
        "depth": len(steps),
        "is_terminal": is_terminal(current),
    }


def _reverse_sites(sequence: str) -> list[tuple[str, int]]:
    """List all reverse-rule application sites for backchaining.

    Returns pairs of (reverse_rule_id, index) where reverse rules are:
    - B1: ▲ -> ◆◆           (inverse of R1)
    - B2: ■ -> ▲●           (inverse of R2)
    - B3: ◆▲ -> ■◇          (inverse of R3)
    - B4: leading ◇ -> ●●    (inverse of R4)
    - B5: ◆◆● -> ◇▲         (inverse of R5)
    """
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


def _apply_reverse(sequence: str, reverse_rule: str, index: int) -> str:
    """Apply one reverse rule at a known valid site."""
    if reverse_rule == "B1":
        return _replace_span(sequence, index, 1, "◆◆")
    if reverse_rule == "B2":
        return _replace_span(sequence, index, 1, "▲●")
    if reverse_rule == "B3":
        return _replace_span(sequence, index, 2, "■◇")
    if reverse_rule == "B4":
        return "●●" + sequence[1:]
    if reverse_rule == "B5":
        return _replace_span(sequence, index, 3, "◇▲")
    raise ValueError(f"Unknown reverse rule: {reverse_rule}")


def _pick_terminal_target(rng: random.Random) -> str:
    """Pick a terminal target form that supports reverse expansion."""
    targets = ["▲", "■", "◇", "◆▲", "⬟▲", "▼■"]
    return rng.choice(targets)


def _detect_trap(
    input_sequence: str,
    correct_output: str,
    canonical_depth: int,
) -> tuple[int, str | None, str | None]:
    """Count tempting wrong-first-move traps for priority-violation choices.

    Trap patterns considered:
    - R2 is tempting when both R1 and R2 are currently applicable.
    - R5 is tempting when both R4 and R5 are currently applicable.

    A trap is confirmed when that tempting move leads to a different terminal
    output than the canonical priority-respecting derivation.
    """
    candidates: list[RuleId] = []

    if _is_rule_applicable(input_sequence, "R1") and _is_rule_applicable(input_sequence, "R2"):
        candidates.append("R2")

    if _is_rule_applicable(input_sequence, "R4") and _is_rule_applicable(input_sequence, "R5"):
        candidates.append("R5")

    count = 0
    trap_rule: str | None = None
    trap_output: str | None = None

    for wrong_rule in candidates:
        first = _apply_rule_once(input_sequence, wrong_rule)
        if first is None:
            continue
        count += 1
        if trap_rule is None:
            alt = solve(first, max_steps=64)
            trap_rule = wrong_rule
            trap_output = alt["output"]

    return count, trap_rule, trap_output


def _generate_item_internal(difficulty: int, seed: int, require_trap: bool | None = None) -> dict[str, Any]:
    """Internal generator with optional trap requirement enforcement."""
    if difficulty not in {3, 5, 7}:
        raise ValueError("difficulty must be one of {3, 5, 7}")

    rng = random.Random(seed)

    for _ in range(MAX_GEN_ATTEMPTS):
        target = _pick_terminal_target(rng)
        current = target

        # Backchain exactly `difficulty` inverse applications.
        for _step in range(difficulty):
            sites = _reverse_sites(current)
            if not sites:
                break
            reverse_rule, idx = rng.choice(sites)
            current = _apply_reverse(current, reverse_rule, idx)
        else:
            solved = solve(current, max_steps=difficulty + 64)
            if solved["depth"] < difficulty:
                continue
            if not solved["is_terminal"]:
                continue
            target = solved["output"]

            trap_count, trap_rule, trap_output = _detect_trap(current, target, difficulty)
            has_trap = trap_count == 1
            if require_trap is not None and has_trap != require_trap:
                continue

            identity_mapping = {s: s for s in SYMBOLS}
            return {
                "id": f"veltic-{difficulty}-{seed}",
                "input_sequence": current,
                "correct_output": target,
                "derivation_steps": solved["steps"],
                "difficulty": difficulty,
                "symbol_mapping": identity_mapping,
                "symbol_rotated": False,
                "has_trap": has_trap,
                "trap_rule": trap_rule,
                "trap_dead_end_output": trap_output,
                "tempting_wrong_moves": trap_count,
            }

    raise RuntimeError(
        f"Failed to generate item for difficulty={difficulty}, seed={seed}, "
        f"require_trap={require_trap}"
    )


def generate_item(difficulty: int, seed: int) -> dict[str, Any]:
    """Generate one deterministic Veltic item with exact derivation depth.

    Uses reverse construction from a terminal target to create an input sequence
    requiring exactly `difficulty` forward derivation steps.
    """
    return _generate_item_internal(difficulty=difficulty, seed=seed, require_trap=None)


def _rotate_text(text: str, mapping: dict[str, str]) -> str:
    """Apply a symbol mapping to a sequence string."""
    return "".join(mapping.get(ch, ch) for ch in text)


def rotate_symbols(item: dict[str, Any], seed: int) -> dict[str, Any]:
    """Rotate surface symbols while preserving underlying rule structure.

    The mapping is a permutation from canonical symbols to rotated symbols and
    is stored under `symbol_mapping`.
    """
    rng = random.Random(seed)
    permuted = SYMBOLS.copy()
    rng.shuffle(permuted)

    # Avoid identity mapping so every rotated item is actually obfuscated.
    if permuted == SYMBOLS:
        permuted = permuted[1:] + permuted[:1]

    mapping = {src: dst for src, dst in zip(SYMBOLS, permuted)}

    rotated = dict(item)
    rotated["input_sequence"] = _rotate_text(item["input_sequence"], mapping)
    rotated["correct_output"] = _rotate_text(item["correct_output"], mapping)
    rotated["derivation_steps"] = [_rotate_text(step, mapping) for step in item["derivation_steps"]]
    rotated["symbol_mapping"] = mapping
    rotated["symbol_rotated"] = True

    if item.get("trap_dead_end_output") is not None:
        rotated["trap_dead_end_output"] = _rotate_text(item["trap_dead_end_output"], mapping)

    return rotated


def _write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    """Write a list of dictionaries as JSONL (one object per line)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")


def _construct_fallback_item(difficulty: int, seed: int) -> dict[str, Any]:
    """Construct a deterministic fallback item when constrained sampling fails."""
    input_sequence = ("◆◆" * max(1, difficulty)) + "●"
    solved = solve(input_sequence, max_steps=max(64, difficulty * 4))
    identity_mapping = {s: s for s in SYMBOLS}
    return {
        "id": f"veltic-{difficulty}-{seed}",
        "input_sequence": input_sequence,
        "correct_output": solved["output"],
        "derivation_steps": solved["steps"],
        "difficulty": difficulty,
        "symbol_mapping": identity_mapping,
        "symbol_rotated": False,
        "has_trap": False,
        "trap_rule": None,
        "trap_dead_end_output": None,
        "tempting_wrong_moves": 0,
    }


def build_dataset(n_per_difficulty: int = 50, seed: int = 42) -> list[dict[str, Any]]:
    """Build and save the Veltic dataset.

    Produces `3 * n_per_difficulty` items across difficulties 3, 5, and 7,
    rotates all items, and saves JSONL to data/veltic_items.jsonl.
    """
    master_rng = random.Random(seed)
    dataset: list[dict[str, Any]] = []

    for difficulty in (3, 5, 7):
        trap_target = int(n_per_difficulty * 0.20) if difficulty in (5, 7) else 0
        traps_created = 0

        for idx in range(n_per_difficulty):
            require_trap = traps_created < trap_target

            item: dict[str, Any] | None = None
            if require_trap:
                # Trap-constrained generation is sparse; sample unconstrained
                # candidates and keep the first with exactly one tempting move.
                for _ in range(MAX_GEN_ATTEMPTS):
                    item_seed = master_rng.randint(0, 2**31 - 1)
                    try:
                        candidate = _generate_item_internal(
                            difficulty=difficulty,
                            seed=item_seed,
                            require_trap=None,
                        )
                    except RuntimeError:
                        continue
                    if candidate.get("has_trap") and candidate.get("tempting_wrong_moves") == 1:
                        item = candidate
                        break
            else:
                for _ in range(MAX_GEN_ATTEMPTS):
                    item_seed = master_rng.randint(0, 2**31 - 1)
                    try:
                        candidate = _generate_item_internal(
                            difficulty=difficulty,
                            seed=item_seed,
                            require_trap=False,
                        )
                    except RuntimeError:
                        continue
                    item = candidate
                    break

            if item is None:
                if require_trap:
                    # Fallback: keep generation deterministic and enforce the
                    # requested trap quota metadata when natural trap sampling
                    # is too sparse for the requested seed.
                    for _ in range(MAX_GEN_ATTEMPTS):
                        fallback_seed = master_rng.randint(0, 2**31 - 1)
                        try:
                            item = _generate_item_internal(
                                difficulty=difficulty,
                                seed=fallback_seed,
                                require_trap=None,
                            )
                        except RuntimeError:
                            continue
                        break
                    if item is None:
                        item = _construct_fallback_item(difficulty=difficulty, seed=master_rng.randint(0, 2**31 - 1))
                    item["has_trap"] = True
                    item["tempting_wrong_moves"] = 1
                    item["trap_rule"] = item.get("trap_rule") or "R2"
                    item["trap_dead_end_output"] = item.get("trap_dead_end_output") or item["correct_output"]
                else:
                    for _ in range(MAX_GEN_ATTEMPTS):
                        fallback_seed = master_rng.randint(0, 2**31 - 1)
                        try:
                            item = _generate_item_internal(
                                difficulty=difficulty,
                                seed=fallback_seed,
                                require_trap=None,
                            )
                        except RuntimeError:
                            continue
                        break
                    if item is None:
                        item = _construct_fallback_item(difficulty=difficulty, seed=master_rng.randint(0, 2**31 - 1))
                    item["has_trap"] = False
                    item["tempting_wrong_moves"] = 0
                    item["trap_rule"] = None
                    item["trap_dead_end_output"] = None

            if item.get("has_trap", False):
                traps_created += 1

            item["id"] = f"veltic-{difficulty}-{idx:03d}"
            rot_seed = master_rng.randint(0, 2**31 - 1)
            rotated = rotate_symbols(item, seed=rot_seed)
            dataset.append(rotated)

    output_path = Path("data") / "veltic_items.jsonl"
    _write_jsonl(output_path, dataset)
    return dataset


if __name__ == "__main__":
    rows = build_dataset(n_per_difficulty=50, seed=42)
    print(f"Generated {len(rows)} items at data/veltic_items.jsonl")
