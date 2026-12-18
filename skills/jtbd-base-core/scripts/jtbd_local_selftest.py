"""Selftest for jtbd_local.py: builds a small vault in a temporary folder and checks index, tree, next-id, lint and graph."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPT = Path(__file__).with_name("jtbd_local.py")

FILES = {
    "performers/JP-001.md": '---\nid: JP-001\nname: "Site seller"\nproject: Demo\nstatus: Hypothesis\ncould_be: "Field seller"\naliases: ["Site seller"]\n---\n# Site seller\n',
    "jobs/JOB-001.md": '---\nid: JOB-001\nstatement: "Grow order volume at the sites in a territory"\ntype: Main job\nproject: Demo\nstatus: Hypothesis\nperformer: "[[JP-001]]"\nparent: ""\nstep_order:\nimportance:\nsatisfaction:\naliases: ["Grow order volume at the sites in a territory"]\n---\n# Grow order volume at the sites in a territory\n',
    "jobs/JOB-002.md": '---\nid: JOB-002\nstatement: "Estimate the volume a site will order each month"\ntype: Job step\nproject: Demo\nstatus: Hypothesis\nperformer: "[[JP-001]]"\nparent: "[[JOB-001]]"\nstep_order: 1\nimportance:\nsatisfaction:\naliases: ["Estimate the volume a site will order each month"]\n---\n# Estimate the volume a site will order each month\n',
    "outcomes/OUT-001.md": '---\nid: OUT-001\nstatement: "Minimize the effort to spread a site\'s volume across the months"\nproject: Demo\nstatus: Hypothesis\njob: "[[JOB-002]]"\ndirection: Minimize\nmetric: Effort\nimportance: 6\nsatisfaction: 2\nsatisfaction_post:\naliases: ["Minimize the effort to spread a site\'s volume across the months"]\n---\n# Minimize the effort\n',
}


def run(root, *args):
    return subprocess.run([sys.executable, str(SCRIPT), "--root", str(root), *args], capture_output=True, text=True)


def main():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "jtbd.config.yaml").write_text("backend: local\nprojects: [Demo]\nvault_path: jtbd-vault\n", encoding="utf-8")
        for rel, text in FILES.items():
            path = root / "jtbd-vault" / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")

        nxt = run(root, "next-id", "JOB")
        assert nxt.returncode == 0 and "JOB-003" in nxt.stdout, nxt.stdout + nxt.stderr

        idx = run(root, "index", "--project", "Demo")
        assert idx.returncode == 0, idx.stderr
        assert "OUT-001" in idx.stdout and "JOB-002" in idx.stdout, idx.stdout
        assert "10" in idx.stdout, "opportunity 6 + max(6 - 2, 0) = 10 missing from index:\n" + idx.stdout

        tree = run(root, "tree", "--project", "Demo")
        assert tree.returncode == 0 and tree.stdout.index("JOB-001") < tree.stdout.index("JOB-002"), tree.stdout

        lint = run(root, "lint", "--project", "Demo")
        assert lint.returncode in (0, 1), lint.stderr

        graph = run(root, "graph", "--project", "Demo")
        assert graph.returncode == 0, graph.stderr
        assert (root / "jtbd-vault" / "Graph" / "index.md").exists()

        missing = run(Path(tmp) / "nowhere", "index")
        assert missing.returncode != 0 and "set-up-jtbd-base" in (missing.stderr + missing.stdout)
    print(json.dumps({"ok": True, "checks": ["next-id", "index", "tree", "lint", "graph", "missing vault"]}))


if __name__ == "__main__":
    main()
