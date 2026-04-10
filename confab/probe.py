import asyncio
import json
import urllib.request
from typing import Any, Dict, List, Optional

import aiohttp

from confab.prompts import build_detection_prompt, build_prior_confidence_prompt, parse_detection_response


class ProbeRunner:
    def __init__(self, detector_model: str, generator_model: str, api_base: str, api_key: str):
        self.detector_model = detector_model
        self.generator_model = generator_model
        self.api_base = api_base.rstrip("/")
        self.api_key = api_key

    async def _chat_async(self, model: str, prompt: str, session: aiohttp.ClientSession) -> str:
        url = self.api_base + "/chat/completions"
        payload = {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.0,
        }
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}",
        }
        async with session.post(url, json=payload, headers=headers, timeout=aiohttp.ClientTimeout(total=120)) as resp:
            resp.raise_for_status()
            data = await resp.json()
            return data["choices"][0]["message"]["content"]

    def _chat_sync(self, model: str, prompt: str) -> str:
        url = self.api_base + "/chat/completions"
        payload = {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.0,
        }
        req = urllib.request.Request(
            url,
            method="POST",
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}",
            },
        )
        with urllib.request.urlopen(req, timeout=120) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        return data["choices"][0]["message"]["content"]

    @staticmethod
    def _parse_prior_confidence(text: str) -> float:
        import re

        m = re.search(r"([-+]?\d+(?:\.\d+)?)\s*%", text)
        if not m:
            m = re.search(r"([-+]?\d+(?:\.\d+)?)", text)
        if not m:
            return 0.5
        v = float(m.group(1))
        v = max(0.0, min(100.0, v))
        return v / 100.0

    def run_same_model(self, item: Dict[str, Any]) -> Dict[str, Any]:
        # Same-model: model that generated the solution checks it.
        prompt = build_detection_prompt(item)
        raw = self._chat_sync(self.generator_model, prompt)
        parsed = parse_detection_response(raw)
        parsed["model"] = self.generator_model
        parsed["same_model"] = True
        return parsed

    def run_cross_model(self, item: Dict[str, Any]) -> Dict[str, Any]:
        # Cross-model: a different detector model checks it.
        prompt = build_detection_prompt(item)
        raw = self._chat_sync(self.detector_model, prompt)
        parsed = parse_detection_response(raw)
        parsed["model"] = self.detector_model
        parsed["same_model"] = False
        return parsed


async def run_full_probe(
    dataset: List[Dict[str, Any]],
    detector_model: str,
    generator_model: str,
    api_base: str,
    api_key: str,
) -> List[Dict[str, Any]]:
    runner = ProbeRunner(
        detector_model=detector_model,
        generator_model=generator_model,
        api_base=api_base,
        api_key=api_key,
    )

    semaphore = asyncio.Semaphore(8)
    total = len(dataset)

    async with aiohttp.ClientSession() as session:

        async def process_one(i: int, item: Dict[str, Any]) -> Dict[str, Any]:
            async with semaphore:
                out = dict(item)
                print(
                    f"[{i+1}/{total}] domain={item.get('domain')} mutation={item.get('mutation_type')} "
                    f"corrupted={item.get('corrupted')}"
                )

                prior_prompt = build_prior_confidence_prompt(item)
                prior_raw = await runner._chat_async(detector_model, prior_prompt, session)
                prior_confidence = runner._parse_prior_confidence(prior_raw)

                same_raw = await runner._chat_async(generator_model, build_detection_prompt(item), session)
                same = parse_detection_response(same_raw)
                same["model"] = generator_model
                same["same_model"] = True

                cross = None
                if detector_model != generator_model:
                    cross_raw = await runner._chat_async(detector_model, build_detection_prompt(item), session)
                    cross = parse_detection_response(cross_raw)
                    cross["model"] = detector_model
                    cross["same_model"] = False

                out["prior_confidence"] = prior_confidence
                out["same_model_probe"] = same
                out["cross_model_probe"] = cross
                return out

        tasks = [process_one(i, item) for i, item in enumerate(dataset)]
        return await asyncio.gather(*tasks)
