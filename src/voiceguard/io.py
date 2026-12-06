import json
from collections import defaultdict

from .domain import Event


def parse_input(data):
    text = data.decode("utf-8-sig")
    try:
        raw = json.loads(text)
    except json.JSONDecodeError:
        raw = [json.loads(line) for line in text.splitlines() if line.strip()]
    if isinstance(raw, dict):
        raw = raw.get("events", [raw])
    if not isinstance(raw, list) or not 1 <= len(raw) <= 8192:
        raise ValueError("expected 1–8192 events")
    return [Event.model_validate(item) for item in raw]


def grouped(events):
    groups = defaultdict(list)
    for event in events:
        groups[event.tenant_id, event.call_id].append(event)
    return groups.values()
