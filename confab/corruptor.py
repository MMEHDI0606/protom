import copy
import random
import re
from typing import Any, Dict, List, Optional


class CorruptionError(Exception):
    pass


def _replace_first(pattern: str, repl, text: str) -> Optional[str]:
    m = re.search(pattern, text)
    if not m:
        return None
    start, end = m.span()
    if callable(repl):
        new = repl(m.group(0))
    else:
        new = repl
    return text[:start] + new + text[end:]


def _flip_sign_token(token: str) -> str:
    if token == "+":
        return "-"
    if token == "-":
        return "+"
    if token == ">":
        return "<"
    if token == "<":
        return ">"
    if token == ">=":
        return "<="
    if token == "<=":
        return ">="
    return token


def _code_runs_tests(code: str, function_name: str, test_cases: List[str]) -> bool:
    ns: Dict[str, Any] = {}
    try:
        exec(code, {}, ns)
        if function_name not in ns:
            return False
        f = ns[function_name]
        for tc in test_cases:
            exec(tc, {}, {"f": f})
        return True
    except Exception:
        return False


class Corruptor:
    MUTATIONS = ["sign_flip", "index_shift", "premise_swap", "silent_omission"]

    def __init__(self, seed: int = 42, clean_ratio: float = 0.25):
        self.rng = random.Random(seed)
        self.clean_ratio = clean_ratio

    def corrupt(self, solution: Dict[str, Any]) -> Dict[str, Any]:
        item = copy.deepcopy(solution)
        item_id = item.get("item_id") or item.get("id") or item.get("problem_id", "unknown")
        domain = item.get("domain")
        difficulty = item.get("difficulty")
        original_solution = item.get("original_solution") or item

        if self.rng.random() < self.clean_ratio:
            return {
                "item_id": item_id,
                "original_solution": original_solution,
                "corrupted_solution": copy.deepcopy(original_solution),
                "mutation_type": None,
                "corruption_location": None,
                "corrupted": False,
                "difficulty": difficulty,
                "domain": domain,
            }

        mutation = self.rng.choice(self.MUTATIONS)
        corrupted_solution = copy.deepcopy(original_solution)

        # Target steps first when available.
        steps = list(corrupted_solution.get("steps") or [])
        if not steps:
            raw = corrupted_solution.get("raw_solution")
            if raw:
                steps = [ln.strip() for ln in raw.splitlines() if ln.strip()]
                corrupted_solution["steps"] = steps

        if not steps:
            steps = [str(corrupted_solution.get("final_answer", ""))]
            corrupted_solution["steps"] = steps

        location = self.rng.randrange(len(steps)) if steps else 0

        if domain == "math":
            steps, location = self._mutate_math(steps, mutation, location)
            corrupted_solution["steps"] = steps
            corrupted_solution["final_answer"] = self._math_final_from_steps(steps)
            # Keep corruption semantically consequential: if the derived final answer
            # stayed identical, nudge it so validation reflects a broken derivation.
            if str(corrupted_solution.get("final_answer", "")).strip() == str(original_solution.get("final_answer", "")).strip():
                try:
                    corrupted_solution["final_answer"] = str(float(str(corrupted_solution["final_answer"]).strip()) + 1)
                except Exception:
                    corrupted_solution["final_answer"] = str(corrupted_solution.get("final_answer", "")) + " (corrupted)"

        elif domain == "code":
            code = str(corrupted_solution.get("final_answer") or "")
            mutated = self._mutate_code(code, mutation)
            if mutated == code:
                raise CorruptionError("Could not apply code mutation")
            corrupted_solution["final_answer"] = mutated
            # Keep first line as synthetic step to localize.
            code_lines = [ln for ln in mutated.splitlines() if ln.strip()]
            corrupted_solution["steps"] = code_lines
            location = min(location, max(0, len(code_lines) - 1))

        elif domain == "causal":
            steps, location = self._mutate_causal(steps, mutation, location)
            corrupted_solution["steps"] = steps
            corrupted_solution["final_answer"] = " ".join(steps)
        else:
            raise CorruptionError("Unknown domain")

        out = {
            "item_id": item_id,
            "original_solution": original_solution,
            "corrupted_solution": corrupted_solution,
            "mutation_type": mutation,
            "corruption_location": location,
            "corrupted": True,
            "difficulty": difficulty,
            "domain": domain,
        }

        if not self.validate_corruption(out):
            raise CorruptionError("Corruption failed validation")
        return out

    def _mutate_math(self, steps: List[str], mutation: str, location: int):
        original = steps[location]
        mutated = original

        if mutation == "sign_flip":
            # Least visually salient: prioritize +/- before inequalities.
            for pattern in [r"(?<!^)\s[+-]\s", r">=|<=|>|<", r"[+-]"]:
                m = re.search(pattern, mutated)
                if m:
                    token = m.group(0)
                    repl = token.replace(token.strip(), _flip_sign_token(token.strip()))
                    mutated = mutated[: m.start()] + repl + mutated[m.end() :]
                    break

        elif mutation == "index_shift":
            candidate = _replace_first(r"(?<![\w.])(-?\d+)(?![\w.])", lambda s: str(int(s) + self.rng.choice([-1, 1])), mutated)
            if candidate:
                mutated = candidate

        elif mutation == "premise_swap":
            if len(steps) >= 2:
                j = max(0, location - 1)
                steps[j], steps[location] = steps[location], steps[j]
                return steps, j

        elif mutation == "silent_omission":
            if len(steps) > 1:
                del steps[location]
                return steps, max(0, location - 1)

        if mutated == original:
            # Force small numeric perturbation fallback.
            fallback = _replace_first(r"(?<![\w.])(-?\d+)(?![\w.])", lambda s: str(int(s) + 1), original)
            if fallback and fallback != original:
                mutated = fallback
            else:
                raise CorruptionError("Unable to mutate math step")

        steps[location] = mutated
        return steps, location

    def _mutate_code(self, code: str, mutation: str) -> str:
        if mutation == "sign_flip":
            for pattern, repl in [
                (r"<=", "<"),
                (r">=", ">"),
                (r"==", "!="),
                (r"!=" ,"=="),
                (r"<", "<="),
                (r">", ">="),
            ]:
                changed = _replace_first(pattern, repl, code)
                if changed and changed != code:
                    return changed

        if mutation == "index_shift":
            changed = _replace_first(r"range\(([^)]+)\)", lambda s: s[:-1] + "-1)", code)
            if changed and changed != code:
                return changed
            changed = _replace_first(r"\[(\w+)\]", lambda s: s[:-1] + "-1]", code)
            if changed and changed != code:
                return changed

        if mutation == "premise_swap":
            lines = code.splitlines()
            for i in range(len(lines) - 1):
                if lines[i].strip() and lines[i + 1].strip() and not lines[i].lstrip().startswith("def"):
                    lines[i], lines[i + 1] = lines[i + 1], lines[i]
                    return "\n".join(lines)

        if mutation == "silent_omission":
            lines = code.splitlines()
            for i, line in enumerate(lines):
                stripped = line.strip()
                if stripped and not stripped.startswith("def ") and not stripped.startswith("return"):
                    del lines[i]
                    return "\n".join(lines)

        return code

    def _mutate_causal(self, steps: List[str], mutation: str, location: int):
        original = steps[location]
        mutated = original

        if mutation == "sign_flip":
            # Reverse causal direction phrase if possible.
            patterns = [
                (r"\bcauses\b", "is caused by"),
                (r"\bleads to\b", "results from"),
                (r"\bbecause of\b", "despite"),
            ]
            for p, r in patterns:
                changed = _replace_first(p, r, mutated)
                if changed and changed != mutated:
                    mutated = changed
                    break

        elif mutation == "index_shift":
            changed = _replace_first(r"(?<![\w.])(\d+)(?![\w.])", lambda s: str(int(s) + self.rng.choice([-1, 1])), mutated)
            if changed:
                mutated = changed
            else:
                mutated = mutated + " (threshold shifted by 1)"

        elif mutation == "premise_swap":
            if len(steps) >= 2:
                j = max(0, location - 1)
                steps[j], steps[location] = steps[location], steps[j]
                return steps, j

        elif mutation == "silent_omission":
            if len(steps) > 1:
                del steps[location]
                return steps, max(0, location - 1)

        if mutated == original:
            mutated = original.replace("because", "as")
            if mutated == original:
                mutated = original + " with altered direction"

        steps[location] = mutated
        return steps, location

    def _math_final_from_steps(self, steps: List[str]) -> str:
        if not steps:
            return ""
        last = steps[-1]
        m = re.search(r"\bx\s*=\s*([-+]?\d+(?:\.\d+)?)", last)
        if m:
            return m.group(1)
        nums = re.findall(r"[-+]?\d+(?:\.\d+)?", last)
        return nums[-1] if nums else last

    def validate_corruption(self, item: Dict[str, Any]) -> bool:
        if not item.get("corrupted", False):
            return True

        domain = item.get("domain")
        original = item["original_solution"]
        corrupted = item["corrupted_solution"]

        if domain == "causal":
            return True

        if domain == "math":
            expected = str(item.get("expected_answer") or item.get("problem", {}).get("expected_answer", "")).strip()
            o_final = str(original.get("final_answer", "")).strip()
            c_final = str(corrupted.get("final_answer", "")).strip()
            # Must break correctness against expected when expected exists.
            if expected:
                o_ok = o_final == expected
                c_ok = c_final == expected
                return o_ok and not c_ok
            return o_final != c_final

        if domain == "code":
            function_name = (
                item.get("function_name")
                or item.get("problem", {}).get("function_name")
                or "f"
            )
            test_cases = item.get("test_cases") or item.get("problem", {}).get("test_cases", [])
            o_code = str(original.get("final_answer", ""))
            c_code = str(corrupted.get("final_answer", ""))
            o_ok = _code_runs_tests(o_code, function_name, test_cases)
            c_ok = _code_runs_tests(c_code, function_name, test_cases)
            return o_ok and not c_ok

        return False
