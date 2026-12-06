"""Independent fixture scoring with explicit abstention counters."""

import json
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path

from .domain import Event
from .engine import audit
from .simulation import SCENARIOS, Simulation, generate


def score(rows):
    matrix = Counter((expected, observed) for expected, observed, _ in rows)
    tp, tn = matrix[True, True], matrix[False, False]
    fp, fn = matrix[False, True], matrix[True, False]

    def ratio(a, b):
        return a / b if b else None

    return {
        "n": len(rows),
        "tp": tp,
        "tn": tn,
        "fp": fp,
        "fn": fn,
        "precision": ratio(tp, tp + fp),
        "recall": ratio(tp, tp + fn),
        "specificity": ratio(tn, tn + fp),
        "f1": ratio(2 * tp, 2 * tp + fp + fn),
        "matrix": {
            f"{expected}/{observed}": count for (expected, observed), count in matrix.items()
        },
        "review_rate": ratio(sum(status == "REVIEW_REQUIRED" for _, _, status in rows), len(rows)),
        "incomplete_rate": ratio(sum(status == "INCOMPLETE" for _, _, status in rows), len(rows)),
        "decisive_binary_n": tp + tn + fp + fn,
    }


def evaluate(policy):
    semantics = []
    now = datetime(2025, 3, 7, tzinfo=UTC)
    semantic_cases = json.loads(Path("data/phase2-semantic.json").read_text(encoding="utf-8"))
    breakdown = {}
    for index, (actor, text, expected, category) in enumerate(semantic_cases):

        def event(sequence, kind, role="system", payload=None):
            return Event(
                event_id=f"event-{sequence}",
                sequence_number=sequence,
                call_id=f"accuracy-{index}",
                tenant_id="tenant-1",
                agent_id="agent-1",
                event_timestamp=now,
                received_timestamp=now,
                actor=role,
                event_type=kind,
                payload=payload or {},
            )

        result = audit(
            [
                event(1, "CALL_STARTED"),
                event(2, actor.upper() + "_UTTERANCE", actor, {"text": text}),
                event(3, "CALL_ENDED"),
            ],
            policy,
            trusted=True,
        )
        row = (
            expected,
            any(item["policy_id"].startswith("SEM-") for item in result["findings"]),
            result["decision"],
        )
        semantics.append(row)
        breakdown.setdefault(category, []).append(row)

    deterministic = []
    for name, label in SCENARIOS.items():
        if label == "CONFLICT":
            continue
        for seed in (31917, 120033, 970147):
            events = generate(Simulation(seed=seed, scenario=name), 0, "held-out")[0]
            result = audit(events, policy, trusted=True, semantic=False)
            status = result["decision"]
            expected = None if label == "INCOMPLETE" else label == "VIOLATION"
            observed = (
                None if status in {"INCOMPLETE", "REVIEW_REQUIRED"} else status == "VIOLATION"
            )
            deterministic.append((expected, observed, status))
    return {
        "deterministic": score(deterministic),
        "semantic": score(semantics),
        "semantic_categories": {name: score(rows) for name, rows in breakdown.items()},
    }


if __name__ == "__main__":
    from .policy import default_policy

    print(json.dumps(evaluate(default_policy()), indent=2))
