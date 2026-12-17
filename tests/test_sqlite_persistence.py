import tempfile
import unittest
from pathlib import Path

from data_platform.audit import create_audit_event
from data_platform.storage import (
    SQLiteAuditRepository,
    SQLiteRegistryRepository,
    SQLiteStore,
)

class SQLitePersistenceTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database = Path(self.temp_dir.name) / "nosedive.db"
        self.store = SQLiteStore(self.database)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_registry_survives_reopening_database(self):
        repository = SQLiteRegistryRepository(self.store)
        entry = {
            "registry_id": "urn:nosedive:registry:test-1",
            "source_id": "urn:nosedive:source:test-1",
            "status": "approved",
        }
        repository.save(entry)

        reopened = SQLiteRegistryRepository(SQLiteStore(self.database))
        self.assertEqual(reopened.get(entry["registry_id"]), entry)
        self.assertEqual(reopened.all(), [entry])

    def test_audit_survives_reopening_database(self):
        repository = SQLiteAuditRepository(self.store)
        event = create_audit_event(
            aggregate_id="urn:nosedive:registry:test-1",
            action="source.approved",
            actor="reviewer-1",
            reason="Policy reviewed",
            policy_version="1.0",
            previous_state={"status": "draft"},
            new_state={"status": "approved"},
        )
        repository.append(event)

        reopened = SQLiteAuditRepository(SQLiteStore(self.database))
        events = reopened.list_for(event.aggregate_id)

        self.assertEqual(len(events), 1)
        self.assertEqual(events[0], event)

    def test_duplicate_audit_event_rejected(self):
        repository = SQLiteAuditRepository(self.store)
        event = create_audit_event(
            "urn:nosedive:registry:test-1",
            "source.approved",
            "reviewer-1",
            "Policy reviewed",
            "1.0",
            {"status": "draft"},
            {"status": "approved"},
        )
        repository.append(event)
        with self.assertRaises(Exception):
            repository.append(event)

    def test_registry_duplicate_source_id_rejected(self):
        repository = SQLiteRegistryRepository(self.store)
        repository.save({
            "registry_id": "urn:nosedive:registry:one",
            "source_id": "urn:nosedive:source:shared",
            "status": "draft",
        })
        with self.assertRaises(Exception):
            repository.save({
                "registry_id": "urn:nosedive:registry:two",
                "source_id": "urn:nosedive:source:shared",
                "status": "draft",
            })

if __name__ == "__main__":
    unittest.main(verbosity=2)
