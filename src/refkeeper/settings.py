"""User preferences, stored as JSON next to the library."""

from __future__ import annotations

import contextlib
import json
from pathlib import Path

DEFAULTS: dict[str, object] = {"theme": "light", "online": True}


def load(home: Path) -> dict[str, object]:
    """Return saved preferences merged over the defaults."""
    try:
        saved = json.loads((home / "settings.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        saved = {}
    known = {key: value for key, value in saved.items() if key in DEFAULTS}
    return {**DEFAULTS, **known}


def save(home: Path, values: dict[str, object]) -> None:
    # Preferences are a convenience; never fail because of them.
    with contextlib.suppress(OSError):
        (home / "settings.json").write_text(json.dumps(values, indent=2), encoding="utf-8")
