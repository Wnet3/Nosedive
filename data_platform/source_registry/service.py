"""Source Registry domain service."""

from __future__ import annotations

from copy import deepcopy
from contextlib import nullcontext
from pathlib import Path
from typing import Protocol
from datetime import datetime, timezone
from urllib.parse import urlsplit

from jsonschema import Draft202012Validator, FormatChecker
from data_platform.audit import InMemoryAuditRepository, create_audit_event

class RegistryError(ValueError):
    """Raised when a registry operation violates its rules."""

class RegistryRepository(Protocol):
    def get(self, registry_id: str) -> dict | None: ...
    def save(self, entry: dict) -> None: ...

class InMemoryRegistryRepository:
    """Replaceable repository adapter used for local execution and tests."""

    def __init__(self) -> None:
        self._entries: dict[str, dict] = {}

    def get(self, registry_id: str) -> dict | None:
        entry = self._entries.get(registry_id)
        return deepcopy(entry) if entry is not None else None

    def save(self, entry: dict) -> None:
        self._entries[entry["registry_id"]] = deepcopy(entry)

    def all(self) -> list[dict]:
        return [deepcopy(entry) for entry in self._entries.values()]

class SourceRegistry:
    """Govern source authorization before any acquisition can take place."""

    def __init__(
        self,
        repository: RegistryRepository,
        schema_path: Path | None = None,
        audit_repository=None,
    ) -> None:
        self._repository = repository
        self._audit_repository = audit_repository or InMemoryAuditRepository()
        if schema_path is None:
            schema_path = (
                Path(__file__).resolve().parents[2]
                / "shared"
                / "contracts"
                / "v1"
                / "source-registry-entry.schema.json"
            )

        import json

        schema = json.loads(schema_path.read_text(encoding="utf-8"))
        Draft202012Validator.check_schema(schema)
        self._validator = Draft202012Validator(
            schema,
            format_checker=FormatChecker(),
        )

    @property
    def audit_repository(self):
        return self._audit_repository

    def _atomic_write(self):
        registry_store = getattr(self._repository, "store", None)
        audit_store = getattr(self._audit_repository, "store", None)
        if registry_store is not None and registry_store is audit_store:
            return registry_store.transaction()
        return nullcontext()

    def _record_audit(
        self,
        entry: dict,
        action: str,
        actor: str,
        reason: str,
        previous_state: dict | None,
        new_state: dict,
    ) -> None:
        event = create_audit_event(
            aggregate_id=entry["registry_id"],
            action=action,
            actor=actor,
            reason=reason,
            policy_version=entry["policy_version"],
            previous_state=previous_state,
            new_state=new_state,
        )
        self._audit_repository.append(event)

    def _validate(self, entry: dict) -> None:
        errors = sorted(
            self._validator.iter_errors(entry),
            key=lambda error: list(error.absolute_path),
        )
        if errors:
            details = "; ".join(
                f"{'.'.join(map(str, error.absolute_path)) or '<root>'}: "
                f"{error.message}"
                for error in errors
            )
            raise RegistryError(f"Invalid registry entry: {details}")

    def register(self, entry: dict) -> dict:
        candidate = deepcopy(entry)
        if candidate.get("status") not in {"draft", "pending_review"}:
            raise RegistryError(
                "New sources must start in draft or pending_review status."
            )

        self._validate(candidate)

        if self._repository.get(candidate["registry_id"]) is not None:
            raise RegistryError("Registry ID already exists.")

        for existing in getattr(self._repository, "all", lambda: [])():
            if existing["source_id"] == candidate["source_id"]:
                raise RegistryError("Source ID is already registered.")

        with self._atomic_write():
            self._repository.save(candidate)
            self._record_audit(
                candidate, "source.registered",
                candidate["owner"]["display_name"],
                "Source registered in draft status.", None, candidate,
            )
        return deepcopy(candidate)

    def get(self, registry_id: str) -> dict:
        entry = self._repository.get(registry_id)
        if entry is None:
            raise RegistryError("Registry entry not found.")
        return entry

    def approve(
        self,
        registry_id: str,
        reviewed_by: str,
        reviewed_at: str,
    ) -> dict:
        entry = self.get(registry_id)

        if entry["status"] not in {"draft", "pending_review"}:
            raise RegistryError("Only draft or pending_review entries can be approved.")

        permissions = entry["permissions"]
        required_checks = (
            "terms_reviewed",
            "access_restrictions_reviewed",
            "robots_txt_reviewed",
        )
        if permissions["legal_basis"] == "pending_review":
            raise RegistryError("A legal basis must be established before approval.")
        if not all(permissions.get(check) is True for check in required_checks):
            raise RegistryError("All source access policy checks must pass before approval.")
        if not reviewed_by.strip():
            raise RegistryError("Reviewer identity is required.")

        previous_state = deepcopy(entry)
        entry["status"] = "approved"
        entry["reviewed_by"] = reviewed_by
        entry["reviewed_at"] = reviewed_at
        self._validate(entry)
        with self._atomic_write():
            self._repository.save(entry)
            self._record_audit(
                entry, "source.approved", reviewed_by,
                "Source policy reviewed and approved.", previous_state, entry,
            )
        return deepcopy(entry)

    def suspend(
        self, registry_id: str, actor: str = "system",
        reason: str = "Source authorization suspended.",
    ) -> dict:
        entry = self.get(registry_id)
        if entry["status"] != "approved":
            raise RegistryError("Only approved entries can be suspended.")
        previous_state = deepcopy(entry)
        entry["status"] = "suspended"
        self._validate(entry)
        with self._atomic_write():
            self._repository.save(entry)
            self._record_audit(
                entry, "source.suspended", actor, reason, previous_state, entry
            )
        return deepcopy(entry)

    def retire(
        self, registry_id: str, actor: str = "system",
        reason: str = "Source retired.",
    ) -> dict:
        entry = self.get(registry_id)
        if entry["status"] not in {"approved", "suspended", "rejected"}:
            raise RegistryError("This entry cannot be retired from its current status.")
        previous_state = deepcopy(entry)
        entry["status"] = "retired"
        self._validate(entry)
        with self._atomic_write():
            self._repository.save(entry)
            self._record_audit(
                entry, "source.retired", actor, reason, previous_state, entry
            )
        return deepcopy(entry)

    def check_acquisition_permission(
        self,
        registry_id: str,
        resource_url: str,
        requested_method: str,
    ) -> dict:
        """Evaluate one acquisition request against the approved source policy."""
        checked_at = datetime.now(timezone.utc).isoformat()

        entry = self._repository.get(registry_id)
        if entry is None:
            return {
                "allowed": False,
                "registry_id": registry_id,
                "decision_reason": "Unknown registry entry.",
                "checked_at": checked_at,
            }

        result = {
            "allowed": False,
            "source_id": entry["source_id"],
            "registry_id": registry_id,
            "decision_reason": "",
            "permitted_method": None,
            "scope": deepcopy(entry["authorized_scope"]),
            "policy_version": entry["policy_version"],
            "checked_at": checked_at,
        }

        if entry["status"] != "approved":
            result["decision_reason"] = "Source is not approved."
            return result

        if requested_method != entry["access_method"]:
            result["decision_reason"] = "Acquisition method is not authorized."
            return result

        try:
            parsed = urlsplit(resource_url)
            if (
                parsed.scheme not in {"http", "https"}
                or not parsed.hostname
                or parsed.username is not None
                or parsed.password is not None
            ):
                raise ValueError("Invalid resource URL.")
            host = parsed.hostname.lower().rstrip(".")
            resource_path = parsed.path or "/"
        except (TypeError, ValueError):
            result["decision_reason"] = "Invalid resource URL."
            return result

        scope = entry["authorized_scope"]
        allowed_domains = {
            domain.lower().rstrip(".")
            for domain in scope.get("allowed_domains", [])
        }

        if not allowed_domains:
            result["decision_reason"] = "No authorized domain is defined."
            return result

        if host not in allowed_domains:
            result["decision_reason"] = "Resource domain is outside authorized scope."
            return result

        allowed_paths = scope.get("allowed_paths", [])
        if allowed_paths and not any(
            resource_path == prefix.rstrip("/")
            or resource_path.startswith(prefix.rstrip("/") + "/")
            or prefix == "/"
            for prefix in allowed_paths
        ):
            result["decision_reason"] = "Resource path is outside authorized scope."
            return result

        excluded_paths = scope.get("excluded_paths", [])
        if any(
            resource_path == prefix.rstrip("/")
            or resource_path.startswith(prefix.rstrip("/") + "/")
            or prefix == "/"
            for prefix in excluded_paths
        ):
            result["decision_reason"] = "Resource path is explicitly excluded."
            return result

        result["allowed"] = True
        result["decision_reason"] = "Acquisition is authorized by the approved source policy."
        result["permitted_method"] = entry["access_method"]
        return result

    def is_authorized(self, registry_id: str) -> bool:
        entry = self._repository.get(registry_id)
        return entry is not None and entry["status"] == "approved"
