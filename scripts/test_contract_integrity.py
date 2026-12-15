import sys
from copy import deepcopy
from datetime import datetime

def parse_date(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00"))

def check_integrity(data):
    errors = []

    collections = (
        "entities", "sources", "evidence",
        "assertions", "relationships", "observations",
    )

    indexes = {}

    for collection in collections:
        items = data.get(collection)

        if not isinstance(items, list):
            errors.append(f"Invalid collection: {collection}")
            indexes[collection] = set()
            continue

        ids = [
            item.get("id")
            for item in items
            if isinstance(item, dict) and isinstance(item.get("id"), str)
        ]

        if len(ids) != len(set(ids)):
            errors.append(f"Duplicate IDs in {collection}")

        indexes[collection] = set(ids)

    entities = indexes["entities"]
    sources = indexes["sources"]
    evidence = indexes["evidence"]

    def check_reference(ref, known, description):
        if ref not in known:
            errors.append(f"Unknown {description}: {ref}")

    def check_evidence_refs(item):
        links = item.get("evidence_links", [])
        seen = set()

        for link in links:
            if not isinstance(link, dict):
                errors.append("Invalid evidence link")
                continue

            ref = link.get("evidence_id")
            check_reference(ref, evidence, "evidence")

            if ref in seen:
                errors.append(f"Duplicate evidence link: {ref}")
            seen.add(ref)

    def check_period(item, description):
        start = item.get("valid_from")
        end = item.get("valid_until")

        if start is None or end is None:
            return

        try:
            if parse_date(start) > parse_date(end):
                errors.append(
                    f"Invalid {description} validity period: {item['id']}"
                )
        except (ValueError, TypeError, AttributeError):
            errors.append(
                f"Unparseable {description} validity period: {item['id']}"
            )

    for item in data.get("evidence", []):
        if isinstance(item, dict):
            check_reference(item.get("source_id"), sources, "source")

    for item in data.get("assertions", []):
        if not isinstance(item, dict):
            continue

        check_reference(
            item.get("subject_entity_id"), entities, "entity"
        )
        check_evidence_refs(item)

        if "object_entity_id" in item:
            check_reference(item["object_entity_id"], entities, "entity")

        check_period(item, "assertion")

    for item in data.get("relationships", []):
        if not isinstance(item, dict):
            continue

        check_reference(item.get("from_entity_id"), entities, "entity")
        check_reference(item.get("to_entity_id"), entities, "entity")
        check_evidence_refs(item)
        check_period(item, "relationship")

    for item in data.get("observations", []):
        if not isinstance(item, dict):
            continue

        check_reference(item.get("entity_id"), entities, "entity")
        check_evidence_refs(item)

    return errors

def fixture():
    return {
        "entities": [
            {
                "id": "urn:nosedive:entity:acme",
                "entity_type": "company",
                "primary_name": "Acme",
                "created_at": "2026-01-01T00:00:00Z",
            },
            {
                "id": "urn:nosedive:entity:partner",
                "entity_type": "company",
                "primary_name": "Partner",
                "created_at": "2026-01-01T00:00:00Z",
            },
        ],
        "sources": [
            {
                "id": "urn:nosedive:source:official",
                "source_type": "official_record",
                "uri": "https://example.org",
                "retrieved_at": "2026-01-01T00:00:00Z",
            }
        ],
        "evidence": [
            {
                "id": "urn:nosedive:evidence:record",
                "source_id": "urn:nosedive:source:official",
                "evidence_type": "document",
                "collected_at": "2026-01-01T00:00:00Z",
            }
        ],
        "assertions": [
            {
                "id": "urn:nosedive:assertion:founding",
                "subject_entity_id": "urn:nosedive:entity:acme",
                "predicate": "founded_in",
                "object_value": 2020,
                "assertion_kind": "source_reported",
                "evidence_links": [{"evidence_id": "urn:nosedive:evidence:record", "stance": "supports"}],
                "recorded_at": "2026-01-01T00:00:00Z",
                "valid_from": "2020-01-01T00:00:00Z",
                "valid_until": "2025-01-01T00:00:00Z",
            }
        ],
        "relationships": [
            {
                "id": "urn:nosedive:relationship:partnership",
                "from_entity_id": "urn:nosedive:entity:acme",
                "to_entity_id": "urn:nosedive:entity:partner",
                "relationship_type": "business_partner",
                "evidence_links": [{"evidence_id": "urn:nosedive:evidence:record", "stance": "supports"}],
                "recorded_at": "2026-01-01T00:00:00Z",
            }
        ],
        "observations": [
            {
                "id": "urn:nosedive:observation:revenue",
                "entity_id": "urn:nosedive:entity:acme",
                "metric": "annual_revenue",
                "value": 1250000,
                "observed_at": "2025-01-01T00:00:00Z",
                "recorded_at": "2026-01-01T00:00:00Z",
            }
        ],
    }

def main():
    tests = []

    def add(name, data, should_fail):
        tests.append((name, data, should_fail))

    add("valid graph", fixture(), False)

    case = fixture()
    case["assertions"][0]["subject_entity_id"] = "urn:nosedive:entity:unknown"
    add("missing assertion subject", case, True)

    case = fixture()
    case["evidence"][0]["source_id"] = "urn:nosedive:source:unknown"
    add("missing evidence source", case, True)

    case = fixture()
    case["assertions"][0]["evidence_links"] = [
        {"evidence_id": "urn:nosedive:evidence:unknown", "stance": "supports"}
    ]
    add("missing assertion evidence", case, True)

    case = fixture()
    case["assertions"][0]["evidence_links"].append(
        deepcopy(case["assertions"][0]["evidence_links"][0])
    )
    add("duplicate assertion evidence link", case, True)

    case = fixture()
    case["assertions"][0]["object_entity_id"] = "urn:nosedive:entity:unknown"
    add("missing assertion object entity", case, True)

    case = fixture()
    case["relationships"][0]["to_entity_id"] = "urn:nosedive:entity:unknown"
    add("missing relationship target", case, True)

    case = fixture()
    case["observations"][0]["entity_id"] = "urn:nosedive:entity:unknown"
    add("missing observation entity", case, True)

    case = fixture()
    case["observations"][0]["evidence_links"] = [
        {"evidence_id": "urn:nosedive:evidence:unknown", "stance": "supports"}
    ]
    add("missing optional observation evidence", case, True)

    duplicate_cases = (
        ("entities", "urn:nosedive:entity:acme"),
        ("sources", "urn:nosedive:source:official"),
        ("evidence", "urn:nosedive:evidence:record"),
        ("assertions", "urn:nosedive:assertion:founding"),
        ("relationships", "urn:nosedive:relationship:partnership"),
        ("observations", "urn:nosedive:observation:revenue"),
    )

    for collection, identifier in duplicate_cases:
        case = fixture()
        original = next(
            item for item in case[collection]
            if item["id"] == identifier
        )
        case[collection].append(deepcopy(original))
        add(f"duplicate ID in {collection}", case, True)

    case = fixture()
    case["assertions"][0]["valid_from"] = "2026-01-01T00:00:00Z"
    case["assertions"][0]["valid_until"] = "2025-01-01T00:00:00Z"
    add("reversed assertion period", case, True)

    case = fixture()
    case["relationships"][0]["valid_from"] = "2026-01-01T00:00:00Z"
    case["relationships"][0]["valid_until"] = "2025-01-01T00:00:00Z"
    add("reversed relationship period", case, True)

    case = fixture()
    case["assertions"][0]["valid_from"] = "invalid-date"
    case["assertions"][0]["valid_until"] = "2025-01-01T00:00:00Z"
    add("unparseable assertion period", case, True)

    case = fixture()
    case["relationships"][0]["valid_from"] = "invalid-date"
    case["relationships"][0]["valid_until"] = "2025-01-01T00:00:00Z"
    add("unparseable relationship period", case, True)

    case = fixture()
    case["assertions"][0]["valid_from"] = "2025-01-01T00:00:00Z"
    case["assertions"][0]["valid_until"] = "2025-01-01T00:00:00Z"
    add("equal assertion period boundaries", case, False)

    case = fixture()
    del case["assertions"][0]["valid_until"]
    add("open-ended assertion period", case, False)

    failures = 0

    for name, data, should_fail in tests:
        errors = check_integrity(deepcopy(data))
        passed = bool(errors) == should_fail

        if passed:
            print(f"PASS: {name}")
        else:
            failures += 1
            print(f"FAIL: {name}")
            for error in errors:
                print(f"  {error}")

    print(f"\nExecuted {len(tests)} integrity tests.")
    print(f"Failures: {failures}")

    if failures:
        print("INTEGRITY TESTS FAILED.")
        return 1

    print("ALL INTEGRITY TESTS PASSED.")
    return 0

if __name__ == "__main__":
    sys.exit(main())
