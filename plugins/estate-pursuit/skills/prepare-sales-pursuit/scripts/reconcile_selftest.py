#!/usr/bin/env python3
"""Selftest for reconcile.py, the Mode B evidence gate.

Each case asserts that a specific failure mode is caught. The failure modes are
represented by newly authored synthetic workshop-registration examples. No private
meeting, quotation, commercial figure or person is reproduced.

Usage: python3 reconcile_selftest.py
"""
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
RECONCILE = os.path.join(HERE, "reconcile.py")

MEETING = {"title": "T", "when": "W", "owner": "O"}


def run(payload, args=()):
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
        json.dump(payload, f)
        p = f.name
    try:
        r = subprocess.run([sys.executable, RECONCILE, p, "--json", *args],
                           capture_output=True, text=True)
        return json.loads(r.stdout)
    finally:
        os.unlink(p)


CASES = []


def case(name):
    def deco(fn):
        CASES.append((name, fn))
        return fn
    return deco


@case("conflicting values for one quantity are caught")
def _():
    # Synthetic disagreement between a booking estimate and register.
    out = run({"meeting": MEETING, "figures": [
        {"key": "workshop_fee", "label": "Workshop fee", "value": "$800",
         "source": "Synthetic booking estimate", "meaning": "NTE"},
        {"key": "workshop_fee", "label": "Workshop fee", "value": "$900",
         "source": "Synthetic register", "meaning": "NTE"},
    ], "landmines": [{"title": "x", "body": "y"}]})
    codes = [e["code"] for e in out["errors"]]
    assert "FIGURE_CONFLICT" in codes, codes
    assert not out["pass"]


@case("matching values across sources do not false-positive")
def _():
    out = run({"meeting": MEETING, "figures": [
        {"key": "places", "label": "Workshop places", "value": "40",
         "source": "Synthetic booking records", "meaning": "per workshop"},
        {"key": "places", "label": "Workshop places", "value": "40",
         "source": "Synthetic signed register", "meaning": "per workshop"},
    ]})
    assert out["pass"], out["errors"]


@case("a figure with no source fails")
def _():
    out = run({"meeting": MEETING, "figures": [
        {"label": "Recoverable", "value": "$60-$80", "meaning": "near term"}]})
    assert "FIGURE_NO_SOURCE" in [e["code"] for e in out["errors"]]


@case("spoken lines without a mined voice fail")
def _():
    out = run({"meeting": MEETING, "voice_inventory": [], "talk_track": [
        {"title": "Open", "say": ["Here is what we found."]}]})
    assert "VOICE_NOT_MINED" in [e["code"] for e in out["errors"]]


@case("spoken lines with a mined voice pass")
def _():
    out = run({"meeting": MEETING,
               "voice_inventory": [{"phrase": "a queue without numbered tickets",
                                    "kind": "analogy", "source": "Synthetic interview SYNTH-T1"}],
               "talk_track": [{"title": "Open", "say": ["It is a queue without numbered tickets."],
                               "voice_basis": "a queue without numbered tickets"}]})
    assert out["pass"], out["errors"]


@case("a Q&A answer with no source fails")
def _():
    out = run({"meeting": MEETING, "qa": [
        {"q": "What is deployed?", "answer": ["Three tickets."]}]})
    assert "QA_NO_SOURCE" in [e["code"] for e in out["errors"]]


@case("a 'never' item placed into content fails")
def _():
    # Synthetic restricted planning note must not reach the public brief.
    out = run({"meeting": MEETING, "claims": [
        {"text": "An unpublished workshop date is under discussion", "source": "Synthetic interview SYNTH-T1",
         "sensitivity": "never", "placement": "qa_answer"}]})
    assert "SENSITIVITY_LEAK" in [e["code"] for e in out["errors"]]


@case("an untagged claim fails")
def _():
    out = run({"meeting": MEETING, "claims": [
        {"text": "Registration paused pending a room check", "source": "Synthetic coordinator note"}]})
    assert "CLAIM_NO_SENSITIVITY" in [e["code"] for e in out["errors"]]


@case("a conflict that is not flagged for the reader fails")
def _():
    out = run({"meeting": MEETING, "figures": [
        {"key": "k", "label": "L", "value": "10", "source": "A"},
        {"key": "k", "label": "L", "value": "20", "source": "B"},
    ]})
    codes = [e["code"] for e in out["errors"]]
    assert "CONFLICT_NOT_FLAGGED" in codes, codes


@case("a conflict that is flagged and landmined passes as acknowledged")
def _():
    # Two workshop fee estimates, both shown, disagreement named. The presenter decides.
    out = run({"meeting": MEETING, "figures": [
        {"key": "workshop", "label": "Workshop fee", "value": "$800", "source": "Synthetic booking estimate",
         "meaning": "NTE", "flag": True},
        {"key": "workshop", "label": "Workshop fee", "value": "$900", "source": "Record",
         "meaning": "NTE", "flag": True},
    ], "landmines": [{"title": "Two conflicting SOW totals",
                      "body": "Verify before quoting", "do": "Confirm in writing"}]})
    assert out["pass"], out["errors"]
    assert "FIGURE_CONFLICT_ACKNOWLEDGED" in [w["code"] for w in out["warnings"]]


def dates(first, second, landmines=False):
    figures = [
        {"key": "founded", "label": "Founding date", "value": first, "source": "Synthetic notes A",
         "meaning": "when the firm began", "flag": True},
        {"key": "founded", "label": "Founding date", "value": second, "source": "Synthetic notes B",
         "meaning": "when the firm began", "flag": True}]
    payload = {"meeting": MEETING, "figures": figures}
    if landmines:
        payload["landmines"] = [{"title": "Two founding dates", "body": "Verify", "do": "Ask"}]
    return run(payload)


@case("nearby years are different figures, as nearby counts are not")
def _():
    out = dates("March 2019", "March 2021")
    assert "FIGURE_CONFLICT" in [e["code"] for e in out["errors"]], out
    assert not out["pass"]
    seats = run({"meeting": MEETING, "figures": [
        {"key": "seats", "label": "Seats", "value": "50", "source": "A", "meaning": "m", "flag": True},
        {"key": "seats", "label": "Seats", "value": "80", "source": "B", "meaning": "m", "flag": True}]})
    assert not seats["pass"]


@case("a date conflict with a landmine is acknowledged, not silent")
def _():
    out = dates("May 2025", "May 2026", landmines=True)
    assert out["pass"] and "FIGURE_CONFLICT_ACKNOWLEDGED" in [w["code"] for w in out["warnings"]], out


@case("the same date written two ways is one figure, and other months differ")
def _():
    assert dates("March 2019", "2019 March")["pass"]
    assert dates("2019-03-05", "5 March 2019")["pass"]
    assert not dates("March 2019", "April 2019")["pass"]


@case("near counts and amounts still match within the tolerance")
def _():
    out = run({"meeting": MEETING, "figures": [
        {"key": "k", "label": "Fee", "value": "$1.2M", "source": "A", "meaning": "m", "flag": True},
        {"key": "k", "label": "Fee", "value": "$1,210,000", "source": "B", "meaning": "m", "flag": True}]})
    assert out["pass"], out["errors"]


@case("a stale source warns without failing")
def _():
    out = run({"meeting": MEETING, "figures": [
        {"key": "k", "label": "Old", "value": "5", "source": "Doc",
         "source_date": "2019-01-01", "meaning": "m"}]})
    assert "FIGURE_STALE" in [w["code"] for w in out["warnings"]]
    assert out["pass"]


def main():
    failed = 0
    for name, fn in CASES:
        try:
            fn()
            print("  pass  {}".format(name))
        except AssertionError as e:
            failed += 1
            print("  FAIL  {}\n        {}".format(name, e))
    print("\n  {}/{} passed\n".format(len(CASES) - failed, len(CASES)))
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
