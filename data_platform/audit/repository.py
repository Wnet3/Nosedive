"""Append-only audit event primitives for the data platform."""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Protocol

@dataclass(frozen=True)
class AuditEvent:
    event_id: str
    aggregate_id: str
    action: str
    actor: str
    occurred_at: str
    reason: str
    policy_version: str
    previous_state: dict | None
    new_state: dict

class AuditRepository(Protocol):
    def append(self, event: AuditEvent) -> None: ...
    def list_for(self, aggregate_id: str) -> list[AuditEvent]: ...

class InMemoryAuditRepository:
    """In-memory append-only adapter, replaceable by persistent storage."""

    def __init__(self) -> None:
        self._events: list[AuditEvent] = []

    def append(self, event: AuditEvent) -> None:
        if any(item.event_id == event.event_id for item in self._events):
            raise ValueError("Duplicate audit event ID.")
        self._events.append(deepcopy(event))

    def list_for(self, aggregate_id: str) -> list[AuditEvent]:
        return [
            deepcopy(event)
            for event in self._events
            if event.aggregate_id == aggregate_id
        ]

    def all(self) -> list[AuditEvent]:
        return deepcopy(self._events)

def create_audit_event(
    aggregate_id: str,
    action: str,
    actor: str,
    reason: str,
    policy_version: str,
    previous_state: dict | None,
    new_state: dict,
) -> AuditEvent:
    import uuid

    if not actor.strip():
        raise ValueError("Audit actor is required.")
    if not reason.strip():
        raise ValueError("Audit reason is required.")

    return AuditEvent(
        event_id=f"urn:nosedive:audit:{uuid.uuid4()}",
        aggregate_id=aggregate_id,
        action=action,
        actor=actor,
        occurred_at=datetime.now(timezone.utc).isoformat(),
        reason=reason,
        policy_version=policy_version,
        previous_state=deepcopy(previous_state),
        new_state=deepcopy(new_state),
    )
