#!/usr/bin/env python3
"""Behavior tests for the JSONL ledger event log: check rules and projection.

The projection is judged by the existing validator in evidence_core.py, so the
trial authoring form cannot drift from the schema the finalization gate reads.
"""

import contextlib
import io
import json
import pathlib
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

import ledger_events as le  # noqa: E402
from evidence_core import EvidenceCore  # noqa: E402

passed = 0
failed = 0


def check(label, condition):
    global passed, failed
    if condition:
        passed += 1
        print("  PASS {}".format(label))
    else:
        failed += 1
        print("  FAIL {}".format(label))


def run(*argv):
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
        code = le.main(list(argv))
    return code, out.getvalue()


def codes_of(text):
    findings = le.Findings()
    with tempfile.NamedTemporaryFile("w", suffix=".jsonl", delete=False) as handle:
        handle.write(text)
        path = pathlib.Path(handle.name)
    events = le.read_events(path, findings)
    le.validate(events, findings)
    path.unlink()
    return {row["code"] for row in findings.rows}


FIXTURE = ROOT / "fixtures" / "pursuit-ledger.jsonl"
fixture_text = FIXTURE.read_text(encoding="utf-8")
lines = fixture_text.splitlines()

# --- the fixture is clean and projects into a ledger the gate accepts ---------
code, out = run("check", str(FIXTURE))
check("fixture passes check with the low-authority warning", code == 0 and "0 errors" in out and "TAG-AUTHORITY" in out)

with tempfile.TemporaryDirectory() as directory:
    output = pathlib.Path(directory) / "evidence-ledger.json"
    code, out = run("project", str(FIXTURE), "--output", str(output), "--as-of", "2026-09-05T12:00:00Z")
    check("project exits 0", code == 0 and output.exists())
    document = json.loads(output.read_text())
    core = EvidenceCore(ROOT / "reference" / "artifact-registry.json")
    findings = core.validate_ledger(document)
    check("projection has no validator errors: {}".format([f.code for f in findings]),
          not [f for f in findings if f.level == "error"])
    claims = {c["claimId"]: c for c in document["claims"]}
    check("STATED projects to Confirmed", claims["CLM-018"]["status"] == "Confirmed")
    check("OBSERVED from an authority-40 source projects to Inferred, not Confirmed",
          claims["CLM-015"]["status"] == "Inferred")
    check("INFERRED projects to Inferred, then Contested by the open conflict",
          claims["CLM-016"]["status"] == "Contested" and claims["CLM-016"]["owner"] == "deal owner")
    check("ASSUMED projects to Unknown with owner and closure",
          claims["CLM-017"]["status"] == "Unknown" and claims["CLM-017"]["closureCondition"])
    check("supersede projects the old claim as Superseded",
          claims["CLM-014"]["status"] == "Superseded" and "CLM-018" in claims["CLM-014"]["confidenceRationale"])
    check("claim rows carry only schema fields",
          set(claims["CLM-014"]) == set(le.CLAIM_FIELDS))
    check("registers carry decisions and assumptions",
          document["registers"]["decisions"][0]["itemId"] == "DEC-002"
          and document["registers"]["assumptions"][0]["itemId"] == "ASM-007")
    check("asOf honours --as-of", document["asOf"] == "2026-09-05T12:00:00Z")
    check("context is carried from the first event",
          document["context"]["scopeType"] == "opportunity" and document["context"]["contextId"] == "opp-2026-example")
    try:
        from jsonschema import Draft202012Validator
    except ImportError:
        print("  SKIP jsonschema validation (module not installed)")
    else:
        schema = json.loads((ROOT / "schemas" / "evidence-ledger.schema.json").read_text())
        errors = list(Draft202012Validator(schema).iter_errors(document))
        check("projection validates against evidence-ledger.schema.json: {}".format([e.message for e in errors][:2]),
              not errors)

# --- a commercial_policy source passes the event check (issue 161) ----------
policy_lines = []
for line in lines:
    event = json.loads(line)
    if event.get("sourceId") == "SRC-001" and event.get("event") == "source":
        event.update(sourceType="commercial_policy", authority=85, title="Rate card (synthetic)")
    policy_lines.append(json.dumps(event))
check("commercial_policy sourceType is accepted", "SOURCE-TYPE" not in codes_of("\n".join(policy_lines) + "\n"))
bogus_lines = [l.replace('"client_document"', '"commercial_polcy"') for l in lines]
check("a misspelled sourceType is still refused", "SOURCE-TYPE" in codes_of("\n".join(bogus_lines) + "\n"))

# --- issue 151: check agrees with the gate on authority caps and locations ---
cap_lines = [json.dumps({**json.loads(l), "sourceType": "other", "authority": 60}) if '"SRC-001"' in l and '"event":"source"' in l.replace(" ", "") else l
             for l in lines]
check("a source above its type's authority cap is refused", "SOURCE-AUTHORITY-CAP" in codes_of("\n".join(cap_lines) + "\n"))
check("a generated artifact above authority 0 is refused",
      "SOURCE-NON-EVIDENCE" in codes_of("\n".join(
          json.dumps({**json.loads(l), "sourceType": "generated_artifact", "authority": 5})
          if json.loads(l).get("sourceId") == "SRC-001" and json.loads(l).get("event") == "source" else l
          for l in lines) + "\n"))
check("a source at its cap passes",
      "SOURCE-AUTHORITY-CAP" not in codes_of("\n".join(
          json.dumps({**json.loads(l), "sourceType": "other", "authority": 40})
          if json.loads(l).get("sourceId") == "SRC-001" and json.loads(l).get("event") == "source" else l
          for l in lines) + "\n"))
riverbend = "\n".join([
    '{"event":"context","clientId":"client-riverbend","clientName":"Riverbend Library (synthetic)","scopeType":"opportunity","contextId":"opp-1"}',
    '{"event":"source","sourceId":"SRC-001","sourceType":"client_document","title":"Renewal note (synthetic)","authority":70,"observedAt":"2026-11-18T10:00:00Z","locator":"notes/renewal.md"}',
    '{"event":"claim","claimId":"CLM-001","statement":"Patrons renew by phone.","tag":"STATED","sourceIds":["SRC-001"],"asOf":"2026-11-18T10:00:00Z","loadBearing":true,"domains":["findings"],"sourceLocations":["SRC-001 page 2"]}',
]) + "\n"
check("a location written as text passes check", not codes_of(riverbend) - {"TAG-AUTHORITY"})
bad_places = {
    "a location that names an uncited source": '["SRC-009 page 2"]',
    "a location with no source id": '["page 2"]',
    "a location record with no place": '[{"sourceId":"SRC-001"}]',
    "sourceLocations that is not a list": '"SRC-001 page 2"',
}
for label, value in bad_places.items():
    check(label + " is refused", "CLAIM-LOCATION" in codes_of(riverbend.replace('["SRC-001 page 2"]', value)))
with tempfile.TemporaryDirectory() as directory:
    log = pathlib.Path(directory) / "riverbend.jsonl"
    log.write_text(riverbend)
    output = pathlib.Path(directory) / "riverbend.json"
    code, _ = run("project", str(log), "--output", str(output), "--as-of", "2026-11-18T12:00:00Z")
    document = json.loads(output.read_text())
    check("projection writes locations as records",
          code == 0 and document["claims"][0]["sourceLocations"] == [{"sourceId": "SRC-001", "location": "page 2"}])
    result = EvidenceCore(ROOT / "reference" / "artifact-registry.json").evaluate(document, "business_case")
    check("the projection reaches the gate without a crash or a location finding",
          not [f for f in result.findings if f.code.startswith("CLAIM_LOCATION")])

# --- conditional-coverage fields carry through the projection ---------------
with tempfile.TemporaryDirectory() as directory:
    ruled = pathlib.Path(directory) / "ruled.jsonl"
    rule = "Hold the proposal until the deal owner confirms the scope."
    ruled_lines = []
    for line in lines:
        event = json.loads(line)
        if event.get("event") == "conflict":
            event.update(affectedDomains=["scope"], stopRule=rule)
        if event.get("claimId") == "CLM-017":
            event["stopRule"] = "Hold the estimate until the count is confirmed."
        ruled_lines.append(json.dumps(event))
    ruled.write_text("\n".join(ruled_lines) + "\n")
    output = pathlib.Path(directory) / "ruled.json"
    code, _ = run("project", str(ruled), "--output", str(output), "--as-of", "2026-09-05T12:00:00Z")
    document = json.loads(output.read_text())
    claims = {c["claimId"]: c for c in document["claims"]}
    check("a claim's stop rule and a conflict's affected domains and stop rule project through",
          code == 0 and claims["CLM-017"]["stopRule"].startswith("Hold the estimate")
          and document["conflicts"][0]["affectedDomains"] == ["scope"]
          and document["conflicts"][0]["stopRule"] == rule)
    check("an open conflict's stop rule reaches the claims it contests",
          claims["CLM-016"]["stopRule"] == rule)

# --- check rules ------------------------------------------------------------
context = lines[0]
source = lines[2]
good_claim = lines[5]

check("a DECIDED claim is refused",
      "DECIDED-IS-NOT-A-CLAIM" in codes_of("\n".join([context, source, good_claim.replace('"tag":"STATED"', '"tag":"DECIDED"')])))
check("a tag and an explicit contradicting status is refused",
      "TAG-STATUS" in codes_of("\n".join([context, source, good_claim.replace('"tag":"STATED"', '"tag":"STATED","status":"Inferred"')])))
check("an explicit status matching the authority-aware projection is accepted",
      "TAG-STATUS" not in codes_of("\n".join([context, lines[3], good_claim.replace('"sourceIds":["SRC-002"]', '"sourceIds":["SRC-003"]').replace('"tag":"STATED"', '"tag":"STATED","status":"Inferred"')])))
check("an unknown tag is refused",
      "TAG" in codes_of("\n".join([context, source, good_claim.replace('"tag":"STATED"', '"tag":"CONFIRMED"')])))
check("a STATED claim with no source is refused",
      "CLAIM-UNSOURCED" in codes_of("\n".join([context, source, good_claim.replace('"sourceIds":["SRC-002"]', '"sourceIds":[]')])))
check("a claim naming an unknown source is refused",
      "CLAIM-SOURCE" in codes_of("\n".join([context, good_claim])))
check("a load-bearing ASSUMED claim needs owner and closure",
      "ASSUMED-LOAD-BEARING" in codes_of("\n".join([context, source,
          '{"event":"claim","claimId":"CLM-099","statement":"x","tag":"ASSUMED","sourceIds":[],"asOf":"2026-09-04T00:00:00Z","loadBearing":true,"domains":["scope"]}'])))
check("a missing context line is refused",
      "CONTEXT-FIRST" in codes_of("\n".join([source, good_claim])))
check("supersede naming an unknown claim is refused",
      "SUPERSEDE-UNKNOWN" in codes_of("\n".join([context, source, good_claim,
          '{"event":"supersede","claimId":"CLM-014","by":"CLM-500","asOf":"2026-09-05T00:00:00Z"}'])))
check("a two-digit source id is refused",
      "SOURCE-ID" in codes_of("\n".join([context, source.replace("SRC-002", "SRC-02")])))
check("a decision row needs who and when",
      "DECISION-FIELD" in codes_of("\n".join([context, source, good_claim,
          '{"event":"register","register":"decisions","itemId":"DEC-009","claimIds":["CLM-014"]}'])))
check("an assumption row needs if-false and communicate",
      {"ASSUMPTION-IF-FALSE", "ASSUMPTION-COMMUNICATE"} <= codes_of("\n".join([context, source, good_claim,
          '{"event":"register","register":"assumptions","itemId":"ASM-009","claimIds":["CLM-014"]}'])))
check("an open material conflict needs owner and closure",
      "CONFLICT-OPEN" in codes_of("\n".join([context, source, good_claim, lines[6],
          '{"event":"conflict","conflictId":"CNF-002","claimIds":["CLM-014","CLM-015"],"materiality":"material","status":"open","description":"x"}'])))
check("an unknown event kind is refused",
      "EVENT-KIND" in codes_of("\n".join([context, '{"event":"note","text":"hi"}'])))
check("a non-JSON line is refused",
      "JSON" in codes_of("\n".join([context, "not json"])))

with tempfile.TemporaryDirectory() as directory:
    bad = pathlib.Path(directory) / "bad.jsonl"
    bad.write_text("\n".join([context, source, good_claim.replace('"tag":"STATED"', '"tag":"DECIDED"')]) + "\n")
    code, _ = run("check", str(bad))
    check("check exits 1 on errors", code == 1)
    code, _ = run("project", str(bad), "--output", str(pathlib.Path(directory) / "out.json"))
    check("project refuses a ledger with errors", code == 1 and not (pathlib.Path(directory) / "out.json").exists())
    code, _ = run("check", str(pathlib.Path(directory) / "missing.jsonl"))
    check("a missing ledger exits 2", code == 2)

print("{} passed, {} failed".format(passed, failed))
if failed:
    sys.exit(1)
