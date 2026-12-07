#!/usr/bin/env python3
"""Self-test for the cloud runtime and asset preflight."""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import runtime_preflight  # noqa: E402

report = runtime_preflight.resolve()
print("runtime ok={}".format(report["ok"]))
print("asset resolver={}".format(report["asset_resolver"]))
print("prose checker={}".format(report["prose_check"]))
print("brand checker={}".format(report["brand_check"]))
print("release validator={}".format(report["quality_gate"]))
# Issue 186: the preflight names the layout check's browser. Where Playwright is absent the
# preflight reports it missing instead of ok; the other runtime parts still have to resolve.
browser = report["layout_browser"]
print("layout browser={}".format(browser.get("status")))
other_missing = [m for m in report["missing"] if not m.startswith("layout check browser")]
if other_missing:
    print("missing={}".format(", ".join(other_missing)))
    raise SystemExit(1)
if browser.get("status") == "ready":
    if not (browser["playwright"].get("version") and browser.get("chromiumVersion")):
        print("the layout browser is ready but names no version")
        raise SystemExit(1)
    if not report["ok"]:
        print("the browser is ready but the preflight reports not ok")
        raise SystemExit(1)
else:
    if report["ok"] or not any(m.startswith("layout check browser") for m in report["missing"]):
        print("no browser, but the preflight does not report it missing")
        raise SystemExit(1)
# Issue 146: the preflight starts child Python with -B, so it writes no __pycache__ into the skill.
import os
import shutil
import subprocess
import tempfile
with tempfile.TemporaryDirectory(prefix="preflight-cache-") as temp:
    copy = Path(temp) / "brand-renderer"
    shutil.copytree(HERE.parent, copy, ignore=shutil.ignore_patterns("__pycache__", "_runtime", "node_modules"))
    env = {k: v for k, v in os.environ.items() if k != "PYTHONDONTWRITEBYTECODE"}
    # The parent runs with -B too, so only the child the preflight starts can write a cache.
    subprocess.run([sys.executable, "-B", str(copy / "scripts" / "runtime_preflight.py"), "--json"],
                   capture_output=True, text=True, env=env, timeout=240)
    caches = sorted(str(p.relative_to(copy)) for p in copy.rglob("__pycache__"))
    if caches:
        print("the preflight wrote caches into the skill: {}".format(caches))
        raise SystemExit(1)
print("SELFTEST PASSED")
