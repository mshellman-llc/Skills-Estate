---
name: prepare-session-handoff
description: 'Prepare a handoff when the user asks or someone needs to resume unfinished work across sessions. Keep corrections and decisions. Include any running work. Skip routine completions and automatic compaction when the current work can continue.'
---


# Prepare session handoff

If the task is complete and the user did not request a handoff, stop. Continue through automatic compaction when the work can resume in the same session.

For a short handoff, give the next person the current result and where to find it. Tell them what to do next. Mention a running process or a constraint when it affects that step. Use chat unless the user asked for a saved handoff or a project requires one.

Use the full form below when several threads of work must survive a transfer, or when requested. Include the provenance and only the sections that help the next person resume.

## Step 1. Stamp the provenance

Run this once, first. It is the only filesystem lookup this skill performs:

```bash
date -u '+%Y-%m-%d %H:%M UTC'; pwd; git branch --show-current 2>/dev/null; git rev-parse --short HEAD 2>/dev/null; git status --porcelain 2>/dev/null | wc -l
```

Why this matters more than it looks: a handoff is a **snapshot**, and multi-session or parallel-agent work is common. Without a timestamp and commit, the next agent has no way to tell whether your "deferred work" list is still true or whether another session already shipped half of it. Trusting a stale list means duplicated work or a clobbered tree. The stamp converts "trust me" into "diff me."

This is a narrow exception to the no-auditing rule below. Capture HEAD; do not go reading logs or diffing.

## Step 2. Gather from the session, not the disk

Pull state from these, in order:

- **Plan or spec files** referenced this session. Name the path the user or you actually used. Do not guess at a conventional location; if no plan file drove the session, say so.
- **Task/todo list state**, whatever the harness calls it. Any in-progress or pending items.
- **Background processes** you started. Their IDs are load-bearing and the next agent cannot recover them.
- **Files created or modified** this session. You know what you touched; don't grep to rediscover.
- **Memory files** written or updated, at whatever memory directory this environment provides.
- **Corrections the user made to you.** The most expensive thing to lose, because a fresh agent will cheerfully repeat the mistake.
- **Approaches tried and abandoned**, and why.
- **Unresolved questions.** Things you asked that never got a clear answer, or things the user asked that got deflected.

**Do not audit the filesystem.** Beyond the provenance stamp: no `git log`, no broad `Glob` sweeps, no re-reading files to check your work. This is synthesis of what happened in THIS session. If you didn't touch it this session, it doesn't belong here.

## Step 3. Output template

For a detailed handoff, select the relevant sections.

```
# Session Handoff: <one-line title of what this session was about>

Written: <UTC timestamp> | <branch> @ <short SHA> | tree <clean|N files dirty> | cwd <absolute path>

## Where it started
<2-3 sentences: what the user asked for, key framing or constraints that emerged>

## Decisions locked + what shipped
- <decision or change>. <why, and where it lives (absolute path if a file)>
- Tried and rejected: <approach>. <why it failed, so it isn't retried>
- Corrected by user: <what you had wrong>. <what's actually true>

## Key files for next session
- `<absolute path>`. <why the next agent should read this first>
- Plan/spec file: `<path>` (if one drove the session). List this first
- Memory files touched: `<paths>`

## Running state
- Background processes: <IDs + what they are + how to kill>, or "none"
- Dev servers / ports: <url + port>, or "none"
- Worktrees / branches: <absolute path>, <live | merged | abandoned>, or "none"
- Uncommitted work in the tree: <what, and whether it's yours>, or "none"

## Verification: how to confirm things still work
- `<command>`. <expected outcome>

## Deferred + open questions
- Deferred: <item>. <why pushed>. Touches: `<paths>`
- Open: <question needing the user's input>. <context>

## Pick up here
<1-2 sentences: the single most likely next action for a fresh agent>
<If any deferred item touches files, add: "Re-verify the deferred list against HEAD before acting. It was true at the stamp above, not necessarily now.">
```

## Where to leave it

Use one destination. When a saved handoff is needed, update the existing handoff or use the configured project location. Give the link in chat. If there is no persistent destination, give the handoff in chat and say so when a save was requested. Keep assistant memory separate.

Use absolute paths where available. Name the plan first if it drove the work. Include active process IDs and safe stop commands. Explain a rejected approach only if it could save the next person a failed attempt. Keep the next step specific and distinguish the state you observed from anything that could change later.

## Shared standards

Apply the [shared workflow](references/estate/workflow.md) and [writing standard](references/estate/writing.md).
