from refkeeper.citation import citation_text, format_authors, format_citation, short_authors


def test_article():
    fields = {
        "author": "Hutchinson, John W. and Budiansky, Bernard",
        "year": "1975",
        "title": "Buckling of Shells",
        "journal": "Journal of Applied Mechanics",
        "volume": "42",
        "number": "3",
        "pages": "552--556",
    }
    assert citation_text("article", fields) == (
        "John W. Hutchinson and Bernard Budiansky (1975). Buckling of Shells. "
        "Journal of Applied Mechanics, 42(3), 552–556."
    )
    italic = [text for text, is_italic in format_citation("article", fields) if is_italic]
    assert italic == ["Journal of Applied Mechanics"]


def test_thesis_title_is_italic():
    fields = {
        "author": "Shannon, Claude",
        "year": "1940",
        "title": "Relay Circuits",
        "school": "MIT",
    }
    assert citation_text("mastersthesis", fields) == (
        "Claude Shannon (1940). Relay Circuits. Master's thesis, MIT."
    )
    assert ("Relay Circuits", True) in format_citation("mastersthesis", fields)


def test_report_and_proceedings():
    report = {"title": "Guidance", "number": "TR-1", "institution": "Draper Laboratory"}
    assert citation_text("techreport", report) == (
        "Guidance. Technical report TR-1, Draper Laboratory."
    )
    paper = {"author": "Cohen, W.", "title": "Rules", "booktitle": "Proc. ICML", "pages": "1--9"}
    assert citation_text("inproceedings", paper) == "W. Cohen. Rules. In Proc. ICML, pp. 1–9."


def test_missing_everything():
    assert citation_text("misc", {}) == "Untitled."


def test_author_lists():
    many = "A, W. and B, X. and C, Y. and D, Z."
    assert format_authors(many) == "W. A et al."
    assert format_authors("A, W. and B, X. and C, Y.") == "W. A, X. B and Y. C"
    assert short_authors("Hutchinson, John W. and Budiansky, Bernard") == "Hutchinson and Budiansky"
    assert short_authors(many) == "A et al."
    assert short_authors("") == ""
