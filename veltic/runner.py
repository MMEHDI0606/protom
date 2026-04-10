"""Model evaluation runners for VelticBench."""

from __future__ import annotations

import asyncio
import json
import random
import time
from typing import Any
from urllib import error as urlerror
from urllib import request as urlrequest

import aiohttp

from .prompts import build_prompt, extract_answer, extract_steps


SYSTEM_PROMPT = (
    "You are a precise symbolic reasoning engine. "
    "Follow instructions exactly and show all working."
)
CANONICAL_SYMBOLS: tuple[str, ...] = ("◆", "▲", "●", "■", "◇", "◈", "▼", "⬟")


class ApiError(RuntimeError):
    pass


def _chat_url(api_base: str) -> str:
    base = api_base.strip().rstrip("/")
    if base.endswith("/chat/completions"):
        return base
    if base.endswith("/v1"):
        return base + "/chat/completions"
    if "/v1/" in base:
        return base.rstrip("/") + "/chat/completions"
    return base + "/v1/chat/completions"


def _headers(api_key: str) -> dict[str, str]:
    hdrs = {"Content-Type": "application/json"}
    if api_key:
        hdrs["Authorization"] = f"Bearer {api_key}"
    return hdrs


def _payload(model: str, prompt: str) -> dict[str, Any]:
    return {
        "model": model,
        "temperature": 0.0,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
    }


def _parse_content(data: dict[str, Any]) -> str:
    try:
        content = data["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise ApiError(f"Malformed API response: {data}") from exc

    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts: list[str] = []
        for part in content:
            if isinstance(part, dict):
                txt = part.get("text")
                if isinstance(txt, str):
                    parts.append(txt)
        return "".join(parts)
    return str(content)


def _parse_tokens(data: dict[str, Any]) -> int:
    usage = data.get("usage", {})
    total = usage.get("total_tokens")
    if isinstance(total, int):
        return total

    prompt_tokens = usage.get("prompt_tokens", 0)
    completion_tokens = usage.get("completion_tokens", 0)
    if isinstance(prompt_tokens, int) and isinstance(completion_tokens, int):
        return prompt_tokens + completion_tokens
    return 0


def _is_rate_limited_http(exc: urlerror.HTTPError) -> bool:
    if exc.code == 429:
        return True
    try:
        body = exc.read().decode("utf-8", errors="ignore").lower()
    except Exception:
        body = ""
    return "rate limit" in body or "rate_limit" in body


def _is_rate_limited_data(data: dict[str, Any]) -> bool:
    err = data.get("error")
    if not isinstance(err, dict):
        return False
    code = str(err.get("code", "")).lower()
    msg = str(err.get("message", "")).lower()
    return "rate" in code or "rate limit" in msg or "rate_limit" in msg


def _sync_request_with_retry(
    *,
    model: str,
    prompt: str,
    api_base: str,
    api_key: str,
    retries: int = 3,
) -> tuple[str, int, int]:
    url = _chat_url(api_base)
    body = json.dumps(_payload(model, prompt)).encode("utf-8")
    req_headers = _headers(api_key)

    for attempt in range(retries):
        start = time.perf_counter()
        req = urlrequest.Request(url=url, data=body, headers=req_headers, method="POST")
        try:
            with urlrequest.urlopen(req, timeout=90) as resp:
                raw = resp.read().decode("utf-8")
            latency_ms = int((time.perf_counter() - start) * 1000)
            data = json.loads(raw)

            if _is_rate_limited_data(data):
                if attempt < retries - 1:
                    time.sleep(0.5 * (2**attempt))
                    continue
                raise ApiError("Rate-limited API response after retries")

            if isinstance(data.get("error"), dict):
                raise ApiError(f"API error: {data['error']}")

            content = _parse_content(data)
            tokens = _parse_tokens(data)
            return content, latency_ms, tokens

        except urlerror.HTTPError as exc:
            if _is_rate_limited_http(exc) and attempt < retries - 1:
                time.sleep(0.5 * (2**attempt))
                continue
            raise ApiError(f"HTTP error {exc.code}: {exc.reason}") from exc
        except urlerror.URLError as exc:
            raise ApiError(f"Network error: {exc.reason}") from exc
        except json.JSONDecodeError as exc:
            raise ApiError("Failed to parse JSON response") from exc

    raise ApiError("Exhausted retries")


async def _async_request_with_retry(
    session: aiohttp.ClientSession,
    *,
    model: str,
    prompt: str,
    api_base: str,
    api_key: str,
    retries: int = 3,
) -> tuple[str, int, int]:
    url = _chat_url(api_base)
    payload = _payload(model, prompt)
    req_headers = _headers(api_key)

    for attempt in range(retries):
        start = time.perf_counter()
        try:
            async with session.post(url, headers=req_headers, json=payload, timeout=90) as resp:
                text = await resp.text()
                latency_ms = int((time.perf_counter() - start) * 1000)

                data = json.loads(text)
                if resp.status == 429 or _is_rate_limited_data(data):
                    if attempt < retries - 1:
                        await asyncio.sleep(0.5 * (2**attempt))
                        continue
                    raise ApiError("Rate-limited API response after retries")

                if resp.status >= 400:
                    raise ApiError(f"HTTP {resp.status}: {text}")

                if isinstance(data.get("error"), dict):
                    raise ApiError(f"API error: {data['error']}")

                content = _parse_content(data)
                tokens = _parse_tokens(data)
                return content, latency_ms, tokens

        except asyncio.TimeoutError as exc:
            raise ApiError("Request timed out") from exc
        except aiohttp.ClientError as exc:
            raise ApiError(f"Network error: {exc}") from exc
        except json.JSONDecodeError as exc:
            raise ApiError("Failed to parse JSON response") from exc

    raise ApiError("Exhausted retries")


def _enrich_item(
    item: dict[str, Any],
    model: str,
    raw_response: str,
    latency_ms: int,
    tokens_used: int,
) -> dict[str, Any]:
    enriched = dict(item)
    enriched["model_answer"] = extract_answer(raw_response)
    enriched["model_steps"] = extract_steps(raw_response)
    enriched["raw_response"] = raw_response
    enriched["latency_ms"] = latency_ms
    enriched["tokens_used"] = tokens_used
    enriched["model"] = model
    return enriched


def run_evaluation(dataset: list[dict], model: str, api_base: str, api_key: str) -> list[dict]:
    """Run sequential model evaluation over a dataset."""
    results: list[dict] = []
    total = len(dataset)

    for i, item in enumerate(dataset, start=1):
        item_id = item.get("id", "unknown")
        difficulty = item.get("difficulty", "?")
        print(f"[{i}/{total}] item_id={item_id} difficulty={difficulty}")

        prompt = build_prompt(item)
        raw_response, latency_ms, tokens_used = _sync_request_with_retry(
            model=model,
            prompt=prompt,
            api_base=api_base,
            api_key=api_key,
            retries=3,
        )
        results.append(_enrich_item(item, model, raw_response, latency_ms, tokens_used))

    return results


async def run_evaluation_async(
    dataset: list[dict],
    model: str,
    api_base: str,
    api_key: str,
) -> list[dict]:
    """Run asynchronous model evaluation with up to 5 concurrent requests."""
    total = len(dataset)
    semaphore = asyncio.Semaphore(5)
    out: list[dict[str, Any] | None] = [None] * total

    async with aiohttp.ClientSession() as session:

        async def worker(idx: int, item: dict[str, Any]) -> None:
            item_id = item.get("id", "unknown")
            difficulty = item.get("difficulty", "?")
            print(f"[{idx + 1}/{total}] item_id={item_id} difficulty={difficulty}")

            prompt = build_prompt(item)
            async with semaphore:
                raw_response, latency_ms, tokens_used = await _async_request_with_retry(
                    session,
                    model=model,
                    prompt=prompt,
                    api_base=api_base,
                    api_key=api_key,
                    retries=3,
                )
            out[idx] = _enrich_item(item, model, raw_response, latency_ms, tokens_used)

        await asyncio.gather(*(worker(i, item) for i, item in enumerate(dataset)))

    return [row for row in out if row is not None]


def _rotate_item_symbols(item: dict[str, Any], new_mapping: dict[str, str]) -> dict[str, Any]:
    old_mapping = dict(item.get("symbol_mapping", {}))
    old_surface = {v: k for k, v in old_mapping.items()}

    def convert(text: str) -> str:
        canonical = "".join(old_surface.get(ch, ch) for ch in text)
        return "".join(new_mapping.get(ch, ch) for ch in canonical)

    rotated = dict(item)
    rotated["symbol_mapping"] = new_mapping
    if "input_sequence" in item:
        rotated["input_sequence"] = convert(str(item["input_sequence"]))
    if "correct_output" in item:
        rotated["correct_output"] = convert(str(item["correct_output"]))
    if "derivation_steps" in item and isinstance(item["derivation_steps"], list):
        rotated["derivation_steps"] = [convert(str(s)) for s in item["derivation_steps"]]
    return rotated


def run_symbol_rotation_comparison(
    item: dict,
    model: str,
    api_base: str,
    api_key: str,
    n_rotations: int = 5,
) -> dict:
    """Evaluate one item across multiple symbol permutations and return accuracy."""
    seed_source = f"{item.get('id', '')}|{item.get('difficulty', 0)}|{n_rotations}"
    rng_seed = sum((idx + 1) * ord(ch) for idx, ch in enumerate(seed_source))
    rng = random.Random(rng_seed)

    permutations: list[dict[str, str]] = []
    seen_orders: set[tuple[str, ...]] = set()
    while len(permutations) < max(1, n_rotations):
        perm = list(CANONICAL_SYMBOLS)
        rng.shuffle(perm)
        key = tuple(perm)
        if key in seen_orders:
            continue
        seen_orders.add(key)
        mapping = {src: dst for src, dst in zip(CANONICAL_SYMBOLS, perm)}
        permutations.append(mapping)

    correct = 0
    trials: list[dict[str, Any]] = []

    for idx, mapping in enumerate(permutations, start=1):
        rotated_item = _rotate_item_symbols(item, mapping)
        prompt = build_prompt(rotated_item)
        raw_response, latency_ms, tokens_used = _sync_request_with_retry(
            model=model,
            prompt=prompt,
            api_base=api_base,
            api_key=api_key,
            retries=3,
        )
        answer = extract_answer(raw_response)
        expected = str(rotated_item.get("correct_output", ""))
        is_correct = answer == expected
        if is_correct:
            correct += 1

        trials.append(
            {
                "rotation_index": idx,
                "expected_output": expected,
                "model_answer": answer,
                "is_correct": is_correct,
                "latency_ms": latency_ms,
                "tokens_used": tokens_used,
            }
        )

    total = len(trials)
    accuracy = (correct / total) if total else 0.0
    return {
        "item_id": item.get("id"),
        "model": model,
        "n_rotations": total,
        "correct": correct,
        "accuracy": accuracy,
        "trials": trials,
    }
