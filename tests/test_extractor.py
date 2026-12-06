"""End-to-end checks: synthetic PDF in, typed record out."""

import pytest

from refkeeper import crossref
from refkeeper.bibtex import make_key
from refkeeper.extractor import extract

EXPECTED = {
    "journal": ("article", "hutchinson1975buckling"),
    "conference": ("inproceedings", "cohen1995fast"),
    "masters": ("mastersthesis", "shannon1940symbolic"),
    "doctoral": ("phdthesis", "delacruz2011learning"),
    "report": ("techreport", "klumpp1968lunar"),
    "old_journal": ("article", "shannon1948mathematical"),
    "with_metadata": ("article", "abbott2016observation"),
}


@pytest.mark.parametrize("name", sorted(EXPECTED))
def test_type_and_key(pdfs, name):
    result = extract(pdfs[name])
    entry_type, key = EXPECTED[name]
    assert result.entry_type == entry_type
    assert make_key(result.fields) == key
    assert not result.needs_review


def test_journal_article_fields(pdfs):
    fields = extract(pdfs["journal"]).fields
    assert fields["title"] == "Buckling of Thin Cylindrical Shells Under Axial Compression"
    assert fields["author"] == "Hutchinson, John W. and Budiansky, Bernard"
    assert fields["journal"] == "Journal of Applied Mechanics"
    assert (fields["volume"], fields["number"], fields["pages"]) == ("42", "3", "552--556")
    assert fields["doi"] == "10.1115/1.3423640"
    assert fields["publisher"] == "ASME"


def test_thesis_school_and_report_institution(pdfs):
    assert extract(pdfs["masters"]).fields["school"] == "Massachusetts Institute of Technology"
    assert extract(pdfs["doctoral"]).fields["school"] == "Stanford University"
    report = extract(pdfs["report"]).fields
    assert report["institution"] == "Charles Stark Draper Laboratory"
    assert report["number"] == "TR-R-277"


def test_springer_layout(pdfs):
    result = extract(pdfs["springer"])
    fields = result.fields
    assert result.entry_type == "article"
    assert fields["author"] == "Wahba, Y. K. and Mi, X. C. and Kiyanda, C. B. and Higgins, A. J."
    assert fields["journal"] == "Shock Waves"
    assert (fields["volume"], fields["pages"], fields["year"]) == ("36", "22", "2026")


def test_failed_online_check_is_reported(pdfs, monkeypatch):
    monkeypatch.setattr(crossref, "lookup", lambda doi: None)
    result = extract(pdfs["springer"], online=True)
    assert any("online check failed" in note for note in result.notes)
    assert result.fields["journal"] == "Shock Waves"  # the offline reading is kept


def test_unreadable_file_is_flagged_not_fatal(tmp_path):
    broken = tmp_path / "my_old_paper.pdf"
    broken.write_bytes(b"not a pdf at all")
    result = extract(broken)
    assert result.needs_review
    assert result.fields["title"] == "my old paper"


def test_online_record_replaces_local_guess(pdfs, monkeypatch):
    remote = ("article", {"title": "Buckling of Thin Cylindrical Shells", "volume": "99"})
    monkeypatch.setattr(crossref, "lookup", lambda doi: remote)
    result = extract(pdfs["journal"], online=True)
    assert result.fields["volume"] == "99"
    assert any("Crossref" in note for note in result.notes)


def test_mismatched_doi_is_ignored(pdfs, monkeypatch):
    remote = ("article", {"title": "Completely Unrelated Zoology Monograph", "volume": "99"})
    monkeypatch.setattr(crossref, "lookup", lambda doi: remote)
    result = extract(pdfs["journal"], online=True)
    assert result.fields["volume"] == "42"
    assert any("different title" in note for note in result.notes)
