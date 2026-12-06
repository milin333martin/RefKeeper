"""User preferences, stored as JSON next to the library."""

from __future__ import annotations

import contextlib
import json
import os
from pathlib import Path

DEFAULTS: dict[str, object] = {
    "theme": "light",
    "online": True,
    "ai_model": "gpt-6.2-sol",
    "ai_base_url": "https://api.openai.com/v1",
}
KEY_FILE = "api_key"
KEY_ENVIRONMENT_VARIABLE = "OPENAI_API_KEY"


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


def load_api_key(home: Path) -> str:
    """The saved API key, else the ``OPENAI_API_KEY`` environment variable."""
    try:
        saved = (home / KEY_FILE).read_text(encoding="utf-8").strip()
    except OSError:
        saved = ""
    return saved or os.environ.get(KEY_ENVIRONMENT_VARIABLE, "")


def save_api_key(home: Path, key: str) -> None:
    """Store the key in a file only the current user can read; empty removes it."""
    path = home / KEY_FILE
    with contextlib.suppress(OSError):
        if not key.strip():
            path.unlink(missing_ok=True)
            return
        path.write_text(key.strip(), encoding="utf-8")
        path.chmod(0o600)
