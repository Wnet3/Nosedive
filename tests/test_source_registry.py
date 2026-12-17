import unittest
from copy import deepcopy

from data_platform.source_registry import (
    InMemoryRegistryRepository,
    RegistryError,
    SourceRegistry,
)

NOW = "2026-12-16T04:00:00Z"

def make_entry():
    return {
        "registry_id": "urn:nosedive:source-registry:test",
        "source_id": "urn:nosedive:source:test",
        "owner": {
            "owner_type": "organization",
            "display_name": "Test Publisher",
        },
        "source_type": "website",
        "access_method": "public_web",
        "authorized_scope": {
            "scope_description": "Public test records",
            "allowed_domains": ["example.org"],
        },
        "permissions": {
            "legal_basis": "public_information",
            "terms_reviewed": True,
            "access_restrictions_reviewed": True,
            "robots_txt_reviewed": True,
        },
        "requested_frequency": "daily",
        "status": "draft",
        "created_at": NOW,
        "updated_at": NOW,
        "policy_version": "1.0",
    }

class SourceRegistryTests(unittest.TestCase):
    def setUp(self):
        self.repository = InMemoryRegistryRepository()
        self.registry = SourceRegistry(self.repository)

    def test_register_draft_source(self):
        entry = self.registry.register(make_entry())
        self.assertEqual(entry["status"], "draft")
        self.assertFalse(self.registry.is_authorized(entry["registry_id"]))

    def test_duplicate_registry_id_rejected(self):
        self.registry.register(make_entry())
        with self.assertRaises(RegistryError):
            self.registry.register(make_entry())

    def test_duplicate_source_id_rejected(self):
        self.registry.register(make_entry())
        duplicate = make_entry()
        duplicate["registry_id"] = "urn:nosedive:source-registry:other"
        with self.assertRaises(RegistryError):
            self.registry.register(duplicate)

    def test_approved_registration_rejected(self):
        entry = make_entry()
        entry["status"] = "approved"
        with self.assertRaises(RegistryError):
            self.registry.register(entry)

    def test_approval_authorizes_source(self):
        entry = self.registry.register(make_entry())
        approved = self.registry.approve(
            entry["registry_id"], "reviewer-1", NOW
        )
        self.assertEqual(approved["status"], "approved")
        self.assertTrue(self.registry.is_authorized(entry["registry_id"]))

    def test_approval_rejected_without_policy_checks(self):
        entry = make_entry()
        entry["permissions"]["robots_txt_reviewed"] = False
        self.registry.register(entry)
        with self.assertRaises(RegistryError):
            self.registry.approve(entry["registry_id"], "reviewer-1", NOW)

    def test_approval_rejected_without_legal_basis(self):
        entry = make_entry()
        entry["permissions"]["legal_basis"] = "pending_review"
        self.registry.register(entry)
        with self.assertRaises(RegistryError):
            self.registry.approve(entry["registry_id"], "reviewer-1", NOW)

    def test_approval_rejected_without_reviewer(self):
        entry = self.registry.register(make_entry())
        with self.assertRaises(RegistryError):
            self.registry.approve(entry["registry_id"], " ", NOW)

    def test_suspend_revokes_authorization(self):
        entry = self.registry.register(make_entry())
        self.registry.approve(entry["registry_id"], "reviewer-1", NOW)
        suspended = self.registry.suspend(entry["registry_id"])
        self.assertEqual(suspended["status"], "suspended")
        self.assertFalse(self.registry.is_authorized(entry["registry_id"]))

    def test_retire_suspended_source(self):
        entry = self.registry.register(make_entry())
        self.registry.approve(entry["registry_id"], "reviewer-1", NOW)
        self.registry.suspend(entry["registry_id"])
        retired = self.registry.retire(entry["registry_id"])
        self.assertEqual(retired["status"], "retired")
        self.assertFalse(self.registry.is_authorized(entry["registry_id"]))

    def test_invalid_entry_rejected(self):
        entry = make_entry()
        entry["source_id"] = "invalid-id"
        with self.assertRaises(RegistryError):
            self.registry.register(entry)

    def test_returned_entry_is_isolated(self):
        entry = self.registry.register(make_entry())
        entry["owner"]["display_name"] = "Tampered"
        stored = self.registry.get(entry["registry_id"])
        self.assertEqual(stored["owner"]["display_name"], "Test Publisher")

    def _approved_entry(self, scope=None):
        entry = make_entry()
        if scope is not None:
            entry["authorized_scope"] = scope
        registered = self.registry.register(entry)
        self.registry.approve(registered["registry_id"], "reviewer-1", NOW)
        return registered

    def test_acquisition_allows_authorized_domain(self):
        entry = self._approved_entry()
        decision = self.registry.check_acquisition_permission(
            entry["registry_id"], "https://example.org/public/page", "public_web"
        )
        self.assertTrue(decision["allowed"])
        self.assertEqual(decision["source_id"], entry["source_id"])
        self.assertEqual(decision["permitted_method"], "public_web")
        self.assertEqual(decision["policy_version"], "1.0")

    def test_acquisition_rejects_unknown_registry_entry(self):
        decision = self.registry.check_acquisition_permission(
            "urn:nosedive:source-registry:unknown",
            "https://example.org/page",
            "public_web",
        )
        self.assertFalse(decision["allowed"])
        self.assertIn("Unknown", decision["decision_reason"])

    def test_acquisition_rejects_unapproved_source(self):
        entry = self.registry.register(make_entry())
        decision = self.registry.check_acquisition_permission(
            entry["registry_id"], "https://example.org/page", "public_web"
        )
        self.assertFalse(decision["allowed"])

    def test_acquisition_rejects_suspended_source(self):
        entry = self._approved_entry()
        self.registry.suspend(entry["registry_id"])
        decision = self.registry.check_acquisition_permission(
            entry["registry_id"], "https://example.org/page", "public_web"
        )
        self.assertFalse(decision["allowed"])

    def test_acquisition_rejects_scope_without_domains(self):
        entry = self._approved_entry({
            "scope_description": "Path-only scope must fail closed",
            "allowed_paths": ["/public"],
        })
        decision = self.registry.check_acquisition_permission(
            entry["registry_id"], "https://example.org/public/item", "public_web"
        )
        self.assertFalse(decision["allowed"])
        self.assertIn("domain", decision["decision_reason"])

    def test_acquisition_rejects_unlisted_domain(self):
        entry = self._approved_entry()
        decision = self.registry.check_acquisition_permission(
            entry["registry_id"], "https://outside.org/page", "public_web"
        )
        self.assertFalse(decision["allowed"])
        self.assertIn("domain", decision["decision_reason"])

    def test_acquisition_rejects_unlisted_subdomain(self):
        entry = self._approved_entry()
        decision = self.registry.check_acquisition_permission(
            entry["registry_id"], "https://sub.example.org/page", "public_web"
        )
        self.assertFalse(decision["allowed"])

    def test_acquisition_rejects_wrong_method(self):
        entry = self._approved_entry()
        decision = self.registry.check_acquisition_permission(
            entry["registry_id"], "https://example.org/page", "manual"
        )
        self.assertFalse(decision["allowed"])
        self.assertIn("method", decision["decision_reason"])

    def test_acquisition_enforces_allowed_paths(self):
        entry = self._approved_entry({
            "scope_description": "Public records only",
            "allowed_domains": ["example.org"],
            "allowed_paths": ["/public"],
        })
        allowed = self.registry.check_acquisition_permission(
            entry["registry_id"], "https://example.org/public/item", "public_web"
        )
        denied = self.registry.check_acquisition_permission(
            entry["registry_id"], "https://example.org/private/item", "public_web"
        )
        self.assertTrue(allowed["allowed"])
        self.assertFalse(denied["allowed"])

    def test_acquisition_enforces_excluded_paths(self):
        entry = self._approved_entry({
            "scope_description": "Public records excluding restricted paths",
            "allowed_domains": ["example.org"],
            "excluded_paths": ["/private"],
        })
        allowed = self.registry.check_acquisition_permission(
            entry["registry_id"], "https://example.org/public/item", "public_web"
        )
        denied = self.registry.check_acquisition_permission(
            entry["registry_id"], "https://example.org/private/item", "public_web"
        )
        self.assertTrue(allowed["allowed"])
        self.assertFalse(denied["allowed"])

    def test_acquisition_rejects_invalid_or_unsafe_url(self):
        entry = self._approved_entry()
        for url in (
            "not-a-url",
            "ftp://example.org/file",
            "https://user:password@example.org/private",
        ):
            with self.subTest(url=url):
                decision = self.registry.check_acquisition_permission(
                    entry["registry_id"], url, "public_web"
                )
                self.assertFalse(decision["allowed"])

    def test_acquisition_decision_includes_timestamp_and_reason(self):
        entry = self._approved_entry()
        decision = self.registry.check_acquisition_permission(
            entry["registry_id"], "https://outside.org/page", "public_web"
        )
        self.assertIn("checked_at", decision)
        self.assertTrue(decision["decision_reason"])
        self.assertFalse(decision["allowed"])


    def test_audit_records_complete_source_lifecycle(self):
        entry = self.registry.register(make_entry())
        self.registry.approve(entry["registry_id"], "reviewer-1", NOW)
        self.registry.suspend(
            entry["registry_id"], actor="operator-1", reason="Policy review"
        )
        self.registry.retire(
            entry["registry_id"], actor="operator-2", reason="Source discontinued"
        )

        events = self.registry.audit_repository.list_for(entry["registry_id"])
        self.assertEqual(
            [event.action for event in events],
            [
                "source.registered",
                "source.approved",
                "source.suspended",
                "source.retired",
            ],
        )
        self.assertEqual(events[1].actor, "reviewer-1")
        self.assertEqual(events[2].actor, "operator-1")
        self.assertEqual(events[2].reason, "Policy review")
        self.assertEqual(events[3].actor, "operator-2")
        self.assertEqual(events[3].reason, "Source discontinued")
        self.assertEqual(events[0].previous_state, None)
        self.assertEqual(events[0].new_state["status"], "draft")
        self.assertEqual(events[1].previous_state["status"], "draft")
        self.assertEqual(events[1].new_state["status"], "approved")
        self.assertEqual(events[2].previous_state["status"], "approved")
        self.assertEqual(events[2].new_state["status"], "suspended")
        self.assertEqual(events[3].previous_state["status"], "suspended")
        self.assertEqual(events[3].new_state["status"], "retired")

    def test_audit_does_not_record_failed_approval(self):
        entry = self.registry.register(make_entry())
        before = len(self.registry.audit_repository.list_for(entry["registry_id"]))
        with self.assertRaises(RegistryError):
            self.registry.approve(entry["registry_id"], " ", NOW)
        after = len(self.registry.audit_repository.list_for(entry["registry_id"]))
        self.assertEqual(after, before)


if __name__ == "__main__":
    unittest.main(verbosity=2)
