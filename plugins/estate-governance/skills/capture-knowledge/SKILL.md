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

Use the current project context or request `get_context` with `view: brief` when supported. Find the answer that changed. If it already says the same thing, stop there. A routine lookup needs no note or new file.

For a settled project decision, use the shared workflow’s decision save even when a guide already covers the subject. A guide edit alone skips the comparison.

For other changes, read the target at its current revision. Correct the relevant passage in place through the authorized writer. If there is no existing home, use the Hub save operation for the outcome or fact. Keep the source and its access limits. Mention a conflict if it affects the answer. Keep proposals separate from approvals. Follow the destination's approval rules for changes to contracts and confirmed facts. Check sharing permissions before expanding access.

Check the returned receipt with `get_save_receipt` where required. Reuse the same key after an interrupted save. If the response already verifies the change, skip a second search. On a revision conflict, read the new version and preserve both edits. If a proposal is required, wait for acceptance before treating it as current. Never borrow owner credentials. If writing is unavailable, give the user the proposed edit in chat unless they requested a saved draft or the project requires a private intake.

Update other current answers only when the change affects them. Use `manage-consulting-knowledge` for affected consulting records. Keep submitted and published history intact. Use [verify-work-state](_runtime/verify-work-state/WORKFLOW.md) quietly for material changes. Save a handoff only for unfinished work someone needs to resume.

Examples: `$capture-knowledge Hold the sales-pursuit number until we have supporting evidence.` / `$capture-knowledge Save this as a proposed product idea, not a committed plan.`

## Shared standards

Apply the [shared workflow](references/estate/workflow.md) and [writing standard](references/estate/writing.md).
