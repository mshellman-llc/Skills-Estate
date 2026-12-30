---
name: load-project-context
description: Start or resume knowledge-hub work from current hub context and subject authorities. Use at the start of ordinary client or project work, including new meeting notes, uploaded sources and implementation findings, as well as requests to get oriented or resume. Route career drafting to prepare-job-application; do not run a whole-drive audit for an ordinary task.
metadata:
  version: "2026.09.30.2"
---


# Load project context

## Host access

Resolve the hub endpoint, router, local roots and permitted account from explicit task or project configuration. No personal drive, owner profile, schedule or account is a default. Confirm that the selected adapter implements the named operations; if it does not, use its supported equivalent and preserve the same revision, authorization and acceptance checks.

Use only tools and files actually available in this session. In Claude Code invoke `/load-project-context`; in Codex use `$load-project-context`; in Claude chat/Cowork ask to use `load-project-context`. Mac paths identify local authorities; in Cowork resolve them only through a folder already shared with this session. Cloud chat cannot read a Mac path or localhost merely because this skill names it. When hub access or a required foundation is unavailable, report that gap and continue only work supported by accessible evidence. Use named companion skills when available; otherwise apply the safeguards below and identify any required review gate you cannot complete. Do not install dependencies or broaden permissions automatically.

Start with the current project and the question being asked. Use the configured Hub and its permitted account. Reuse a current response in this session. For a folder or file location, use `get_context` with `view: route` when available. Match the project name, aliases and company before creating a project. For a question about the work, use `view: brief` when available. For a decision, check the relevant passage and its date. For a file edit, read the current file first. Get the full context or the rest of a clipped record only when you need it. Pin longer reads to the same revision.

Keep personal material within its authorized scope. A restricted search tells you only what that account can see. When a service is unavailable, use a dated snapshot if appropriate, identify any limit that affects the answer and continue independent work.

On resumption, check the state of unfinished work at its destination. Inspect the relevant branch and local changes for a code task. A handoff points to that work. Skip completed inventories. If a Brain task ID is the work source, use [manage-linked-task](_runtime/manage-linked-task/WORKFLOW.md) with the configured routes.

Reuse settled facts. Check changed or conflicting details and anything consequential for the reader. Keep proposals, held claims and dates intact. For external writing, apply the project's voice and publication rules. Use `prepare-job-application` for applications and the existing rights record for portfolio publication. Keep the original limits on what the person did and how the role changed.

Do the work. Use [verify-work-state](_runtime/verify-work-state/WORKFLOW.md) quietly for material changes. Leave unrelated reviews alone. Mention a gap only if it affects the result.

Examples: `$load-project-context Resume my portfolio work from the current sources.` / `$load-project-context What should I use to explain my AI work to a hiring manager?`

## Shared standards

Apply the [shared workflow](references/estate/workflow.md) and [writing standard](references/estate/writing.md).
