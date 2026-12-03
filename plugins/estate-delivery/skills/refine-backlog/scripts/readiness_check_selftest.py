#!/usr/bin/env python3
"""Run readiness_check.py against its fixtures. Exit 0 when every case behaves as specified."""

import csv
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
FIX = HERE / "fixtures"
EXPECTED = {"ONB-001": "READY", "ONB-002": "READY", "ONB-003": "REFINE", "ONB-004": "DISCOVERY"}


def run(*args):
    proc = subprocess.run([sys.executable, str(HERE / "readiness_check.py"), *map(str, args)], capture_output=True, text=True)
    return proc.returncode, proc.stdout


def main():
    failures = []
    code, out = run(FIX / "requirements.csv", "--raid-log", FIX / "RAID.md", "--format", "json")
    verdicts = {row["id"]: row["verdict"] for row in json.loads(out)["items"]}
    if code != 1:
        failures.append(f"full backlog: expected exit 1 because two items are not ready, got {code}")
    if verdicts != EXPECTED:
        failures.append(f"full backlog: expected {EXPECTED}, got {verdicts}")

    code, _ = run(FIX / "requirements.csv", "--raid-log", FIX / "RAID.md", "--ids", "ONB-001,ONB-002")
    if code != 0:
        failures.append(f"ready subset: expected exit 0, got {code}")

    code, out = run(FIX / "requirements.csv", "--format", "json")
    onb1 = next(r for r in json.loads(out)["items"] if r["id"] == "ONB-001")
    independent = onb1["criteria"]["Independent"]
    if independent["pass"] or "No RAID log" not in independent["reason"]:
        failures.append("no RAID log: a D-### number no log holds must not count as tracked")

    # A bakery item with no estimate, one untracked dependency and an implementation term:
    # the missing estimate counts once, so the item goes to refinement, not discovery.
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "bakery.csv"
        with path.open("w", newline="", encoding="utf-8") as handle:
            w = csv.writer(handle)
            w.writerow(["Requirement Number", "Name", "As A", "I Want To", "So That", "Acceptance Criteria",
                        "Priority", "Status", "Estimate Days", "Depends On", "Refinement Sessions"])
            w.writerow(["BAK-001", "Cake order", "counter clerk", "send each cake order to the API",
                        "the baker sees every order before the morning bake starts",
                        "Scenario: Order reaches the baker\nGiven a paid order\nWhen the clerk saves it\nThen the baker's list shows it",
                        "Must Have", "Approved", "", "D-001", ""])
        code, out = run(path, "--raid-log", FIX / "RAID.md", "--format", "json")
        bak = json.loads(out)["items"][0]
        if bak["verdict"] != "REFINE" or bak["criteria"]["Small"]["pass"] is not None:
            failures.append(f"missing estimate: expected REFINE with Small not graded, got {bak['verdict']} "
                            f"and Small {bak['criteria']['Small']['pass']}")

    code, _ = run(FIX / "requirements.csv", "--ids", "ONB-404")
    if code != 2:
        failures.append(f"unknown ID: expected exit 2, got {code}")

    for line in failures:
        print("FAIL " + line)
    print(f"{5 - len(failures)} of 5 cases passed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
