#!/usr/bin/env python3
"""Selftest for plan-team-onboarding. Stdlib only, no network.

Checks the canonical identifier, trigger description, reference integrity, and
required onboarding structure. Exit 0 when every case matches, 1 otherwise.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILL = HERE.parent
MD = SKILL / "SKILL.md"


def _resolves(rel: str) -> bool:
    """True when a promised file exists, here or in a sibling skill.

    Skills cite files across the estate (a prose register, the shared build
    card). Those are real promises and must be checked, but they do not live
    under this skill, so a same-dir-only lookup reports them missing.
    """
    for cand in (SKILL / rel, SKILL / "scripts" / rel, SKILL / "references" / rel,
                 SKILL.parent / rel):
        if cand.exists():
            return True
    name = Path(rel).name
    return any(SKILL.parent.glob(f"*/**/{name}")) or any(SKILL.parent.glob(f"_shared/**/{name}"))


fail: list[str] = []
text = MD.read_text(encoding="utf-8")
# This skill documents structure, so heading-shaped lines inside a fence are
# examples, not sections. Strip fences before any structural check.
prose = re.sub(r"```.*?```", "", text, flags=re.S)


def expect(label, got, want):
    ok = got == want
    print(f"  {label:54} got={str(got):<7} want={want}")
    if not ok:
        fail.append(f"{label}: got {got}, want {want}")
    return ok


def has(label, pattern, in_prose=True, want=True):
    hay = prose if in_prose else text
    return expect(label, bool(re.search(pattern, hay, re.I | re.S)), want)


# --- house canon --------------------------------------------------------------
expect("no em dashes", text.count("\u2014"), 0)
expect("no section sign", text.count("\u00a7"), 0)

size = len(text.encode())
print(f"  SKILL.md is {size} bytes (budget 12288)")
expect("under the size budget", size <= 12288, True)

fm = re.match(r"^---\n(.*?)\n---\n", text, re.S)
expect("has frontmatter", bool(fm), True)
if fm:
    keys = set(re.findall(r"^([A-Za-z_][\w-]*):", fm.group(1), re.M))
    expect("only house frontmatter keys",
           sorted(keys - {"name", "description", "license"}), [])
    expect("name matches the folder", re.search(r"^name:\s*(\S+)", fm.group(1), re.M).group(1),
           SKILL.name)
    desc = re.search(r"^description:\s*(.*)", fm.group(1), re.M | re.S).group(1).strip().strip('"')
    print(f"  description is {len(desc)} chars (claude.ai limit 1024)")
    expect("description under the surface limit", len(desc) <= 1024, True)
    expect("description says when to trigger",
           bool(re.search(r"use (this )?(skill )?(wh|for)|triggers? on|use it when", desc, re.I)), True)

# --- promised files exist ------------------------------------------------------
promised = set(re.findall(r"`?\[?`?([a-z0-9-]+\.md)`?\]?\(references/", text))
promised |= set(re.findall(r"references/([a-z0-9-]+\.md)", text))
missing = [r for r in sorted(promised) if not _resolves(r)]
print(f"\n  cites {len(promised)} reference(s), missing: {missing or 'none'}")
if missing:
    fail.append(f"missing references: {missing}")

refdir = SKILL / "references"
if refdir.exists():
    thin = [f.name for f in refdir.glob("*.md") if f.stat().st_size < 400]
    expect("no stub references", thin, [])
    orphans = [f.name for f in refdir.glob("*.md") if f.name not in promised]
    expect("no orphaned references", orphans, [])


# --- the substance -------------------------------------------------------------
for milestone in ("30 days", "60 days", "90 days"):
    if milestone not in prose:
        fail.append(f"the {milestone} milestone is gone")
print("  all three milestones present")
layers = re.findall(r"^### Layer \d+: (\w+)", prose, re.M)
print(f"  layers found: {layers}")
expect("keeps the four layers in order",
       [l.lower() for l in layers],
       ["belonging", "context", "contribution", "mastery"])
has("keeps the role overlay", r"engineering.{0,600}design.{0,600}product")
has("warns about the unprotected buddy", r"buddy.{0,80}(time|drowning)")

# --- proof-run fixes (issues 204 to 207) -----------------------------------------
section = re.search(r"^## Customer staff variant\n(.*?)^## ", prose, re.M | re.S)
expect("has the customer staff variant (204)", bool(section), True)
variant = section.group(1) if section else ""
expect("variant ties checkpoints to rollout events (204)",
       bool(re.search(r"rollout.{0,200}go-live.{0,200}hypercare", variant, re.I | re.S)), True)
expect("variant puts the buddy on the customer's side (204)",
       bool(re.search(r"customer-side buddy", variant, re.I)), True)
expect("variant limits access to a sign-in plus keys (204)",
       bool(re.search(r"one sign-in plus any keys", variant, re.I)), True)
has("description names customer staff (204)", r"(?m)^description:.{0,400}customer staff learning", in_prose=False)
budget = re.search(r"^- Time budget:(.*?)^\n", prose, re.M | re.S)
budget = budget.group(1) if budget else ""
expect("time budget says whose time for each case (205)",
       all(re.search(p, budget, re.I) for p in (r"internal hire", r"customer staff", r"client commitment")), True)
expect("one-person provider records priced hours on its own line (205)",
       bool(re.search(r"one-person provider.{0,200}prices training hours separately.{0,120}own line",
                      budget, re.I | re.S)), True)
has("overlay has an administrator row (206)", r"(?m)^\| Administrator \(records, legal or operations\) \|")
has("overlay says how to derive a missing row (206)",
    r"role with no row, derive one.{0,120}routine tasks.{0,160}evidence")
gate = prose.split("## Release gate", 1)[-1]
expect("release gate scopes the full gate to written files (207)",
       bool(re.search(r"full gate applies to written files", gate, re.I)), True)
expect("release gate states the chat delivery check (207)",
       bool(re.search(r"for a chat delivery, review the reply with `writing`.{0,300}no receipt", gate, re.I | re.S)), True)
checklist = (SKILL / "references" / "onboarding-checklist.md").read_text(encoding="utf-8")
expect("checklist has the customer staff checklist (204)",
       "## Customer staff checklist" in checklist, True)
expect("checklist has administrator first tasks (206)",
       "### Administrator (records, legal or operations)" in checklist, True)

if fail:
    print("\nSELFTEST FAILED")
    for f in fail:
        print("  -", f)
    sys.exit(1)
print("\nSELFTEST PASSED")
