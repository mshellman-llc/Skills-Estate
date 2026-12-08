"""Locate the kit and its sibling runtimes in a source checkout or a built package.

Source checkout: <repo>/skills/review-site-runtime, siblings under <repo>/skills.
Built package:   <package>/_runtime/review-site-runtime, siblings under <package>/_runtime.
"""
import os
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parents[2]
SIBLINGS = KIT.parent


def sibling(name):
    path = SIBLINGS / name
    return path if path.is_dir() else None


def writing_checker():
    """The owner's pattern engine: pattern_check.py in the folder PATTERN_ENGINE_DIR names."""
    folder = os.environ.get('PATTERN_ENGINE_DIR')
    candidate = Path(folder).expanduser() / 'pattern_check.py' if folder else None
    return candidate if candidate and candidate.is_file() else None


def writing_python():
    """The Python that runs the engine. It needs 3.12 or newer, so PATTERN_ENGINE_PYTHON can name one."""
    return os.environ.get('PATTERN_ENGINE_PYTHON') or sys.executable


def launch_policy():
    base = sibling('brand-renderer')
    candidate = base / 'scripts/browser_launch_policy.cjs' if base else None
    return candidate if candidate and candidate.is_file() else None


def brand_policy():
    """The estate brand policy: generated into packages, authored at the repository root."""
    for candidate in (SIBLINGS.parent / 'references/estate/brand.md',
                      SIBLINGS.parent / 'policies/brand.md',
                      KIT / 'references/estate/brand.md'):
        if candidate.is_file():
            return candidate
    return None


def schema(name):
    return KIT / 'schema' / f'{name}.schema.json'


def assets():
    return KIT / 'assets/site'
