"""Turn a PDF into a typed bibliographic record."""

from __future__ import annotations

import re
from pathlib import Path

from refkeeper import classifier, crossref, metadata
from refkeeper.models import Extraction, empty_fields
from refkeeper.pdftext import read_pdf

THESIS_TYPES = ("phdthesis", "mastersthesis")
#: Classifier confidence below which the entry is flagged for review.
REVIEW_THRESHOLD = 0.3
#: Characters of text given to the classifier.
CLASSIFIER_WINDOW = 6000


def _titles_agree(local: str, remote: str) -> bool:
    """Guard against a DOI that belongs to a cited work, not to this PDF."""
    local_words = set(re.findall(r"[a-z]{4,}", local.lower()))
    remote_words = set(re.findall(r"[a-z]{4,}", remote.lower()))
    if not local_words or not remote_words:
        return True
    shared = len(local_words & remote_words)
    return shared >= 0.5 * min(len(local_words), len(remote_words))


def _apply_type_rules(entry_type: str, fields: dict[str, str], doc, title: str) -> None:
    """Fill and clear the fields that depend on the entry type."""
    first_page = doc.page_text(0)
    if entry_type == "inproceedings":
        fields["booktitle"] = metadata.find_booktitle(first_page, title)
        fields["journal"] = ""
    elif entry_type in THESIS_TYPES:
        fields["school"] = metadata.find_institution(doc.first_page, title)
        fields["journal"] = fields["volume"] = fields["number"] = fields["pages"] = ""
    elif entry_type == "techreport":
        fields["institution"] = metadata.find_institution(doc.first_page, title)
        fields["number"] = metadata.find_report_number(first_page) or fields["number"]
        fields["journal"] = fields["volume"] = ""

    if entry_type not in THESIS_TYPES:
        fields["publisher"] = metadata.find_publisher(fields["doi"], doc.text)


def extract(path: str | Path, online: bool = False) -> Extraction:
    """Analyse ``path`` and return the best-guess record.

    With ``online=True`` a DOI found in the document is looked up on Crossref
    and, if the titles agree, the online record replaces the local guess.
    """
    path = Path(path)
    doc = read_pdf(path)
    notes = list(doc.notes)
    fields = empty_fields()
    first_page = doc.page_text(0)

    fields["doi"] = metadata.find_doi(first_page, doc.text, doc.meta_blob)
    arxiv_id = metadata.find_arxiv_id(doc.text)
    if arxiv_id:
        fields["url"] = f"https://arxiv.org/abs/{arxiv_id}"
        fields["note"] = f"arXiv:{arxiv_id}"

    title, authors, names_confident = metadata.find_title_and_authors(
        doc.first_page, doc.meta_title, doc.meta_author
    )
    fields["title"] = title
    fields["author"] = " and ".join(authors)
    fields["year"], year_confident = metadata.find_year(first_page, doc.text, doc.meta_created)
    fields["volume"], fields["number"], fields["pages"] = metadata.find_volume_number_pages(
        first_page
    )
    fields["journal"] = metadata.find_journal(doc.first_page, title)
    header_journal, header_volume, header_pages = metadata.find_compact_header(doc.first_page)
    if header_volume:
        fields["journal"] = fields["journal"] or header_journal
        fields["volume"], fields["pages"] = header_volume, fields["pages"] or header_pages

    entry_type, confidence = classifier.classify(
        doc.text[:CLASSIFIER_WINDOW],
        doc.page_count,
        has_journal=bool(fields["journal"]),
        has_volume=bool(fields["volume"]),
    )
    _apply_type_rules(entry_type, fields, doc, title)

    confirmed_online = False
    if online and fields["doi"]:
        found = crossref.lookup(fields["doi"])
        if not found:
            notes.append("online check failed (no connection, or DOI unknown to Crossref)")
        elif found[1].get("title"):
            remote_type, remote_fields = found
            if _titles_agree(fields["title"], remote_fields["title"]):
                for name in ("journal", "booktitle", "school", "institution"):
                    fields[name] = ""
                fields.update(remote_fields)
                entry_type = remote_type or entry_type
                confirmed_online = True
                notes.append("metadata confirmed online via DOI (Crossref)")
            else:
                notes.append("DOI in the PDF resolves to a different title online; ignored")

    if not fields["title"]:
        fields["title"] = path.stem.replace("_", " ")
        notes.append("title not found; file name used")

    needs_review = not confirmed_online and not (
        names_confident and year_confident and confidence >= REVIEW_THRESHOLD
    )
    if needs_review:
        notes.append("low confidence; please check the fields")
    return Extraction(entry_type, fields, needs_review, notes)
