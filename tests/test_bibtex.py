from refkeeper.bibtex import make_key, sanitize_key, to_bibtex


def test_key_from_author_year_title():
    fields = {"author": "Shannon, C. E.", "year": "1948", "title": "A Mathematical Theory"}
    assert make_key(fields) == "shannon1948mathematical"


def test_key_folds_accents_and_skips_stop_words():
    fields = {"author": "Müller, J.", "year": "1899", "title": "Über die Theorie"}
    assert make_key(fields) == "muller1899theorie"


def test_key_collision_gets_letter_suffix():
    fields = {"author": "Doe, J.", "year": "2001", "title": "Things"}
    assert make_key(fields, {"doe2001things"}) == "doe2001thingsa"
    assert make_key(fields, {"doe2001things", "doe2001thingsa"}) == "doe2001thingsb"


def test_key_without_author_or_year():
    assert make_key({"title": "Untitled Notes"}) == "anonnduntitled"


def test_sanitize_key():
    assert sanitize_key(" doe 2001{x} ") == "doe2001x"


def test_bibtex_escapes_and_skips_empty_fields():
    text = to_bibtex(
        "k",
        "article",
        {"title": "R&D", "publisher": "Taylor & Francis", "doi": "10.1/a&b", "year": ""},
    )
    assert "title       = {{R\\&D}}," in text
    assert "Taylor \\& Francis" in text
    assert "10.1/a&b" in text  # DOIs are written verbatim
    assert "year" not in text
    assert text.startswith("@article{k,") and text.endswith("}")
