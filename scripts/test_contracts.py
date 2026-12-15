import json
import sys
from copy import deepcopy
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker

ROOT = Path(__file__).resolve().parents[1]
SCHEMA_DIR = ROOT / "shared" / "contracts" / "v1"

NOW = "2026-12-15T01:00:00Z"

FIXTURES = {
    "entity": {
        "id": "urn:nosedive:entity:acme",
        "entity_type": "company",
        "primary_name": "Acme Corporation",
        "created_at": NOW,
    },
    "source": {
        "id": "urn:nosedive:source:official",
        "source_type": "official_record",
        "uri": "https://example.org/record",
        "retrieved_at": NOW,
    },
    "evidence": {
        "id": "urn:nosedive:evidence:record",
        "source_id": "urn:nosedive:source:official",
        "evidence_type": "document",
        "collected_at": NOW,
    },
    "assertion": {
        "id": "urn:nosedive:assertion:claim",
        "subject_entity_id": "urn:nosedive:entity:acme",
        "predicate": "founded_in",
        "object_value": 2020,
        "assertion_kind": "source_reported",
        "evidence_links": [{"evidence_id": "urn:nosedive:evidence:record", "stance": "supports"}],
        "recorded_at": NOW,
    },
    "relationship": {
        "id": "urn:nosedive:relationship:partnership",
        "from_entity_id": "urn:nosedive:entity:acme",
        "to_entity_id": "urn:nosedive:entity:partner",
        "relationship_type": "business_partner",
        "evidence_links": [{"evidence_id": "urn:nosedive:evidence:record", "stance": "supports"}],
        "recorded_at": NOW,
    },
    "observation": {
        "id": "urn:nosedive:observation:revenue",
        "entity_id": "urn:nosedive:entity:acme",
        "metric": "annual_revenue",
        "value": 1250000,
        "unit": "USD",
        "observed_at": NOW,
        "recorded_at": NOW,
    },
}

def main():
    checker = FormatChecker()
    total = 0
    failures = []

    def run_test(name, validator, instance, expected):
        nonlocal total
        total += 1
        actual = validator.is_valid(instance)

        if actual == expected:
            print(f"PASS: {name}")
        else:
            failures.append(name)
            print(f"FAIL: {name}")

    for name, fixture in FIXTURES.items():
        schema_path = SCHEMA_DIR / f"{name}.schema.json"

        if not schema_path.is_file():
            failures.append(f"{name}: missing schema")
            print(f"FAIL: missing schema {schema_path}")
            continue

        with schema_path.open(encoding="utf-8") as file:
            schema = json.load(file)

        Draft202012Validator.check_schema(schema)
        validator = Draft202012Validator(
            schema,
            format_checker=checker,
        )

        run_test(
            f"{name}: valid example",
            validator,
            deepcopy(fixture),
            True,
        )

        for required_field in schema.get("required", []):
            invalid = deepcopy(fixture)
            invalid.pop(required_field, None)
            run_test(
                f"{name}: missing required {required_field}",
                validator,
                invalid,
                False,
            )

        invalid = deepcopy(fixture)
        invalid["unexpected_field"] = "forbidden"
        run_test(
            f"{name}: additional property rejected",
            validator,
            invalid,
            False,
        )

        invalid = deepcopy(fixture)
        invalid["id"] = "invalid-id"
        run_test(
            f"{name}: invalid identifier",
            validator,
            invalid,
            False,
        )

        for field, definition in schema.get("properties", {}).items():
            if definition.get("format") == "date-time":
                invalid = deepcopy(fixture)
                invalid[field] = "not-a-date"
                run_test(
                    f"{name}: invalid date-time {field}",
                    validator,
                    invalid,
                    False,
                )

            if definition.get("format") == "uri":
                invalid = deepcopy(fixture)
                invalid[field] = "not a valid uri"
                run_test(
                    f"{name}: invalid URI {field}",
                    validator,
                    invalid,
                    False,
                )

            if "enum" in definition:
                invalid = deepcopy(fixture)
                invalid[field] = "__invalid_enum_value__"
                run_test(
                    f"{name}: invalid enum {field}",
                    validator,
                    invalid,
                    False,
                )

        if name == "assertion":
            invalid = deepcopy(fixture)
            invalid["evidence_links"][0]["stance"] = "invalid"
            run_test(
                "assertion: invalid evidence stance",
                validator,
                invalid,
                False,
            )

            invalid = deepcopy(fixture)
            invalid.pop("object_value")
            run_test(
                "assertion: missing object",
                validator,
                invalid,
                False,
            )

            invalid = deepcopy(fixture)
            invalid["object_entity_id"] = "urn:nosedive:entity:partner"
            run_test(
                "assertion: mutually exclusive objects",
                validator,
                invalid,
                False,
            )

            invalid = deepcopy(fixture)
            invalid["evidence_links"] = []
            run_test(
                "assertion: empty evidence list",
                validator,
                invalid,
                False,
            )

        if name == "relationship":
            invalid = deepcopy(fixture)
            invalid["evidence_links"] = []
            run_test(
                "relationship: empty evidence list",
                validator,
                invalid,
                False,
            )

        if name == "observation":
            invalid = deepcopy(fixture)
            invalid["evidence_links"] = [
                {"evidence_id": "urn:nosedive:evidence:record", "stance": "invalid"}
            ]
            run_test(
                "observation: invalid evidence stance",
                validator,
                invalid,
                False,
            )

    print(f"\nExecuted {total} contract tests.")
    print(f"Failures: {len(failures)}")

    if failures:
        print("CONTRACT TESTS FAILED.")
        return 1

    print("ALL CONTRACT TESTS PASSED.")
    return 0

if __name__ == "__main__":
    sys.exit(main())
