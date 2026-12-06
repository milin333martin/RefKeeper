"""Parsing of personal names from free-form author lines."""

from __future__ import annotations

import re

_PARTICLES = frozenset(
    "van von de der den del della di da dos du la le ter ten bin ibn al el st.".split()
)

# Words that never occur in a personal name on a title page. A candidate that
# contains one of them is an affiliation, a heading or part of the title.
_NOT_NAME = frozenset(
    """
    of the for in on at to a an by with from university department dept institute
    laboratory laboratories school college research center centre abstract received
    journal vol usa inc ltd street road technical report thesis dissertation
    proceedings conference science sciences engineering introduction keywords faculty
    division corporation company press society national international memorandum
    submitted degree doctor master philosophy page volume number new york london
    review letters transactions original article paper note communication
    short brief regular full open access editorial contents invited rapid
    """.split()
)

_INITIALS = re.compile(r"([A-ZÀ-Þ]\.-?)+")
_NAME_TOKEN = re.compile(
    r"([A-ZÀ-Þ]\.?-?)+"  # initials: J. / J.-P. / JP
    r"|[A-ZÀ-Þ][a-zà-ÿ'’\-]+(-[A-ZÀ-Þ][a-zà-ÿ]+)?\.?"  # Capitalised word
    r"|[A-ZÀ-Þ][A-ZÀ-Þ'’\-]+"  # ALL CAPS surname
    r"|(Mc|Mac|O'|D')[A-Z][a-z]+"
)
_SURNAME = re.compile(r"[A-ZÀ-Þ][a-zà-ÿ'’\-]+(-[A-ZÀ-Þ][a-zà-ÿ]+)?|[A-ZÀ-Þ'’\-]{3,}")
_TITLES = re.compile(
    r"\b(Ph\.?D\.?|M\.?D\.?|Dr\.|Prof\.|M\.?Sc\.?|B\.?Sc\.?|Jr\.?|Senior Member|Member|"
    r"Fellow|IEEE|Student)\b,?"
)
_SEPARATORS = re.compile(r"\s*(?:,|;|&|·|•|\band\b|\bund\b|\bet\b)\s*", re.IGNORECASE)


def looks_like_name(candidate: str) -> bool:
    """Return True if ``candidate`` plausibly is one person's name."""
    tokens = candidate.split()
    if not 2 <= len(tokens) <= 5:
        return False
    for token in tokens:
        lowered = token.lower().strip(".,")
        if lowered in _PARTICLES or _INITIALS.fullmatch(token):
            continue
        if lowered in _NOT_NAME or not _NAME_TOKEN.fullmatch(token):
            return False
    # Initials alone ("A. B.") are not a name, but short surnames ("X. C. Mi") are.
    return any(_SURNAME.fullmatch(token) for token in tokens)


def to_last_first(name: str) -> str:
    """Convert ``"Ludwig van Beethoven"`` to ``"van Beethoven, Ludwig"``."""
    tokens = [t.title() if t.isupper() and len(t) > 2 else t for t in name.split()]
    split = len(tokens) - 1
    while split > 0 and tokens[split - 1].lower() in _PARTICLES:
        split -= 1
    last, first = " ".join(tokens[split:]), " ".join(tokens[:split])
    return f"{last}, {first}" if first else last


def parse_authors(line: str) -> list[str]:
    """Extract ``"Last, First"`` names from an author line.

    Returns an empty list when the line does not look like a list of names, so
    callers can use the result to decide whether a line *is* an author line.
    """
    text = re.sub(r"\S+@\S+", " ", line)
    text = _TITLES.sub(" ", text)
    text = re.sub(r"[\d*†‡§¶∗⋆#()\[\]{}]", " ", text)
    text = re.sub(r"^\s*(by|authors?:?)\s+", "", text, flags=re.IGNORECASE)
    candidates = [" ".join(piece.split()) for piece in _SEPARATORS.split(text)]
    candidates = [c for c in candidates if c]
    names = [c for c in candidates if looks_like_name(c)]
    if not names or len(names) < len(candidates) / 2:
        return []
    return [to_last_first(name) for name in names]
