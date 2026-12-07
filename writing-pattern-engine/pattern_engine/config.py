"""Path resolution for the Writing Pattern Engine.

Precedence:
1. Explicit CLI argument override
2. Environment variable ($WRITING_PATTERNS_DIR, etc.)
3. Default macOS BeastMode mount (/Volumes/BeastMode/05-ai-context/writing/...)
"""

from __future__ import annotations

import os
from pathlib import Path

DEFAULT_WRITING_ROOT = Path("/Volumes/BeastMode/05-ai-context/writing")


def resolve_patterns_dir(override: Path | None = None) -> Path:
    """Resolve the directory containing pattern Markdown entries."""
    if override is not None:
        return override
    env_val = os.environ.get("WRITING_PATTERNS_DIR", "").strip()
    if env_val:
        return Path(env_val)
    return DEFAULT_WRITING_ROOT / "patterns"


def resolve_samples_dir(override: Path | None = None) -> Path:
    """Resolve the directory containing the owner's human voice samples."""
    if override is not None:
        return override
    env_val = os.environ.get("WRITING_SAMPLES_DIR", "").strip()
    if env_val:
        return Path(env_val)
    return DEFAULT_WRITING_ROOT / "samples"


def resolve_corrections_path(override: Path | None = None) -> Path:
    """Resolve the path to the private corrections.md log."""
    if override is not None:
        return override
    env_val = os.environ.get("WRITING_CORRECTIONS_PATH", "").strip()
    if env_val:
        return Path(env_val)
    return DEFAULT_WRITING_ROOT / "corrections.md"


def resolve_state_dir(override: Path | None = None) -> Path:
    """Resolve the local ephemeral state directory (~/.pattern_engine)."""
    if override is not None:
        return override
    env_val = os.environ.get("PATTERN_ENGINE_STATE_DIR", "").strip()
    if env_val:
        return Path(env_val)
    return Path.home() / ".pattern_engine"
