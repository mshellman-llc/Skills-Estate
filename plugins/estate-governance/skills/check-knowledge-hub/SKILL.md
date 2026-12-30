---
name: check-knowledge-hub
description: 'Diagnose the knowledge hub when saves fail, context looks stale or missing, connections drop, ingestion or maintenance stops, or budgets run out. Reports scoped evidence. Read-only unless the user also asks for a repair; never starts new recurring jobs.'
metadata:
  version: "2026.10.01.2"
---


# Check knowledge hub

## Host access

Resolve the hub endpoint, router, local roots and permitted account from explicit task or project configuration. No personal drive, owner profile, schedule or account is a default. Confirm that the selected adapter implements the named operations; if it does not, use its supported equivalent and preserve the same revision, authorization and acceptance checks.

Use only tools and files actually available in this session. In Claude Code invoke `/check-knowledge-hub`; in Codex use `$check-knowledge-hub`; in Claude chat/Cowork ask to use `check-knowledge-hub`. Mac paths identify local authorities; in Cowork resolve them only through a folder already shared with this session. Cloud chat cannot read a Mac path or localhost merely because this skill names it. When hub access or a required foundation is unavailable, report that gap and continue only work supported by accessible evidence. Use named companion skills when available; otherwise apply the safeguards below and identify any required review gate you cannot complete. Do not install dependencies or broaden permissions automatically.

Start with the reported symptom. Read the configured route, call `get_context` and check `check_health` on that connection. Check which account and revision the connection can see. Use the time of that read. A local result covers the local service. A remote connection needs its own harmless read. For a Mac-hosted Hub, check whether the Mac is awake and online before diagnosing clients.

Use the smallest check that can explain the symptom. For a stale answer, compare its current revision with what search returns. For a failed save, check the receipt before retrying. Trace a stalled job through its existing log and queue. Keep missing or restricted information distinct from an empty result. Never change production content to test access.

For a full audit, also check registered coverage, source freshness, overdue work, costs and recovery. Distinguish usage records from provider billing limits. When the configured adapter keeps backup and restore receipts in an index, use `python3 scripts/collect_evidence.py --index CONFIG.json` with its existing owner-authorized configuration. Read the configuration first. The bundled template has no live destinations. For other adapters, use their native diagnostics. A recorded restore covers only its verified generation. Check off-service delivery and separate key recovery independently.

Use the existing findings and reopen a recurring issue if needed. Mark untested areas as such in a requested audit. For an authorized repair, fix the cause and retry the original operation. Use [verify-work-state](_runtime/verify-work-state/WORKFLOW.md) quietly. Preserve account, sharing and spending limits. Use the existing scheduler. Report what works and any remaining problem that affects the user.

Examples: `$check-knowledge-hub Check what is working and what needs attention.` / `$check-knowledge-hub Diagnose the stale context and repair reversible local failures.`

## Shared standards

Apply the [shared workflow](references/estate/workflow.md) and [writing standard](references/estate/writing.md).
