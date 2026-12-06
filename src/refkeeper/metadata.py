"""Heuristics that locate bibliographic fields in title-page text.

Every function is a pure function of text, which keeps the rules testable in
isolation. Functions return ``""`` when nothing convincing is found: an empty
field is better than a wrong one, because the user reviews empty fields.
"""

from __future__ import annotations

import datetime
import re

from refkeeper import publishers
from refkeeper.models import TextLine
from refkeeper.names import parse_authors

DOI = re.compile(r"\b(10\.\d{4,9}/[^\s\"<>,;]+)", re.IGNORECASE)
ARXIV = re.compile(r"arXiv:\s?(\d{4}\.\d{4,5}(?:v\d+)?|[a-z\-]+(?:\.[A-Z]{2})?/\d{7})")
YEAR = re.compile(r"(?<![\d./-])(1[5-9]\d\d|20\d\d)(?![\d/]|-\d{4})")

#: Lines that belong to a running head or imprint rather than to the title.
HEADER = re.compile(
    r"journal|zeitschrift|annalen|\bband\s+\d|transactions|bulletin|\bvol\.|\bvolume\b|"
    r"\bdoi\b|https?:|www\.|©|copyright|arxiv|issn|isbn|proceedings|received|\bpp\.|"
    r"technical report|\bno\.\s*\d|all rights reserved|downloaded|printed in",
    re.IGNORECASE,
)
AFFILIATION = re.compile(
    r"universit|department|dept\.|institut|laborator|college|school of|@|\bstreet\b|"
    r"\broad\b|\bcorp|\binc\.|center for|centre for|faculty|division|\d{5}",
    re.IGNORECASE,
)
JOURNAL = re.compile(
    r"\b(Journal|Transactions|Annals|Letters|Reviews?|Bulletin|Magazine|Quarterly|"
    r"Archives?|Acta|Zeitschrift|Annalen|Revue|Philosophical|Comptes Rendus|"
    r"Communications|Reports on|Monthly|"
    r"Proceedings of the (?:National|Royal|IEEE|London|American))\b",
    re.IGNORECASE,
)
BOOKTITLE = re.compile(
    r"((?:In:?\s+)?Proceedings of [^\n]{5,140}|"
    r"[^\n]{0,90}\b(?:Conference|Symposium|Workshop|Congress|Colloquium|Meeting)\b[^\n]{0,90})",
    re.IGNORECASE,
)
INSTITUTION = re.compile(
    r"universit|institute of|college|école|ecole|hochschule|polytechni|laborator|"
    r"research cent|corporation|\bNASA\b|\bagency\b|\bRAND\b|national bureau|observatory",
    re.IGNORECASE,
)
# Stamps added by archives and scanners carry dates unrelated to publication.
_ARCHIVE_STAMP = re.compile(
    r"downloaded|accessed|retrieved|https?:|jstor|terms of use|reprint|digitized|scanned",
    re.IGNORECASE,
)
_BAD_META_TITLE = re.compile(
    r"\.(docx?|pdf|tex|dvi|ps|indd)$|untitled|microsoft word|^\W*$", re.IGNORECASE
)
_BAD_META_AUTHOR = re.compile(r"user|admin|owner|\d|latex|word|adobe|scanner", re.IGNORECASE)
_SECTION_START = re.compile(
    r"\s*(abstract|summary|introduction|keywords|contents|1\.?\s)", re.IGNORECASE
)
_SMALL_WORDS = ("Of", "The", "Der", "And", "On", "In", "For")

#: How many lines from the top of the first page are considered.
HEAD_LINES = 45


def _norm(text: str) -> str:
    return re.sub(r"[^a-z0-9]", "", text.lower())


def _squash(text: str) -> str:
    return " ".join(text.split())


def _title_case(text: str) -> str:
    """Title-case an ALL-CAPS string, keeping short connecting words lower."""
    if not text.isupper():
        return text
    result = text.title()
    for word in _SMALL_WORDS:
        result = result.replace(f" {word} ", f" {word.lower()} ")
    return result


def find_doi(*texts: str) -> str:
    """Return the first DOI found in ``texts`` (searched in order)."""
    for text in texts:
        match = DOI.search(text)
        if match:
            return match.group(1).rstrip(".)]}'")
    return ""


def find_arxiv_id(text: str) -> str:
    match = ARXIV.search(text)
    return match.group(1) if match else ""


def _title_from_metadata(meta_title: str, head: list[TextLine]) -> tuple[str, int]:
    """Use the PDF title property, but only if it also appears on the page."""
    title = _squash(meta_title)
    if not 8 < len(title) < 300 or _BAD_META_TITLE.search(title):
        return "", -1
    prefix = _norm(title)[:25]
    if not prefix or prefix not in _norm(" ".join(line.text for line in head)):
        return "", -1
    tail, seen = _norm(title)[-15:], ""
    for index, line in enumerate(head):
        seen = (seen + _norm(line.text))[-400:]
        if tail in seen:
            return title, index
    return title, -1


def _title_from_layout(head: list[TextLine]) -> tuple[str, int, bool]:
    """Pick the title as the largest-font plausible line near the top."""
    candidates = [
        (index, line)
        for index, line in enumerate(head[:30])
        if 6 <= len(line.text) <= 250
        and len(re.findall(r"[A-Za-zÀ-ÿ]{2,}", line.text)) >= 2
        and not HEADER.search(line.text)
        and not AFFILIATION.search(line.text)
    ]
    if not candidates:
        return "", -1, False
    has_sizes = len({line.size for _, line in candidates}) > 1
    if has_sizes:
        largest = max(line.size for _, line in candidates)
        start = next(index for index, line in candidates if line.size == largest)
    else:
        start = candidates[0][0]

    # A title may wrap; following lines in the same font belong to it.
    parts: list[str] = []
    index = start
    while index < len(head) and len(parts) < 4:
        line = head[index]
        if abs(line.size - head[start].size) >= 0.6:
            break
        if parts and (
            not has_sizes
            or HEADER.search(line.text)
            or AFFILIATION.search(line.text)
            or re.match(r"\s*by\b", line.text, re.IGNORECASE)
        ):
            break
        parts.append(line.text)
        index += 1
    return _squash(" ".join(parts)), index - 1, has_sizes


def _authors_after(head: list[TextLine], title_end: int) -> list[str]:
    authors: list[str] = []
    for line in head[title_end + 1 : title_end + 9]:
        if _SECTION_START.match(line.text):
            break
        names = parse_authors(line.text)
        if names:
            authors += [name for name in names if name not in authors]
        elif authors:
            break  # names are followed by affiliations or the abstract
    return authors


def find_title_and_authors(
    lines: list[TextLine], meta_title: str = "", meta_author: str = ""
) -> tuple[str, list[str], bool]:
    """Return ``(title, authors, confident)`` for a title page."""
    head = lines[:HEAD_LINES]
    title, title_end = _title_from_metadata(meta_title, head)
    confident = bool(title)
    if not title:
        title, title_end, confident = _title_from_layout(head)
    elif title_end < 0:
        # The title is known but could not be located on the page; without its
        # position the author search would start at the running head.
        _, title_end, _ = _title_from_layout(head)

    authors = _authors_after(head, title_end)
    if not authors:
        match = re.search(r"\bby\s*\n?\s*([A-Z][^\n]{3,60})", "\n".join(l.text for l in head))
        if match:
            authors = parse_authors(match.group(1))
    if not authors and meta_author:
        candidate = _squash(meta_author)
        if not _BAD_META_AUTHOR.search(candidate):
            authors = parse_authors(candidate) or parse_authors(candidate.replace(",", " and "))
    return title, authors, confident and bool(authors)


def find_year(first_page: str, other_text: str = "", meta_created: str = "") -> tuple[str, bool]:
    """Return ``(year, confident)``.

    Preference order: a copyright or "published" statement, a year in the
    journal header, then the latest year on the first page (a paper cannot cite
    work newer than itself). The PDF creation date is a last resort because for
    scans it records when the scan was made.
    """
    latest_allowed = datetime.date.today().year + 1

    def years(text: str) -> list[int]:
        return [int(y) for y in YEAR.findall(text) if int(y) <= latest_allowed]

    kept = [line for line in first_page.split("\n") if not _ARCHIVE_STAMP.search(line)]
    page = "\n".join(kept)

    stated = re.findall(
        r"(?:©|\(c\)|copyright|published)[^\n]{0,40}?(1[5-9]\d\d|20\d\d)", page, re.IGNORECASE
    )
    stated_years = [int(y) for y in stated if int(y) <= latest_allowed]
    if stated_years:
        return str(max(stated_years)), True

    header_years = [
        year for line in kept if HEADER.search(line) or JOURNAL.search(line) for year in years(line)
    ]
    if header_years:
        return str(max(header_years)), True

    page_years = years(page)
    if page_years:
        return str(max(page_years)), True

    later_years = years(other_text[:3000])
    if later_years:
        return str(max(later_years)), False

    match = re.search(r"(1[5-9]\d\d|20\d\d)", meta_created)
    return (match.group(1), False) if match else ("", False)


def find_volume_number_pages(text: str) -> tuple[str, str, str]:
    """Return ``(volume, number, pages)`` from a journal header."""
    volume = number = pages = ""
    # Typesetting stamps such as "0123456789().: V,-vol 123" are not headers.
    text = "\n".join(line for line in text.split("\n") if "0123456789" not in line)
    match = re.search(
        r"\b(?:vol(?:ume)?|bd|band|tome?)\.?\s*([0-9]{1,4}|[IVXLCDM]{1,8})\b", text, re.IGNORECASE
    )
    if match:
        volume = match.group(1)
    match = re.search(
        r"\b(?:no|nr|num(?:ber)?|issue|heft)\.?\s*([0-9]{1,4})\b", text, re.IGNORECASE
    )
    if match:
        number = match.group(1)
    match = re.search(r"\b(?:pp?|pages?|S)\.?\s*(\d{1,5})\s*[-–—]+\s*(\d{1,5})\b", text)
    if match:
        pages = f"{match.group(1)}--{match.group(2)}"

    # Compact forms: "12(3):45-67" and "12 (1998) 45-67".
    match = re.search(
        r"\b(\d{1,4})\s*\((\d{1,4})\)\s*[:,]?\s*(\d{1,5})\s*[-–—]\s*(\d{1,5})\b", text
    )
    if match:
        is_year = bool(YEAR.fullmatch(match.group(2)))
        volume = volume or match.group(1)
        if not is_year:
            number = number or match.group(2)
        pages = pages or f"{match.group(3)}--{match.group(4)}"
    return volume, number, pages


def find_journal(lines: list[TextLine], title: str) -> str:
    """Find a journal name in the running head or foot of the first page."""
    title_norm = _norm(title)
    for line in lines[:14] + lines[-6:]:
        text = line.text
        if len(text) > 140 or _norm(text) in title_norm or not JOURNAL.search(text):
            continue
        if re.search(r"received|accepted|abstract|@", text, re.IGNORECASE):
            continue
        name = re.split(
            r"[,;:]?\s*(?:\bVol\b|\bVolume\b|\bBand\b|\bBd\b|\bNo\.|\d|©|\()",
            text,
            flags=re.IGNORECASE,
        )[0].strip(" ,.;:-")
        if 5 < len(name) < 110 and JOURNAL.search(name):
            return _title_case(name)
    return ""


_COMPACT_HEADERS = (
    # "Shock Waves (2026) 36:22"
    re.compile(
        r"^(?P<journal>[A-Z][\w&.,' \-]{2,80}?)\s*\((?:1[5-9]\d\d|20\d\d)\)\s*"
        r"(?P<volume>\d{1,4})\s*:\s*(?P<pages>[\w\-–]+)$"
    ),
    # "Phys. Rev. Lett. 116, 061102 (2016)"
    re.compile(
        r"^(?P<journal>[A-Z][\w&.' \-]{2,80}?)\s+(?P<volume>\d{1,4}),\s*"
        r"(?P<pages>[\w\-–]+)\s*\((?:1[5-9]\d\d|20\d\d)\)$"
    ),
)


def find_compact_header(lines: list[TextLine]) -> tuple[str, str, str]:
    """Parse one-line citation headers into ``(journal, volume, pages)``.

    Many publishers print the citation of the article itself as the first line
    of the page. The last element is a page range or an article number.
    """
    for line in lines[:6]:
        for pattern in _COMPACT_HEADERS:
            match = pattern.match(line.text)
            if match:
                pages = re.sub(r"\s*[-–]\s*", "--", match["pages"])
                return match["journal"].strip(" ,"), match["volume"], pages
    return "", "", ""


def find_booktitle(first_page: str, title: str) -> str:
    match = BOOKTITLE.search(first_page)
    if not match or _norm(match.group(1)) == _norm(title):
        return ""
    return re.sub(r"^In:?\s+", "", _squash(match.group(1))).strip(" ,.;")


def find_institution(lines: list[TextLine], title: str) -> str:
    """Find the school (thesis) or issuing body (report) on a title page."""
    title_norm = _norm(title)
    candidates = [
        line.text
        for line in lines[:60]
        if INSTITUTION.search(line.text)
        and len(line.text) < 120
        and _norm(line.text) not in title_norm
        and not re.search(r"report|prepared|contract", line.text, re.IGNORECASE)
    ]
    if not candidates:
        return ""
    # Lines such as "B.S., University of Michigan, 1936" describe the author's
    # earlier degree, so a line without digits or degree abbreviations wins.
    clean = [c for c in candidates if not re.search(r"\d|\bB\.?[SA]\b|M\.?S\.", c)]
    return _title_case((clean or candidates)[0].strip(" ,.;"))


def find_report_number(first_page: str) -> str:
    match = re.search(
        r"(?:technical report|report\s+(?:no|number|nr)\.?|\bTR)[\s:#\-]*"
        r"([A-Z0-9][\w\-/.]*\d[\w\-/.]*)",
        first_page,
        re.IGNORECASE,
    )
    return match.group(1).rstrip(".") if match else ""


def find_publisher(doi: str, text: str) -> str:
    """Infer the publisher from the DOI prefix, else from names in the text."""
    if doi:
        by_prefix = publishers.BY_DOI_PREFIX.get(doi.split("/")[0], "")
        if by_prefix:
            return by_prefix
    lowered = text.lower()
    for name in publishers.KNOWN_NAMES:
        if re.search(r"(?<![a-z])" + re.escape(name.lower()) + r"(?![a-z])", lowered):
            return name
    return ""
