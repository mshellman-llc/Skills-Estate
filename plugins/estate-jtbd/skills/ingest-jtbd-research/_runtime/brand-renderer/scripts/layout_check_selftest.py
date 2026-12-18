#!/usr/bin/env python3
"""Selftest for layout_check.cjs. Stdlib only, no network.

The visual gate reads layout from the DOM and writes no image files. The static
half asserts that the checker never calls a screenshot API or writes a raster
file. Where Node and Playwright are available (ESTATE_NODE_MODULES or NODE_PATH
naming a node_modules that holds playwright), it renders two synthetic pages at
1280px and 390px: a clean one must pass, and one with sideways scroll, clipped
text, low contrast and a hidden qualifier must fail on each. Without a browser
runtime the live half reports SKIP and the static half still runs.

Prints observed versus expected; exits nonzero on a mismatch.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
CHECK = HERE / "layout_check.cjs"
fail: list[str] = []


def expect(label, got, want):
    print(f"  {label:44} got={str(got)[:60]:<20} want={want}")
    if got != want:
        fail.append(f"{label}: got {got!r}, want {want!r}")


source = CHECK.read_text(encoding="utf-8")
expect("no screenshot call", bool(re.search(r"\.screenshot\s*\(", source)), False)
expect("no raster file named", bool(re.search(r"\.(png|jpe?g|webp|gif)\b", source, re.I)), False)
expect("uses the launch policy", "launchOptions()" in source, True)

GOOD = """<!doctype html><html><head><meta name="viewport" content="width=device-width">
<style>body{margin:0;font:16px/1.5 sans-serif;color:#1a1a1a;background:#fff}
main{max-width:720px;margin:0 auto;padding:16px}</style></head>
<body><main><h1>Quarterly scope</h1><p>Phase one covers ordering, estimated at 12 weeks.</p></main></body></html>"""

BAD = """<!doctype html><html><head><meta name="viewport" content="width=device-width">
<style>body{margin:0;font:16px/1.5 sans-serif;color:#1a1a1a;background:#fff}
.wide{width:900px}.clip{width:80px;white-space:nowrap;overflow:hidden}
.faint{color:#d0d0d0}.gone{display:none}</style></head>
<body><main><h1>Quarterly scope</h1><p class="wide">This row is wider than a phone.</p>
<p class="clip">A label that cannot fit its box</p><p class="faint">Low contrast note</p>
<p>Estimated at 12 weeks<span class="gone"> if the data export arrives</span>.</p></main></body></html>"""

# Issue 146: computed colors can come back as color(srgb r g b) with 0 to 1 channels.
SRGB = """<!doctype html><html><head><meta name="viewport" content="width=device-width">
<style>body{margin:0;font:16px/1.5 sans-serif;color:color(srgb 0.1 0.1 0.1);background:color(srgb 1 1 1)}
.faint{color:color(srgb 0.82 0.82 0.82)}</style></head>
<body><main><h1>Quarterly scope</h1><p>Phase one covers ordering.</p></main></body></html>"""
SRGB_BAD = SRGB.replace("</main>", '<p class="faint">Low contrast note</p></main>')

# Issue 144: a page whose script fills the template and whose phrases sit in other states.
STATEFUL = """<!doctype html><html lang="en"><head><meta charset="utf-8"><title>t</title>
<style>body{margin:0;font:16px/1.5 sans-serif;color:#1a1a1a;background:#fff}</style></head>
<body><main><h1 id="t"></h1><button id="tab-A">Option A</button><button id="tab-B">Option B</button>
<p id="body"></p></main>
<script>document.getElementById('t').textContent='Riverbend Library (synthetic)';
const text={A:'Option A covers the desk.',B:'Option B also measures response time.'};
const show=k=>document.getElementById('body').textContent=text[k];show('A');
for(const k of ['A','B'])document.getElementById('tab-'+k).onclick=()=>show(k);</script></body></html>"""
STATEFUL_MANIFEST = {
    "manifestVersion": "1.0",
    "requiredPhrases": ["Riverbend Library (synthetic)", "Option A covers the desk.",
                        "Option B also measures response time."],
    "states": [{"name": "option-B", "click": "#tab-B"}],
    "phraseStates": {"Option B also measures response time.": "option-B"}}


def playwright_entry() -> Path | None:
    roots = [Path(x) for x in (os.environ.get("ESTATE_NODE_MODULES", "") + os.pathsep +
                               os.environ.get("NODE_PATH", "")).split(os.pathsep) if x]
    roots += [parent / "node_modules" for parent in [HERE, *HERE.parents]]
    for root in roots:
        for name in ("index.mjs", "index.js"):
            if (root / "playwright" / name).is_file():
                return root / "playwright" / name
    return None


node = os.environ.get("ESTATE_NODE") or shutil.which("node")
# Issue 186: with no Playwright the check says so and names the module it looked for.
if node:
    absent = subprocess.run([node, str(CHECK), "--probe"], capture_output=True, text=True, timeout=120,
                            env={**os.environ, "PW_MODULE": "/nonexistent/playwright"})
    absent_report = json.loads(absent.stdout)
    expect("probe without playwright is pending", (absent.returncode, absent_report["status"]), (2, "pending"))
    expect("pending report names the module it looked for", absent_report["playwright"]["module"], "/nonexistent/playwright")
entry = playwright_entry()
if not node or entry is None:
    print("  SKIP live layout check: Node or Playwright is not available")
else:
    with tempfile.TemporaryDirectory(prefix="layout-check-") as temp:
        folder = Path(temp)
        (folder / "good.html").write_text(GOOD, encoding="utf-8")
        (folder / "bad.html").write_text(BAD, encoding="utf-8")
        (folder / "srgb.html").write_text(SRGB, encoding="utf-8")
        (folder / "srgb-bad.html").write_text(SRGB_BAD, encoding="utf-8")
        (folder / "manifest.json").write_text(json.dumps({
            "manifestVersion": "1", "requiredPhrases": ["Quarterly scope"],
            "protectedClaims": [{"id": "C1", "text": "Estimated at 12 weeks",
                                 "requiredQualifiers": ["if the data export arrives"]}]}))
        env = {**os.environ, "PW_MODULE": entry.resolve().as_uri()}

        def run(name):
            result = subprocess.run([node, str(CHECK), str(folder / name), "--manifest",
                                     str(folder / "manifest.json")],
                                    capture_output=True, text=True, timeout=120, env=env)
            try:
                return result.returncode, json.loads(result.stdout)
            except ValueError:
                return result.returncode, {"failures": [result.stdout + result.stderr]}

        code, report = run("good.html")
        if code == 2:
            print("  SKIP live layout check: " + str(report.get("reason", "browser unavailable")))
        else:
            # The clean page states no qualifier, so only its manifest finding is expected.
            expect("clean page has no layout failure",
                   [f for f in report.get("failures", []) if "qualifier" not in f], [])
            code, report = run("bad.html")
            text = "\n".join(report.get("failures", []))
            expect("defective page fails", code, 1)
            expect("flags sideways scroll at 390px", "390px: page scrolls sideways" in text, True)
            expect("flags clipped text", "clipped text" in text, True)
            expect("flags low contrast", "contrast below the floor" in text, True)
            expect("flags a hidden qualifier", "qualifier for C1 not visible" in text, True)
            code, report = run("srgb.html")
            expect("color(srgb) text on color(srgb) is read as dark on light",
                   [f for f in report.get("failures", []) if "contrast" in f], [])
            code, report = run("srgb-bad.html")
            expect("color(srgb) pale text still fails contrast",
                   any("contrast below the floor" in f and "Low contrast note" in f for f in report.get("failures", [])), True)
            (folder / "stateful.html").write_text(STATEFUL, encoding="utf-8")
            (folder / "stateful.json").write_text(json.dumps(STATEFUL_MANIFEST))
            flat = {k: v for k, v in STATEFUL_MANIFEST.items() if k not in ("states", "phraseStates")}
            (folder / "flat.json").write_text(json.dumps(flat))

            def run_stateful(manifest, *extra):
                result = subprocess.run([node, str(CHECK), str(folder / "stateful.html"), "--manifest",
                                         str(folder / manifest), *extra],
                                        capture_output=True, text=True, timeout=120, env=env)
                return result.returncode, json.loads(result.stdout)

            code, report = run_stateful("stateful.json", "--dump-dom", str(folder / "dom.html"))
            expect("a phrase in a named state is found there", (code, report["failures"]), (0, []))
            code, report = run_stateful("flat.json")
            expect("the same phrase fails without a state", code, 1)
            audit = HERE / "parity_audit.py"

            def parity(artifact, *extra):
                result = subprocess.run([sys.executable, "-B", str(audit), str(folder / "stateful.json"),
                                         str(folder / artifact), *extra], capture_output=True, text=True)
                return result.returncode, [e["code"] for e in json.loads(result.stdout).get("errors", [])]

            expect("parity on the template finds no h1 text", "H1_INVALID" in parity("stateful.html")[1], True)
            expect("parity on the rendered DOM passes", parity("dom.html"), (0, []))
            expect("parity on the state's DOM passes", parity("dom.option-B.html", "--state", "option-B"), (0, []))
            expect("parity on the default DOM skips the state's phrase",
                   "REQUIRED_TEXT_MISSING" in parity("dom.html", "--state", "option-B")[1], True)
            images = [p.name for p in folder.rglob("*") if p.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp", ".gif"}]
            expect("writes no image files", images, [])
            code, report = run("good.html")
            browser_info = report.get("browser", {})
            expect("report names the playwright version", bool(browser_info.get("playwright", {}).get("version")), True)
            expect("report names the browser build", bool(browser_info.get("chromiumVersion")), True)

if fail:
    print("\nSELFTEST FAILED")
    for item in fail:
        print("  -", item)
    sys.exit(1)
print("\nSELFTEST PASSED")
