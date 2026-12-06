from refkeeper.crossref import parse_work

ARTICLE = {
    "message": {
        "type": "journal-article",
        "title": ["A <i>Mathematical</i> Theory of Communication"],
        "author": [{"family": "Shannon", "given": "C. E."}, {"name": "Bell Labs Group"}],
        "issued": {"date-parts": [[1948, 7]]},
        "container-title": ["Bell System Technical Journal"],
        "volume": "27",
        "issue": "3",
        "page": "379-423",
        "publisher": "Wiley",
    }
}


def test_parse_article():
    entry_type, fields = parse_work(ARTICLE)
    assert entry_type == "article"
    assert fields == {
        "title": "A Mathematical Theory of Communication",
        "author": "Shannon, C. E. and Bell Labs Group",
        "year": "1948",
        "journal": "Bell System Technical Journal",
        "volume": "27",
        "number": "3",
        "pages": "379--423",
        "publisher": "Wiley",
    }


def test_parse_proceedings_uses_booktitle():
    payload = {
        "message": {
            "type": "proceedings-article",
            "title": ["T"],
            "container-title": ["Proc. of X"],
        }
    }
    entry_type, fields = parse_work(payload)
    assert entry_type == "inproceedings"
    assert fields["booktitle"] == "Proc. of X"
    assert "journal" not in fields


def test_parse_empty_payload():
    assert parse_work({}) == ("", {})
