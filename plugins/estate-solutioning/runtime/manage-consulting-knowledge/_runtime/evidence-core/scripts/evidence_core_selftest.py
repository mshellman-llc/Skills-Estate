from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
from evidence_core import SOURCE_AUTHORITY_CAPS, EvidenceCore  # noqa: E402

core = EvidenceCore(ROOT / "reference" / "artifact-registry.json")
cases = [
    ("rich-solution-ledger.json", "solution_brief", "Sufficient", "solution_brief"),
    ("sparse-solution-ledger.json", "solution_brief", "Insufficient", "readiness_gap_memo"),
    ("conflicting-solution-ledger.json", "solution_brief", "Insufficient", "readiness_gap_memo"),
    ("stale-rom-ledger.json", "rom", "Insufficient", "readiness_gap_memo"),
]
failed = False
for filename, artifact_type, status, output in cases:
    ledger = json.loads((ROOT / "fixtures" / filename).read_text(encoding="utf-8"))
    result = core.evaluate(ledger, artifact_type)
    passed = result.status == status and result.outputArtifactType == output
    failed = failed or not passed
    print(f"{filename}: observed={result.status}/{result.outputArtifactType} expected={status}/{output} pass={passed}")

# Discovery synthesis: one interview passes when every claim gives its source
# location and the single-source limit is stated as a gap.
synthesis = json.loads((ROOT / "fixtures" / "discovery-synthesis-ledger.json").read_text(encoding="utf-8"))


def synthesis_case(label: str, ledger: dict, status: str) -> None:
    global failed
    result = core.evaluate(ledger, "discovery_synthesis")
    passed = result.status == status and not result.findings
    failed = failed or not passed
    print(f"discovery-synthesis {label}: observed={result.status} expected={status} pass={passed}")


synthesis_case("single interview, limit stated", synthesis, "Sufficient")

unstated = copy.deepcopy(synthesis)
unstated["claims"] = [c for c in unstated["claims"] if c.get("gapKind") != "single_source"]
synthesis_case("single interview, limit unstated", unstated, "Insufficient")

unlocated = copy.deepcopy(synthesis)
unlocated["claims"][0].pop("sourceLocations")
synthesis_case("finding without source location", unlocated, "Insufficient")

open_gap = copy.deepcopy(synthesis)
open_gap["claims"][4]["closureCondition"] = None
synthesis_case("open question without closure", open_gap, "Insufficient")

corroborated = copy.deepcopy(synthesis)
corroborated["claims"][5].update({
    "statement": "Neither interview covered what the bakery would pay for an ordering tool.",
    "status": "Unknown", "sourceIds": [], "sourceLocations": [], "gapKind": None,
    "closureCondition": "Ask about budget in the next owner interview."})
corroborated["sources"].append({**corroborated["sources"][0], "sourceId": "SRC-002",
                                "title": "Discovery interview with a delivery driver",
                                "locator": "fixture://discovery-synthesis/driver-interview",
                                "interviewees": ["delivery driver"]})
corroborated["claims"][1]["sourceIds"].append("SRC-002")
corroborated["claims"][1]["sourceLocations"].append({"sourceId": "SRC-002", "location": "00:02:10"})
synthesis_case("two interviewees, no limit needed", corroborated, "Sufficient")

# Conditional coverage: a load-bearing Unknown or Contested claim, or a
# load-bearing open conflict, leaves its domains Conditional when it has an
# owner, a closure condition, affected domains and a stop rule. Missing any one
# keeps it a blocker, and the gate routes to the readiness memo.
FOUR = ("owner", "closureCondition", "affectedDomains", "stopRule")


def gate_case(label: str, ledger: dict, artifact_type: str, status: str, output: str, check=None) -> None:
    global failed
    result = core.evaluate(ledger, artifact_type)
    passed = result.status == status and result.outputArtifactType == output and (check is None or check(result))
    failed = failed or not passed
    print(f"{label}: observed={result.status}/{result.outputArtifactType} expected={status}/{output} pass={passed}")


def listed(entries, key: str, item_id: str, missing=None) -> bool:
    return any(entry.get(key) == item_id and (missing is None or missing in entry.get("missingConditions", []))
               for entry in entries)


# The fictional bakery till rollout from issue 140: the unknown till count is
# carried as the install item's high bound, with an owner, a closure condition
# and a stop rule.
bakery = json.loads((ROOT / "fixtures" / "bakery-rom-conditional-ledger.json").read_text(encoding="utf-8"))
gate_case("bakery rom, unknown till count with all four conditions", bakery, "rom", "Conditional", "rom",
          lambda r: not r.blockers and not r.findings and listed(r.openItems, "claimId", "CLM-008")
          and r.domainCoverage["workstream effort"] == "Conditional")

for name in FOUR:
    if name == "affectedDomains":
        continue  # a claim's affected domains are its required `domains`; the conflict cases cover this one
    for blank in (None, "", "  "):
        case = copy.deepcopy(bakery)
        case["claims"][7][name] = blank
        gate_case(f"bakery rom, claim {name}={blank!r}", case, "rom", "Insufficient", "readiness_gap_memo",
                  lambda r, n=name: listed(r.blockers, "claimId", "CLM-008", n) and not r.openItems)

# The issue's reproduction as filed had an owner and a closure condition but no
# stop rule; that remains a blocker, and the blocker says what is missing.
as_filed = copy.deepcopy(bakery)
as_filed["claims"][7].pop("stopRule")
gate_case("bakery rom as filed, no stop rule", as_filed, "rom", "Insufficient", "readiness_gap_memo",
          lambda r: listed(r.blockers, "claimId", "CLM-008", "stopRule"))

# The ledger validator's errors do not change: an open item without an owner
# still raises LOAD_BEARING_OWNER, and one without a closure condition still
# raises LOAD_BEARING_CLOSURE. A missing stop rule adds no validator error.
codes = {}
for name in ("owner", "closureCondition", "stopRule"):
    case = copy.deepcopy(bakery)
    case["claims"][7].pop(name)
    codes[name] = sorted(f.code for f in core.validate_ledger(case))
validator_passed = codes == {"owner": ["LOAD_BEARING_OWNER"], "closureCondition": ["LOAD_BEARING_CLOSURE"], "stopRule": []}
failed = failed or not validator_passed
print(f"validator errors unchanged: observed={codes} pass={validator_passed}")

# A claim that names no domain is a validator error, so it never passes as Conditional.
nameless = copy.deepcopy(bakery)
nameless["claims"][7]["domains"] = []
gate_case("bakery rom, claim with no affected domains", nameless, "rom", "Insufficient", "readiness_gap_memo",
          lambda r: any(f.code == "CLAIM_DOMAIN" for f in r.findings))

conflict = {
    "conflictId": "CNF-001", "claimIds": ["CLM-002", "CLM-006"], "materiality": "load_bearing", "status": "open",
    "description": "The effort model and the operations team disagree on the hours per till.",
    "resolutionClaimId": None, "owner": "ops lead", "closureCondition": "time one install in a pilot store",
    "affectedDomains": ["workstream effort", "range reopeners"],
    "stopRule": "Do not narrow the install range until a pilot install is timed.",
}
conflicted = copy.deepcopy(bakery)
conflicted["conflicts"] = [conflict]
gate_case("bakery rom, open conflict with all four conditions", conflicted, "rom", "Conditional", "rom",
          lambda r: not r.blockers and listed(r.openItems, "conflictId", "CNF-001"))
for name in FOUR:
    for blank in (None, [] if name == "affectedDomains" else "  "):
        case = copy.deepcopy(conflicted)
        case["conflicts"][0][name] = blank
        gate_case(f"bakery rom, conflict {name}={blank!r}", case, "rom", "Insufficient", "readiness_gap_memo",
                  lambda r, n=name: listed(r.blockers, "conflictId", "CNF-001", n))

business_case = json.loads((ROOT / "fixtures" / "business-case-conditional-ledger.json").read_text(encoding="utf-8"))
gate_case("business case, unpriced investment item with all four conditions", business_case, "business_case",
          "Conditional", "business_case",
          lambda r: not r.blockers and listed(r.openItems, "claimId", "CLM-009")
          and r.domainCoverage["investment"] == "Conditional")
unruled = copy.deepcopy(business_case)
unruled["claims"][8]["stopRule"] = None
gate_case("business case, unpriced item without a stop rule", unruled, "business_case",
          "Insufficient", "readiness_gap_memo", lambda r: listed(r.blockers, "claimId", "CLM-009", "stopRule"))


def contract_ledger(artifact_type: str) -> dict:
    """A synthetic ledger that covers every required domain, plus one open item in the first."""
    domains = core.contracts[artifact_type]["requiredDomains"]
    source = {"sourceType": "meeting_transcript", "authority": 70, "observedAt": "2026-11-18T12:00:00Z",
              "effectiveAt": None, "supersedes": [], "notes": None}
    claims = [{"claimId": f"CLM-{index:03d}", "statement": f"Synthetic statement for {domain}.", "status": "Confirmed",
               "sourceIds": ["SRC-001"], "sourceLocations": [{"sourceId": "SRC-001", "location": f"00:0{index % 10}:00"}],
               "asOf": "2026-11-18T12:00:00Z", "loadBearing": True, "domains": [domain],
               "confidenceRationale": None, "closureCondition": None, "owner": None}
              for index, domain in enumerate(domains, start=1)]
    executed_domains = core.contracts[artifact_type].get("executedDomains", [])
    executed_source = {**source, "sourceId": "SRC-003", "sourceType": "executed_contract", "authority": 100,
                       "title": "Signed agreement (synthetic)", "locator": "fixture://signed", "interviewees": []}
    for claim in claims:
        if claim["domains"][0] in executed_domains:
            claim["executed"] = True
            claim["sourceIds"] = ["SRC-003"]
            claim["sourceLocations"] = [{"sourceId": "SRC-003", "location": "page 9"}]
    claims.append({"claimId": "CLM-900", "statement": f"One open item in {domains[0]}.", "status": "Unknown",
                   "sourceIds": [], "sourceLocations": [], "asOf": "2026-11-18T12:00:00Z", "loadBearing": True,
                   "domains": [domains[0]], "confidenceRationale": None, "owner": "synthetic owner",
                   "closureCondition": "synthetic closing step", "stopRule": "Hold the dependent work until it closes."})
    for rule in core.contracts[artifact_type].get("traceRules", []):
        targets = [c["claimId"] for c in claims if set(c["domains"]) & set(rule["tracesToDomains"])]
        for claim in claims:
            if rule["domain"] in claim["domains"]:
                claim["tracesTo"] = targets
    return {"ledgerVersion": "0.1.0", "asOf": "2026-11-18T12:00:00Z",
            "context": {"clientId": "client-synthetic", "clientName": "Synthetic client", "scopeType": "opportunity",
                        "contextId": "opp-synthetic"},
            "sources": [{**source, "sourceId": "SRC-001", "title": "First synthetic session", "locator": "fixture://one",
                         "interviewees": ["first person"]},
                        {**source, "sourceId": "SRC-002", "title": "Second synthetic session", "locator": "fixture://two",
                         "interviewees": ["second person"]}] + ([executed_source] if executed_domains else []),
            "claims": claims, "conflicts": [], "coverage": []}


# Every contract routes the same way: Conditional allows the full artifact with
# the open item listed, and Insufficient produces the readiness memo.
for artifact_type in core.contracts:
    ledger = contract_ledger(artifact_type)
    ledger["claims"][0]["sourceIds"].append("SRC-002")
    ledger["claims"][0]["sourceLocations"].append({"sourceId": "SRC-002", "location": "00:01:00"})
    gate_case(f"{artifact_type} contract, conditional open item", ledger, artifact_type, "Conditional", artifact_type,
              lambda r: listed(r.openItems, "claimId", "CLM-900") and not r.terminal)
    ledger["claims"][-1]["stopRule"] = None
    gate_case(f"{artifact_type} contract, open item without a stop rule", ledger, artifact_type, "Insufficient",
              "readiness_gap_memo", lambda r: r.terminal and r.conclusionForce == "stop")

# Issue 192: the charter has a callable evidence contract. A complete ledger passes;
# absent handoff coverage or an unsigned commitment stops mobilization.
charter = contract_ledger("project_charter")
charter["claims"] = [c for c in charter["claims"] if c["claimId"] != "CLM-900"]
gate_case("charter with signed agreement and handoff evidence", charter, "project_charter",
          "Sufficient", "project_charter", lambda r: not r.terminal)
for domain in ("accepted handoff", "executed commitment"):
    absent = copy.deepcopy(charter)
    absent["claims"] = [c for c in absent["claims"] if domain not in c["domains"]]
    gate_case("charter missing " + domain, absent, "project_charter", "Insufficient",
              "readiness_gap_memo", lambda r: r.terminal)

# Issue 175: an unsigned deal cannot pass the handoff contract. The only claim in
# the executed commitment domain says the invented bakery's agreement is unsigned,
# so the domain stays Insufficient and the output is the readiness memo.
unsigned = contract_ledger("sales_to_delivery_handoff")
for claim in unsigned["claims"]:
    if claim["domains"][0] == "executed commitment" and claim["claimId"] != "CLM-900":
        claim["statement"] = "The agreement with the bakery is not signed."
        claim.pop("executed", None)
unsigned["claims"] = [c for c in unsigned["claims"] if c["claimId"] != "CLM-900"]
gate_case("handoff contract, unsigned deal is not an executed commitment", unsigned, "sales_to_delivery_handoff",
          "Insufficient", "readiness_gap_memo",
          lambda r: r.terminal and r.domainCoverage["executed commitment"] == "Insufficient"
          and any(b["domain"] == "executed commitment" for b in r.blockers))
signed = copy.deepcopy(unsigned)
for claim in signed["claims"]:
    if claim["domains"][0] == "executed commitment":
        claim["statement"] = "The agreement with the bakery was signed on 2026-08-01."
        claim["executed"] = True
gate_case("handoff contract, signed deal covers the executed commitment", signed, "sales_to_delivery_handoff",
          "Sufficient", "sales_to_delivery_handoff", lambda r: not r.terminal)

# Issue 184: the executed flag needs an executed_contract source behind it. A claim
# flagged executed on a working draft (an invented bakery agreement) stays Insufficient.
drafted = copy.deepcopy(signed)
drafted["sources"][2].update(sourceType="current_sow", authority=95, title="Bakery agreement, working draft, not for signature")
gate_case("handoff contract, executed flag on a draft source is refused", drafted, "sales_to_delivery_handoff",
          "Insufficient", "readiness_gap_memo",
          lambda r: r.terminal and r.domainCoverage["executed commitment"] == "Insufficient")

# Issue 185: the blocker keeps the owner, closure condition and stop rule the ledger already names.
owned = copy.deepcopy(unsigned)
owned["claims"].append({"claimId": "CLM-950", "statement": "Both parties have not yet signed.", "status": "Unknown",
                        "sourceIds": [], "sourceLocations": [], "asOf": "2026-11-18T12:00:00Z", "loadBearing": True,
                        "domains": ["executed commitment"], "confidenceRationale": None, "owner": "Bakery owner",
                        "closureCondition": "Both parties sign", "stopRule": "No handoff until signed"})
gate_case("handoff contract, the executed commitment blocker keeps the named owner", owned, "sales_to_delivery_handoff",
          "Insufficient", "readiness_gap_memo",
          lambda r: not r.ownershipGaps and any(b["domain"] == "executed commitment" and b["owner"] == "Bakery owner"
                                                and b["closureCondition"] == "Both parties sign" for b in r.blockers))

# Issue 161: a rate card or commercial policy is its own source type, capped at
# 85. The fictional Riverbend Library (synthetic) Deal Desk ledger carries its
# margin floor from a commercial_policy source; a type outside the table or a
# score above the cap still fails.
riverbend = contract_ledger("deal_desk")
riverbend["context"]["clientName"] = "Riverbend Library (synthetic)"
riverbend["sources"][0].update(sourceType="commercial_policy", authority=85, title="Rate card (synthetic)")
policy_ok = core.evaluate(riverbend, "deal_desk")
policy_codes = [item.code for item in core.validate_ledger(riverbend)]
policy_passed = (policy_ok.status == "Conditional" and "SOURCE_TYPE" not in policy_codes
                 and SOURCE_AUTHORITY_CAPS.get("commercial_policy") == 85)
failed = failed or not policy_passed
print(f"commercial_policy source type accepted for deal_desk: observed={policy_ok.status} pass={policy_passed}")
riverbend["sources"][0]["authority"] = 90
capped = [item.code for item in core.validate_ledger(riverbend)]
capped_passed = "SOURCE_AUTHORITY_CAP" in capped
failed = failed or not capped_passed
print(f"commercial_policy authority above 85 is capped: pass={capped_passed}")
schema_types = json.loads((ROOT / "schemas" / "evidence-ledger.schema.json").read_text(encoding="utf-8"))["$defs"]["source"]["properties"]["sourceType"]["enum"]
import ledger_events  # noqa: E402
types_passed = ("commercial_policy" in schema_types and "commercial_policy" in ledger_events.SOURCE_TYPES
                and set(schema_types) == set(SOURCE_AUTHORITY_CAPS) == ledger_events.SOURCE_TYPES)
failed = failed or not types_passed
print(f"source type lists agree across core, schema and ledger_events: pass={types_passed}")

# The command line exits 0 for a Conditional result and 1 for the readiness memo.
import subprocess  # noqa: E402
import tempfile  # noqa: E402

with tempfile.TemporaryDirectory() as directory:
    filed = Path(directory) / "as-filed.json"
    filed.write_text(json.dumps(as_filed), encoding="utf-8")
    exits = [subprocess.run([sys.executable, str(HERE / "evidence_core.py"), str(path), "rom"],
                            capture_output=True, text=True).returncode
             for path in (ROOT / "fixtures" / "bakery-rom-conditional-ledger.json", filed)]
cli_passed = exits == [0, 1]
failed = failed or not cli_passed
print(f"command line exit codes conditional/insufficient: observed={exits} pass={cli_passed}")

# Issue 121: a journey map has its own contract. The fictional Riverbend Library (synthetic) renewal
# map passes when each entry is located or labeled a hypothesis and each opportunity traces to a
# sourced pain point. An opportunity with no pain point behind it, or an unlabeled unsourced
# entry, stops the map; the discovery synthesis contract never checks either.
journey = contract_ledger("journey_map")
journey["claims"] = [c for c in journey["claims"] if c["claimId"] != "CLM-900"]
gate_case("journey map, located entries and traced opportunity", journey, "journey_map", "Sufficient", "journey_map",
          lambda r: not r.terminal)
untraced = copy.deepcopy(journey)
untraced["claims"][3].pop("tracesTo")
gate_case("journey map, opportunity with no pain point behind it", untraced, "journey_map", "Insufficient",
          "readiness_gap_memo", lambda r: any(b.get("claimId") == "CLM-004" and "trace" in b["reason"] for b in r.blockers))
wrong_domain = copy.deepcopy(journey)
wrong_domain["claims"][3]["tracesTo"] = ["CLM-001"]
gate_case("journey map, opportunity traced to a lane entry, not a pain point", wrong_domain, "journey_map",
          "Insufficient", "readiness_gap_memo", lambda r: r.terminal)
hypothesis_pain = copy.deepcopy(journey)
hypothesis_pain["claims"][1].update(status="Inferred", sourceIds=[], sourceLocations=[], gapKind="hypothesis",
                                    confidenceRationale="Reasoned from the renewal desk's opening hours.")
gate_case("journey map, sourced opportunity traced to a hypothesis pain point", hypothesis_pain, "journey_map",
          "Insufficient", "readiness_gap_memo", lambda r: any(b.get("claimId") == "CLM-004" for b in r.blockers))
hypothesis_pain["claims"][3].update(status="Inferred", sourceIds=[], sourceLocations=[], gapKind="hypothesis",
                                    confidenceRationale="Reasoned from the same opening hours.")
gate_case("journey map, hypothesis opportunity traced to a hypothesis pain point", hypothesis_pain, "journey_map",
          "Conditional", "journey_map", lambda r: not r.terminal)
unlabeled = copy.deepcopy(journey)
unlabeled["claims"][0].update(status="Inferred", sourceIds=[], sourceLocations=[])
gate_case("journey map, lane entry with no source and no hypothesis label", unlabeled, "journey_map",
          "Insufficient", "readiness_gap_memo", lambda r: any(b.get("claimId") == "CLM-001" for b in r.blockers))
unlocated_lane = copy.deepcopy(journey)
unlocated_lane["claims"][2]["sourceLocations"] = []
gate_case("journey map, blueprint step without a source location", unlocated_lane, "journey_map",
          "Insufficient", "readiness_gap_memo", lambda r: any(b.get("claimId") == "CLM-003" for b in r.blockers))
no_reason = copy.deepcopy(hypothesis_pain)
no_reason["claims"][1]["confidenceRationale"] = None
gate_case("journey map, hypothesis without its reasoning", no_reason, "journey_map",
          "Insufficient", "readiness_gap_memo", lambda r: any(b.get("claimId") == "CLM-002" for b in r.blockers))
# Issue 151: a source location written as text is a finding, not a crash.
texty = copy.deepcopy(journey)
texty["claims"][0]["sourceLocations"] = ["SRC-001 page 2"]
for contract in ("journey_map", "business_case"):
    try:
        result = core.evaluate(texty, contract)
        text_passed = any(item.code == "CLAIM_LOCATION_MALFORMED" for item in result.findings) and result.terminal
    except AttributeError:
        text_passed = False
    failed = failed or not text_passed
    print(f"source location as text is reported as a finding, not a crash ({contract}): pass={text_passed}")
texty["claims"][0]["sourceLocations"] = "SRC-001 page 2"
shape_passed = any(item.code == "CLAIM_LOCATION_MALFORMED" for item in core.evaluate(texty, "journey_map").findings)
failed = failed or not shape_passed
print(f"sourceLocations that is not a list is reported as a finding: pass={shape_passed}")

opportunity = json.loads((ROOT / "fixtures" / "rich-solution-ledger.json").read_text(encoding="utf-8"))
opportunity.pop("engagement")
opportunity["context"] = {
    "clientId": "client-example",
    "clientName": "Example Manufacturing (synthetic)",
    "scopeType": "opportunity",
    "contextId": "opp-2026-example",
    "opportunityId": "opp-2026-example",
    "engagementId": None,
    "contractId": None,
}
context_findings = core.validate_ledger(opportunity)
context_passed = not [item for item in context_findings if item.code.startswith("CONTEXT") or item.code == "LEDGER_CONTEXT"]
failed = failed or not context_passed
print(f"opportunity-context: pass={context_passed}")
raise SystemExit(1 if failed else 0)
