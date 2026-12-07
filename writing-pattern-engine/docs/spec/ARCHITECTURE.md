# Formal System Architecture & Technical Interface Specification

## 1. System Intent & Operational Model
The **Writing Pattern Engine** operates on the principle of **in-turn writer remediation with zero secondary model calls**.
When an AI agent (Claude Code, Codex, Cowork, or Claude.ai via Hub) writes a non-chat prose artifact, the engine parses reader-facing prose, evaluates units against named stylometric patterns, and returns immediate diagnostic feedback so the drafting model corrects its own text in the same turn.

### System Topology & Public/Private Isolation

```text
+----------------------------------------------------------------------------------------+
|                                 SYSTEM TOPOLOGY                                        |
+------------------------------------------------+---------------------------------------+
| PUBLIC ENGINE REPO (Skills Estate)             | PRIVATE LOCAL STORAGE (BeastMode)     |
+------------------------------------------------+---------------------------------------+
| pattern_engine/                                | /Volumes/BeastMode/05-ai-context/     |
| ├── cli.py            (CLI interface)          | └── writing/                          |
| ├── config.py         (Path resolution)        |     ├── patterns/ (Git Repository)    |
| ├── models.py         (Frozen dataclasses)     |     │   ├── prose/*.md                |
| ├── parser.py         (Block/sentence parser)  |     │   └── formatting/*.md           |
| ├── evaluator.py      (4-level engine)         |     ├── samples/ (Human baseline)     |
| ├── session.py        (24h keep state)         |     └── corrections.md (Audit log)    |
| ├── monitor.py        (90-day counts.tsv)      |                                       |
| └── finders/          (Deterministic regex)    | Local Machine Ephemeral State:        |
| tests/fixtures/       (Synthetic CI fixtures)  | ├── ~/.pattern_engine/session_keeps.json
| .claude/hooks.json    (Claude Code hook)       | └── ~/.pattern_engine/counts.tsv      |
| hub/                  (MCP bridge for cloud)   |                                       |
+------------------------------------------------+---------------------------------------+
```

---

## 2. Path & Environment Resolution (`pattern_engine/config.py`)

The engine resolves the private patterns directory at runtime using the following precedence:
1. CLI flag `--patterns-dir <path>` (used primarily by tests with `tests/fixtures/` and overrides).
2. Environment variable `$WRITING_PATTERNS_DIR` (if set and non-empty).
3. Default macOS BeastMode mount path: `/Volumes/BeastMode/05-ai-context/writing/patterns/`.

Similarly:
- `samples_dir`: `$WRITING_SAMPLES_DIR` -> `/Volumes/BeastMode/05-ai-context/writing/samples/`
- `corrections_file`: `$WRITING_CORRECTIONS_PATH` -> `/Volumes/BeastMode/05-ai-context/writing/corrections.md`
- `state_dir`: `~/.pattern_engine/` (holds `session_keeps.json` and `counts.tsv`; never writes to BeastMode during routine checks).

If `--patterns-dir` is not supplied and the resolved BeastMode path does not exist (e.g., drive unmounted), `check` must fail cleanly with exit code `2` and an explicit error message rather than silently passing unchecked prose.

**Where to set the variables.** With the drive mounted at the default path, none are needed. To use another mount or a staging folder, export them in the shell profile. A hook may run in a shell that has not read the profile. Pass them inline in `scripts/pattern_gate_hook.sh`, or in the `env` block of Claude Code's settings file, or leave the default in place. A Hub process run as a background service needs the same variables in its service definition, if the mount is not the default. Public CI never touches the drive: tests pass `--patterns-dir tests/fixtures`, which outranks both the variables and the default.

---

## 3. Data Models (`pattern_engine/models.py`)

All core models use `@dataclass(frozen=True, slots=True)` for immutability and low memory overhead:

```python
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Any


class UnitType(Enum):
    HEADING = "heading"
    PARAGRAPH = "paragraph"
    LIST_ITEM = "list_item"
    SENTENCE = "sentence"


class EnforcementLevel(Enum):
    DESCRIBE = "describe"
    JUDGE = "judge"
    DEVICE = "device"
    FLAG = "flag"


@dataclass(frozen=True, slots=True)
class ProseUnit:
    unit_type: UnitType
    text: str
    line_number: int
    char_offset: int
    parent_type: UnitType | None = None
    block_index: int = 0
    is_block_last: bool = False


@dataclass(frozen=True, slots=True)
class Pattern:
    name: str
    group: str
    level: EnforcementLevel
    finder: str
    finder_args: dict[str, Any]
    what_it_is: str
    why_it_reads_as_ai: str
    allowed_when: str
    examples: tuple[str, ...]
    added: str = ""
    source_path: Path | None = None


@dataclass(frozen=True, slots=True)
class Hit:
    line_number: int
    pattern_name: str
    matched_text: str
    level: EnforcementLevel
    what_it_is: str
    why_it_reads_as_ai: str
    allowed_when: str
    examples: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class SessionKeep:
    file_path: str
    line_number: int
    pattern_name: str
    reason: str
    timestamp: float
```

---

## 4. Text Extraction & Parsing State Machine (`pattern_engine/parser.py`)

### 4.1 Scope & Stripping Rules
1. **YAML Frontmatter:** If line 1 is `---`, skip until the closing `---` line.
2. **Fenced Code Blocks:** Lines starting with ` ``` ` or `~~~` toggle `in_code_block`. All lines inside code fences are skipped.
3. **Blockquotes:** Lines starting with `>` are skipped so quoted citations do not trigger false positives.
4. **Inline Normalization:**
   - Markdown links `[label](url)` are collapsed to `label`.
   - Inline code spans `` `token` `` are preserved as `token` (backticks stripped) for word-count accuracy without breaking sentence flow.
   - Bold/italic markers (`**`, `__`, `*`, `_`) are stripped cleanly.
   - Raw HTML tags (`<[^>]+>`) are stripped.
5. **Block Units Emitted:**
   - `HEADING`: Lines matching `^(#{1,6})\s+(.+)$` (records heading text without `#` prefix).
   - `LIST_ITEM`: Lines matching `^(?:\s*[-*+]|\s*\d+\.)\s+(.+)$`.
   - `PARAGRAPH`: Contiguous non-empty, non-heading, non-list, non-quote lines joined by single spaces, retaining `para_start_line`.

### 4.2 Abbreviation-Safe Sentence Segmentation
Paragraphs and list items are segmented into `SENTENCE` units with no NLP library. Python's `re` module rejects a lookbehind whose alternatives differ in length, so the splitter must not use one. It works in two steps:

1. Find candidate boundaries with a fixed-width pattern: a `.`, `?` or `!` followed by whitespace and then an uppercase letter, a digit, a quote or the end of the text. A `.` between two digits (`14.5`) is never a boundary.
2. Reject a candidate when the word before the `.` is in `ABBREVIATIONS`, a plain `frozenset` of lowercase words without dots (`e.g`, `i.e`, `etc`, `mr`, `mrs`, `ms`, `dr`, `vs`, `fig`, `inc`, `corp`, `no`, `vol`, `pp`, `st`, `jan`, `feb`, `mar`, `apr`, `jun`, `jul`, `aug`, `sep`, `sept`, `oct`, `nov`, `dec`). The check is a set lookup on the token, not a regex.

Each helper stays under the 40-line function limit in `CLAUDE.md`. `tests/test_parser.py` holds the cases (`e.g.`, `vs.`, `7.2`, `14.5%`).
Every `SENTENCE` emitted from a `PARAGRAPH` or `LIST_ITEM` records:
- `line_number`: line number of its parent block (or exact line if tracked).
- `block_index`: sequential ID of the parent paragraph/list block.
- `is_block_last`: `True` if this sentence is the final sentence of its parent `PARAGRAPH`.

---

## 5. Pattern Entry File Schema

Each pattern file in `patterns/prose/<name>.md` or `patterns/formatting/<name>.md` uses a `key: value` header followed by four fixed sections:

```markdown
name: tagline-sentence
group: prose
level: flag
finder: closing-verdict
finder_args: max_words=8
added: 2026-11-17

What it is: a short line that closes a paragraph by summing it up as a verdict. It adds nothing new.
Why it reads as machine-written: it tells the reader what to think of the point instead of making it.
Allowed when: the line states a fact or decision the reader needs, such as a date or an owner.
Examples:
- "<flagged line>" -> cut (<date>)
- "<flagged line>" -> "<fix>" (<date>)
```

---

## 6. Finder Specifications (`pattern_engine/finders/`)

Every finder implements:
`def finder_fn(units: list[ProseUnit], pattern: Pattern) -> list[Hit]:`

1. **`closing-verdict` (`structural.py`):**
   - Targets `SENTENCE` units where `parent_type == UnitType.PARAGRAPH` and `is_block_last is True`.
   - Word count `<= int(finder_args.get("max_words", 10))`.
   - Matches linking verbs/copulas (`is`, `are`, `was`, `were`, `represents`, `remains`, `serves as`, `marks`, `signals`, `underscores`).
   - **Negative Guardrails (must NOT match if):**
     - Contains digits (`\d`), ISO dates (`\d{4}-\d{2}-\d{2}`), or percentages.
     - Contains mid-sentence capitalized proper nouns or acronyms (excluding the first word of the sentence).
2. **`triad` (`syntactic.py`):**
   - Targets `SENTENCE` units.
   - Detects three comma-separated items of one to four words each, the last joined by `and` or `or`, with the Oxford comma optional. Case-insensitive:
     `(ITEM),\s+(ITEM),?\s+(?:and|or)\s+(ITEM)` with `ITEM = \w[\w'-]*(?:\s+\w[\w'-]*){0,3}`
   - The earlier single-word-item pattern could not match the fixture sentence "The tool streamlines workflows, enhances security, and drives efficiency", so it would have failed `tests/test_finders.py`.
3. **`contrast-reframe` (`syntactic.py`):**
   - Targets `SENTENCE` units.
   - Matches negation-correction reframes:
     `^(?:it\s+is|it's|this\s+is|that\s+is)?\s*not\s+(?:just\s+|about\s+|merely\s+)?[^,.]+,\s*(?:but|it\s+is|it's|rather)\b`
4. **`trailing-ing` (`syntactic.py`):**
   - Targets `SENTENCE` units.
   - Matches dangling participial result clauses at sentence end:
     `,\s+(?:ensuring|enabling|creating|driving|fostering|highlighting|making|leaving|providing|streamlining)\b[^.!?]+[.!?]$`
5. **`title-tail` (`structural.py`):**
   - Targets `HEADING` units.
   - Matches a short heading followed by a colon or comma and a promotional/explanatory tail:
     `^[^,:]+[,:]\s+[A-Z]?[a-z]+\s+[^,:]+$`
6. **`question-close` (`structural.py`):**
   - Targets `SENTENCE` units where `is_block_last is True`.
   - Matches sentences ending with `?`.
7. **`phrase` (`lexical.py`):**
   - Targets `SENTENCE` and `HEADING` units.
   - Compiles word-boundary regexes from `finder_args["pattern"]` or `finder_args["terms"]` (case-insensitive `\b...\b`).

---

## 7. Evaluation & Enforcement Engine (`pattern_engine/evaluator.py`)

1. **`flag`:** Every match from the finder emits a blocking `Hit`.
2. **`device`:** Tracks matches per `pattern.name` across a sliding window of `window` sentences (default: `10`).
   - Within any window of 10 consecutive `SENTENCE` units, if `count <= max_allowed` (default: `1`), matches are suppressed.
   - On the 2nd (and any subsequent) occurrence within the window, or in an immediately adjacent sentence/list item, a blocking `Hit` is emitted.
3. **`judge`:** Does not auto-fail on regex; instead collects all units of the target kind (e.g., all `HEADING` units) and includes them in the diagnostic output as a mandatory writer self-check list.
4. **`describe`:** No finder executed; emitted in pre-flight instructions and post-check reminders. Never causes exit code `1`.
5. **Session Keep Filtering (`session.py`):**
   - Reads `~/.pattern_engine/session_keeps.json`, purging entries older than 24 hours (`86400` seconds).
   - If a valid keep matches `(canonical_file_path, line_number, pattern_name)`, that hit is filtered out.
   - `pattern_check.py keep` enforces **max 1 keep per pattern per file**; attempting a second keep for the same `pattern_name` on the same `file_path` raises an error and exits `1`.
6. **Rewrite Loop Breaker:**
   - Tracks rewrite attempts per `(file_path, line_number)` in `~/.pattern_engine/session_keeps.json` (or `rewrite_attempts` map). After **2 failed rewrites** of the same line, the check stops blocking that line and outputs a warning naming it.

---

## 8. Telemetry & Autonomic Monitor (`pattern_engine/monitor.py`)

- Appends one TSV line per `check` run to `~/.pattern_engine/counts.tsv`:
  `{iso_utc_timestamp}\t{app}\t{file_type}\t{hit_count}\t{patterns_csv}\t{action}`
- **Zero Text Stored:** Never records filenames, prose sentences, or user content.
- **90-Day TTL:** On every write, lines with timestamps older than 90 days are pruned automatically.
- **`test` is read-only.** It reports strict-finder hits on `samples/` and example misses. It never edits, demotes or commits a pattern.
- **CLI Subcommands (`cli.py`):**
  - `check [FILE] [--stdin] [--app NAME] [--json] [--patterns-dir PATH]`
  - `keep --file PATH --line INT --pattern NAME --reason TEXT`
  - `flag --line TEXT --pattern NAME [--fix TEXT] [--patterns-dir PATH]`
  - `test [--pattern NAME] [--patterns-dir PATH] [--samples-dir PATH]`
  - `report`
  - `regress [--patterns-dir PATH] [--samples-dir PATH] [--corrections PATH]`
