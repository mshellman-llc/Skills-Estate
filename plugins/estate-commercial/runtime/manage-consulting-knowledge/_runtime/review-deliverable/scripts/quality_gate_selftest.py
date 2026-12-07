#!/usr/bin/env python3
"""Self-test for the quality gate validator.

Every case asserts a behaviour the skill body promises. The rejection cases matter
more than the acceptance one: a gate that cannot refuse is not a gate.

    python3 quality_gate_selftest.py
"""

from __future__ import annotations

import copy
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from quality_gate import validate  # noqa: E402

PASSES = 0
FAILURES = []


def check(label, got, want):
    global PASSES
    if got == want:
        PASSES += 1
    else:
        FAILURES.append("{}: got {!r}, want {!r}".format(label, got, want))


def codes(record):
    return {f.code for f in validate(record).findings}


# Use a real artifact and a record written by check.py for the passing case. The
# rules folder is a one-rule fixture, so the test does not depend on the owner's rules.
TEMP = tempfile.TemporaryDirectory()
ROOT = Path(TEMP.name)
ARTIFACT = ROOT / "memo.md"
ARTIFACT.write_text("Support Operations owns the routing queue.\n", encoding="utf-8")
RULES = ROOT / "rules"
RULES.mkdir()
(RULES / "rules.md").write_text("Fixture rules file.\n", encoding="utf-8")
(RULES / "patterns.json").write_text(json.dumps({
    "version": 1, "config": {},
    "rules": [{"id": "fixture-residue", "class": "chat", "scope": "general", "status": "active",
               "weight": 3, "repair": "Delete it.", "pattern": r"\bI hope this helps\b"}]}), encoding="utf-8")
MODULE = HERE.parent
CHECKER = next((p for p in [MODULE / "_runtime/writing/scripts/check.py",
                            MODULE.parent / "writing/scripts/check.py"] if p.is_file()), None)
if CHECKER is None:
    print("SELFTEST FAILED: the writing check.py is missing")
    sys.exit(1)
ENV = dict(os.environ, WRITING_AGENT_HOME=str(ROOT / "agent-home"))
setup = subprocess.run([sys.executable, str(CHECKER), "--file", str(ARTIFACT), "--json",
                        "--rules-dir", str(RULES), "--receipt-dir", str(ROOT / "receipts")],
                       capture_output=True, text=True, env=ENV)
records = sorted((ROOT / "receipts").glob("*.json")) if (ROOT / "receipts").is_dir() else []
if setup.returncode or len(records) != 1:
    print("SELFTEST FAILED: check.py record setup\n" + setup.stdout + setup.stderr)
    sys.exit(1)
RECEIPT = records[0]

# A complete, releasable record. Every other case is a mutation of this one, so a
# failure points at the mutation rather than at incidental shape problems.
GOOD = {
    "artifact": {
        "id": "SOW-000181",
        "path": str(ARTIFACT),
        "type": "sow",
        "audience": "client",
        "client_prose": True,
        "contract_scope": True,
        "brand_render": False,
        "narrative_final": True,
    },
    "controls_selected": ["writing", "review-contract-scope"],
    "checks": [
        {"control": "writing", "verdict": "pass", "citation": "section 3, lines 40-58",
         "receipt": str(RECEIPT)},
        {"control": "review-contract-scope", "verdict": "pass", "citation": "scope table, rows 1-9"},
        {"control": "deal-desk-tieout", "verdict": "pass", "citation": "quote Q-000181, role rollup"},
        {"control": "brand-renderer", "verdict": "not_applicable"},
    ],
    "assertions": [
        {"id": "A1", "kind": "financial_figure", "supported_by": "deal-desk-tieout"},
        {"id": "A2", "kind": "contract_scope", "supported_by": "review-contract-scope"},
    ],
    "release": {"released": True},
    "hub_update": {"status": "written", "file": "07-deliverables-register.md"},
}

verdict = validate(GOOD)
check("complete record is valid", verdict.ok, True)
check("complete record releases", verdict.released, True)
check("complete record has no blockers", verdict.blockers, [])
relative_record = copy.deepcopy(GOOD)
relative_record["checks"][0]["receipt"] = str(RECEIPT.relative_to(ROOT))
check("library relative paths require an explicit base",
      "prose-path-base" in codes(relative_record), True)
check("library resolves a receipt with an explicit base",
      validate(relative_record, Path(TEMP.name)).released, True)

# The check.py record must cover this artifact's current bytes with a passing status.
OTHER = ROOT / "other.md"
OTHER.write_text("A different memo.\n", encoding="utf-8")
record = copy.deepcopy(GOOD)
record["artifact"]["path"] = str(OTHER)
check("a record for another file is rejected", "prose-receipt-invalid" in codes(record), True)
failing = json.loads(RECEIPT.read_text(encoding="utf-8"))
failing["status"] = "fail"
FAILING = ROOT / "failing-record.json"
FAILING.write_text(json.dumps(failing), encoding="utf-8")
record = copy.deepcopy(GOOD)
record["checks"][0]["receipt"] = str(FAILING)
check("a failing check.py record is rejected", "prose-receipt-invalid" in codes(record), True)
forged = json.loads(RECEIPT.read_text(encoding="utf-8"))
forged["sha256"] = "0" * 64
FORGED = ROOT / "forged-record.json"
FORGED.write_text(json.dumps(forged), encoding="utf-8")
record = copy.deepcopy(GOOD)
record["checks"][0]["receipt"] = str(FORGED)
check("a record whose hash does not match the file is rejected",
      "prose-receipt-invalid" in codes(record), True)
check("and it does not release", validate(record).released, False)

# Required fields.
for field in ("artifact", "controls_selected", "checks", "release", "hub_update"):
    record = copy.deepcopy(GOOD)
    del record[field]
    check("missing {} is rejected".format(field), "missing-field" in codes(record), True)

# A pass must cite something. This is the rule that stops a record from claiming a
# control ran when it was only named.
record = copy.deepcopy(GOOD)
record["checks"][0]["citation"] = ""
check("uncited pass is rejected", "uncited-pass" in codes(record), True)
check("uncited pass cannot release", validate(record).released, False)
record = copy.deepcopy(GOOD)
del record["checks"][0]["citation"]
check("absent citation is rejected", "uncited-pass" in codes(record), True)
record = copy.deepcopy(GOOD)
record["checks"][0]["citation"] = "   "
check("whitespace citation is rejected", "uncited-pass" in codes(record), True)

# Verdict vocabulary.
record = copy.deepcopy(GOOD)
record["checks"][0]["verdict"] = "probably fine"
check("unknown verdict is rejected", "check-verdict" in codes(record), True)

# not_applicable needs no citation.
record = copy.deepcopy(GOOD)
check("not_applicable without citation is accepted", validate(record).ok, True)

# The bypass regression: a narrative artifact marked final with no writing
# check at all must be refused, not waved through on the checker's reputation.
record = copy.deepcopy(GOOD)
record["checks"] = [c for c in record["checks"] if c["control"] != "writing"]
record["artifact"]["client_prose"] = False
record["assertions"] = []
check("narrative final without writing is rejected",
      "prose-receipt-missing" in codes(record), True)
check("and does not release", validate(record).released, False)

# The mention-is-not-enforcement regression: writing ran but left no receipt.
record = copy.deepcopy(GOOD)
del record["checks"][0]["receipt"]
check("writing without a receipt is rejected",
      "prose-receipt-missing" in codes(record), True)
record = copy.deepcopy(GOOD)
record["checks"][0]["receipt"] = "   "
check("whitespace receipt is rejected",
      "prose-receipt-missing" in codes(record), True)

# A non-final draft does not need the receipt yet.
record = copy.deepcopy(GOOD)
record["artifact"]["narrative_final"] = False
del record["checks"][0]["receipt"]
check("draft without receipt is accepted", validate(record).ok, True)

# Fail-closed: a financial figure with nothing behind it.
record = copy.deepcopy(GOOD)
record["assertions"][0]["supported_by"] = "tieout-that-never-ran"
check("unsupported financial figure fails closed", "fail-closed" in codes(record), True)
check("and does not release", validate(record).released, False)

# Fail-closed: the supporting check exists but did not pass.
record = copy.deepcopy(GOOD)
record["checks"][2]["verdict"] = "blocked"
check("blocked support fails closed", "fail-closed" in codes(record), True)

# Fail-closed: the supporting check passed but cites nothing.
record = copy.deepcopy(GOOD)
record["checks"][2]["citation"] = ""
check("uncited support fails closed", "fail-closed" in codes(record), True)

# A low-risk assertion class is not subject to the fail-closed rule.
record = copy.deepcopy(GOOD)
record["assertions"] = [{"id": "A3", "kind": "narrative", "supported_by": "nothing"}]
check("narrative assertion is not fail-closed", validate(record).ok, True)

# Release may not stand while a blocker stands.
record = copy.deepcopy(GOOD)
record["checks"][1]["verdict"] = "fail"
check("release with a failed check is rejected",
      "released-with-blockers" in codes(record), True)
check("and reports the blocker", validate(record).blockers != [], True)

# A blocked record that admits it is not released stays valid; it is an honest
# refusal, which the gate must permit.
record = copy.deepcopy(GOOD)
record["checks"][1]["verdict"] = "fail"
record["release"]["released"] = False
record["assertions"] = []
check("honest refusal is valid", validate(record).ok, True)
check("honest refusal does not release", validate(record).released, False)

# Routed controls: the artifact declares client prose, so writing must appear.
record = copy.deepcopy(GOOD)
record["checks"] = [c for c in record["checks"] if c["control"] != "writing"]
record["assertions"] = []
check("declared client prose requires writing",
      "unrouted-control" in codes(record), True)
record = copy.deepcopy(GOOD)
record["artifact"]["brand_render"] = True
record["checks"] = [c for c in record["checks"]
                    if c["control"] != "brand-renderer"]
check("declared brand render requires the renderer",
      "unrouted-control" in codes(record), True)

# A control the artifact declares cannot be waved off as not_applicable.
record = copy.deepcopy(GOOD)
record["artifact"]["brand_render"] = True
check("declared brand render with not_applicable is rejected",
      "unrouted-control" in codes(record), True)
check("declared brand render cannot release without its check",
      validate(record).released, False)
record = copy.deepcopy(GOOD)
record["checks"][1]["verdict"] = "not_applicable"
record["assertions"] = []
check("declared contract scope with not_applicable is rejected",
      "unrouted-control" in codes(record), True)
record = copy.deepcopy(GOOD)
record["artifact"]["brand_render"] = True
record["checks"][3] = {"control": "brand-renderer", "verdict": "blocked",
                       "citation": "no rendered output available"}
record["release"]["released"] = False
check("declared brand render with a blocked check is a valid refusal",
      validate(record).ok, True)
check("and the refusal does not release", validate(record).released, False)

# Decks (issue 169). estate-pursuit does not ship review-contract-scope, so a
# deck's scope claims are backed by build-deck's own check-deck-scope-claims.
DECK = {
    "artifact": {"id": "DECK-1", "path": str(ARTIFACT), "type": "deck", "audience": "client",
                 "client_prose": False, "contract_scope": True, "brand_render": False,
                 "narrative_final": False},
    "controls_selected": ["check-deck-scope-claims"],
    "checks": [{"control": "check-deck-scope-claims", "verdict": "pass",
                "citation": "scope-claims.json: 1 claim checked, 0 not supported"}],
    "assertions": [{"id": "A1", "kind": "contract_scope", "text": "Delivery of wedding cakes is out of scope.",
                    "supported_by": "check-deck-scope-claims"}],
    "release": {"released": True},
    "hub_update": {"status": "not_applicable"},
}
verdict = validate(DECK)
check("Example bakery pitch deck releases on its own scope check", verdict.released, True)
check("and is valid with no blockers", (verdict.ok, verdict.blockers), (True, []))
record = copy.deepcopy(DECK)
record["checks"][0]["verdict"] = "fail"
record["release"]["released"] = False
check("a failed deck scope check blocks release", validate(record).released, False)
record = copy.deepcopy(DECK)
record["checks"][0]["citation"] = ""
check("an uncited deck scope check fails closed", "fail-closed" in codes(record), True)
record = copy.deepcopy(DECK)
record["checks"][0]["verdict"] = "blocked"
record["release"]["released"] = False
check("a blocked deck scope check fails closed", "fail-closed" in codes(record), True)
# A passing check from an unrelated control cannot back a scope claim.
record = copy.deepcopy(DECK)
record["controls_selected"].append("deal-desk-tieout")
record["checks"].append({"control": "deal-desk-tieout", "verdict": "pass", "citation": "quote Q-1"})
record["assertions"][0]["supported_by"] = "deal-desk-tieout"
check("an unrelated passing check cannot back a scope claim", "fail-closed" in codes(record), True)
check("and the record does not release", validate(record).released, False)
# The statement-of-work control stays accepted.
record = copy.deepcopy(DECK)
record["controls_selected"] = ["review-contract-scope"]
record["checks"] = [{"control": "review-contract-scope", "verdict": "pass", "citation": "scope table"}]
record["assertions"][0]["supported_by"] = "review-contract-scope"
check("review-contract-scope still backs a scope claim", validate(record).released, True)
# A declared contract_scope artifact needs one of the two scope controls to have run.
record = copy.deepcopy(DECK)
record["controls_selected"] = ["writing"]
record["checks"] = [{"control": "writing", "verdict": "pass", "citation": "scan"}]
record["assertions"] = []
check("declared contract scope requires a scope control", "unrouted-control" in codes(record), True)

# Issue 121: a journey map declares its evidence contract. An evidence-core pass on another
# artifact's contract, such as the discovery ledger's, does not check the map.
record = copy.deepcopy(GOOD)
record["artifact"]["evidence_contract"] = "journey_map"
record["controls_selected"].append("evidence-core")
record["checks"].append({"control": "evidence-core", "verdict": "pass", "citation": "gate-report.json",
                         "artifact_type": "discovery_synthesis"})
check("evidence-core run on another contract is rejected", "evidence-contract-mismatch" in codes(record), True)
check("and the record does not release", validate(record).released, False)
record["checks"][-1]["artifact_type"] = "journey_map"
check("evidence-core run on the declared contract releases", validate(record).released, True)
del record["checks"][-1]["artifact_type"]
check("a pass that names no contract is rejected", "evidence-contract-mismatch" in codes(record), True)
record["checks"].pop()
record["controls_selected"].remove("evidence-core")
check("a declared contract needs an evidence-core check", "evidence-contract-missing" in codes(record), True)
record["artifact"]["evidence_contract"] = " "
check("a blank contract name is rejected", "evidence-contract-shape" in codes(record), True)

# Structural refusals.
check("non-object record is rejected", "shape" in codes([]), True)
record = copy.deepcopy(GOOD)
record["checks"] = []
check("empty checks list is rejected", "no-checks" in codes(record), True)
record = copy.deepcopy(GOOD)
record["checks"] = "writing passed"
check("checks as a string is rejected", "no-checks" in codes(record), True)
record = copy.deepcopy(GOOD)
record["checks"].append({"control": "writing", "verdict": "pass", "citation": "again"})
check("duplicate control is rejected", "duplicate-check" in codes(record), True)
record = copy.deepcopy(GOOD)
record["checks"].append({"verdict": "pass", "citation": "somewhere"})
check("check with no control is rejected", "check-control" in codes(record), True)
record = copy.deepcopy(GOOD)
record["hub_update"] = {}
check("hub_update without status is rejected", "hub-update" in codes(record), True)
check("invalid hub status cannot release", validate(record).released, False)
record = copy.deepcopy(GOOD)
record["artifact"] = "SOW-000181"
check("artifact as a string is rejected", "artifact-shape" in codes(record), True)

# Issue 178: an honest blocked record is valid. The supporting check is blocked and
# the record says it is not released, so the gate reports the blocker and exits 0.
record = copy.deepcopy(GOOD)
record["checks"][2]["verdict"] = "blocked"
record["release"]["released"] = False
verdict = validate(record)
check("an honest blocked record is valid", verdict.ok, True)
check("and it does not release", verdict.released, False)
check("and it still reports the blocker", bool(verdict.blockers), True)
blocked_path = Path(TEMP.name) / "blocked-record.json"
blocked_path.write_text(json.dumps(record), encoding="utf-8")
check("the command exits 0 on an honest blocked record",
      subprocess.run([sys.executable, str(HERE / "quality_gate.py"), str(blocked_path)],
                     capture_output=True, text=True).returncode, 0)
record["release"]["released"] = True
check("the same record claiming release is invalid", validate(record).ok, False)

if FAILURES:
    print("SELFTEST FAILED")
    for line in FAILURES:
        print("  {}".format(line))
    sys.exit(1)
print("{} assertions passed".format(PASSES))
print("SELFTEST PASSED")
