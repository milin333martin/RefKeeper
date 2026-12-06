"""Citation keys and BibTeX serialisation."""

from __future__ import annotations

import re
import string
import unicodedata
from collections.abc import Collection

from refkeeper.models import FIELDS

# Leading title words that make poor key material.
_STOP_WORDS = frozenset(
    """
    a an the on of in for to and with from by at is are some note notes
    über zur der die das sur de la le un une el
    """.split()
)
# Fields whose value must be written verbatim.
_VERBATIM = frozenset({"doi", "url"})


def _ascii_slug(text: str) -> str:
    folded = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]", "", folded.lower())


def make_key(fields: dict[str, str], taken: Collection[str] = ()) -> str:
    """Build a key of the form ``surname`` + ``year`` + ``first title word``.

    A letter suffix (``a``, ``b``, ...) is appended if the key is in ``taken``.
    """
    first_author = (fields.get("author") or "").split(" and ")[0]
    if "," in first_author:
        surname = first_author.split(",")[0]
    else:
        surname = (first_author.split() or [""])[-1]

    words = re.findall(r"[^\W\d_]+", fields.get("title", ""))
    words = [w for w in words if len(w) > 1 and w.lower() not in _STOP_WORDS]

    base = (
        (_ascii_slug(surname) or "anon")
        + (fields.get("year") or "nd")
        + (_ascii_slug(words[0]) if words else "")
    )
    key, attempt = base, 0
    while key in taken:
        letter = string.ascii_lowercase[attempt % 26]
        key = base + letter * (attempt // 26 + 1)
        attempt += 1
    return key


def sanitize_key(key: str) -> str:
    """Remove characters that BibTeX does not accept in a citation key."""
    return re.sub(r"[^\w:.\-]", "", key.strip())


def _escape(value: str) -> str:
    return re.sub(r"(?<!\\)([&%#])", r"\\\1", value)


def to_bibtex(key: str, entry_type: str, fields: dict[str, str]) -> str:
    """Serialise one entry. Empty fields are omitted."""
    lines = [f"@{entry_type}{{{key},"]
    for name in FIELDS:
        value = (fields.get(name) or "").strip()
        if not value:
            continue
        if name not in _VERBATIM:
            value = _escape(value)
        if name == "title":
            value = "{" + value + "}"  # protect capitalisation
        lines.append(f"  {name:<11} = {{{value}}},")
    lines.append("}")
    return "\n".join(lines)
