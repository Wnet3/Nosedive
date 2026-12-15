import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

SCRIPTS = [
    "validate_contracts.py",
    "test_contracts.py",
    "test_contract_integrity.py",
]

def main():
    results = []

    print("====================================")
    print("       NOSEDIVE VALIDATION")
    print("====================================")

    for script in SCRIPTS:
        path = ROOT / "scripts" / script

        print(f"\n>>> Running {script}")

        if not path.is_file():
            print(f"ERROR: Script not found: {path}")
            results.append((script, False))
            continue

        result = subprocess.run(
            [sys.executable, str(path)],
            cwd=ROOT,
        )

        success = result.returncode == 0
        results.append((script, success))

        print(f"RESULT: {'PASS' if success else 'FAIL'}")

    print("\n====================================")
    print("          FINAL SUMMARY")
    print("====================================")

    for script, success in results:
        print(f"{'PASS' if success else 'FAIL'}: {script}")

    failures = sum(not success for _, success in results)

    print(f"\nScripts executed: {len(results)}")
    print(f"Failures: {failures}")

    if failures:
        print("VALIDATION FAILED.")
        return 1

    print("ALL VALIDATION CHECKS PASSED.")
    return 0

if __name__ == "__main__":
    sys.exit(main())
