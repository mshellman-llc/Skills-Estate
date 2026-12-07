# CLAUDE.md: Writing Pattern Engine Development Harness

Paths in this file are relative to this folder (`writing-pattern-engine/` in Skills Estate). Run every command from here.

## 1. System Identity & Core Directive
You are building the **Writing Pattern Engine**, an air-gapped, zero-external-dependency Python 3.12 library and CLI (`pattern_check.py` / `pattern_engine`) that deterministically intercepts and prevents machine-written prose patterns in non-chat Markdown artifacts, decks, workbooks, and Hub records before they reach human review.

The primary design principle is: **"Count all the work, fix the process before the automation, and let the engine operate itself."**

---

## 2. Non-Negotiable Operational Constraints

1. **Zero External Production Dependencies (Stdlib Only):**
   - Production code under `pattern_engine/` MUST use the **Python 3.12 standard library exclusively** (`re`, `pathlib`, `argparse`, `dataclasses`, `typing`, `json`, `datetime`, `subprocess`, `sys`, `time`, `os`, `enum`, `collections`).
   - Absolute prohibition against third-party NLP, ML, or validation packages (`nltk`, `spacy`, `tiktoken`, `pydantic`, `langchain`, `regex`, `pyyaml`) in production code.
2. **Sub-Second Execution Invariant:**
   - Running `pattern_check.py check <file>` on a 10,000-word Markdown document (equivalent to a 30-page deck) MUST complete in **< 1.0 second** on standard macOS workstation hardware.
3. **Private Drive Path & Environment Override:**
   - Default private patterns path: `/Volumes/BeastMode/05-ai-context/writing/patterns/`
   - Environment variable override: `$WRITING_PATTERNS_DIR` (if set and non-empty, takes precedence over the default `/Volumes/BeastMode/...` path).
   - Private voice samples path: `/Volumes/BeastMode/05-ai-context/writing/samples/` (or `$WRITING_SAMPLES_DIR`).
   - Private correction log path: `/Volumes/BeastMode/05-ai-context/writing/corrections.md` (or `$WRITING_CORRECTIONS_PATH`).
   - **Never** hardcode `/Volumes/GoogleDrive/` or any cloud-sync path.
   - **Never** require the BeastMode drive to be mounted during public CI unit tests; public CI MUST run exclusively against `tests/fixtures/`.
4. **Zero False Positives for Strict Finders on Finished Writing (Invariant B):**
   - Strict finders are the ones at `level: flag`. Running `pattern_check.py test` on the owner's finished writing in `samples/` reports any strict-finder hit as a failure.
   - Finders at `device`, `judge` and `describe` level are exempt. The owner's first drafts use a list of three on purpose, so a device-level hit on a sample is not a failure.
   - `test` only reports. It never edits a pattern, a level, a finder or its arguments, and it never commits. Changing a pattern after a failed test needs the owner's word.
5. **Codebase Structural Limits:**
   - Maximum **300 lines of code** per Python module.
   - Maximum **40 lines of code** per function.
   - Cyclomatic complexity **<= 7** for all functions.
   - **100% strict type annotation coverage** passing `mypy --strict pattern_engine`.
   - **100% clean linting and formatting** passing `ruff check .` and `ruff format --check .`.
6. **Zero Receipt Debt & Telemetry Invariant:**
   - Never write `.receipt` files, proof files, copies of draft text, or Hub audit records.
   - Telemetry is strictly limited to single-line tab-separated appends in `~/.pattern_engine/counts.tsv` with an automatic **90-day TTL** (lines older than 90 days are dropped on write).
7. **Asymmetric Healing Invariant:**
   - Autonomous heal routines may only add examples, or drop a pattern from the `< 250-word` pre-flight instruction block when it has had no hits and no flags in 90 days. A dropped pattern stays active in the checker.
   - Autonomous routines and writer `keep` actions must **NEVER** loosen a finder, alter `finder_args`, or raise or lower a level. A level change needs the owner's word.

---

## 3. Build, Test, and Quality Gate Commands

Run these commands continuously during development. Every phase gate and pull request requires all public checks to pass with zero warnings:

```bash
# 1. Execute all unit tests and synthetic fixture evaluations
python3 -m unittest discover -s tests -v

# 2. Strict static typing validation
mypy --strict pattern_engine

# 3. Linter and formatting validation
ruff check .
ruff format --check .

# 4. Performance benchmark verification (< 1.0s on 10,000 words)
python3 -m unittest tests/test_performance.py -v

# 5. Local private drive calibration & regression (macOS workstation with BeastMode mounted)
python3 -m pattern_engine.cli test
python3 -m pattern_engine.cli regress
```

---

## 4. Target Repository & File Layout

```text
pattern_engine/
├── __init__.py
├── cli.py             # CLI commands: check, keep, flag, test, report, regress
├── config.py          # Path resolution ($WRITING_PATTERNS_DIR -> /Volumes/BeastMode/...)
├── loader.py          # Pattern .md files -> Pattern objects (skips files without a name: header)
├── models.py          # Frozen dataclasses: ProseUnit, UnitType, Pattern, Hit, SessionKeep
├── parser.py          # Markdown stripper, block walker, abbreviation-safe sentence splitter
├── evaluator.py       # Level resolution (flag, device, judge, describe) + keep filtering
├── session.py         # Ephemeral 24h keep state manager (~/.pattern_engine/session_keeps.json)
├── monitor.py         # 90-day rolling TSV telemetry (~/.pattern_engine/counts.tsv)
└── finders/
    ├── __init__.py    # Finder registry and dynamic dispatch
    ├── structural.py  # closing_verdict, title_tail, question_close
    ├── syntactic.py   # triad, contrast_reframe, trailing_ing
    └── lexical.py     # phrase (word-boundary regex)
tests/
├── __init__.py
├── fixtures/          # Synthetic fixture Markdown entries & mock drafts (CI-safe)
│   ├── closing-verdict.md
│   ├── triad-structure.md
│   ├── contrast-reframe.md
│   ├── draft-dirty.md
│   └── draft-clean.md
├── test_parser.py
├── test_finders.py
├── test_evaluator.py
├── test_session.py
├── test_cli.py
└── test_performance.py
hooks/
└── claude-code-settings.example.json  # PostToolUse block to merge into .claude/settings.json in Phase 5
scripts/
└── pattern_gate_hook.sh               # exit 2 + stderr when blocking hits remain
hub/
├── mcp_spec.json      # Hub MCP tools (check_writing, flag_pattern)
└── handler.py         # Local Hub MCP Python bridge
docs/spec/
├── ARCHITECTURE.md
├── ROADMAP.md
└── CHAT_COMPENDIUM.md
pyproject.toml         # ruff & mypy --strict configuration
```

---

## 5. Development Workflow & Recovery Rules for Claude Code

1. **Test-Driven Development (TDD) Gate:**
   - The tests in `tests/` are already scaffolded with synthetic fixtures. Run `python3 -m unittest discover -s tests` BEFORE writing implementation code to observe the expected failures.
   - Implement one phase at a time per `docs/spec/ROADMAP.md`.
   - Do **NOT** advance to Phase `N+1` until all unit tests, `mypy --strict`, and `ruff check .` pass for Phase `N`.
2. **Handling Test Failures:**
   - Never weaken or delete a test assertion in `tests/` to make a failing implementation pass.
   - If a finder regex fails a boundary case (e.g., an ISO date or proper noun in `closing_verdict`), fix the finder logic in `pattern_engine/finders/`.
3. **Commit Discipline:**
   - Make atomic, conventional commits per completed phase:
     - `feat(models): implement frozen data contracts and BeastMode path config`
     - `feat(parser): implement markdown stripper and abbreviation-safe sentence splitter`
     - `feat(finders): implement structural, syntactic, and lexical finders`
     - `feat(evaluator): implement 4-level enforcement and sliding-window device logic`
     - `feat(cli): implement check, keep, flag, test, report, and regress commands`
4. **Stop & Ask:**
   - Stop and ask for clarification only if a requirement conflicts with the `< 1.0s` execution budget, the Python 3.12 stdlib-only constraint, or the BeastMode private/public isolation boundary.
