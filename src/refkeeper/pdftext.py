"""Reading text out of PDFs, with font sizes, and OCR as a fallback."""

from __future__ import annotations

import logging
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

from pypdf import PdfReader

from refkeeper.models import TextLine

log = logging.getLogger(__name__)
# pypdf reports every font it cannot fully decode; none of that is actionable here.
logging.getLogger("pypdf").setLevel(logging.ERROR)

#: Number of leading pages that are analysed.
PAGES_TO_READ = 3
#: Below this many characters a document is treated as having no text layer.
MIN_TEXT_CHARS = 80


@dataclass
class PdfText:
    """Text and document properties of the first pages of a PDF."""

    page_count: int = 0
    pages: list[list[TextLine]] = field(default_factory=list)
    meta_title: str = ""
    meta_author: str = ""
    meta_created: str = ""
    meta_blob: str = ""
    used_ocr: bool = False
    notes: list[str] = field(default_factory=list)

    @property
    def first_page(self) -> list[TextLine]:
        return self.pages[0] if self.pages else []

    def page_text(self, index: int) -> str:
        if index >= len(self.pages):
            return ""
        return "\n".join(line.text for line in self.pages[index])

    @property
    def text(self) -> str:
        return "\n".join(self.page_text(i) for i in range(len(self.pages)))


def _squash(text: str) -> str:
    """Collapse whitespace and fold ligatures ("ﬁ" -> "fi") and similar forms."""
    return " ".join(unicodedata.normalize("NFKC", text).replace("\x00", "").split())


def _page_lines(page) -> list[TextLine]:
    """Split a page into lines, recording the largest font size on each line."""
    lines: list[TextLine] = []
    buffer: list[str] = []
    line_size = 0.0

    def flush() -> None:
        nonlocal line_size
        text = _squash("".join(buffer))
        if text:
            lines.append(TextLine(text, line_size))
        buffer.clear()
        line_size = 0.0

    def visit(text, cm, tm, _font, font_size) -> None:
        nonlocal line_size
        if not text:
            return
        try:
            # The effective size is the nominal size scaled by both matrices.
            text_scale = abs(tm[3]) or abs(tm[0]) or 1.0
            page_scale = abs(cm[3]) or abs(cm[0]) or 1.0
            size = round(abs(float(font_size)) * text_scale * page_scale, 1)
        except (TypeError, ValueError, IndexError):
            size = 0.0
        for index, part in enumerate(text.split("\n")):
            if index:
                flush()
            if part.strip():
                line_size = max(line_size, size)
            buffer.append(part)

    try:
        page.extract_text(visitor_text=visit)
        flush()
    except Exception:  # pypdf raises many different errors on damaged files
        log.debug("visitor extraction failed", exc_info=True)
        lines = []
    if lines:
        return lines
    try:
        plain = page.extract_text() or ""
    except Exception:
        log.debug("plain extraction failed", exc_info=True)
        return []
    return [TextLine(_squash(raw), 0.0) for raw in plain.split("\n") if _squash(raw)]


def ocr_pages(path: Path, count: int = 2) -> list[list[TextLine]]:
    """OCR the first pages of a scanned PDF.

    Needs the optional ``pytesseract`` and ``pypdfium2`` packages and the
    Tesseract program. Returns an empty list when they are unavailable. Line
    height stands in for font size so that title detection still works.
    """
    try:
        import pypdfium2
        import pytesseract
    except ImportError:
        return []
    pages: list[list[TextLine]] = []
    try:
        document = pypdfium2.PdfDocument(str(path))
        for index in range(min(count, len(document))):
            image = document[index].render(scale=2.5).to_pil()
            data = pytesseract.image_to_data(image, output_type=pytesseract.Output.DICT)
            rows: dict[tuple[int, int, int], list[tuple[str, int]]] = {}
            for i, word in enumerate(data["text"]):
                if word.strip():
                    key = (data["block_num"][i], data["par_num"][i], data["line_num"][i])
                    rows.setdefault(key, []).append((word, data["height"][i]))
            lines = []
            for key in sorted(rows):
                heights = sorted(height for _, height in rows[key])
                median = heights[len(heights) // 2]
                lines.append(TextLine(" ".join(w for w, _ in rows[key]), float(round(median / 4))))
            pages.append(lines)
    except Exception:  # missing Tesseract binary, unreadable page, ...
        log.debug("OCR failed", exc_info=True)
    return pages


def read_pdf(path: Path) -> PdfText:
    """Read the leading pages of ``path``. Never raises for a damaged PDF."""
    result = PdfText()
    try:
        reader = PdfReader(str(path), strict=False)
        if reader.is_encrypted:
            reader.decrypt("")
        result.page_count = len(reader.pages)
        info = reader.metadata or {}
        result.meta_title = str(info.get("/Title") or "")
        result.meta_author = str(info.get("/Author") or "")
        result.meta_created = str(info.get("/CreationDate") or "")
        result.meta_blob = " ".join(str(value) for value in info.values())
        count = min(PAGES_TO_READ, result.page_count)
        result.pages = [_page_lines(reader.pages[i]) for i in range(count)]
    except Exception as error:
        log.debug("cannot read %s", path, exc_info=True)
        result.notes.append(f"PDF could not be read completely ({error})")

    # Repositories such as JSTOR prepend a cover sheet; skip a near-empty page.
    if len(result.pages) > 1 and len(result.page_text(0)) < MIN_TEXT_CHARS <= len(
        result.page_text(1)
    ):
        result.pages = result.pages[1:]

    if len(result.text) < MIN_TEXT_CHARS:
        scanned = ocr_pages(path)
        if sum(len(line.text) for page in scanned for line in page) > MIN_TEXT_CHARS // 2:
            result.pages = scanned
            result.used_ocr = True
            result.notes.append("text obtained by OCR")
        else:
            result.notes.append("no text layer (scanned PDF); install Tesseract to enable OCR")
    return result
