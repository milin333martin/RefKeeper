"""Whole-document text for search and summarisation."""

from __future__ import annotations

import logging
import re
import unicodedata
from pathlib import Path

from pypdf import PdfReader

log = logging.getLogger(__name__)

#: Longer documents are truncated; this covers papers, reports and most theses.
MAX_PAGES = 300
PASSAGE_CHARS = 1400
_REFERENCES_HEADING = re.compile(
    r"^\s*(references|bibliography|literature cited|works cited)\s*$", re.IGNORECASE | re.MULTILINE
)
_SENTENCE_END = re.compile(r"(?<=[.!?])\s+(?=[A-Z(\[])")


def read_full_text(path: Path) -> str:
    """Return the text layer of a PDF, or ``""`` if it has none or is damaged."""
    try:
        reader = PdfReader(str(path), strict=False)
        if reader.is_encrypted:
            reader.decrypt("")
        pages = [page.extract_text() or "" for page in reader.pages[:MAX_PAGES]]
    except Exception:  # pypdf raises many different errors on damaged files
        log.debug("cannot read %s", path, exc_info=True)
        return ""
    text = unicodedata.normalize("NFKC", "\n".join(pages)).replace("\x00", "")
    # Rejoin words hyphenated across line breaks: "confine-\nment" -> "confinement".
    return re.sub(r"(?<=[a-z])-\n(?=[a-z])", "", text)


def strip_references(text: str) -> str:
    """Drop the reference list, which would otherwise match every search.

    Only a heading in the second half of the document counts, so a table of
    contents entry does not truncate a thesis.
    """
    headings = [m for m in _REFERENCES_HEADING.finditer(text) if m.start() > len(text) / 2]
    return text[: headings[0].start()] if headings else text


def split_passages(text: str, size: int = PASSAGE_CHARS) -> list[str]:
    """Split text into passages of about ``size`` characters at sentence ends."""
    flat = " ".join(text.split())
    passages: list[str] = []
    current = ""
    for sentence in _SENTENCE_END.split(flat):
        if current and len(current) + len(sentence) > size:
            passages.append(current)
            current = ""
        current = f"{current} {sentence}".strip()
        while len(current) > 2 * size:  # text without sentence breaks, e.g. tables
            passages.append(current[:size])
            current = current[size:]
    if current:
        passages.append(current)
    return passages
