from refkeeper import metadata
from refkeeper.models import TextLine


def test_find_doi_strips_trailing_punctuation():
    assert metadata.find_doi("see doi:10.1115/1.3423640.") == "10.1115/1.3423640"
    assert metadata.find_doi("nothing here") == ""


def test_year_prefers_header_over_received_date():
    page = "Journal of Things, Vol. 4, 1975\nReceived March 1974; accepted August 1974"
    assert metadata.find_year(page) == ("1975", True)


def test_year_ignores_archive_stamps():
    page = "A Paper\nJ. Smith\nRoyal Society, 1887\nDownloaded from jstor.org on 3 May 2021"
    assert metadata.find_year(page)[0] == "1887"


def test_year_falls_back_to_creation_date_without_confidence():
    assert metadata.find_year("no digits", "", "D:20030405120000") == ("2003", False)


def test_volume_number_pages_long_form():
    text = "Vol. 42, No. 3, pp. 552-556"
    assert metadata.find_volume_number_pages(text) == ("42", "3", "552--556")


def test_volume_number_pages_compact_forms():
    assert metadata.find_volume_number_pages("12(3):45-67") == ("12", "3", "45--67")
    assert metadata.find_volume_number_pages("12 (1998) 45-67") == ("12", "", "45--67")


def test_roman_volume():
    assert metadata.find_volume_number_pages("Vol. XXVII July, 1948 No. 3")[:2] == ("XXVII", "3")


def test_journal_from_all_caps_header():
    lines = [TextLine("THE BELL SYSTEM TECHNICAL JOURNAL", 9), TextLine("A Title Here", 16)]
    assert metadata.find_journal(lines, "A Title Here") == "The Bell System Technical Journal"


def test_title_is_largest_font_and_may_wrap():
    lines = [
        TextLine("Some Running Head 12", 8),
        TextLine("Buckling of Thin Shells", 18),
        TextLine("Under Axial Compression", 18),
        TextLine("John W. Hutchinson", 12),
        TextLine("Abstract", 10),
    ]
    title, authors, confident = metadata.find_title_and_authors(lines)
    assert title == "Buckling of Thin Shells Under Axial Compression"
    assert authors == ["Hutchinson, John W."]
    assert confident


def test_metadata_title_is_ignored_when_not_on_page():
    lines = [TextLine("The Real Title of the Paper", 16), TextLine("Ann Lee", 11)]
    title, _, _ = metadata.find_title_and_authors(lines, meta_title="Microsoft Word - draft3.doc")
    assert title == "The Real Title of the Paper"


def test_institution_skips_earlier_degree_line():
    lines = [
        TextLine("B.S., University of Michigan, 1936", 11),
        TextLine("Massachusetts Institute of Technology", 12),
    ]
    assert metadata.find_institution(lines, "") == "Massachusetts Institute of Technology"


def test_publisher_from_doi_prefix_then_text():
    assert metadata.find_publisher("10.1109/5.771073", "") == "IEEE"
    assert metadata.find_publisher("", "Printed by Pergamon Press, Oxford") == "Pergamon Press"
    assert metadata.find_publisher("", "nothing") == ""


def test_compact_citation_headers():
    springer = [TextLine("Shock Waves (2026) 36:22", 8)]
    assert metadata.find_compact_header(springer) == ("Shock Waves", "36", "22")
    aps = [TextLine("Phys. Rev. Lett. 116, 061102 (2016)", 8)]
    assert metadata.find_compact_header(aps) == ("Phys. Rev. Lett.", "116", "061102")
    assert metadata.find_compact_header([TextLine("An Ordinary Title (2020)", 16)]) == ("", "", "")


def test_typesetting_stamp_is_not_a_volume():
    assert metadata.find_volume_number_pages("0123456789().: V,-vol 123") == ("", "", "")


def test_authors_found_when_metadata_title_cannot_be_located():
    # The page wraps the title differently from the PDF property, so its end
    # cannot be matched; the author search must not restart at the running head.
    lines = [
        TextLine("Shock Waves (2026) 36:22", 8),
        TextLine("ORIGINAL ARTICLE", 9),
        TextLine("Detonation propagation in weakly confined", 16),
        TextLine("gases and other media", 16),
        TextLine("Y. K. Wahba · X. C. Mi", 10),
    ]
    _, authors, _ = metadata.find_title_and_authors(
        lines, meta_title="Detonation propagation in weakly confined gases: a study"
    )
    assert authors == ["Wahba, Y. K.", "Mi, X. C."]
