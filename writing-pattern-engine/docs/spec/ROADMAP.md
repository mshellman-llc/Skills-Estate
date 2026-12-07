# Writing Pattern Engine: Phased AI-Native SDLC Roadmap

The stages follow [The AI-Native SDLC Playbook](https://claude.com/resources/articles/the-ai-native-sdlc-playbook) (Anthropic, 21 August 2026): Plan, Design, Build, Test, Deploy, Maintain, with a committed file handed from each stage to the next. Nothing in this repository is labelled an "Anthropic principle".

This roadmap defines the strict sequential execution plan for **Claude Code**. Each phase must pass all unit tests, `mypy --strict`, and `ruff` checks before proceeding to the next phase.

---

## Phase 1: Path Configuration, Data Models & Prose Parser
**Goal:** Establish immutable data contracts, BeastMode drive path resolution, and the sub-second Markdown/prose parser.

- [ ] **1.1 Config (`pattern_engine/config.py`):**
  - Implement `resolve_patterns_dir()`, `resolve_samples_dir()`, `resolve_corrections_path()`, and `resolve_state_dir()`.
  - Precedence: explicit CLI override -> `$WRITING_PATTERNS_DIR` -> `/Volumes/BeastMode/05-ai-context/writing/patterns/`.
- [ ] **1.2 Data Models (`pattern_engine/models.py`):**
  - Implement frozen slotted dataclasses: `ProseUnit`, `Pattern`, `Hit`, `SessionKeep`, and enums `UnitType`, `EnforcementLevel`.
- [ ] **1.3 Pattern Loader (`pattern_engine/loader.py`):**
  - Parse pattern `.md` files (`key: value` header + `What it is:`, `Why it reads as machine-written:`, `Allowed when:`, `Examples:`).
  - Handle missing optional fields gracefully without third-party YAML parsers.
- [ ] **1.4 Markdown Prose Parser (`pattern_engine/parser.py`):**
  - Strip YAML frontmatter, fenced code blocks (```` ``` ```` and `~~~`), and blockquotes (`>`).
  - Normalize inline links (`[text](url)` -> `text`), inline code, and HTML tags.
  - Segment into `HEADING`, `LIST_ITEM`, `PARAGRAPH`, and `SENTENCE` units with abbreviation/decimal lookbehinds and `is_block_last` tracking.
- [ ] **Phase 1 Acceptance Gate:**
  - `python3 -m unittest tests/test_parser.py -v` passes 100%.
  - `mypy --strict pattern_engine` and `ruff check .` pass with 0 errors.
  - Commit: `feat(parser): implement models, BeastMode config, loader, and prose parser`

---

## Phase 2: Finder Registry & 4-Level Enforcement Evaluator
**Goal:** Implement deterministic structural, syntactic, and lexical finders plus sliding-window `device` and `keep` evaluation.

- [ ] **2.1 Structural Finders (`pattern_engine/finders/structural.py`):**
  - Implement `closing_verdict` (paragraph tail, word count cap, linking verb, negative guardrails for dates/digits/proper nouns).
  - Implement `title_tail` and `question_close`.
- [ ] **2.2 Syntactic Finders (`pattern_engine/finders/syntactic.py`):**
  - Implement `triad`, `contrast_reframe`, and `trailing_ing`.
- [ ] **2.3 Lexical Finders (`pattern_engine/finders/lexical.py` and `finders/__init__.py`):**
  - Implement `phrase` word-boundary regex finder and the `FINDER_REGISTRY` dispatcher.
- [ ] **2.4 Evaluator (`pattern_engine/evaluator.py`):**
  - Implement `flag`, `device` (10-sentence sliding window, `max_allowed=1`), `judge` (collects all target units), and `describe` (advisory reminder).
  - Integrate `SessionKeep` filtering and 2-attempt rewrite loop breaker.
- [ ] **Phase 2 Acceptance Gate:**
  - `python3 -m unittest tests/test_finders.py tests/test_evaluator.py -v` passes 100%.
  - `mypy --strict pattern_engine` and `ruff check .` pass with 0 errors.
  - Commit: `feat(finders): implement finders and 4-level evaluator`

---

## Phase 3: Ephemeral Session Keeps & 90-Day Telemetry Monitor
**Goal:** Implement state persistence in `~/.pattern_engine/` with zero receipt debt and automatic TTL pruning.

- [ ] **3.1 Session Manager (`pattern_engine/session.py`):**
  - Persist keeps and rewrite attempt counts to `~/.pattern_engine/session_keeps.json`.
  - Auto-purge entries older than 24 hours (`86400s`).
  - Reject duplicate keeps for the same `(file_path, pattern_name)`.
- [ ] **3.2 Telemetry Monitor (`pattern_engine/monitor.py`):**
  - Append single-line TSV entries to `~/.pattern_engine/counts.tsv`.
  - Auto-prune lines older than 90 days on every write.
  - Implement `generate_report()` surfacing exceptions only (unchecked files, 7-day silent apps, high-keep finders, heal commits).
- [ ] **Phase 3 Acceptance Gate:**
  - `python3 -m unittest tests/test_session.py -v` passes 100%.
  - `mypy --strict pattern_engine` and `ruff check .` pass with 0 errors.
  - Commit: `feat(state): implement 24h session keeps and 90-day TSV telemetry`

---

## Phase 4: CLI Interface, Performance Gate & Subcommands
**Goal:** Wire the complete CLI (`check`, `keep`, `flag`, `test`, `report`, `regress`) and verify the `< 1.0s` speed invariant.

- [ ] **4.1 CLI (`pattern_engine/cli.py` and `pattern_check.py`):**
  - `check`: Supports file path or `--stdin`, `--json`, `--app`, `--patterns-dir`. Exits `0` if clean, `1` if blocking hits remain, `2` if BeastMode patterns dir is missing.
  - `keep`: Registers justified keep (max 1 per pattern per file).
  - `flag`: Appends example to pattern `.md` on BeastMode, appends row to `corrections.md`, runs `test`, and commits to the private Git repo.
  - `test`: Reports whether each pattern catches its own examples and whether any strict (`flag`-level) finder hits `samples/`. Read-only: it never changes a pattern, level or finder, and never commits.
  - `report`: Prints exception-only operational summary.
  - `regress`: Evaluates engine against `corrections.md` and `samples/` without writing anything.
- [ ] **Phase 4 Acceptance Gate:**
  - `python3 -m unittest discover -s tests -v` passes 100% (including `test_cli.py` and `test_performance.py` < 1.0s on 10,000 words).
  - `mypy --strict pattern_engine` and `ruff check .` and `ruff format --check .` pass cleanly.
  - Commit: `feat(cli): implement pattern_check CLI and verify <1s benchmark`

---

## Phase 5: Hook Wiring, Hub MCP Bridge & Private Calibration
**Goal:** Connect local developer hooks and the Hub MCP bridge, then calibrate against real BeastMode data.

- [ ] **5.1 Hook Integration:**
  - Merge the `PostToolUse` block from `hooks/claude-code-settings.example.json` into `.claude/settings.json` (Claude Code reads hooks from settings files, not from a `hooks.json` in `.claude/`). `scripts/pattern_gate_hook.sh` exits `2` with the reason on stderr when blocking hits remain, which Claude Code returns to the model.
  - Codex hook setup: check the format against Codex's own documentation before writing it; this scaffold does not include one.
- [ ] **5.2 Hub MCP Bridge (`hub/handler.py` & `hub/mcp_spec.json`):**
  - Wire `check_writing` and `flag_pattern` tools to invoke `pattern_engine.cli` on the local Mac.
  - Hub-side change, tracked separately: make Hub `write_record` / `bulk_edit_records` consult the engine. This lives outside this repository and waits for the owner's word.
- [ ] **5.3 Private Calibration (macOS Workstation with BeastMode mounted):**
  - Run `python3 -m pattern_engine.cli test` (no strict-finder hits on `samples/`; other levels may hit).
  - Run `python3 -m pattern_engine.cli regress` against `corrections.md`.
  - Verify the three walkthrough cases (17 Nov headings, 1 Dec reply, 2 Dec demo script).
- [ ] **Phase 5 Acceptance Gate:**
  - No strict-finder hits on finished samples; all walkthrough cases verified.
  - Commit: `feat(integration): wire Claude Code hook and Hub MCP bridge`

---

## Phase 6: Decommission Legacy Infrastructure (Separate PR After Proof)
**Goal:** Remove the old reviewer agent, 44-phrase scanner, and legacy receipt clutter once the owner approves the proof run.

- [ ] **6.1 Code Removal PR:**
  - Remove `review_policy.py`, old `rules.md`, `patterns.json` (44 fixed phrases), `gate_watch.py`, `writing_cost.py`, and old `check.py` reviewer passes.
  - Point `check_selection.py` and CI prose gate (`tools/house-writing`) at `pattern_engine`.
- [ ] **6.2 Drive Cleanup (Only on Explicit Owner Word):**
  - Archive or delete the legacy receipt files after confirming no Hub references remain. Count them first; this scaffold carries no figure.
