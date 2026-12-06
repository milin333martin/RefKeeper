"""Entry-type classification by weighted evidence.

Each document type has a list of cue patterns with weights. The scores are
adjusted for document length (a 150-page PDF is unlikely to be a journal
article) and the best-scoring type wins. The margin over the runner-up gives
a confidence value used to flag entries for review.
"""

from __future__ import annotations

import re

_CUES: dict[str, list[tuple[str, float]]] = {
    "thesis": [
        (r"\bthesis\b", 3),
        (r"dissertation", 4),
        (r"partial fulfil", 5),
        (r"doctor of philosophy|doktor|doctorat|\bph\.?\s?d\b", 3),
        (r"master of|master'?s|\bm\.?sc\b|diplomarbeit|magister", 2.5),
        (r"for the degree|requirements for the", 3),
        (r"supervisor|advisor|committee", 1.5),
    ],
    "inproceedings": [
        (r"proceedings", 4),
        (r"\bconference\b", 3),
        (r"symposium", 3),
        (r"workshop", 3),
        (r"\bcongress\b|colloquium", 2),
        (r"permission to make digital or hard copies", 3),
    ],
    "techreport": [
        (r"technical report|tech\.\s?rep", 5),
        (r"report\s+(no|number|nr)\b\.?", 4),
        (r"research report|internal report|progress report|final report", 4),
        (r"working paper|discussion paper|white paper", 4),
        (r"memorandum|technical note|\bmemo\b", 3),
        (r"contract\s+(no|number)", 2),
        (r"prepared (for|by)|sponsored by|distribution (statement|unlimited)", 2),
    ],
    "article": [
        (r"journal|zeitschrift|revue|annalen|annals", 3),
        (r"transactions|letters", 2.5),
        (r"\bissn\b", 2),
        (r"received[^\n]{0,60}(accepted|revised)", 3),
        (r"\bvol(ume)?\.?\s*\d", 2),
        (r"communicated by", 2.5),
        # Journals whose name starts with "Proceedings" are not conferences.
        (r"proceedings of the (national academy|royal society|ieee\b|london math)", 7),
    ],
    "book": [
        (r"\bisbn\b", 4),
        (r"table of contents|\bcontents\b", 1),
        (r"\bedition\b", 2),
        (r"library of congress", 3),
    ],
    "misc": [
        (r"arxiv", 3),
        (r"preprint", 2),
    ],
}

#: Minimum winning score; below it the evidence is treated as absent.
MIN_SCORE = 2.0
LONG_DOCUMENT_PAGES = 60
SHORT_DOCUMENT_PAGES = 40


def score(text: str, page_count: int, has_journal: bool, has_volume: bool) -> dict[str, float]:
    """Return the evidence score for each candidate type."""
    lowered = text.lower()
    scores = {
        kind: float(sum(weight for pattern, weight in cues if re.search(pattern, lowered)))
        for kind, cues in _CUES.items()
    }
    if has_journal:
        scores["article"] += 3
    if has_volume:
        scores["article"] += 1.5

    if page_count > LONG_DOCUMENT_PAGES:
        scores["thesis"] *= 1.4
        scores["book"] *= 1.5
        scores["techreport"] *= 1.2
        scores["article"] *= 0.5
        scores["inproceedings"] *= 0.5
    elif page_count <= SHORT_DOCUMENT_PAGES:
        scores["thesis"] *= 0.6
        scores["book"] *= 0.4
    return scores


def classify(
    text: str, page_count: int, has_journal: bool = False, has_volume: bool = False
) -> tuple[str, float]:
    """Return ``(bibtex_entry_type, confidence)`` with confidence in 0..1."""
    scores = score(text, page_count, has_journal, has_volume)
    ranked = sorted(scores.items(), key=lambda item: item[1], reverse=True)
    (kind, top), (_, runner_up) = ranked[0], ranked[1]

    if top < MIN_SCORE:
        fallback = "article" if page_count <= SHORT_DOCUMENT_PAGES else "misc"
        return fallback, 0.0

    confidence = min(1.0, (top - runner_up) / top * 0.6 + min(top, 8) / 20)
    if kind == "thesis":
        lowered = text.lower()
        is_masters = re.search(r"master|m\.?sc\b|diplom|magister|m\.?\s?eng", lowered)
        is_doctoral = re.search(r"doctor|ph\.?\s?d|doktor", lowered)
        kind = "mastersthesis" if is_masters and not is_doctoral else "phdthesis"
    return kind, confidence
