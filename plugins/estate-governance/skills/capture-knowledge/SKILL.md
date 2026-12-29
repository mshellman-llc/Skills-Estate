---
name: capture-knowledge
description: Save a knowledge-hub decision, discovery, or factual correction with evidence and review state. Use during normal client work when new findings, corrections, decisions, outcomes or work status need durable capture, including when the user does not say remember or update the Hub. Do not treat brainstorming as confirmed fact or claim a proposal is accepted.
metadata:
  version: "2026.09.30.2"
---


# Capture knowledge

## Host access

Resolve the hub endpoint, router, local roots and permitted account from explicit task or project configuration. No personal drive, owner profile, schedule or account is a default. Confirm that the selected adapter implements the named operations; if it does not, use its supported equivalent and preserve the same revision, authorization and acceptance checks.

Use only tools and files actually available in this session. In Claude Code invoke `/capture-knowledge`; in Codex use `$capture-knowledge`; in Claude chat/Cowork ask to use `capture-knowledge`. Mac paths identify local authorities; in Cowork resolve them only through a folder already shared with this session. Cloud chat cannot read a Mac path or localhost merely because this skill names it. When hub access or a required foundation is unavailable, report that gap and continue only work supported by accessible evidence. Use named companion skills when available; otherwise apply the safeguards below and identify any required review gate you cannot complete. Do not install dependencies or broaden permissions automatically.

Use the existing hub update workflow. Do not write a second memory database or edit an assistant's separate memory unless the user explicitly requests that separate destination.

1. Read the current configured hub router when available and call the permitted hub's `get_context`. Establish exactly what the user wants retained, where it belongs, and its existing sharing boundary. Default private personal capture to a permitted local destination; never infer approval to upload it to hosted or shared spaces.
2. Search for the existing subject record. Fully fetch the relevant record and sources in bounded parts, pinned to exact revisions. A correction belongs with its subject and provenance, not in a competing rulebook. If several authorities disagree, keep the conflict visible; neither drive, the newest timestamp, nor an AI synthesis wins automatically.
3. Preserve the user’s decision and its meaning. Keep proposals distinct from decisions. Use the evidence fields required by the destination.
4. Inspect the actual proposal schema in the available tool/service before constructing input; do not invent required fields or a new-record revision sentinel. Use the supported write operation, such as a versioned proposal or the configured Hub save path. Preserve its exact record and contract revisions; do not assume a proposal endpoint exists. Contract, confirmed-fact, and sharing changes follow the service's owner-review rules. On revision conflict, refetch and compare; preserve both edits and do not force an overwrite.
5. If the connector lacks write access, use an already-authorized local hub workflow only when the current task permits it. Never elevate a shared/cloud actor by borrowing local owner credentials. If no permitted write path exists, save a clearly marked private pending proposal under the current local intake route, including target, base revisions, evidence, and reason it is pending. If even that destination is unavailable, return the draft without claiming it was saved.
6. Verify the service response and fetch the resulting state. Distinguish draft, saved pending, proposal submitted, accepted, and dependent review needed. Acceptance requires an acceptance receipt or current accepted revision; creating a proposal is insufficient. After an accepted correction, identify registered dependents, request the supported refresh, and verify what changed. Unregistered documents may still be stale. Preserve submitted résumés, published historical artifacts, and archived evidence; create corrected successors where appropriate.

Save a lasting change once in the existing record. Use the configured writer and check its response. When a change affects other current answers, reconcile just those passages through `manage-consulting-knowledge`. Keep a source collection as it is unless a durable answer needs a home.

Say what was saved. Mention a conflict only when it affects the result. For material changes use [verify-work-state](_runtime/verify-work-state/WORKFLOW.md) quietly.

Examples: `$capture-knowledge Hold the sales-pursuit number until we have supporting evidence.` / `$capture-knowledge Save this as a proposed product idea, not a committed plan.`

## Shared standards

Apply the [shared workflow](references/estate/workflow.md) and [writing standard](references/estate/writing.md).
