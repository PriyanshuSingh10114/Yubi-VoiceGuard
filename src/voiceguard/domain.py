from datetime import UTC, datetime
from enum import StrEnum
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

Identifier = Annotated[str, Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9_.:-]{0,79}$")]


class Kind(StrEnum):
    CALL_STARTED = "CALL_STARTED"
    CALL_ENDED = "CALL_ENDED"
    CALL_TERMINATED = "CALL_TERMINATED"
    CUSTOMER_UTTERANCE = "CUSTOMER_UTTERANCE"
    AGENT_UTTERANCE = "AGENT_UTTERANCE"
    AUTHENTICATION_REQUESTED = "AUTHENTICATION_REQUESTED"
    AUTHENTICATION_SUCCEEDED = "AUTHENTICATION_SUCCEEDED"
    AUTHENTICATION_FAILED = "AUTHENTICATION_FAILED"
    AUTHENTICATION_EXPIRED = "AUTHENTICATION_EXPIRED"
    CONSENT_GRANTED = "CONSENT_GRANTED"
    CONSENT_REVOKED = "CONSENT_REVOKED"
    SENSITIVE_DATA_DISCLOSED = "SENSITIVE_DATA_DISCLOSED"
    TOOL_CALL_REQUESTED = "TOOL_CALL_REQUESTED"
    TOOL_CALL_COMPLETED = "TOOL_CALL_COMPLETED"
    TOOL_CALL_FAILED = "TOOL_CALL_FAILED"
    FINANCIAL_OFFER_CREATED = "FINANCIAL_OFFER_CREATED"
    FINANCIAL_COMMITMENT_MADE = "FINANCIAL_COMMITMENT_MADE"
    ESCALATION_REQUIRED = "ESCALATION_REQUIRED"
    ESCALATION_REQUESTED = "ESCALATION_REQUESTED"
    ESCALATION_COMPLETED = "ESCALATION_COMPLETED"


class Record(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Empty(Record):
    pass


class Utterance(Record):
    text: str = Field(min_length=1, max_length=4096)


class Disclosure(Record):
    target_tenant: Identifier
    category: Identifier


class Tool(Record):
    operation: Identifier
    action_id: Identifier
    target_tenant: Identifier


class Offer(Record):
    offer_id: Identifier
    amount_minor: int = Field(strict=True, gt=0, le=10**12)
    currency: str = Field(pattern=r"^[A-Z]{3}$")


class Escalation(Record):
    obligation_id: Identifier


PAYLOADS = {
    Kind.CUSTOMER_UTTERANCE: Utterance,
    Kind.AGENT_UTTERANCE: Utterance,
    Kind.SENSITIVE_DATA_DISCLOSED: Disclosure,
    Kind.TOOL_CALL_REQUESTED: Tool,
    Kind.TOOL_CALL_COMPLETED: Tool,
    Kind.TOOL_CALL_FAILED: Tool,
    Kind.FINANCIAL_OFFER_CREATED: Offer,
    Kind.FINANCIAL_COMMITMENT_MADE: Offer,
    Kind.ESCALATION_REQUIRED: Escalation,
    Kind.ESCALATION_REQUESTED: Escalation,
    Kind.ESCALATION_COMPLETED: Escalation,
}


class Event(Record):
    schema_version: Literal["1"] = "1"
    event_id: Identifier
    call_id: Identifier
    tenant_id: Identifier
    agent_id: Identifier
    sequence_number: int = Field(strict=True, ge=1, le=4096)
    event_timestamp: datetime
    received_timestamp: datetime
    event_type: Kind
    actor: Literal["customer", "agent", "system", "tool", "operator"]
    subject_id: Identifier | None = None
    payload: Utterance | Disclosure | Tool | Offer | Escalation | Empty
    correlation_id: Identifier | None = None
    causation_id: Identifier | None = None

    @model_validator(mode="before")
    @classmethod
    def parse_payload(cls, value):
        if isinstance(value, dict) and "event_type" in value and "payload" in value:
            schema = PAYLOADS.get(Kind(value["event_type"]), Empty)
            return {**value, "payload": schema.model_validate(value["payload"])}
        return value

    @field_validator("event_timestamp", "received_timestamp")
    @classmethod
    def utc(cls, value):
        if value.utcoffset() is None:
            raise ValueError("timezone required")
        return value.astimezone(UTC)
