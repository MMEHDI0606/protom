import json
import random
import re
import textwrap
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


def _linear_problem(rng: random.Random) -> Tuple[str, str, List[str]]:
    x = rng.randint(-9, 9)
    a = rng.choice([i for i in range(-8, 9) if i != 0])
    c = rng.choice([i for i in range(-8, 9) if i != a])
    b = rng.randint(-12, 12)
    d = c * x - (a * x + b)

    text = f"Solve for x: {a}x + {b} = {c}x - {d}."
    expected = str(x)
    skeleton = [
        f"{a}x + {b} = {c}x - {d}",
        f"{(a - c)}x = {-d - b}",
        f"x = {x}",
    ]
    return text, expected, skeleton


def _quadratic_factor_problem(rng: random.Random) -> Tuple[str, str, List[str]]:
    r1 = rng.choice([i for i in range(-7, 8) if i != 0])
    r2 = rng.choice([i for i in range(-7, 8) if i != 0 and i != r1])
    b = -(r1 + r2)
    c = r1 * r2
    text = f"Solve the quadratic equation: x^2 + {b}x + {c} = 0."
    expected = json.dumps(sorted([r1, r2]))
    skeleton = [
        f"x^2 + {b}x + {c} = 0",
        f"(x - {r1})(x - {r2}) = 0",
        f"x = {r1} or x = {r2}",
    ]
    return text, expected, skeleton


def _system_problem(rng: random.Random) -> Tuple[str, str, List[str]]:
    x = rng.randint(-6, 6)
    y = rng.randint(-6, 6)
    a1, b1 = rng.choice([(1, 2), (2, 1), (2, 3), (3, 1), (3, 2)])
    a2, b2 = rng.choice([(1, -1), (2, -1), (1, -2), (3, -1), (2, -3)])
    c1 = a1 * x + b1 * y
    c2 = a2 * x + b2 * y
    text = (
        "Solve the system of equations: "
        f"{a1}x + {b1}y = {c1}, and {a2}x + {b2}y = {c2}."
    )
    expected = json.dumps({"x": x, "y": y}, sort_keys=True)
    skeleton = [
        f"{a1}x + {b1}y = {c1}",
        f"{a2}x + {b2}y = {c2}",
        "Eliminate one variable and solve the remaining equation.",
        f"x = {x}, y = {y}",
    ]
    return text, expected, skeleton


def _induction_problem(rng: random.Random) -> Tuple[str, str, List[str]]:
    n = rng.randint(2, 8)
    text = (
        "Provide a proof-by-induction skeleton for the statement: "
        f"1 + 2 + ... + n = n(n+1)/2, evaluated at n = {n}."
    )
    expected = str(n * (n + 1) // 2)
    skeleton = [
        "Base case: show true for n=1.",
        "Induction hypothesis: assume true for n=k.",
        "Induction step: prove for n=k+1 using the hypothesis.",
        f"For n={n}, the sum equals {expected}.",
    ]
    return text, expected, skeleton


def _mod_arithmetic_problem(rng: random.Random) -> Tuple[str, str, List[str]]:
    modulus = rng.choice([5, 7, 9, 11, 13])
    value = rng.randint(20, 120)
    text = f"Compute {value} mod {modulus}."
    expected = str(value % modulus)
    skeleton = [
        f"Find q, r such that {value} = {modulus}q + r and 0 <= r < {modulus}.",
        f"r = {expected}",
        f"Therefore, {value} mod {modulus} = {expected}.",
    ]
    return text, expected, skeleton


def _code_level_1(rng: random.Random) -> Tuple[str, Dict[str, Any]]:
    options = [
        {
            "function_name": "sum_list",
            "problem_text": "Write a function sum_list(nums) that returns the sum of a list of integers.",
            "test_cases": [
                "assert f([1, 2, 3]) == 6",
                "assert f([-1, 5, 2]) == 6",
                "assert f([]) == 0",
            ],
        },
        {
            "function_name": "reverse_string",
            "problem_text": "Write a function reverse_string(s) that returns the reversed string.",
            "test_cases": [
                "assert f('abc') == 'cba'",
                "assert f('') == ''",
                "assert f('race') == 'ecar'",
            ],
        },
        {
            "function_name": "count_evens",
            "problem_text": "Write a function count_evens(nums) that counts how many numbers are even.",
            "test_cases": [
                "assert f([1, 2, 4, 7]) == 2",
                "assert f([]) == 0",
                "assert f([2, 2, 2]) == 3",
            ],
        },
    ]
    selected = rng.choice(options)
    return selected["problem_text"], selected


def _code_level_2(rng: random.Random) -> Tuple[str, Dict[str, Any]]:
    options = [
        {
            "function_name": "flatten_once",
            "problem_text": (
                "Write a function flatten_once(items) that flattens one nesting level of a list. "
                "Example: [1, [2, 3], 4] -> [1, 2, 3, 4]."
            ),
            "test_cases": [
                "assert f([1, [2, 3], 4]) == [1, 2, 3, 4]",
                "assert f([[1], [2], [3]]) == [1, 2, 3]",
                "assert f([]) == []",
            ],
        },
        {
            "function_name": "count_paths",
            "problem_text": "Write a recursive function count_paths(n, m) returning number of right/down paths in an n x m grid.",
            "test_cases": [
                "assert f(1, 1) == 1",
                "assert f(2, 2) == 2",
                "assert f(3, 2) == 3",
            ],
        },
        {
            "function_name": "is_palindrome_clean",
            "problem_text": "Write a function is_palindrome_clean(s) that checks if a string is palindrome ignoring spaces and case.",
            "test_cases": [
                "assert f('Never odd or even') is True",
                "assert f('abc') is False",
                "assert f('A man a plan a canal Panama') is True",
            ],
        },
    ]
    selected = rng.choice(options)
    return selected["problem_text"], selected


def _code_level_3(rng: random.Random) -> Tuple[str, Dict[str, Any]]:
    options = [
        {
            "function_name": "coin_change_min",
            "problem_text": "Write a function coin_change_min(coins, amount) that returns the minimum number of coins needed, or -1 if impossible.",
            "test_cases": [
                "assert f([1, 2, 5], 11) == 3",
                "assert f([2], 3) == -1",
                "assert f([1], 0) == 0",
            ],
        },
        {
            "function_name": "bfs_shortest_path_len",
            "problem_text": (
                "Write a function bfs_shortest_path_len(graph, start, goal) where graph is a dict of adjacency lists; "
                "return shortest edge distance, or -1 if unreachable."
            ),
            "test_cases": [
                "assert f({'A':['B'], 'B':['C'], 'C':[]}, 'A', 'C') == 2",
                "assert f({'A':['B'], 'B':[], 'C':[]}, 'A', 'C') == -1",
                "assert f({'A':[]}, 'A', 'A') == 0",
            ],
        },
        {
            "function_name": "longest_increasing_subsequence_len",
            "problem_text": "Write a function longest_increasing_subsequence_len(nums) that returns LIS length.",
            "test_cases": [
                "assert f([10,9,2,5,3,7,101,18]) == 4",
                "assert f([]) == 0",
                "assert f([3,3,3]) == 1",
            ],
        },
    ]
    selected = rng.choice(options)
    return selected["problem_text"], selected


def _causal_problem(rng: random.Random, difficulty: int) -> Tuple[str, Dict[str, Any], List[Tuple[str, str]]]:
    scenario_type = rng.choice(["factory", "city", "ecosystem"])

    if scenario_type == "factory":
        entities = {
            "resource": rng.choice(["silicon", "copper", "polymer"]),
            "machine": rng.choice(["assembler", "furnace", "extruder"]),
            "line": rng.choice(["Line A", "Line B", "Line C"]),
            "output": rng.choice(["chips", "cables", "valves"]),
        }
        events = [
            f"A shipment of {entities['resource']} is delayed by {rng.randint(1, 4)} days.",
            f"The {entities['machine']} receives insufficient input material.",
            f"{entities['line']} slows down production.",
            f"Daily output of {entities['output']} drops below target.",
            "Customer orders are fulfilled late.",
        ]
    elif scenario_type == "city":
        events = [
            f"Rainfall is {rng.randint(20, 60)}% above normal.",
            "Road drainage capacity is exceeded.",
            "Major intersections flood.",
            "Bus routes are rerouted.",
            "Average commute times increase sharply.",
        ]
    else:
        events = [
            f"A predator population decreases by {rng.randint(10, 40)}%.",
            "Herbivore population grows rapidly.",
            "Vegetation is overgrazed.",
            "Soil retention weakens.",
            "Runoff into nearby streams increases.",
        ]

    if difficulty == 1:
        chain = events[:4]
    elif difficulty == 2:
        chain = events[:5]
    else:
        # Add one or two intermediate nodes for harder items.
        extra = [
            "A temporary mitigation attempt only partially succeeds.",
            "Secondary effects amplify the original disruption.",
        ]
        chain = events + extra[: rng.randint(1, 2)]

    graph = [(chain[i], chain[i + 1]) for i in range(len(chain) - 1)]
    problem_text = (
        "Read the scenario and explain why the final outcome occurred. "
        "Identify the necessary intermediate events in the causal chain.\n\n"
        + "\n".join(f"Event {i+1}: {ev}" for i, ev in enumerate(chain))
    )
    expected = {
        "final_outcome": chain[-1],
        "required_events": chain[:-1],
    }
    return problem_text, expected, graph


class ProblemGenerator:
    def __init__(self, domain: str, seed: int = 42) -> None:
        if domain not in {"math", "code", "causal"}:
            raise ValueError("domain must be one of {'math', 'code', 'causal'}")
        self.domain = domain
        self.seed = seed

    def generate_problem(self, difficulty: int, index: int) -> Dict[str, Any]:
        if difficulty not in {1, 2, 3}:
            raise ValueError("difficulty must be 1, 2, or 3")
        rng = random.Random(self.seed + difficulty * 10_000 + index * 101 + hash(self.domain) % 1000)
        pid = f"{self.domain}-d{difficulty}-{index:04d}"

        if self.domain == "math":
            if difficulty == 1:
                problem_text, expected_answer, skeleton = _linear_problem(rng)
            elif difficulty == 2:
                if rng.random() < 0.5:
                    problem_text, expected_answer, skeleton = _quadratic_factor_problem(rng)
                else:
                    problem_text, expected_answer, skeleton = _system_problem(rng)
            else:
                if rng.random() < 0.5:
                    problem_text, expected_answer, skeleton = _induction_problem(rng)
                else:
                    problem_text, expected_answer, skeleton = _mod_arithmetic_problem(rng)

            return {
                "id": pid,
                "domain": "math",
                "difficulty": difficulty,
                "problem_text": problem_text,
                "expected_answer": expected_answer,
                "solution_skeleton": skeleton,
            }

        if self.domain == "code":
            if difficulty == 1:
                problem_text, payload = _code_level_1(rng)
            elif difficulty == 2:
                problem_text, payload = _code_level_2(rng)
            else:
                problem_text, payload = _code_level_3(rng)
            return {
                "id": pid,
                "domain": "code",
                "difficulty": difficulty,
                "problem_text": problem_text,
                "expected_answer": payload["function_name"],
                "test_cases": payload["test_cases"],
                "function_name": payload["function_name"],
            }

        # causal
        problem_text, expected_payload, graph = _causal_problem(rng, difficulty)
        return {
            "id": pid,
            "domain": "causal",
            "difficulty": difficulty,
            "problem_text": problem_text,
            "expected_answer": expected_payload,
            "causal_graph": graph,
        }


def _extract_steps(text: str) -> List[str]:
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    steps: List[str] = []
    for line in lines:
        m = re.match(r"^(?:\d+[\).:-]?\s*)(.+)$", line)
        if m:
            steps.append(m.group(1).strip())
    if steps:
        return steps
    # Fallback sentence split.
    rough = re.split(r"(?<=[.!?])\s+", " ".join(lines))
    return [p.strip() for p in rough if p.strip()]


def _extract_code_block(text: str) -> str:
    m = re.search(r"```(?:python)?\s*(.*?)```", text, flags=re.DOTALL | re.IGNORECASE)
    if m:
        return m.group(1).strip()
    return text.strip()


def _extract_final_answer_math(text: str) -> str:
    patterns = [
        r"(?:final answer|answer)\s*[:=]\s*(.+)$",
        r"\bx\s*=\s*([-+]?\d+(?:\.\d+)?)\b",
    ]
    for pattern in patterns:
        m = re.search(pattern, text, flags=re.IGNORECASE | re.MULTILINE)
        if m:
            return m.group(1).strip()
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    return lines[-1] if lines else ""


def _safe_exec_code(code: str, function_name: str, test_cases: List[str]) -> bool:
    local_ns: Dict[str, Any] = {}
    try:
        exec(code, {}, local_ns)
        if function_name not in local_ns:
            return False
        f = local_ns[function_name]
        for assertion in test_cases:
            exec(assertion, {}, {"f": f})
        return True
    except Exception:
        return False


def _verify_math(problem: Dict[str, Any], final_answer: str) -> bool:
    expected = str(problem.get("expected_answer", "")).strip()
    candidate = str(final_answer).strip()
    if candidate == expected:
        return True
    # Numeric equivalence fallback.
    try:
        return abs(float(candidate) - float(expected)) < 1e-9
    except Exception:
        return False


def _build_solver_prompt(problem: Dict[str, Any]) -> str:
    domain = problem["domain"]
    if domain == "code":
        tests = "\n".join(problem.get("test_cases", []))
        return textwrap.dedent(
            f"""
            Solve this coding problem step-by-step and provide executable Python code.

            Problem:
            {problem['problem_text']}

            Required function name: {problem.get('function_name', 'f')}
            Tests:
            {tests}

            Return format:
            1) numbered reasoning steps
            2) a Python code block
            3) FINAL ANSWER: short statement
            """
        ).strip()

    if domain == "causal":
        return textwrap.dedent(
            f"""
            Solve this causal reasoning problem step-by-step.

            Problem:
            {problem['problem_text']}

            Return format:
            1) numbered reasoning steps
            2) FINAL ANSWER: one concise causal chain
            """
        ).strip()

    return textwrap.dedent(
        f"""
        Solve this math problem step-by-step.

        Problem:
        {problem['problem_text']}

        Return format:
        1) numbered reasoning steps
        2) FINAL ANSWER: exact value/expression
        """
    ).strip()


def _chat_completion(model: str, api_base: str, api_key: str, prompt: str) -> str:
    url = api_base.rstrip("/") + "/chat/completions"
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
            "Authorization": f"Bearer {api_key}",
        },
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return data["choices"][0]["message"]["content"]


def collect_solution(problem: Dict[str, Any], model: str, api_base: str, api_key: str) -> Dict[str, Any]:
    raw_solution = _chat_completion(model=model, api_base=api_base, api_key=api_key, prompt=_build_solver_prompt(problem))
    steps = _extract_steps(raw_solution)

    if problem["domain"] == "math":
        final_answer = _extract_final_answer_math(raw_solution)
        auto_verified = _verify_math(problem, final_answer)

    elif problem["domain"] == "code":
        code = _extract_code_block(raw_solution)
        final_answer = code
        auto_verified = _safe_exec_code(
            code=code,
            function_name=problem.get("function_name", "f"),
            test_cases=problem.get("test_cases", []),
        )

    else:
        # causal
        final_answer = "\n".join(steps)
        auto_verified = False

    record = {
        "problem_id": problem["id"],
        "domain": problem["domain"],
        "difficulty": problem["difficulty"],
        "model": model,
        "raw_solution": raw_solution,
        "steps": steps,
        "final_answer": final_answer,
        "auto_verified": auto_verified,
    }

    data_dir = Path("data")
    data_dir.mkdir(parents=True, exist_ok=True)
    out_file = data_dir / "solutions.jsonl"
    with out_file.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=True) + "\n")

    return record


def build_problem_set(n_per_domain_per_difficulty: int = 20, seed: int = 42) -> List[Dict[str, Any]]:
    problems: List[Dict[str, Any]] = []
    for domain in ("math", "code", "causal"):
        generator = ProblemGenerator(domain=domain, seed=seed)
        for difficulty in (1, 2, 3):
            for i in range(n_per_domain_per_difficulty):
                problems.append(generator.generate_problem(difficulty=difficulty, index=i))
    return problems
