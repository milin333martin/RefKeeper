"""Optional metadata lookup by DOI through the public Crossref REST API."""

from __future__ import annotations

import json
import logging
import re
import ssl
import urllib.error
import urllib.parse
import urllib.request

from refkeeper import __version__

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


def bundled_ca_context() -> ssl.SSLContext:
    """TLS context that trusts the certificate bundle shipped with the app."""
    import certifi

    return ssl.create_default_context(cafile=certifi.where())


def _fetch(request: urllib.request.Request, timeout: float) -> dict:
    """GET ``request`` as JSON.

    The system certificate store is tried first so that corporate proxies keep
    working. A standalone build has no usable system store on some platforms
    (notably macOS), so a certificate failure is retried with the bundled one.
    """
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return json.load(response)
    except urllib.error.URLError as error:
        if not isinstance(error.reason, ssl.SSLError):
            raise
    with urllib.request.urlopen(request, timeout=timeout, context=bundled_ca_context()) as response:
        return json.load(response)


def lookup(doi: str, timeout: float = TIMEOUT_SECONDS) -> tuple[str, dict[str, str]] | None:
    """Fetch metadata for ``doi``. Returns ``None`` when offline or unknown."""
    request = urllib.request.Request(
        API + urllib.parse.quote(doi, safe="/"),
        headers={"User-Agent": f"RefKeeper/{__version__}"},
    )
    try:
        return parse_work(_fetch(request, timeout))
    except (urllib.error.URLError, TimeoutError, ValueError, OSError):
        log.debug("Crossref lookup failed for %s", doi, exc_info=True)
        return None
