import tempfile
import unittest
from pathlib import Path

from data_platform.bootstrap import create_persistent_source_registry
from data_platform.source_registry.service import RegistryError

class PersistentRegistryIntegrationTests(unittest.TestCase):
    def test_registry_and_audit_survive_service_restart(self):
        from test_source_registry import make_entry, NOW

        with tempfile.TemporaryDirectory() as directory:
            database = Path(directory) / "nosedive.db"

            registry = create_persistent_source_registry(database)
            entry = registry.register(make_entry())
            registry.approve(entry["registry_id"], "reviewer-1", NOW)

            registry_after_restart = create_persistent_source_registry(database)
            persisted = registry_after_restart.get(entry["registry_id"])
            events = registry_after_restart.audit_repository.list_for(
                entry["registry_id"]
            )

            self.assertEqual(persisted["status"], "approved")
            self.assertEqual(
                [event.action for event in events],
                ["source.registered", "source.approved"],
            )
            self.assertEqual(events[1].actor, "reviewer-1")
            self.assertTrue(registry_after_restart.is_authorized(entry["registry_id"]))

if __name__ == "__main__":
    unittest.main(verbosity=2)
