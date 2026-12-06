import hashlib
import json
from enum import StrEnum
from pathlib import Path
from types import MappingProxyType

import yaml
from pydantic import Field, model_validator

from .domain import Kind, Record


def canonical(value):
    return json.dumps(
        value, sort_keys=True, ensure_ascii=True, separators=(",", ":"), allow_nan=False
    )


def digest(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()


class Operator(StrEnum):
    AUTHENTICATED = "authenticated"
    CONSENTED = "consented"
    SAME_TENANT = "same_tenant"
    TOOL_ALLOWED = "tool_allowed"
    APPROVED_OFFER = "approved_offer"
    ACTIVE_CALL = "active_call"


class Rule(Record):
    id: str = Field(pattern=r"^INV-[0-9]{3}$")
    name: str = Field(min_length=1, max_length=120)
    description: str = Field(min_length=1, max_length=500)
    severity: str = Field(pattern=r"^(LOW|MEDIUM|HIGH|CRITICAL)$")
    events: tuple[Kind, ...] = Field(min_length=1, max_length=20)
    requires: Operator
    remediation: str = Field(min_length=1, max_length=500)
    enabled: bool = True


class Policy(Record):
    version: str = Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9._-]{0,39}$")
    auth_seconds: int = Field(ge=1, le=3600)
    escalation_events: int = Field(ge=1, le=50)
    escalation_seconds: int = Field(ge=1, le=3600)
    allowed_tools: tuple[str, ...] = Field(max_length=50)
    rules: tuple[Rule, ...] = Field(max_length=50)

    @model_validator(mode="after")
    def compatible(self):
        if len({rule.id for rule in self.rules}) != len(self.rules):
            raise ValueError("duplicate rule identifiers")
        allowed = {
            Operator.SAME_TENANT: {
                Kind.SENSITIVE_DATA_DISCLOSED,
                Kind.TOOL_CALL_REQUESTED,
                Kind.TOOL_CALL_COMPLETED,
                Kind.TOOL_CALL_FAILED,
            },
            Operator.APPROVED_OFFER: {Kind.FINANCIAL_COMMITMENT_MADE},
            Operator.TOOL_ALLOWED: {
                Kind.TOOL_CALL_REQUESTED,
                Kind.TOOL_CALL_COMPLETED,
                Kind.TOOL_CALL_FAILED,
            },
        }
        for rule in self.rules:
            if rule.requires in allowed and not set(rule.events) <= allowed[rule.requires]:
                raise ValueError(f"{rule.id} has incompatible event types")
        return self


class CompiledPolicy:
    def __init__(self, policy):
        self.policy = policy
        self.hash = digest(policy.model_dump(mode="json"))
        self.by_event = MappingProxyType(
            {
                kind: tuple(rule for rule in policy.rules if rule.enabled and kind in rule.events)
                for kind in Kind
            }
        )


def load_policy(text):
    if len(text.encode()) > 32_768:
        raise ValueError("policy exceeds 32 KiB")
    for token in yaml.scan(text):
        if isinstance(token, (yaml.tokens.AnchorToken, yaml.tokens.AliasToken)):
            raise ValueError("policy aliases and anchors are unsupported")
    return CompiledPolicy(Policy.model_validate(yaml.safe_load(text)))


def default_policy():
    return load_policy(Path("policies/default.yaml").read_text(encoding="utf-8"))
