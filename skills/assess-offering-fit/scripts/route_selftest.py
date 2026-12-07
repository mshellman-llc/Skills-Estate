#!/usr/bin/env python3
"""Selftest for assess-offering-fit. Stdlib only, no network.

Locks in the crash fix: builds a synthetic qualifier directory (one scorable
qualifier plus one malformed qualifier missing "playbook_code") and a signals
file, then invokes route.py as a subprocess exactly as a caller would:

    python3 route.py --qualifiers DIR --signals FILE

Also covers the scorer faults filed from a proof run (issue 148): signal order, a
negated mention hiding later evidence, an empty catalog, cap saturation, bad JSON in one
qualifier file, unknown evidence classes, and disqualifiers matched on tags. All data is
synthetic.

Asserts the run exits 0 (main() completes end to end without crashing), that the
output carries a ROUTE line, and that the malformed qualifier is SKIPPED rather
than crashing the run. Prints observed vs expected; exits nonzero on mismatch.
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROUTE = HERE / "route.py"

GOOD_QUALIFIER = {
    "playbook_code": "TEST-01",
    "playbook_name": "T",
    "tags": {"domain": ["crm migration"]},
    "gates": [{"id": "g1", "pass_on": "yes", "question": "CRM?"}],
    "tiers": [{"name": "A", "signals": ["large enterprise"]}],
    "disqualifiers": [],
}

# Missing "playbook_code" on purpose. score_one() must raise QualifierError and
# main() must record it as skipped, not abort the whole run.
BAD_QUALIFIER = {
    "playbook_name": "Malformed",
    "tags": {"domain": ["crm migration"]},
    "gates": [{"id": "g1", "pass_on": "yes", "question": "CRM?"}],
    "tiers": [{"name": "A", "signals": ["large enterprise"]}],
    "disqualifiers": [],
}

SIGNALS = {
    "client": "Acme",
    "signals": [{"text": "crm migration for sales", "source": "notes", "evidence": "client_stated"}],
    "gate_answers": {"g1": {"answer": "yes", "source": "notes", "evidence": "client_stated"}},
}

fail = []

with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    qdir = tmp / "qualifiers"
    qdir.mkdir()
    (qdir / "good.json").write_text(json.dumps(GOOD_QUALIFIER))
    (qdir / "bad.json").write_text(json.dumps(BAD_QUALIFIER))
    sig = tmp / "signals.json"
    sig.write_text(json.dumps(SIGNALS))

    proc = subprocess.run(
        [sys.executable, str(ROUTE), "--qualifiers", str(qdir), "--signals", str(sig)],
        capture_output=True, text=True,
    )
    out = proc.stdout + proc.stderr

    checks = [
        ("exit code", proc.returncode, 0),
        ("ROUTE line present", "ROUTE" in out, True),
        ("malformed qualifier SKIPPED", "SKIPPED" in out and "bad.json" in out, True),
        ("scorable qualifier survived", "1 of 2 qualifiers scored" in out, True),
    ]
    for label, got, want in checks:
        print(f"  {label:34} got={got!r:24} want={want!r}")
        if got != want:
            fail.append(f"{label}: got {got!r}, want {want!r}")

    if fail:
        print("\n--- captured output ---")
        print(out)


def run(qualifiers, signals, extra=()):
    """Run route.py on dicts. qualifiers maps file name to a dict or raw text."""
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        qd = t / "q"
        qd.mkdir()
        for name, body in qualifiers.items():
            (qd / name).write_text(body if isinstance(body, str) else json.dumps(body))
        sf = t / "s.json"
        sf.write_text(json.dumps(signals))
        out = t / "run.json"
        proc = subprocess.run(
            [sys.executable, str(ROUTE), "--qualifiers", str(qd), "--signals", str(sf),
             "--out", str(out), *extra], capture_output=True, text=True)
        rec = json.loads(out.read_text()) if out.exists() else None
        return proc, rec


def check(label, got, want):
    print(f"  {label:58} got={got!r:12} want={want!r}")
    if got != want:
        fail.append(f"{label}: got {got!r}, want {want!r}")


def tag_qualifier(tags, disq=None):
    return {"playbook_code": "SYN-1", "gates": [], "tiers": [],
            "tags": {"d": tags}, "disqualifiers": disq or []}


def top_score(rec):
    return rec["top_matches"][0]["score"]


def sig(text, ev):
    return {"text": text, "source": "notes", "evidence": ev}


# Score does not depend on signal order (best class credited per tag).
a = sig("Riverbend Library wants catalog search", "inferred")
b = sig("Riverbend Library confirmed catalog search", "client_stated")
q = {"p.json": tag_qualifier(["catalog search"])}
_, r1 = run(q, {"signals": [a, b]})
_, r2 = run(q, {"signals": [b, a]})
check("order independent score", top_score(r1) == top_score(r2), True)
check("best class credited", top_score(r1), 0.4)

# A negated mention does not hide a later positive statement.
neg = sig("Example step is out of scope: no catalog search", "client_stated")
pos = sig("Riverbend Library needs catalog search", "client_stated")
_, r = run(q, {"signals": [neg, pos]})
check("later positive after negated mention counts", top_score(r), 0.4)
_, r = run(q, {"signals": [neg]})
check("negated only scores zero", top_score(r), 0.0)

# Cap saturation: ten tags, six client plus four seller below ten client.
tags = [f"feature {i}" for i in range(10)]
qs = {"p.json": tag_qualifier(tags)}
mixed = [sig(f"need feature {i}", "client_stated" if i < 6 else "seller_asserted")
         for i in range(10)]
allc = [sig(f"need feature {i}", "client_stated") for i in range(10)]
_, rm = run(qs, {"signals": mixed})
_, rc = run(qs, {"signals": allc})
check("cap does not saturate mixed evidence", top_score(rm) < top_score(rc), True)

# Empty catalog writes a record with coverage 0 of 0.
proc, rec = run({}, {"signals": [a]})
check("empty catalog exit", proc.returncode, 0)
check("empty catalog coverage", (rec or {}).get("coverage", {}).get("files_found"), 0)
check("empty catalog marked incomplete", (rec or {}).get("coverage", {}).get("complete"), False)

# One qualifier that is not valid JSON is skipped, not fatal.
proc, rec = run({"p.json": tag_qualifier(["catalog search"]), "broken.json": "{not json"},
                {"signals": [b]})
check("bad JSON file does not abort", proc.returncode, 0)
check("bad JSON file named as skipped",
      [s["file"] for s in (rec or {}).get("coverage", {}).get("skipped", [])], ["broken.json"])

# Unknown evidence class is rejected.
proc, _ = run(q, {"signals": [sig("catalog search", "confirmed")]})
check("unknown evidence class rejected", proc.returncode, 2)

# Disqualifier matches on terms, and a negated mention does not hide a later one.
dq = [{"condition": "Requires on-premise hosting", "terms": ["on-premise"],
       "route_to": "SYN-2"}]
qd_ = {"p.json": tag_qualifier(["catalog search"], dq)}
_, rec = run(qd_, {"signals": [sig("We will not use on-premise", "client_stated"),
                               sig("Riverbend Library runs on-premise servers", "client_stated")]})
check("disqualifier matched on term", rec["top_matches"][0]["fit"], "disqualified")
_, rec = run(qd_, {"signals": [sig("Example step: no on-premise", "client_stated")]})
check("negated disqualifier mention does not reject", rec["top_matches"][0]["fit"] != "disqualified", True)

if fail:
    print("\nSELFTEST FAILED")
    for f in fail:
        print("  -", f)
    sys.exit(1)
print("\nSELFTEST PASSED")
