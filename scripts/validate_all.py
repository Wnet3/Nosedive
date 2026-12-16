import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

CHECKS = [
    ("validate_contracts.py", [sys.executable, "scripts/validate_contracts.py"]),
    ("test_contracts.py", [sys.executable, "scripts/test_contracts.py"]),
    ("test_contract_integrity.py", [sys.executable, "scripts/test_contract_integrity.py"]),
    ("test_source_registry.py", [
        sys.executable, "-m", "unittest",
        "discover", "-s", "tests", "-p", "test_source_registry.py", "-v"
    ]),
    ("test_audit_repository.py", [
        sys.executable, "-m", "unittest",
        "discover", "-s", "tests", "-p", "test_audit_repository.py", "-v"
    ]),
    ("test_sqlite_persistence.py", [
        sys.executable, "-m", "unittest",
        "discover", "-s", "tests", "-p", "test_sqlite_persistence.py", "-v"
    ]),

    ("test_persistent_registry_integration.py", [
        sys.executable, "-m", "unittest",
        "discover", "-s", "tests",
        "-p", "test_persistent_registry_integration.py", "-v"
    ]),

]

def main():
    results = []
    print("====================================")
    print("       NOSEDIVE VALIDATION")
    print("====================================")

    for name, command in CHECKS:
        print(f"\n>>> Running {name}", flush=True)
        result = subprocess.run(command, cwd=ROOT)
        success = result.returncode == 0
        results.append((name, success))
        print(f"RESULT: {'PASS' if success else 'FAIL'}", flush=True)

    print("\n====================================")
    print("          FINAL SUMMARY")
    print("====================================")
    for name, success in results:
        print(f"{'PASS' if success else 'FAIL'}: {name}")

    failures = sum(not success for _, success in results)
    print(f"\nChecks executed: {len(results)}")
    print(f"Failures: {failures}")
    print("ALL VALIDATION CHECKS PASSED." if failures == 0 else "VALIDATION FAILED.")
    return 0 if failures == 0 else 1

if __name__ == "__main__":
    raise SystemExit(main())
