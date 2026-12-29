---
name: evidence-core
description: 'Builds and validates the Knowledge Hub evidence records for Estate consulting work. Use before creating or materially revising a client artifact whose factual claims must trace to governed sources. Owns source authority, atomic claims, confidence, staleness, conflicts, inline claim references, and evidence sufficiency; it does not own Hub storage or the consulting lifecycle layout.'
---

Run this module's relative commands from the directory containing this WORKFLOW.md. Resolve that directory to an absolute path first. A command that explicitly names another working directory keeps that requirement. This file is a supporting workflow, not another installed skill entrypoint.



# Evidence core

> **Before writing: [`build-card.md`](_shared/build-card.md) plus
> [`readout-brief.md`](_runtime/writing/references/registers/readout-brief.md). Inputs, not a final pass.**

Use the formal ledger below for an explicit evidence review or a deliverable that requires traceable claims. For routine work, reuse the current record. Verify the specific detail that matters and skip the ledger. The remaining instructions apply to formal evidence work.

- An absent fact becomes a named gap. Never fill it with plausible language.
- Preserve source conflicts and never silently choose the convenient version.
- A recent message does not override an executed commitment without explicit
  authority.
- Worked examples and generated artifacts have zero evidentiary authority.
- Every load-bearing claim carries governed claim IDs and source IDs.
- Unknown or contested load-bearing claims require an owner and closure
  condition. With a stop rule as well, they leave the domain Conditional, not
  Insufficient; see Conditional coverage.
- If a required load-bearing domain is Insufficient, output a compact
  readiness-gap memo and stop. Do not continue into the requested full artifact.
  A Conditional result is not a stop: write the full artifact and list every open item.

## Inputs

Accept source files and exports in any practical format, but normalize their
meaning into `schemas/evidence-ledger.schema.json`. The ledger carries a stable
client, opportunity, or engagement context. Legacy engagement metadata remains
readable during migration.

Each source records:

- source ID and type
- title and resolvable locator
- authority score
- observed and effective dates
- supersession relationships
- notes about limitations

Each claim records:

- claim ID and statement
- Confirmed, Inferred, Unknown, Contested, or Superseded status
- source IDs
- as-of time
- load-bearing flag
- artifact domains
- confidence rationale
- for an unresolved claim, its owner, the condition that closes it, and its
  stop rule: the dependent work that waits until it closes

## Authority model

The validator caps authority by source type. Highest authority belongs to
executed commitments and current authorized design or commercial records.
Meeting records, client documents, CRM, internal models, and messages have
bounded authority. Generated artifacts and worked examples have authority zero.

Do not inflate a source's authority to make a claim pass.

## Knowledge Hub ownership

Knowledge Hub owns where `evidence.sources` and `evidence.claims` live, how they
are resolved across storage surfaces, and whether a write persisted. This skill
owns what those records mean and whether the evidence is sufficient. Do not
create a second evidence store beside the Hub.

An inline marker such as `[CLM-0042]` is a pointer to a complete claim in the
ledger. It does not replace the ledger entry. Preserve an existing governed ID
when importing another research workspace; map its fields before minting a new
identifier.

Claim IDs, source IDs and sentence locators such as `I1.s24` are ledger keys.
A finished page, brief, proposal or reply states each claim in plain words and
names its source by title, such as "the customer's first interview". Its claim and
source IDs move to the deliverable's source index or a link target, and the
adjacent source marker becomes the title or a numbered note that resolves
there. Drafts may carry inline markers while they are assembled.

## Source register

The logical Hub record `evidence.sources` records where facts came from. Every
inventoried source gets a register row with the source fields listed under
Inputs. When a source supersedes
another, record that lineage in the register and mark the dependent claims
Superseded rather than deleting them. Evidence status in the register follows
the claim statuses above; the register row and its claims may never disagree.

The register enforces one rule at finalization: every load-bearing claim in a
client artifact names its source. Quantified and factual claims, meaning
dollar and hour figures, percentages, counts, dates, named capabilities, and
vague quantifiers such as "most" or "several", each need an adjacent source
marker: a document name, a `[SOURCE: ...]` tag, a confirmed quote id, or an
evidence reference resolving to a register row. A claim with no marker fails
the artifact. A vague quantifier warns even when sourced; prefer the number
with its source. Honest uncertainty is never the failure: Confirmed, Inferred,
Unknown, estimated, ranges, and "not priced" all stand.

Numerical agreement with the quote does not establish a narrative claim's
origin. This rule checks that every claim names an origin. No script
enforces it yet; apply it by hand at finalization and note the manual pass in
the release record.

## Workflow

1. Resolve the Knowledge Hub, then inventory sources into `evidence.sources` and identify lineage,
   supersession, and staleness.
2. Create atomic claims. Split mixed statements when their sources or confidence
   differ.
3. Record open conflicts and their materiality.
4. Populate the shared scope, estimate, decision, risk, assumption,
   stakeholder, and timeline registers when relevant.
5. Choose the artifact contract from `reference/artifact-registry.json`.
6. Evaluate required domains with the standalone validator:

```bash
python3 scripts/evidence_core.py path/to/ledger.json solution_brief --output gate-report.json
```

7. If the result is Insufficient, produce the named readiness-gap memo with:
   direction worth retaining, blockers, closure conditions, ownership gaps,
   evidence references, and the next gate. Stop.
8. If Sufficient or Conditional, pass the validated ledger and gate report to
   the artifact-specific skill. A Conditional report lists its open items in
   `openItems`; the full artifact shows each one with its owner, closure
   condition and stop rule.

The CLI exits nonzero for a terminal result so automation cannot accidentally
continue into full generation.

## The event log, a trial

Inside a pursuit workspace the ledger is authored as `evidence/evidence-ledger.jsonl`,
an append-only event log under git, one JSON object per line. This is the
authoring form supported by the workspace standard. The schema
document above stays the form the gate reads; `scripts/ledger_events.py project`
produces it, so nothing downstream changes, and if the trial fails the projection
step is dropped and the document is authored directly.

Events: `context` first, then `source`, `claim`, `supersede`, `conflict`, and
`register` (scope, estimate, decisions, risks, assumptions, stakeholders,
timeline). A claim carries the inline authoring tag from the workspace
standard: `STATED` and `OBSERVED` project to Confirmed when a supporting source
has authority 70 or higher and to Inferred otherwise, `INFERRED` to Inferred,
`ASSUMED` to Unknown, which needs an owner and a closing condition when load-bearing. A
decision is a `register` row in `decisions`, never a claim; the check refuses a
`DECIDED` claim because tagging a decision as evidence launders judgment. A
superseded claim gets a `supersede` line, never an edit; a restated claim is a new
line with the same id and the latest wins. Open conflicts project their claims as
Contested. Only load-bearing claims are recorded.

```bash
python3 scripts/ledger_events.py check evidence/evidence-ledger.jsonl
python3 scripts/ledger_events.py project evidence/evidence-ledger.jsonl \
  --output evidence/evidence-ledger.json
```

Run `check` at every orchestrator gate commit, alongside `manage-consulting-knowledge`'s
`hub_workspace.py check`, which proves the file is append-only against the
committed copy and resolves the ids cited in prose. The projection then goes
through `evidence_core.py` at finalization as before. `fixtures/pursuit-ledger.jsonl`
is a worked example with every event kind.

## Discovery synthesis contract

`discovery_synthesis` covers findings, pain points, job statements, verbatims,
open questions and gaps. Each claim in those domains records a
`sourceLocations` entry, the timestamp, line or section, for every source it
cites. Open questions and gaps are satisfied by named gaps: each states the
follow-up that would close it in `closureCondition`.

A synthesis that rests on one source, or on sources that record one
interviewee (`interviewees` on the source), can pass. It must state that limit
as a `gaps` claim with `gapKind: single_source`. The gate passes when every
domain has a located claim, every gap names its closure, and the single-source
limit is stated where it applies. The discovery call-prep brief is a
different contract, `discovery_brief`; do not use it for a synthesis.

```bash
python3 scripts/evidence_core.py ledger.json discovery_synthesis --output gate-report.json
```

## Conditional coverage

A load-bearing Unknown or Contested claim, or a load-bearing open conflict, is
an open item. It leaves its domains Conditional only when it has all four of:

- a named owner: `owner`
- a closure condition: `closureCondition`
- affected entities or artifact domains: a claim's `domains`, or a conflict's
  `affectedDomains`
- a clear rule preventing dependent work from proceeding early: `stopRule`,
  such as "do not quote a fixed install fee until the tills are counted"

The gate reports such an item under `openItems` and continues to the full
artifact. An item missing any of the four is a blocker, the gate report names
the missing fields in `missingConditions`, and the domain is Insufficient. A
rough estimate or a business case may carry an open item this way; do not mark
a real open item as not load-bearing to get past the gate.

## Validation and maintenance

Run the selftest after any script, schema, or registry change:

```bash
python3 scripts/evidence_core_selftest.py
python3 scripts/ledger_events_selftest.py
```

The fixtures are synthetic and cover rich evidence, sparse evidence, an open
load-bearing conflict, superseded pricing, and a single-interview discovery
synthesis. Bundled names, dates, quotations, approvals and commercial scenarios are test data, not client records or actual approvals. Supply authorized task evidence for real work.

## Handoff to artifact skills

Pass these together:

- validated evidence ledger
- gate report
- artifact contract
- source manifest

The downstream skill may reason from the ledger. It may not bypass the gate,
change source authority, or treat an example as content.

## Shared standards

Apply the [shared workflow](references/estate/workflow.md) and [writing standard](references/estate/writing.md).
