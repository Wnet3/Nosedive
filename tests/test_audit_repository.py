import unittest

from data_platform.audit import (
    InMemoryAuditRepository,
    create_audit_event,
)

class AuditRepositoryTests(unittest.TestCase):
    def setUp(self):
        self.repository = InMemoryAuditRepository()

    def make_event(self, action="source.registered"):
        return create_audit_event(
            aggregate_id="urn:nosedive:source-registry:test",
            action=action,
            actor="reviewer-1",
            reason="Initial registration",
            policy_version="1.0",
            previous_state=None,
            new_state={"status": "draft"},
        )

    def test_append_and_retrieve_event(self):
        event = self.make_event()
        self.repository.append(event)
        self.assertEqual(
            self.repository.list_for(event.aggregate_id),
            [event],
        )

    def test_duplicate_event_id_rejected(self):
        event = self.make_event()
        self.repository.append(event)
        with self.assertRaises(ValueError):
            self.repository.append(event)

    def test_events_are_append_only(self):
        first = self.make_event("source.registered")
        second = self.make_event("source.approved")
        self.repository.append(first)
        self.repository.append(second)
        self.assertEqual(
            [event.action for event in self.repository.all()],
            ["source.registered", "source.approved"],
        )

    def test_event_state_is_isolated(self):
        state = {"status": "draft"}
        event = create_audit_event(
            "urn:nosedive:source-registry:test",
            "source.registered",
            "reviewer-1",
            "Initial registration",
            "1.0",
            None,
            state,
        )
        state["status"] = "tampered"
        self.repository.append(event)
        retrieved = self.repository.list_for(event.aggregate_id)
        self.assertEqual(retrieved[0].new_state["status"], "draft")

    def test_empty_actor_rejected(self):
        with self.assertRaises(ValueError):
            create_audit_event(
                "registry:test", "source.approved", " ",
                "Approval", "1.0", None, {"status": "approved"}
            )

    def test_empty_reason_rejected(self):
        with self.assertRaises(ValueError):
            create_audit_event(
                "registry:test", "source.approved", "reviewer-1",
                " ", "1.0", None, {"status": "approved"}
            )

if __name__ == "__main__":
    unittest.main(verbosity=2)
