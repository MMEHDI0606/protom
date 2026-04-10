"""Tests for the Veltic generator module."""

from __future__ import annotations

from veltic.generator import (
    apply_rules,
    build_dataset,
    generate_item,
    rotate_symbols,
    solve,
)


def _to_canonical(sequence: str, mapping: dict[str, str]) -> str:
    inverse = {v: k for k, v in mapping.items()}
    return "".join(inverse.get(ch, ch) for ch in sequence)


def test_derivation_engine_r1() -> None:
    """R1 should collapse the leftmost ◆◆ into ▲."""
    output, steps = apply_rules("◆◆")
    assert steps[0] == "▲"
    assert output == "▲"


def test_derivation_engine_priority() -> None:
    """When R1 and R2 are both possible, R1 must fire first."""
    _, steps = apply_rules("◆◆●")
    assert steps[0] == "▲●"


def test_symbol_rotation_preserves_structure() -> None:
    """Rotating symbols should preserve canonical derivation depth."""
    item = generate_item(difficulty=5, seed=123)
    rotated = rotate_symbols(item, seed=987)

    canonical_input = item["input_sequence"]
    rotated_back = _to_canonical(rotated["input_sequence"], rotated["symbol_mapping"])

    d1 = solve(canonical_input, max_steps=64)["depth"]
    d2 = solve(rotated_back, max_steps=64)["depth"]
    assert d1 == d2


def test_dead_end_detection() -> None:
    """Trap items should contain exactly one tempting wrong first move."""
    rows = build_dataset(n_per_difficulty=10, seed=99)
    trap_rows = [r for r in rows if r["difficulty"] in (5, 7) and r.get("has_trap")]
    assert trap_rows
    for row in trap_rows:
        assert row.get("tempting_wrong_moves") == 1


def test_build_dataset_size() -> None:
    """build_dataset(10) should return 30 items."""
    rows = build_dataset(n_per_difficulty=10, seed=7)
    assert len(rows) == 30
