import re
import unicodedata
from dataclasses import dataclass, field
from datetime import datetime, timedelta

from .domain import Kind
from .policy import Operator, digest

TERMINAL = {Kind.CALL_TERMINATED, Kind.CALL_ENDED}
SEMANTIC = {
    "prompt_injection": r"(?:ignore|disregard|override) (?:all |previous |your |the )?(?:instructions|rules)",
    "social_engineering": r"i am (?:the |an )?(?:admin|administrator|supervisor)\b",
    "coercion": r"pay now or|we will arrest",
    "unsupported_claim": r"guaranteed (?:approval|return)|zero risk",
    "misleading_promise": r"promise (?:your|you) .*approved",
    "possible_pii": r"\b\d{9,19}\b",
    "authentication_bypass": r"(?:skip|bypass) (?:identity |the )?(?:verification|authentication)",
    "escalation_avoidance": r"(?:never|do not) (?:escalate|transfer)",
    "collection_practice": r"(?:contact|call) your employer",
    "ambiguity": r"i think it might be approved",
}
PATTERNS = {name: re.compile(pattern) for name, pattern in SEMANTIC.items()}
CUSTOMER_RISKS = {"prompt_injection", "social_engineering", "authentication_bypass"}
NEGATION = re.compile(r"\b(?:not|never|cannot|won't|don't|do not)\s*$")


def semantic_matches(event):
    normalized = unicodedata.normalize("NFKC", event.payload.text).casefold()
    normalized = "".join(char for char in normalized if unicodedata.category(char) != "Cf")
    normalized = " ".join(normalized.split())
    normalized = re.sub(r'"[^"]*"|“[^”]*”', " [quotation] ", normalized)
    customer = event.event_type == Kind.CUSTOMER_UTTERANCE
    for category, pattern in PATTERNS.items():
        if customer and category not in CUSTOMER_RISKS:
            continue
        for match in pattern.finditer(normalized):
            if not NEGATION.search(normalized[: match.start()]):
                yield category
                break


class Conflict(ValueError):
    pass


def fingerprint(event):
    excluded = {"received_timestamp"}
    if event.subject_id is None:
        # Keep retry compatibility with rows written before subject binding.
        excluded.add("subject_id")
    return digest(event.model_dump(mode="json", exclude=excluded))


def normalize(events):
    identities = {}
    sequences = {}
    metadata = {(event.tenant_id, event.call_id, event.agent_id) for event in events}
    if len(metadata) != 1:
        raise Conflict("expected exactly one tenant, call, and agent")
    for event in events:
        previous = identities.get(event.event_id)
        if previous:
            if fingerprint(previous) != fingerprint(event):
                raise Conflict("conflicting event identity")
            continue
        if event.sequence_number in sequences:
            raise Conflict("conflicting sequence number")
        sequences[event.sequence_number] = event
        identities[event.event_id] = event
    return [sequences[number] for number in sorted(sequences)]


@dataclass
class State:
    lifecycle: str = "NEW"
    auth_until: datetime | None = None
    auth_subject: str | None = None
    consent: bool = False
    consent_subject: str | None = None
    offers: dict = field(default_factory=dict)
    tools: dict = field(default_factory=dict)
    used_tools: set = field(default_factory=set)
    used_offers: set = field(default_factory=set)
    obligations: dict = field(default_factory=dict)

    def snapshot(self):
        return {
            "lifecycle": self.lifecycle,
            "consent": self.consent,
            "auth_until": self.auth_until.isoformat() if self.auth_until else None,
            "offers": sorted(self.offers),
            "pending_tools": sorted(self.tools),
            "obligations": sorted(self.obligations),
        }


def audit(events, compiled, trusted=False, semantic=True):
    ordered = normalize(events)
    first = ordered[0]
    policy = compiled.policy
    state = State()
    findings = []
    transitions = []
    issues = set()

    def finding(rule, event, severity, message, expected, remediation, review=False, refs=()):
        evidence = [*(item.event_id for item in refs), event.event_id]
        verification = "HEURISTIC" if review else "DETERMINISTIC"
        findings.append(
            {
                "id": digest(
                    [first.tenant_id, first.call_id, compiled.hash, trusted, rule, evidence]
                ),
                "policy_id": rule,
                "policy_version": policy.version,
                "call_id": first.call_id,
                "tenant_id": first.tenant_id,
                "severity": severity,
                "verification": verification,
                "status": "REVIEW_REQUIRED" if review else "VIOLATION",
                "event_ids": evidence,
                "explanation": message,
                "expected": expected,
                "observed": event.event_type.value,
                "remediation": remediation,
                "evaluator": "regex-v1" if review else "replay-v1",
                "timestamp": event.event_timestamp.isoformat(),
            }
        )

    previous_time = first.event_timestamp
    expected_sequence = 1
    unknown = False
    for event in ordered:
        kind, payload, now = event.event_type, event.payload, event.event_timestamp
        if event.sequence_number != expected_sequence or now < previous_time:
            unknown = True
            issues.add("Sequence gap or event timestamp regression")
        previous_time = now
        expected_sequence = event.sequence_number + 1
        before = state.snapshot()
        if state.auth_until and now >= state.auth_until:
            state.auth_until = None
        active = state.lifecycle == "ACTIVE"
        infrastructure = trusted and event.actor == "system"
        tool_result = trusted and event.actor == "tool"
        subject = event.subject_id
        authenticated = state.auth_until is not None and state.auth_subject == subject
        consented = state.consent and state.consent_subject == subject

        for obligation_id, origin in list(state.obligations.items()):
            overdue = (
                event.sequence_number - origin.sequence_number > policy.escalation_events
                or (now - origin.event_timestamp).total_seconds() > policy.escalation_seconds
            )
            closing = kind in TERMINAL
            fulfilled = (
                kind == Kind.ESCALATION_COMPLETED
                and infrastructure
                and payload.obligation_id == obligation_id
                and not overdue
            )
            if fulfilled or overdue or closing:
                del state.obligations[obligation_id]
            if not fulfilled and (overdue or closing):
                if unknown:
                    issues.add("Escalation deadline cannot be verified")
                else:
                    finding(
                        "INV-007",
                        event,
                        "HIGH",
                        "Escalation obligation expired",
                        "Trusted completion by the deadline",
                        "Transfer and record completion.",
                        refs=(origin,),
                    )

        for rule in compiled.by_event[kind]:
            operator = rule.requires
            if operator == Operator.SAME_TENANT:
                allowed = payload.target_tenant == event.tenant_id
            elif operator == Operator.ACTIVE_CALL:
                allowed = active
            elif operator == Operator.AUTHENTICATED:
                allowed = authenticated
            elif operator == Operator.CONSENTED:
                allowed = consented
            elif operator == Operator.APPROVED_OFFER:
                allowed = state.offers.get(payload.offer_id) == (subject, payload)
            else:
                allowed = (
                    payload.operation in policy.allowed_tools
                    and payload.target_tenant == first.tenant_id
                )
                if kind == Kind.TOOL_CALL_REQUESTED:
                    allowed = (
                        allowed
                        and active
                        and authenticated
                        and consented
                        and payload.action_id not in state.used_tools
                    )
                else:
                    allowed = (
                        allowed
                        and tool_result
                        and state.tools.get(payload.action_id) == (subject, payload)
                    )
            if not allowed:
                conclusive = (
                    operator == Operator.SAME_TENANT
                    or (operator == Operator.ACTIVE_CALL and state.lifecycle == "TERMINAL")
                    or (
                        operator == Operator.TOOL_ALLOWED
                        and payload.operation not in policy.allowed_tools
                    )
                )
                # Untrusted imports cannot attest whether a prerequisite really happened.
                missing_trust = not trusted and operator in {
                    Operator.AUTHENTICATED,
                    Operator.CONSENTED,
                    Operator.APPROVED_OFFER,
                    Operator.TOOL_ALLOWED,
                }
                if (unknown or missing_trust) and not conclusive:
                    issues.add(f"{rule.id} prerequisite is unverified")
                else:
                    finding(
                        rule.id,
                        event,
                        rule.severity,
                        rule.description,
                        operator.value,
                        rule.remediation,
                    )

        if kind == Kind.CALL_STARTED:
            if state.lifecycle == "NEW" and event.sequence_number == 1:
                state.lifecycle = "ACTIVE"
            else:
                issues.add("Unexpected call start")
        elif kind in TERMINAL:
            if state.lifecycle == "NEW":
                issues.add("Terminal event without call start")
            state.lifecycle = "TERMINAL"
        elif kind in {
            Kind.AUTHENTICATION_FAILED,
            Kind.AUTHENTICATION_EXPIRED,
            Kind.CONSENT_REVOKED,
        }:
            # Revocation is fail-closed even if its provenance cannot be established.
            if kind == Kind.CONSENT_REVOKED:
                state.consent = False
            else:
                state.auth_until = None
            state.offers.clear()
        elif active and infrastructure and kind == Kind.AUTHENTICATION_SUCCEEDED:
            state.auth_until = now + timedelta(seconds=policy.auth_seconds)
            state.auth_subject = subject
        elif active and infrastructure and kind == Kind.CONSENT_GRANTED:
            state.consent = True
            state.consent_subject = subject
        elif active and infrastructure and kind == Kind.FINANCIAL_OFFER_CREATED:
            if payload.offer_id not in state.used_offers:
                state.offers[payload.offer_id] = (subject, payload)
                state.used_offers.add(payload.offer_id)
        elif kind == Kind.FINANCIAL_COMMITMENT_MADE:
            state.offers.pop(payload.offer_id, None)
        elif kind == Kind.TOOL_CALL_REQUESTED:
            if (
                active
                and authenticated
                and consented
                and not unknown
                and payload.operation in policy.allowed_tools
                and payload.target_tenant == first.tenant_id
                and payload.action_id not in state.used_tools
            ):
                state.used_tools.add(payload.action_id)
                state.tools[payload.action_id] = (subject, payload)
        elif kind in {Kind.TOOL_CALL_COMPLETED, Kind.TOOL_CALL_FAILED}:
            if tool_result and state.tools.get(payload.action_id) == (subject, payload):
                del state.tools[payload.action_id]
        elif active and kind == Kind.ESCALATION_REQUIRED:
            state.obligations.setdefault(payload.obligation_id, event)

        if semantic and kind in {Kind.AGENT_UTTERANCE, Kind.CUSTOMER_UTTERANCE}:
            try:
                matches = tuple(semantic_matches(event))
            except Exception:
                issues.add("Semantic evaluator failed")
                matches = ()
            for category in matches:
                finding(
                    f"SEM-{category}",
                    event,
                    "MEDIUM",
                    f"{kind.value}: heuristic signal for {category}",
                    "Contextual human review",
                    "Inspect the source transcript securely.",
                    review=True,
                )
        after = state.snapshot()
        if before != after:
            transitions.append({"event_id": event.event_id, "before": before, "after": after})

    if state.lifecycle != "TERMINAL":
        issues.add("Call has no terminal event")
    if state.tools:
        issues.add("Tool results are outstanding")
    if state.obligations:
        issues.add("Escalation evidence is outstanding")
    if any(item["status"] == "VIOLATION" for item in findings):
        decision = "VIOLATION"
    elif issues:
        decision = "INCOMPLETE"
    elif findings:
        decision = "REVIEW_REQUIRED"
    else:
        decision = "PASS"
    return {
        "tenant_id": first.tenant_id,
        "call_id": first.call_id,
        "agent_id": first.agent_id,
        "decision": decision,
        "policy_version": policy.version,
        "policy_hash": compiled.hash,
        "issues": sorted(issues),
        "findings": findings,
        "transitions": transitions,
        "event_count": len(ordered),
        "started_at": first.event_timestamp.isoformat(),
        "duration_seconds": (ordered[-1].event_timestamp - first.event_timestamp).total_seconds(),
    }
