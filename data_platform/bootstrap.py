"""Application composition for the persistent Data Platform."""

from pathlib import Path

from data_platform.source_registry import SourceRegistry
from data_platform.storage import (
    SQLiteAuditRepository,
    SQLiteRegistryRepository,
    SQLiteStore,
)

def create_persistent_source_registry(database_path: str | Path) -> SourceRegistry:
    """Build a Source Registry backed by persistent SQLite repositories."""
    store = SQLiteStore(database_path)

    registry_repository = SQLiteRegistryRepository(store)
    audit_repository = SQLiteAuditRepository(store)

    return SourceRegistry(
        repository=registry_repository,
        audit_repository=audit_repository,
    )
