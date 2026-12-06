"""Tenant-bound authenticated request envelopes."""

import hashlib
import hmac
import json
import re
import time

from fastapi import HTTPException
from pydantic import Field, TypeAdapter

from .domain import Identifier, Kind, Record
from .policy import canonical

WINDOW_SECONDS = 300
TOKEN = re.compile(r"[A-Za-z0-9_-]{16,80}")
SIGNATURE = re.compile(r"[0-9a-f]{64}")
IDENTIFIER = TypeAdapter(Identifier)


class ProducerKey(Record):
    tenant: Identifier
    secret_hex: str = Field(pattern=r"^[0-9a-f]{64}$")
    events: frozenset[Kind]
    read: bool = False


def load_producers(raw):
    try:
        return {
            IDENTIFIER.validate_python(key): ProducerKey.model_validate(value)
            for key, value in json.loads(raw).items()
        }
    except (ValueError, TypeError, AttributeError):
        raise RuntimeError("Invalid producer configuration") from None


def sign(secret, key_id, timestamp, nonce, method, target, body):
    envelope = [
        "voiceguard-producer-v1",
        key_id,
        timestamp,
        nonce,
        method,
        target,
        hashlib.sha256(body).hexdigest(),
    ]
    return hmac.digest(secret, canonical(envelope).encode(), "sha256").hex()


def authenticate(request, body):
    headers = request.headers
    key_id = headers.get("x-producer-key-id", "")
    stamp = headers.get("x-producer-timestamp", "")
    nonce = headers.get("x-producer-nonce", "")
    signature = headers.get("x-producer-signature", "")
    key = request.app.state.producers.get(key_id)
    now = int(time.time())
    if (
        key is None
        or not re.fullmatch(r"[0-9]{10}", stamp)
        or not TOKEN.fullmatch(nonce)
        or not SIGNATURE.fullmatch(signature)
        or abs(now - int(stamp)) > WINDOW_SECONDS
    ):
        raise HTTPException(401, "Invalid producer credentials")
    target = request.scope["raw_path"].decode("ascii")
    if request.scope["query_string"]:
        target += "?" + request.scope["query_string"].decode("ascii")
    expected = sign(
        bytes.fromhex(key.secret_hex), key_id, stamp, nonce, request.method, target, body
    )
    if not hmac.compare_digest(expected, signature):
        raise HTTPException(401, "Invalid producer credentials")
    tenant = headers.get("x-tenant-id")
    if tenant is not None and tenant != key.tenant:
        raise HTTPException(403, "Tenant does not match producer scope")
    return key, (key_id, nonce, int(stamp) + WINDOW_SECONDS, now)
