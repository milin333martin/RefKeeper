"""Shared data types and constants."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import NamedTuple

#: BibTeX fields the application knows about, in output order.
FIELDS: tuple[str, ...] = (
    "author",
    "title",
    "year",
    "journal",
    "booktitle",
    "publisher",
    "school",
    "institution",
    "volume",
    "number",
    "pages",
    "doi",
    "url",
    "note",
)

#: Entry types offered in the editor.
ENTRY_TYPES: tuple[str, ...] = (
    "article",
    "inproceedings",
    "techreport",
    "phdthesis",
    "mastersthesis",
    "book",
    "incollection",
    "unpublished",
    "misc",
)


class TextLine(NamedTuple):
    """One line of page text with its approximate font size (0 if unknown)."""

    text: str
    size: float


def empty_fields() -> dict[str, str]:
    """Return a field dictionary with every known field set to ``""``."""
    return dict.fromkeys(FIELDS, "")


@dataclass
class Extraction:
    """Result of analysing one PDF."""

    entry_type: str
    fields: dict[str, str]
    needs_review: bool = False
    notes: list[str] = field(default_factory=list)


@dataclass
class Entry:
    """One stored library record."""

    id: int
    key: str
    entry_type: str
    fields: dict[str, str]
    pdf_name: str
    needs_review: bool = False
