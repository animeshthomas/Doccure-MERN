import csv
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEST_FILE = ROOT / "test" / "security_and_code_quality_tests.py"
REPO_CSV = ROOT / "test" / "test_execution_results.csv"
PIPELINE_CSV = ROOT / "test" / "pipeline_test_execution_results.csv"


def run_security_tests():
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", str(TEST_FILE), "-v"],
        capture_output=True,
        text=True,
    )
    print(proc.stdout)
    if proc.stderr:
        print(proc.stderr)

    rows = []
    pattern = re.compile(r"^(.*?::(test_[^\s]+))\s+(PASSED|FAILED|SKIPPED|ERROR)\b")
    for line in proc.stdout.splitlines():
        m = pattern.match(line.strip())
        if m:
            raw = m.group(3)
            status = "PASS" if raw == "PASSED" else ("NOT_RUN" if raw == "SKIPPED" else "FAIL")
            rows.append((len(rows) + 1, m.group(2), status))

    with PIPELINE_CSV.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["id", "test_case_name", "status"])
        writer.writerows(rows)

    return proc.returncode == 0 and len(rows) > 0


def all_passed(csv_path: Path) -> bool:
    if not csv_path.exists():
        print(f"Missing CSV: {csv_path}")
        return False
    with csv_path.open("r", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        print(f"Empty CSV: {csv_path}")
        return False
    failed = [r for r in rows if r.get("status", "").strip() != "PASS"]
    if failed:
        print(f"Non-PASS rows in {csv_path.name}: {failed}")
        return False
    return True


if __name__ == "__main__":
    ok_run = run_security_tests()
    ok_repo = all_passed(REPO_CSV)
    ok_pipe = all_passed(PIPELINE_CSV)
    if not (ok_run and ok_repo and ok_pipe):
        sys.exit(1)
    print("GATE PASSED: Both repo and pipeline CSVs are 100% PASS.")
