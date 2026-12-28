# Writing

One entry point for writing and reviewing every word a person will read. The owner's pattern engine, a separate private tool, does the checking; this skill says when and how to call it.

## Files

| Path | Purpose |
| --- | --- |
| `SKILL.md` | Modes, the engine routes and logging a correction as a pattern |
| `references/author-profiles.md` | When another person's confirmed profile applies |
| `scripts/route_check.py` | The routing gate for another person's profile |
| `scripts/writing_system.py` | Builds the Claude Code and Codex instruction files from one source |

## Decisions

1. On 2026-12-08 the owner retired the earlier writing system: `check.py`, its review receipts, the reviewer agent, the read guard, the publish hook, the watch and cost jobs, the repository prose gate and the `patterns.json` ledger. The pattern engine replaced them.
2. Skills in this estate do not call the engine from their own scripts. The engine reads private pattern files that this public repository and its CI cannot reach, so a skill tells the agent to check the text and the engine runs where those files are.
3. The rules folder path is not written here, because the estate keeps workstation paths out of skills.
4. `writing_system.py` keeps only its `instructions` command. It writes no receipts; a backup of the previous home file is enough to undo an install.
5. On 2026-12-28 the owner decided that a flagged habit works from the next check, with no approval step. Before that, a new pattern only reminded until the owner raised its level.
