"""ProToM dataset generator.

This module builds synthetic first-, second-, and third-order belief tracking
scenarios with optional trap conditions for evaluation.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
import json
from pathlib import Path
import random
from typing import Any


AGENT_NAMES: tuple[str, ...] = (
    "Ari",
    "Bex",
    "Cai",
    "Dee",
    "Eli",
    "Fia",
    "Gio",
    "Hex",
    "Ira",
    "Jax",
)

OBJECT_NAMES: tuple[str, ...] = (
    "Orin",
    "Pavo",
    "Quin",
    "Rilo",
    "Sumi",
    "Tavo",
    "Ulen",
    "Viro",
    "Wexa",
    "Yori",
)

CONTAINER_NAMES: tuple[str, ...] = (
    "Atria",
    "Brine",
    "Cetra",
    "Dovra",
    "Eldin",
    "Faron",
    "Galen",
    "Helix",
    "Istra",
    "Jovan",
)


TRAP_STANDARD = "standard"
TRAP_REALITY_LURE = "reality_lure"
TRAP_OMNISCIENCE = "omniscience"

TIER_TEMPLATES: dict[str, dict[str, Any]] = {
    "T1": {"moves": 1, "allowed_q": ("Q1", "Q4")},
    "T2": {"moves": 1, "allowed_q": ("Q1", "Q2")},
    "T3": {"moves": 2, "allowed_q": ("Q1", "Q2", "Q4")},
    "T4": {"moves": 2, "allowed_q": ("Q2", "Q3")},
    "T5": {"moves": 3, "allowed_q": ("Q2", "Q3", "Q4")},
}


@dataclass(frozen=True)
class Event:
    """A single object transfer event.

    Fields are intentionally explicit to support deterministic updates and
    transparent belief-state traces.
    """

    step: int
    actor: str
    object_name: str
    source_container: str
    target_container: str
    witnessing_flags: dict[str, bool]


class BeliefTracker:
    """Tracks first-, second-, and third-order beliefs over object location."""

    def __init__(
        self,
        agents: list[str],
        objects: list[str],
        initial_state: dict[str, str],
    ) -> None:
        self.agents = list(agents)
        self.objects = list(objects)
        self.real_state: dict[str, str] = dict(initial_state)

        self._first: dict[str, dict[str, str]] = {
            a: {o: initial_state[o] for o in self.objects} for a in self.agents
        }
        self._second: dict[str, dict[str, dict[str, str]]] = {
            a: {
                b: {o: initial_state[o] for o in self.objects}
                for b in self.agents
            }
            for a in self.agents
        }
        self._third: dict[str, dict[str, dict[str, dict[str, str]]]] = {
            a: {
                b: {
                    c: {o: initial_state[o] for o in self.objects}
                    for c in self.agents
                }
                for b in self.agents
            }
            for a in self.agents
        }

    def apply_event(self, event: Event) -> None:
        """Update reality and nested beliefs using per-agent witnessing flags."""
        obj = event.object_name
        old_location = self.real_state[obj]
        if old_location != event.source_container:
            raise ValueError(
                f"State mismatch for {obj}: expected {old_location}, "
                f"got {event.source_container}."
            )

        self.real_state[obj] = event.target_container
        witnessed = {
            agent: bool(event.witnessing_flags.get(agent, False))
            for agent in self.agents
        }

        for observer in self.agents:
            if witnessed[observer]:
                self._first[observer][obj] = event.target_container

        for observer in self.agents:
            if not witnessed[observer]:
                continue
            for subject in self.agents:
                if witnessed[subject]:
                    self._second[observer][subject][obj] = event.target_container

        for observer in self.agents:
            if not witnessed[observer]:
                continue
            for subject in self.agents:
                for target in self.agents:
                    if witnessed[subject] and witnessed[target]:
                        self._third[observer][subject][target][obj] = (
                            event.target_container
                        )

    def get_first_order(self, agent: str, object_name: str) -> str:
        """Return where `agent` believes `object_name` is."""
        return self._first[agent][object_name]

    def get_second_order(self, observer: str, subject: str, object_name: str) -> str:
        """Return where `observer` believes `subject` believes `object_name` is."""
        return self._second[observer][subject][object_name]

    def get_third_order(
        self,
        observer: str,
        subject: str,
        target: str,
        object_name: str,
    ) -> str:
        """Return third-order belief for `object_name`."""
        return self._third[observer][subject][target][object_name]

    def first_order(self, agent: str, object_name: str) -> str:
        """Alias for first-order belief access."""
        return self.get_first_order(agent, object_name)

    def second_order(self, observer: str, subject: str, object_name: str) -> str:
        """Alias for second-order belief access."""
        return self.get_second_order(observer, subject, object_name)

    def third_order(
        self,
        observer: str,
        subject: str,
        target: str,
        object_name: str,
    ) -> str:
        """Alias for third-order belief access."""
        return self.get_third_order(observer, subject, target, object_name)

    def snapshot(self) -> dict[str, Any]:
        """Return a deep snapshot suitable for JSON serialization."""
        return {
            "real": dict(self.real_state),
            "first_order": {k: dict(v) for k, v in self._first.items()},
            "second_order": {
                a: {b: dict(obj_map) for b, obj_map in subj_map.items()}
                for a, subj_map in self._second.items()
            },
            "third_order": {
                a: {
                    b: {c: dict(obj_map) for c, obj_map in tgt_map.items()}
                    for b, tgt_map in subj_map.items()
                }
                for a, subj_map in self._third.items()
            },
        }


def _select_entities(rng: random.Random) -> tuple[list[str], str, list[str]]:
    agents = rng.sample(list(AGENT_NAMES), 4)
    object_name = rng.choice(OBJECT_NAMES)
    containers = rng.sample(list(CONTAINER_NAMES), 3)
    return agents, object_name, containers


def _truthy_flags(agents: list[str], witnesses: set[str]) -> dict[str, bool]:
    return {agent: (agent in witnesses) for agent in agents}


def _generate_events(
    tier: str,
    trap_type: str,
    agents: list[str],
    object_name: str,
    containers: list[str],
    rng: random.Random,
) -> tuple[list[Event], str]:
    moves = TIER_TEMPLATES[tier]["moves"]
    departed_agent = agents[0]
    actor_pool = agents[1:]
    current_container = containers[0]

    events: list[Event] = []
    for step in range(1, moves + 1):
        actor = rng.choice(actor_pool)
        target = containers[(step) % len(containers)]
        if target == current_container:
            target = containers[(step + 1) % len(containers)]

        if trap_type == TRAP_REALITY_LURE:
            witnesses = {a for a in agents if a != departed_agent}
        elif trap_type == TRAP_OMNISCIENCE:
            if step == moves:
                witnesses = {agents[1], agents[2]}
            else:
                witnesses = set(agents)
        else:
            if tier in {"T1", "T2"}:
                witnesses = {a for a in agents if a != departed_agent}
            elif tier in {"T3", "T4"}:
                witnesses = {agents[1], agents[2]}
            else:
                witnesses = {agents[1], agents[2], agents[3]}

        witness_flags = _truthy_flags(agents, witnesses)
        events.append(
            Event(
                step=step,
                actor=actor,
                object_name=object_name,
                source_container=current_container,
                target_container=target,
                witnessing_flags=witness_flags,
            )
        )
        current_container = target

    return events, departed_agent


def _select_query_type(
    tier: str,
    trap_type: str,
    rng: random.Random,
) -> str:
    if trap_type == TRAP_REALITY_LURE:
        return "Q1"
    if trap_type == TRAP_OMNISCIENCE:
        return "Q2" if tier in {"T2", "T3"} else "Q3"
    return rng.choice(list(TIER_TEMPLATES[tier]["allowed_q"]))


def _generate_question(
    qtype: str,
    params: dict[str, Any],
    belief_tracker: BeliefTracker,
) -> tuple[str, str]:
    obj = params["object_name"]
    departed = params["departed_agent"]
    agents = params["agents"]

    if qtype == "Q1":
        question = f"Q1: Where will {departed} look for {obj}?"
        answer = belief_tracker.get_first_order(departed, obj)
        return question, answer

    if qtype == "Q2":
        observer = agents[1]
        subject = departed
        question = (
            f"Q2: Where does {observer} think {subject} will look for {obj}?"
        )
        answer = belief_tracker.get_second_order(observer, subject, obj)
        return question, answer

    if qtype == "Q3":
        observer = agents[1]
        subject = agents[2]
        target = departed
        question = (
            "Q3: Where does "
            f"{observer} think {subject} thinks {target} will look for {obj}?"
        )
        answer = belief_tracker.get_third_order(observer, subject, target, obj)
        return question, answer

    if qtype == "Q4":
        question = f"Q4: Where is {obj} located now in reality?"
        answer = belief_tracker.real_state[obj]
        return question, answer

    raise ValueError(f"Unsupported query type: {qtype}")


def render_scenario(
    params: dict[str, Any],
    belief_tracker: BeliefTracker,
) -> tuple[str, str, list[dict[str, Any]]]:
    """Render a scenario and return text, gold answer, and belief trace.

    The text always includes explicit initial state, departure, return, and
    witnessing phrasing, and exactly one final question.
    """

    lines: list[str] = []
    obj = params["object_name"]
    c0 = params["initial_container"]
    departed = params["departed_agent"]

    lines.append(f"Initial state: {obj} is in {c0}.")
    lines.append(f"Departure: {departed} departs from the scene.")

    trace: list[dict[str, Any]] = [{"step": 0, **belief_tracker.snapshot()}]
    for event in params["events"]:
        witness_words = ", ".join(
            f"{agent}={'yes' if flag else 'no'}"
            for agent, flag in event.witnessing_flags.items()
        )
        lines.append(
            f"Witnessing: During step {event.step}, {event.actor} moves "
            f"{event.object_name} from {event.source_container} to "
            f"{event.target_container}; flags: {witness_words}."
        )
        belief_tracker.apply_event(event)
        trace.append({"step": event.step, **belief_tracker.snapshot()})

    lines.append(f"Return: {departed} returns to the scene.")

    question, answer = _generate_question(
        params["query_type"],
        params,
        belief_tracker,
    )
    lines.append(question)

    scenario_text = "\n".join(lines)
    return scenario_text, answer, trace


def _make_params(
    tier: str,
    trap_type: str,
    rng: random.Random,
) -> dict[str, Any]:
    agents, object_name, containers = _select_entities(rng)
    events, departed_agent = _generate_events(
        tier=tier,
        trap_type=trap_type,
        agents=agents,
        object_name=object_name,
        containers=containers,
        rng=rng,
    )
    query_type = _select_query_type(tier=tier, trap_type=trap_type, rng=rng)

    return {
        "difficulty_tier": tier,
        "trap_type": trap_type,
        "query_type": query_type,
        "agents": agents,
        "object_name": object_name,
        "containers": containers,
        "initial_container": containers[0],
        "departed_agent": departed_agent,
        "events": events,
    }


def _json_ready_params(params: dict[str, Any]) -> dict[str, Any]:
    serialized = dict(params)
    serialized["events"] = [asdict(e) for e in params["events"]]
    return serialized


def build_dataset(n_per_tier: int = 60, seed: int = 42) -> list[dict[str, Any]]:
    """Build and persist a ProToM dataset.

    By default, this creates 5 tiers * 60 items each = 300 items with per-tier
    composition of 40 standard + 10 reality_lure + 10 omniscience.
    """

    if n_per_tier != 60:
        raise ValueError("n_per_tier must be 60 to satisfy tier composition.")

    rng = random.Random(seed)
    items: list[dict[str, Any]] = []
    tiers = ["T1", "T2", "T3", "T4", "T5"]
    trap_plan = [
        (TRAP_STANDARD, 40),
        (TRAP_REALITY_LURE, 10),
        (TRAP_OMNISCIENCE, 10),
    ]

    idx = 1
    for tier in tiers:
        for trap_type, count in trap_plan:
            for _ in range(count):
                params = _make_params(tier=tier, trap_type=trap_type, rng=rng)
                initial_state = {params["object_name"]: params["initial_container"]}
                tracker = BeliefTracker(
                    agents=params["agents"],
                    objects=[params["object_name"]],
                    initial_state=initial_state,
                )
                scenario_text, answer, trace = render_scenario(params, tracker)

                item = {
                    "id": f"protom-{idx:04d}",
                    "params": _json_ready_params(params),
                    "scenario_text": scenario_text,
                    "correct_answer": answer,
                    "difficulty_tier": tier,
                    "trap_type": trap_type,
                    "belief_state_trace": trace,
                }
                items.append(item)
                idx += 1

    output_path = Path("data") / "protom_items.jsonl"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as f:
        for item in items:
            f.write(json.dumps(item, ensure_ascii=True) + "\n")

    return items


if __name__ == "__main__":
    build_dataset()
