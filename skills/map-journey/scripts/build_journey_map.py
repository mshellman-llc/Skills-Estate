#!/usr/bin/env python3
"""Build a journey map page from map JSON, with the roadmap components inline.

    python3 scripts/build_journey_map.py map-data.json --output journey-map.html

The page stays one file with no network requests. Colors come from the
starter's :root roles; replace them with a confirmed project profile.

Unknown visibility. Each `visibilityUnknown` entry, one per phase, is null, plain
text, or {"text", "basis", "source"} with basis observed, reported or hypothesis.
The object form adds the basis and source (or the reasoning for a hypothesis) to
the page's evidence list, with a reference number on the cell, so an inferred
action such as a reminder email nobody confirmed reaches the list that method.md
requires every hypothesis to appear in.

Evidence gate for a governed engagement. Run evidence-core with the journey_map
contract: python3 evidence-core/scripts/evidence_core.py ledger.json journey_map.
Record each lane entry (touchpoint, goal, thought, emotion, pain point), each
blueprint step and each opportunity as a claim in the domains "journey lanes",
"pain points", "blueprint" and "opportunities". A claim gives a source location
for each source it cites, or is a labeled hypothesis (gapKind hypothesis, with
its reasoning in confidenceRationale). Each opportunity lists in tracesTo the
pain point or job statement claims it addresses. A contract built for another
artifact, such as discovery_synthesis, does not check the map. In the quality
record set artifact.evidence_contract to journey_map and give the evidence-core
check artifact_type journey_map; review-deliverable rejects a pass that ran
another contract.
"""
import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
STARTER = HERE.parent / "assets/journey-map.html"


def roadmap_assets():
    for path in (HERE.parent / "_runtime/build-roadmap/scripts", HERE.parent.parent / "build-roadmap/scripts"):
        if (path / "rk_embed.py").is_file():
            sys.path.insert(0, str(path))
            import rk_embed
            return rk_embed.assets()
    raise RuntimeError("Roadmap runtime is missing. Rebuild this skill with its declared dependencies.")


def build(data, starter=None):
    html = (starter or STARTER).read_text(encoding="utf-8")
    start = html.index("const MAP = {")
    end = html.index("\n};", start) + 3
    body = json.dumps(data, ensure_ascii=False, indent=2).replace("<", "\\u003c")
    html = html[:start] + "const MAP = " + body + ";" + html[end:]
    kit = roadmap_assets()
    for slot, value in (("/*__RK_CSS__*/", kit["css"]), ("/*__RK_JS__*/", kit["js"])):
        if html.count(slot) != 1:
            raise ValueError("Starter is missing the roadmap slot " + slot)
        html = html.replace(slot, value)
    return html


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("data", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Output exists; choose a new attempt")
    try:
        html = build(json.loads(args.data.read_text(encoding="utf-8")))
    except (ValueError, OSError, RuntimeError) as error:
        parser.exit(2, str(error) + "\n")
    args.output.write_text(html, encoding="utf-8")
    print(args.output)


if __name__ == "__main__":
    main()
