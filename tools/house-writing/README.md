# House writing check

These scripts check Markdown in this repository before it merges. `tools/writing_gate.py`, the pre-commit hook and CI run `scripts/writing_check.py` with `house.json`. They are repository tooling and do not ship in any skill package.

The owner's writing check for finished work is `skills/writing/scripts/check.py`, which reads the owner's rules folder.
