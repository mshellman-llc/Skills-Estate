# Writing Pattern Engine: Complete Architectural & Operational Compendium

This document preserves the full architectural decisions, operational model, cost analysis, tool routing, and ownership requirements discussed during the design of the Writing Pattern Engine.

---

## 1. The ELI5: Skill, Hook, Plugin, or MCP?

The engine is a **hybrid**: **a Plugin where it can be, and an MCP tool where it has to be—both powered by the exact same local Python script.**

* **A Skill** is guidance in the prompt (like a sign on the wall: *"Please wash your hands"*). An AI can read it and still forget to follow it.
* **A Hook** is a mechanical, non-negotiable gate at the OS/tool boundary (like a turnstile that locks until the check passes).
* **A Plugin** bundles the Skill (prompt instructions) and the Hook (the locking turnstile) together in the `estate-writing` plugin.
* **MCP (Model Context Protocol)** is the bridge for cloud sessions (like Claude.ai in a browser). Because Claude.ai cannot touch your Mac's hard drive directly, it calls your local **Hub** over MCP using two new tools (`check_writing` and `flag_pattern`), which execute `pattern_check.py` on your Mac.

---

## 2. Local Mac vs. Cloud Sessions (Two Execution Tracks, One Engine)

| Environment | Enforcement Mechanism | Can the AI Bypass It? | What Happens if Mac is Offline? |
| :--- | :--- | :--- | :--- |
| **Claude Code CLI** | Plugin Hook (`WriteFile`, `EditFile`) | **No.** Exit code `1` blocks the file save in-turn. | Runs locally on Mac; requires BeastMode mounted (or `$WRITING_PATTERNS_DIR`). |
| **Codex / ChatGPT CLI** | `hooks.json` (`file_write:after`) | **No.** JSON diagnostics feed back into the turn. | Runs locally on Mac. |
| **Cowork / Scripts** | Device shell with drive mounted | **No** (when invoked in script). | Runs locally on Mac. |
| **Claude.ai (Hub Records)** | Hub `write_record` / `bulk_edit_records` guard | **No.** Hub refuses to save records with hits. | Hub unreachable; save cannot run. |
| **Claude.ai (artifacts and documents)** | Prompt instruction calling Hub `check_writing` | **Yes** (advisory; model must call the tool). | Claude.ai alerts user: *"Engine unavailable: Local Mac offline. Prose generated unchecked."* |

Chat replies are out of scope for the engine. It checks files and documents only.

### Why Rule Drift Cannot Happen
Even though there are two invocation tracks (local hooks vs. cloud MCP), there is **only one Python script** and **only one pattern database** (`/Volumes/BeastMode/05-ai-context/writing/patterns/`). The Hub shells out to the exact same `pattern_check.py` code and reads the exact same pattern files on BeastMode. The only difference is enforcement reliability for Claude.ai artifacts, which is surfaced explicitly in `pattern_check.py report` whenever an app goes 7 days without logging a check.

---

## 3. Cost Analysis: Counting All the Work

| Cost Vector | Legacy System | Writing Pattern Engine |
| :--- | :--- | :--- |
| **Check / Inference Cost** | Model calls on every draft and a reviewer agent. | **No model cost:** Local Python 3.12 stdlib execution (`< 1.0s` budget), zero LLM calls. |
| **Writer Token Overhead** | Multi-turn writer/reviewer debates. | **Strictly Bounded:** In-turn rewrite of flagged lines only, capped at 2 attempts. |
| **Context Window Overhead** | A long, overlapping rule set loaded into prompts (not yet measured). | **< 250 words:** Top 12 most recently flagged patterns compiled by `writing_system.py build`. |
| **Storage & Receipt Debt** | Many `.receipt` files, proof logs, and Hub records (not yet counted). | **Zero Receipt Debt:** One TSV line per run in `~/.pattern_engine/counts.tsv` (90-day TTL, zero prose text). |
| **Maintenance Toil** | Manual phrase list curation and triage. | **Autonomous:** Self-healing Git commits and exception-only reporting. |

---

## 4. What You Need to Own & Supply

1. **Primary Workstation (Mac):** Stays awake during working hours to run local checks and host the Hub MCP server.
2. **Mounted BeastMode Drive:** `/Volumes/BeastMode/05-ai-context/writing/` holding the private Git repo `patterns/`, your human baseline `samples/`, and `corrections.md`.
3. **Public Code Repository (`Skills Estate`):** Holds `pattern_engine/`, unit tests, synthetic fixtures (`tests/fixtures/`), and CI (`ruff`, `mypy --strict`, `unittest`).
4. **Python 3.12+ Runtime:** Zero third-party production dependencies. Dev environment uses `ruff` and `mypy`.
5. **Baseline Human Voice Samples:** 3–10 finished documents written entirely by you in `samples/`. Strict finders must not hit them; first drafts that use a list of three on purpose are not a test of the lighter levels.

---

## 5. Self-Healing Mechanics & The Asymmetric Invariant

The engine operates a closed 4-part loop (**Monitor -> Heal -> Resolve -> Operate**):

1. **Monitor:** Appends 1 TSV line per check (`timestamp`, `app`, `file_type`, `hit_count`, `patterns_csv`, `action`) to `~/.pattern_engine/counts.tsv`. Drops lines > 90 days old.
2. **Heal (Strictness Invariant):** Autonomous routines may **never** loosen a finder on a writer's say-so. They can only:
   - Drop a pattern from the `< 250-word` pre-flight prompt block only when it has had no hits and no flags for 90 days. It stays active in the checker.
   - Tag a pattern as `missing-case` in the report if an owner flags a line that its finder failed to catch.
   - Break infinite rewrite loops after 2 failed attempts on the same line.
   - They never change a level. A strict finder that hits a sample is reported, and the owner decides.
3. **Resolve:** When you flag a line in chat, the model runs `pattern_check.py flag` (or Hub `flag_pattern`), runs `pattern_check.py test` (reports example misses and strict-finder hits on `samples/`, changes nothing), and commits to the BeastMode Git repo.
4. **Operate:** `pattern_check.py report` surfaces exceptions only (unchecked files, 7-day silent apps, high-keep finders, missing cases, and heal commits).

---

## 6. Optional Future Enhancements (Dashboard & Pattern Scout)

* **Human-Facing Exception Dashboard:** Reads `counts.tsv` and `patterns/` on demand (no always-on DB) to show plain-English summaries of caught habits, before/after pairs, heal actions, and blind spots.
* **Scheduled "Pattern Scout" (not in this scaffold; needs the owner's go-ahead because it adds a model run):** A periodic research agent that scans emerging AI-writing taxonomies (e.g., Wikipedia *Signs of AI writing*, stylometric papers), drafts candidate entries at `level: describe` in `patterns/candidates/`, filters out anything that triggers on `samples/`, and queues clean candidates for your one-click approval—never auto-blocking your writing without consent.
