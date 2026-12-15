import json
import sys
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker

ROOT = Path(__file__).resolve().parents[1]
SCHEMA_DIR = ROOT / "shared" / "contracts" / "v1"

def main():
    schema_files = sorted(SCHEMA_DIR.glob("*.schema.json"))

    if not schema_files:
        print(f"ERROR: No schemas found in {SCHEMA_DIR}")
        return 1

    failures = 0

    for path in schema_files:
        try:
            schema = json.loads(path.read_text(encoding="utf-8"))
            Draft202012Validator.check_schema(schema)
            Draft202012Validator(
                schema,
                format_checker=FormatChecker()
            )
            print(f"VALID: {path.relative_to(ROOT)}")
        except Exception as error:
            failures += 1
            print(f"INVALID: {path.name}")
            print(f"  {error}")

    if failures:
        print(f"\nFailed: {failures}/{len(schema_files)}")
        return 1

    print(f"\nValidated {len(schema_files)} JSON Schema files.")
    return 0

if __name__ == "__main__":
    sys.exit(main())
