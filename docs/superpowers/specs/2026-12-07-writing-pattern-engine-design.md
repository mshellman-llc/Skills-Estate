# Writing pattern engine design

Status: draft for the owner's approval, 7 December 2026.

## Intent

The owner wants two things from the writing system. Writing an AI produces for her should read as if a person wrote it. The engine that catches machine habits should learn from her corrections as they come in. Success is a piece of writing she would send without editing.

The system that exists today does not get there. It has around 90 rules, a list of 44 fixed phrases, a reviewer agent with two rounds, receipts for every check and a scan of every chat reply. It costs model calls on every run and fills her drive and Hub with records. Its phrase list was built by copying the lines she corrected. It matches those lines and little else, which is why this design replaces it.

## What a pattern is

A pattern is a named habit of machine-written prose, such as triads in sentence after sentence, a "not X, it's Y" contrast, or a paragraph that ends on a one-line verdict. It is a description of a shape, written so a model can recognise new instances of it. It is never a copy of a corrected line. The corrected lines are kept as examples inside the pattern.

Some patterns are devices that a person also uses. A triad or a closing question is fine once, placed for effect. The fault is using it by default, again and again. Each pattern says when it is allowed.

## Goals

1. Every piece of non-chat writing (files, pages, artifacts, decks, records) is checked against the named patterns before the owner sees it. The writer fixes what the check finds.
2. A correction from the owner becomes engine behaviour in the same conversation, with no manual step on her side.
3. The check is local code. A run uses no model call and writes no record.
4. The patterns reach the writer before it writes, through the loaded instructions, which leaves the check less to catch.

## Non-goals

- Chat replies. The owner has said the engine does not need to check conversation.
- Fact checking. Facts and sourcing stay with the existing workflow policy.
- Formatting rules such as bold labels on list items. They can live in the same engine as their own group. The design is judged on the prose patterns.
- Detecting whether a text was written by AI.

## Anti-goals

The design fails, even if its code works, when any of these happen:

- A finder is written from one corrected line and only ever matches that line. This is how the current phrase list failed.
- A finder fires on the owner's own writing samples.
- A second agent or model pass is added to check writing.
- A run leaves a receipt, a copy of the text or a Hub record behind. The one counts file described under self-monitoring is the only thing a run writes.
- The instructions every AI loads grow until models stop reading them.

## Approaches considered

1. Named pattern library, local finder code, same writer rewrites. Each pattern is a short Markdown entry. Code finds candidate lines cheaply; the writer that produced the draft reads the entry and rewrites or keeps each line in the same turn. This is the owner's model of the engine and the chosen approach.
2. Correction pairs with shape similarity. Each correction is stored as a rejected and accepted line, and code scores new sentences by their similarity to rejected lines. A test on her past corrections caught about half of the rejected sentences and failed on two to four word headings. Storing copies of lines rather than named patterns repeats the old failure. Dropped; its sentence-shape measure may return later as one finder kind.
3. A reviewer model reads every draft. This is the current system. It costs a model call per check, the reviewer shares the writer's habits, and the owner has ruled out extra agents. Dropped.
4. Blocking phrases while the model generates. Research systems suppress overused phrases at sampling time, which needs control of the model. Claude in its hosted apps offers none. Dropped; its method of counting how much more often a model uses a form than people do informs the device rule below.

## How it works

### Pattern entries

Each pattern is one Markdown file in the owner's rules folder on her drive, under `writing/patterns/`. Entries hold her examples and stay out of this public repository. The repository holds synthetic fixture entries for tests.

An entry has a short header of `key: value` lines, then four fixed sections:

```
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
- "<flagged line>" -> "<her fix>" (<date>)
```

The description and the allowed-when line are what the model reads to understand the pattern. The finder only points at candidates.

`level` takes one of four values:

- `describe`: no finder. The writer sees the entry in its instructions and in the check's output, but code cannot find it. Meaning-level patterns stay here, such as a line that would fit any company.
- `judge`: the check lists every unit of the relevant kind (for example every heading) next to the entry, and the writer judges each one. Used where code cannot separate good from bad, as with short headings.
- `device`: a single use passes; a second use within the window counts as a hit. The window is the next sentence or list item, and more than one use per ten sentences in a longer piece.
- `flag`: every finder match is a hit.

### Finders

Finders are named functions in the engine's code, each with tests. An entry chooses a finder and sets its arguments. Examples of finder kinds: `phrase` (a word-boundary regular expression the entry supplies), `closing-verdict` (a paragraph's short last sentence with a linking verb and no name, number or date), `triad` (three parallel items in one sentence), `contrast-reframe` (a negation followed by a correction), `trailing-ing` (a sentence ending in a participle clause), `title-tail` (a heading with a comma followed by a short phrase), `question-close` (a paragraph or piece ending on a question).

A new finder kind is code and arrives through a pull request with its tests. Choosing a finder and its arguments for an entry is data, kept on the drive.

### The check

`pattern_check.py check FILE` (or text on standard input) runs in under a second with the standard library only. It:

1. Reads Markdown directly. HTML, decks and workbooks go through the existing `extract_review_text.py` first, so the check reads the reader-facing text.
2. Splits the text into units: headings, paragraphs, list items and sentences, each with its line number. Code blocks, block quotes and quoted passages are skipped.
3. Runs each entry's finder at its level and collects hits.
4. Removes hits the writer has already kept with a reason (below).
5. Prints each remaining hit with the line, the pattern name, its description, its allowed-when line and up to two of its examples. It then prints the `judge` lists and the `describe` entries as a short reminder.
6. Exits 1 while hits remain, 0 otherwise. `--json` gives the same result for tools.

### What the writer does with a hit

The writer that drafted the text reads the hit and either rewrites the line or keeps it. Keeping it means running `pattern_check.py keep` with that line, its pattern and one sentence naming the allowed-when case it meets. A piece may keep one line per pattern; a second keep for the same pattern in the same piece is refused. Keeps are held in a session file outside the drive and expire after a day. Then the writer runs the check again. After two rewrites of the same line the check stops blocking it and names it in its output. A loop cannot run forever.

### Where the check runs

- In Claude Code and Codex, a hook runs the check after a prose file is written or edited, and before an artifact is published, and hands the result back to the model. Chat replies are not checked.
- Cowork runs the script through its device shell, which has the drive mounted.
- Claude.ai cannot run local scripts. The Hub gains a `check_writing` tool that runs the same script on the owner's Mac and returns the same result. The loaded instructions tell the model to call it before it makes a file or artifact. Nothing can force the call there.
- Sessions without the drive, such as cloud sessions, use the Hub tools for both the check and flags.
- The Hub's `write_record` and `bulk_edit_records` today require a full-review receipt from the old checker. They change to run the new check on the content and refuse a save while hits remain.

### Loaded instructions

`writing_system.py build` adds a patterns block to the text every AI loads (the home instruction files and the core file Claude.ai reads through the Hub). It holds one line per entry, with its allowed-when case and one example, for the twelve entries flagged most recently. The block stays under 250 words. Every other entry is still checked by code. This block replaces the current "corrections she made" section, which pairs her notes with old rule text and has no before and after lines.

### When the owner flags a line

The model in the conversation:

1. Names the pattern. If an entry fits, it says the pattern is known and whether the check should have caught it. If none fits, it proposes a name and a description. If it thinks the line is fine, it says why.
2. Runs `pattern_check.py flag` (or the Hub's `flag_pattern` tool from Claude.ai) with the line, her fix if she gave one, and the entry name or the new entry's text. The example is added to the entry and a row is added to `corrections.md`.
3. A new entry starts at `describe`. When a second flag lands on the same entry, the model proposes a finder and arguments from the existing kinds.
4. `pattern_check.py test` runs before any finder is saved. The finder must match every example in its entry and must match nothing in the owner's writing samples. A finder that fails is not saved and the entry stays at `describe`.
5. The entry is live from the next check. The model shows the owner the entry in its reply, where she can reject it.

## Self-monitoring

The engine watches its own results, so the owner does not have to find its failures by reading output.

Each check appends one line to a local counts file on the machine that ran it: the date, the app, the file type, and for each hit its pattern and whether the writer rewrote or kept it. The line holds no text from the piece. Lines older than 90 days are dropped when the file is next written.

`pattern_check.py report` reads that file with the correction log and prints a short summary when asked. The engine acts on the same reading without being asked:

- A finder whose hits the writer keeps more often than it rewrites is lowered one level, from `flag` to `judge` or from `judge` to `describe`, and the change is shown to the owner the next time a line is flagged.
- When she flags a line under a pattern whose finder should have caught it, the line is added to the entry's examples, and `test` must then pass with it. A finder that cannot catch it without firing on her samples stays as it is and the entry is marked as missing that case.
- An app that has produced files but no checks in a week is named in the report, since it means a hook or instruction is not working there.

The report is the only place these changes are listed. No message, record or receipt is sent when they happen.

## Code standards

The repository requires a self-test for every script, run in CI. The new engine adds more, on its own files only:

- Python 3.12, standard library only, type hints on every function.
- Ruff for linting and formatting, and a type checker, both run in CI on the engine's files.
- Tests written before the code for each behaviour, using synthetic fixture entries and text.
- One module per job: reading units, finders, entries, the command line. No function over about 40 lines.

`policies/skill-standard.md` says checker changes may add checks and must never relax one. That rule is rewritten in the same work, since this design removes the old phrase checks.

## What is removed

Nothing below is removed until the new engine passes the proof step. Removal is its own pull request, and deleting files on the drive waits for the owner's word.

| Piece | What it does today | Why it goes | Replaced by |
|---|---|---|---|
| `rules.md`, about 90 rules | Rule text the checker and reviewer cite | Too long to be read; several rules contradict the current nine lines, and one the owner dropped is still there | Pattern entries plus the nine rule lines |
| `patterns.json`, 44 active phrase patterns | Fixed phrases the scanner matches | Built from copied lines; matches her own writing | Pattern entries; any still-useful shape is migrated as an entry |
| `check.py` line pass, document map, spot audit, claims check and receipts | Model-driven review steps and proof files | Each costs model work and leaves records | `pattern_check.py` |
| `review_policy.py` and the reviewer agent | Runs an independent reviewer for up to two rounds | Extra agent and cost; ruled out by the owner | The writer's own rewrite after the check |
| Publish hold in `hook.py` | Blocks publishing without a full-review receipt | Tied to the reviewer and receipts | The check hook before publishing |
| Reply scan in `hook.py` and the instruction sentence asking for it | Scans every chat reply | Chat is out of scope | Nothing |
| `gate_watch.py` | Runs a headless reviewer on every file in a watched folder | Model cost on every file | The check hook |
| `writing_cost.py` | Weekly cost of the writing checks | Nothing left to measure once checks are free | Nothing |
| `check_selection.py` | Checks selected text from a Mac menu with the old checker | Tied to the old checker | Points at the new check |
| Receipts, state, nightly receipts, hit and writer logs on the drive, about 17,000 files | Records of past checks | Nothing reads them after the change | Nothing; the Hub is checked for references first |
| `tools/house-writing` and `tools/writing_gate.py` | The repository's own prose gate in CI and pre-commit | A second copy of the old approach | The same engine, run in CI with generic entries |

Kept: the correction log, the voice samples, `sync_corrections.py`, `extract_review_text.py`, `rendered_read_guard.py`, `route_check.py`, `install_local.py` and the build and install parts of `writing_system.py`.

## Proof before the old system goes

1. Run the engine on the three past cases on the walkthrough page (course headings on 17 November, a Claude.ai reply on 1 December, a demo script page on 2 December) and report which lines it caught and missed.
2. Run it on the owner's correction log and voice samples and report hits on rejected lines and on her own lines.
3. The owner judges one piece she needs, written with the engine in place.

The second run must show no hits on her own sentences, since that is an anti-goal. The catch rate on rejected lines is reported without a pass mark; her judgment of the third step decides.

## Delivery

Three pull requests in this repository, plus one in the Hub's repository:

1. The engine, its finders, tests, code standards in CI, and the first entries written to the drive from the correction log.
2. Hooks for both coding apps, the loaded-instructions block, and the Hub's `check_writing` and `flag_pattern` tools and the record-save change.
3. Removal, after the proof step.

## Decisions the owner still holds

- The owner's preferences ask for one independent reviewer for copy leaving her hands. This design has no reviewer agent. That line is hers to keep or drop.
- Deleting the old receipt files on the drive.

## Left to the builder

The exact finder thresholds, the sentence splitter, the session keep file's location, the hook matchers for each app, and how entries are cached between runs.
