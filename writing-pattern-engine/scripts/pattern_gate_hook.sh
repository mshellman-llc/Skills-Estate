#!/usr/bin/env bash
# Claude Code PostToolUse hook. Reads the hook JSON on stdin (tool_input.file_path),
# or takes a file path as the first argument for manual runs.
#
# Exit 0: nothing to report.
# Exit 2: blocking hits remain. The reason goes to stderr, which Claude Code returns
#         to the model so it can rewrite in the same turn.
# Exit 1: the engine could not run. Claude Code shows stderr to the user and goes on.
set -uo pipefail

ENGINE_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TARGET_FILE="${1:-}"
if [[ -z "$TARGET_FILE" ]]; then
  INPUT=$(cat || true)
  TARGET_FILE=$(python3 -c '
import json, sys
try:
    data = json.load(sys.stdin)
    ti = data.get("tool_input", {})
    print(ti.get("file_path") or ti.get("path") or "")
except Exception:
    print("")
' <<< "$INPUT")
fi

[[ -z "$TARGET_FILE" ]] && exit 0
case "$TARGET_FILE" in
  *.md|*.markdown|*.txt) ;;
  *) exit 0 ;;
esac
[[ -f "$TARGET_FILE" ]] || exit 0

OUTPUT=$(cd "$ENGINE_ROOT" && python3 -m pattern_engine.cli check "$TARGET_FILE" --app claude-code 2>&1)
STATUS=$?

case "$STATUS" in
  0) exit 0 ;;
  1)
    echo "Writing Pattern Engine found lines to rewrite in $TARGET_FILE. Rewrite them this turn, or record a justified keep with pattern_engine.cli keep." >&2
    echo "$OUTPUT" >&2
    exit 2
    ;;
  *)
    echo "Writing Pattern Engine did not run (exit $STATUS); this file was not checked." >&2
    echo "$OUTPUT" >&2
    exit 1
    ;;
esac
