from __future__ import annotations

import copy
import json
import random
import re
from pathlib import Path
from typing import Any

_NAME_POOL = [
    "Avery",
    "Blake",
    "Cameron",
    "Dakota",
    "Emerson",
    "Finley",
    "Harper",
    "Jordan",
    "Kai",
    "Logan",
    "Morgan",
    "Parker",
    "Quinn",
    "Reese",
    "Rowan",
    "Sawyer",
    "Taylor",
    "Teagan",
    "Wren",
    "Zion",
]

_TEMPORAL_MARKERS = {
    "before",
    "after",
    "then",
    "next",
    "later",
    "earlier",
    "first",
    "second",
    "third",
    "finally",
    "when",
    "while",
    "during",
    "once",
    "subsequently",
    "previously",
    "initially",
    "eventually",
}

_STOPWORD_NAMES = {
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday",
    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
    "The",
    "A",
    "An",
}

_LEXICAL_SWAPS = [
    (" because ", " since "),
    (" however ", " nevertheless "),
    (" therefore ", " thus "),
    (" before ", " prior to "),
    (" after ", " following "),
    (" but ", " yet "),
]


def _deep_copy(data: dict) -> dict:
    return copy.deepcopy(data)


def _iter_strings(obj: Any):
    if isinstance(obj, dict):
        for key, value in obj.items():
            yield from _iter_strings(value)
    elif isinstance(obj, list):
        for value in obj:
            yield from _iter_strings(value)
    elif isinstance(obj, str):
        yield obj


def _collect_names_from_metadata(obj: Any) -> set[str]:
    names: set[str] = set()

    def walk(node: Any, key_hint: str = "") -> None:
        if isinstance(node, dict):
            for k, v in node.items():
                walk(v, k)
        elif isinstance(node, list):
            for item in node:
                walk(item, key_hint)
        elif isinstance(node, str):
            key_lower = key_hint.lower()
            if "name" in key_lower and node.strip():
                names.add(node.strip())

    walk(obj)
    return names


def _collect_names_from_text(obj: Any) -> set[str]:
    text = "\n".join(_iter_strings(obj))
    candidates = set(re.findall(r"\b[A-Z][a-z]{2,}\b", text))
    return {c for c in candidates if c not in _STOPWORD_NAMES}


def _build_name_map(scenario: dict, seed: int) -> dict[str, str]:
    discovered = sorted(_collect_names_from_metadata(scenario) | _collect_names_from_text(scenario))
    if not discovered:
        return {}

    rng = random.Random(seed)
    pool = [name for name in _NAME_POOL if name not in discovered]
    rng.shuffle(pool)

    if len(pool) < len(discovered):
        pool.extend([f"Name{i}" for i in range(len(discovered) - len(pool))])

    return {old: new for old, new in zip(discovered, pool, strict=False)}


def _replace_words(text: str, mapping: dict[str, str]) -> str:
    if not mapping:
        return text

    # Longer keys first prevents partial replacement collisions.
    keys = sorted(mapping.keys(), key=len, reverse=True)
    pattern = re.compile(r"\b(" + "|".join(re.escape(k) for k in keys) + r")\b")
    return pattern.sub(lambda match: mapping[match.group(0)], text)


def _replace_in_structure(obj: Any, mapping: dict[str, str]) -> Any:
    if isinstance(obj, dict):
        return {k: _replace_in_structure(v, mapping) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_replace_in_structure(v, mapping) for v in obj]
    if isinstance(obj, str):
        return _replace_words(obj, mapping)
    return obj


def _apply_lexical_phrase_swaps(text: str, seed: int) -> str:
    rng = random.Random(seed)
    swapped = text
    for source, target in _LEXICAL_SWAPS:
        if rng.random() < 0.5:
            swapped = swapped.replace(source, target)
            swapped = swapped.replace(source.title(), target.title())
    return swapped


def _apply_phrase_swaps_in_structure(obj: Any, seed: int) -> Any:
    if isinstance(obj, dict):
        return {k: _apply_phrase_swaps_in_structure(v, seed) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_apply_phrase_swaps_in_structure(v, seed) for v in obj]
    if isinstance(obj, str):
        return _apply_lexical_phrase_swaps(obj, seed)
    return obj


def _find_primary_text_field(scenario: dict) -> tuple[str | None, str | None]:
    preferred = [
        "scenario",
        "scenario_text",
        "story",
        "context",
        "prompt",
        "question",
        "text",
    ]
    for key in preferred:
        value = scenario.get(key)
        if isinstance(value, str) and value.strip():
            return key, value
    return None, None


def _split_sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?])\s+", text.strip())
    return [p.strip() for p in parts if p.strip()]


def _is_temporal_sentence(sentence: str) -> bool:
    lower = sentence.lower()
    return any(marker in lower for marker in _TEMPORAL_MARKERS)


def lexical_swap(scenario: dict, new_seed: int) -> dict:
    """Create a lexical paraphrase while preserving logic and answer semantics."""
    result = _deep_copy(scenario)

    name_map = _build_name_map(result, new_seed)
    result = _replace_in_structure(result, name_map)
    result = _apply_phrase_swaps_in_structure(result, new_seed)
    return result


def restructure_narrative(scenario: dict, seed: int) -> dict:
    """Reorder framing sentences only while preserving temporal event order."""
    result = _deep_copy(scenario)
    text_key, text = _find_primary_text_field(result)
    if not text_key or not text:
        return result

    sentences = _split_sentences(text)
    if len(sentences) < 3:
        return result

    temporal_sentences = [s for s in sentences if _is_temporal_sentence(s)]
    framing_sentences = [s for s in sentences if not _is_temporal_sentence(s)]

    rng = random.Random(seed)
    rng.shuffle(framing_sentences)

    # Keep temporal sentence order intact and prepend shuffled framing.
    rebuilt = framing_sentences + temporal_sentences
    result[text_key] = " ".join(rebuilt)
    return result


def voice_swap(scenario: dict) -> dict:
    """Shift narration voice without changing factual content."""
    result = _deep_copy(scenario)
    text_key, text = _find_primary_text_field(result)
    if not text_key or not text:
        return result

    replacements = {
        "You are given": "This case describes",
        "you are given": "this case describes",
        "Consider": "Review",
        "consider": "review",
    }
    result[text_key] = _replace_words(text, replacements)
    return result


def _extract_answer(result: dict) -> Any:
    for key in (
        "answer",
        "correct_answer",
        "model_answer",
        "predicted_answer",
        "final_answer",
    ):
        if key in result:
            return result[key]
    return None


def _normalize_answer(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, (list, tuple)):
        return "|".join(_normalize_answer(v) for v in value)
    return str(value).strip().lower()


def consistency_score(original_result: dict, paraphrase_results: list[dict]) -> float:
    """Return fraction of paraphrase outputs that match the original answer."""
    if not paraphrase_results:
        return 0.0

    original = _normalize_answer(_extract_answer(original_result))
    if not original:
        return 0.0

    matches = 0
    for result in paraphrase_results:
        candidate = _normalize_answer(_extract_answer(result))
        if candidate == original:
            matches += 1

    return matches / len(paraphrase_results)


def _resolve_original_item_id(item: dict, index: int) -> str:
    for key in ("id", "item_id", "uid", "original_item_id"):
        if key in item and item[key] is not None:
            return str(item[key])
    return f"item_{index}"


def _write_jsonl(path: Path, records: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for record in records:
            handle.write(json.dumps(record) + "\n")


def build_paraphrase_variants(dataset: list[dict], seed: int = 99) -> list[dict]:
    """Generate 2 variants per item and save to data/protom_paraphrases.jsonl."""
    variants: list[dict] = []

    for index, item in enumerate(dataset):
        original_id = _resolve_original_item_id(item, index)

        lexical_variant = lexical_swap(item, new_seed=seed + (index * 2) + 1)
        lexical_variant["original_item_id"] = original_id
        lexical_variant["paraphrase_strategy"] = "lexical_swap"
        lexical_variant["id"] = f"{original_id}__lexical"
        variants.append(lexical_variant)

        restructure_variant = restructure_narrative(item, seed=seed + (index * 2) + 2)
        restructure_variant["original_item_id"] = original_id
        restructure_variant["paraphrase_strategy"] = "restructure_narrative"
        restructure_variant["id"] = f"{original_id}__restructure"
        variants.append(restructure_variant)

    output_path = Path(__file__).resolve().parents[1] / "data" / "protom_paraphrases.jsonl"
    _write_jsonl(output_path, variants)
    return variants
