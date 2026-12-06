"""Optional metadata lookup by DOI through the public Crossref REST API."""

from __future__ import annotations

import json
import logging
import re
import urllib.error
import urllib.parse
import urllib.request

from refkeeper import __version__
from refkeeper.net import open_url

log = logging.getLogger(__name__)

API = "https://api.crossref.org/works/"
TIMEOUT_SECONDS = 6

_TYPE_MAP = {
    "journal-article": "article",
    "proceedings-article": "inproceedings",
    "book-chapter": "incollection",
    "book": "book",
    "monograph": "book",
    "edited-book": "book",
    "report": "techreport",
    "dissertation": "phdthesis",
    "posted-content": "unpublished",
}
_DATE_KEYS = ("published-print", "issued", "published-online", "created")


def _squash(text: str) -> str:
    return " ".join(text.split())


def _first(values: list[str] | None) -> str:
    return _squash(values[0]) if values else ""


def _author(person: dict) -> str:
    family, given = person.get("family"), person.get("given")
    if family and given:
        return _squash(f"{family}, {given}")
    return _squash(family or person.get("name") or "")


def _year(message: dict) -> str:
    for key in _DATE_KEYS:
        try:
            year = message[key]["date-parts"][0][0]
        except (KeyError, IndexError, TypeError):
            continue
        if year:
            return str(year)
    return ""


def parse_work(payload: dict) -> tuple[str, dict[str, str]]:
    """Convert a Crossref ``works`` response into ``(entry_type, fields)``."""
    message = payload.get("message", {})
    entry_type = _TYPE_MAP.get(message.get("type", ""), "")
    container = _first(message.get("container-title"))
    publisher = message.get("publisher", "")

    fields = {
        "title": re.sub(r"<[^>]+>", "", _first(message.get("title"))),
        "author": " and ".join(filter(None, map(_author, message.get("author", [])))),
        "year": _year(message),
        "volume": message.get("volume", ""),
        "number": message.get("issue", ""),
        "pages": (message.get("page") or "").replace("-", "--"),
        "publisher": publisher,
    }
    if entry_type in ("inproceedings", "incollection"):
        fields["booktitle"] = container
    elif entry_type == "techreport":
        fields["institution"] = publisher
    elif entry_type == "phdthesis":
        fields["school"] = publisher
    else:
        fields["journal"] = container
    return entry_type, {name: value for name, value in fields.items() if value}


def lookup(doi: str, timeout: float = TIMEOUT_SECONDS) -> tuple[str, dict[str, str]] | None:
    """Fetch metadata for ``doi``. Returns ``None`` when offline or unknown."""
    request = urllib.request.Request(
        API + urllib.parse.quote(doi, safe="/"),
        headers={"User-Agent": f"RefKeeper/{__version__}"},
    )
    try:
        with open_url(request, timeout) as response:
            return parse_work(json.load(response))
    except (urllib.error.URLError, TimeoutError, ValueError, OSError):
        log.debug("Crossref lookup failed for %s", doi, exc_info=True)
        return None
