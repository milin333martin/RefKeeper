"""Fixtures that generate small synthetic PDFs, one per document type."""

from __future__ import annotations

from pathlib import Path

import pytest
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

BODY = "Lorem ipsum dolor sit amet, consectetur adipiscing elit, sed do eiusmod tempor."

# name -> (page count, PDF title property, [(font size, text), ...])
DOCUMENTS: dict[str, tuple[int, str, list[tuple[int, str]]]] = {
    "journal": (
        5,
        "",
        [
            (9, "Journal of Applied Mechanics, Vol. 42, No. 3, pp. 552-556, 1975"),
            (18, "Buckling of Thin Cylindrical Shells"),
            (18, "Under Axial Compression"),
            (12, "John W. Hutchinson and Bernard Budiansky"),
            (10, "Division of Engineering, Harvard University, Cambridge, Mass."),
            (10, "Received March 3, 1974; accepted August 1, 1974"),
            (10, "Abstract"),
            (10, BODY),
            (10, "As shown by Koiter (1945) and Donnell (1934), imperfections matter."),
            (9, "doi:10.1115/1.3423640"),
        ],
    ),
    "conference": (
        9,
        "",
        [
            (8, "Proceedings of the 12th International Conference on Machine Learning, 1995"),
            (17, "Fast Effective Rule Induction"),
            (12, "William W. Cohen"),
            (10, "AT&T Bell Laboratories"),
            (10, "600 Mountain Avenue, Murray Hill, NJ 07974"),
            (10, "wcohen@research.att.com"),
            (11, "Abstract"),
            (10, BODY),
        ],
    ),
    "masters": (
        72,
        "",
        [
            (20, "A Symbolic Analysis of Relay"),
            (20, "and Switching Circuits"),
            (12, "by"),
            (13, "Claude Elwood Shannon"),
            (11, "B.S., University of Michigan, 1936"),
            (11, "Submitted in Partial Fulfillment of the Requirements for the Degree of"),
            (11, "Master of Science"),
            (11, "at the"),
            (12, "Massachusetts Institute of Technology"),
            (11, "1940"),
            (10, "Thesis Supervisor: Frank L. Hitchcock"),
        ],
    ),
    "doctoral": (
        140,
        "",
        [
            (12, "STANFORD UNIVERSITY"),
            (20, "Learning Representations for Robotic Grasping"),
            (12, "A DISSERTATION SUBMITTED TO THE DEPARTMENT OF COMPUTER SCIENCE"),
            (12, "IN PARTIAL FULFILLMENT OF THE REQUIREMENTS FOR THE DEGREE OF"),
            (12, "DOCTOR OF PHILOSOPHY"),
            (13, "Maria de la Cruz"),
            (12, "June 2011"),
        ],
    ),
    "report": (
        48,
        "",
        [
            (11, "NASA Technical Report TR-R-277"),
            (18, "Lunar Landing Guidance Equations"),
            (12, "Allan R. Klumpp, George W. Cherry"),
            (11, "Charles Stark Draper Laboratory"),
            (11, "Prepared for National Aeronautics and Space Administration"),
            (11, "Washington, D.C., February 1968"),
            (10, "Contract No. NAS 9-4065"),
            (10, BODY),
        ],
    ),
    "old_journal": (
        45,
        "",
        [
            (9, "THE BELL SYSTEM TECHNICAL JOURNAL"),
            (9, "Vol. XXVII    July, 1948    No. 3"),
            (16, "A Mathematical Theory of Communication"),
            (11, "By C. E. SHANNON"),
            (10, "INTRODUCTION"),
            (10, "The recent development of various methods of modulation such as PCM"),
            (10, "papers by Nyquist (1924) and Hartley (1928) on this subject."),
        ],
    ),
    # Springer layout: one-line citation header, article-type label above the
    # title, superscript affiliation numbers, typesetting stamp at the foot.
    "springer": (
        36,
        "Detonation propagation in weakly confined gases",
        [
            (8, "Shock Waves (2026) 36:22"),
            (8, "https://doi.org/10.1007/s00193-026-01274-4"),
            (9, "ORIGINAL ARTICLE"),
            (16, "Detonation propagation in weakly confined gases"),
            (10, "Y. K. Wahba1 · X. C. Mi2,3 · C. B. Kiyanda4 · A. J. Higgins1"),
            (8, "Received: 31 October 2025 / Revised: 27 April 2026 / Accepted: 17 May 2026"),
            (8, "© The Author(s), under exclusive licence to Springer-Verlag GmbH Germany 2026"),
            (10, "Abstract"),
            (10, BODY),
            (8, "0123456789().: V,-vol 123"),
        ],
    ),
    "with_metadata": (
        16,
        "Observation of Gravitational Waves from a Binary Black Hole Merger",
        [
            (8, "Phys. Rev. Lett. 116, 061102 (2016)"),
            (10, "PHYSICAL REVIEW LETTERS"),
            (14, "Observation of Gravitational Waves from a Binary Black Hole Merger"),
            (10, "B. P. Abbott, R. Abbott, T. D. Abbott"),
            (10, "(Received 21 January 2016; published 11 February 2016)"),
            (10, BODY),
            (9, "DOI: 10.1103/PhysRevLett.116.061102"),
        ],
    ),
}


def _write_pdf(path: Path, pages: int, title: str, lines: list[tuple[int, str]]) -> None:
    pdf = canvas.Canvas(str(path), pagesize=letter)
    if title:
        pdf.setTitle(title)
    y = 740
    for size, text in lines:
        pdf.setFont("Times-Roman", size)
        if size > 14:
            pdf.drawCentredString(306, y, text)
        else:
            pdf.drawString(60, y, text)
        y -= size + 8
    for number in range(2, pages + 1):
        pdf.showPage()
        pdf.setFont("Times-Roman", 10)
        pdf.drawString(60, 700, f"Body text of page {number}. {BODY}")
    pdf.save()


@pytest.fixture(scope="session")
def pdfs(tmp_path_factory) -> dict[str, Path]:
    """Paths of the generated sample PDFs, keyed by document name."""
    folder = tmp_path_factory.mktemp("pdfs")
    paths = {}
    for name, (pages, title, lines) in DOCUMENTS.items():
        paths[name] = folder / f"{name}.pdf"
        _write_pdf(paths[name], pages, title, lines)
    return paths
