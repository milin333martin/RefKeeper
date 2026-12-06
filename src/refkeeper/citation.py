"""Render an entry the way it would read in a reference list.

Used by the interface to show the selected reference in typeset form. The
output is a list of ``(text, italic)`` runs so that any front end can style it.
"""

from __future__ import annotations

Run = tuple[str, bool]

_ITALIC_TITLE_TYPES = frozenset(
    {"book", "phdthesis", "mastersthesis", "techreport", "misc", "unpublished"}
)
_THESIS_LABEL = {"phdthesis": "PhD thesis", "mastersthesis": "Master's thesis"}
MAX_NAMED_AUTHORS = 3


def _display_name(name: str) -> str:
    """``"Shannon, Claude E."`` -> ``"Claude E. Shannon"``."""
    if "," not in name:
        return name.strip()
    last, first = (part.strip() for part in name.split(",", 1))
    return f"{first} {last}".strip()


def format_authors(author_field: str) -> str:
    names = [_display_name(name) for name in author_field.split(" and ") if name.strip()]
    if not names:
        return ""
    if len(names) > MAX_NAMED_AUTHORS:
        return f"{names[0]} et al."
    if len(names) == 1:
        return names[0]
    return ", ".join(names[:-1]) + " and " + names[-1]


def short_authors(author_field: str) -> str:
    """Surnames only, for list views: ``"Hutchinson and Budiansky"``."""
    surnames = [
        name.split(",")[0].strip() if "," in name else name.split()[-1]
        for name in author_field.split(" and ")
        if name.strip()
    ]
    if len(surnames) > 2:
        return f"{surnames[0]} et al."
    return " and ".join(surnames)


def _source_runs(entry_type: str, fields: dict[str, str]) -> list[Run]:
    """The part after the title: where the work appeared."""
    get = lambda name: (fields.get(name) or "").strip()  # noqa: E731
    pages = get("pages").replace("--", "–")
    runs: list[Run] = []

    if entry_type == "article":
        if get("journal"):
            runs.append((get("journal"), True))
        issue = get("volume") + (f"({get('number')})" if get("number") else "")
        detail = ", ".join(part for part in (issue, pages) if part)
        if detail:
            runs.append(((", " if runs else "") + detail, False))
    elif entry_type in ("inproceedings", "incollection"):
        if get("booktitle"):
            runs += [("In ", False), (get("booktitle"), True)]
        if pages:
            runs.append(((", " if runs else "") + f"pp. {pages}", False))
    elif entry_type in _THESIS_LABEL:
        parts = [_THESIS_LABEL[entry_type], get("school")]
        runs.append((", ".join(part for part in parts if part), False))
    elif entry_type == "techreport":
        label = "Technical report" + (f" {get('number')}" if get("number") else "")
        parts = [label, get("institution")]
        runs.append((", ".join(part for part in parts if part), False))
    elif get("publisher"):
        runs.append((get("publisher"), False))

    if runs:
        runs.append((".", False))
    return runs


def format_citation(entry_type: str, fields: dict[str, str]) -> list[Run]:
    """Return the reference as styled runs: authors (year). Title. Source."""
    authors = format_authors(fields.get("author") or "")
    year = (fields.get("year") or "").strip()
    title = (fields.get("title") or "").strip() or "Untitled"

    runs: list[Run] = []
    if authors and year:
        runs.append((f"{authors} ({year}). ", False))
    elif authors or year:
        runs.append((f"{authors or year}. ", False))
    runs.append((title, entry_type in _ITALIC_TITLE_TYPES))
    runs.append(("" if title.endswith((".", "?", "!")) else ".", False))
    source = _source_runs(entry_type, fields)
    if source:
        runs.append((" ", False))
        runs += source
    return runs


def citation_text(entry_type: str, fields: dict[str, str]) -> str:
    """Plain-text form of :func:`format_citation`."""
    return "".join(text for text, _italic in format_citation(entry_type, fields))
