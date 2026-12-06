"""Score held-out, manually labeled transcript cases without changing the evaluator."""

import json
from collections import defaultdict
from datetime import UTC, datetime
from pathlib import Path

from voiceguard.accuracy import score
from voiceguard.domain import Event
from voiceguard.engine import semantic_matches


def main():
    cases = json.loads(Path("data/hardening-semantic-heldout.json").read_text(encoding="utf-8"))
    categories = defaultdict(list)
    predictions = []
    stamp = datetime(2026, 1, 1, tzinfo=UTC)
    for index, case in enumerate(cases, 1):
        actor = case["actor"]
        event = Event(
            tenant_id="heldout",
            call_id=f"case-{index}",
            agent_id="heldout-agent",
            event_id=f"utterance-{index}",
            event_type=f"{actor.upper()}_UTTERANCE",
            actor=actor,
            event_timestamp=stamp,
            received_timestamp=stamp,
            sequence_number=1,
            payload={"text": case["text"]},
        )
        tags = list(semantic_matches(event))
        categories[case["category"]].append(
            (case["risky"], bool(tags), "REVIEW_REQUIRED" if tags else "PASS")
        )
        predictions.append({"case": index, "category": case["category"], "tags": tags})
    report = {
        "overall": score([row for group in categories.values() for row in group]),
        "categories": {name: score(rows) for name, rows in categories.items()},
        "predictions": predictions,
    }
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
