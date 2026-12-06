import pytest

from refkeeper.names import looks_like_name, parse_authors, to_last_first


@pytest.mark.parametrize(
    ("line", "expected"),
    [
        ("John W. Hutchinson and Bernard Budiansky", ["Hutchinson, John W.", "Budiansky, Bernard"]),
        ("Allan R. Klumpp, George W. Cherry", ["Klumpp, Allan R.", "Cherry, George W."]),
        ("By C. E. SHANNON", ["Shannon, C. E."]),
        ("A. Einstein", ["Einstein, A."]),
        ("Maria de la Cruz", ["de la Cruz, Maria"]),
        ("Jane Doe1,2*, Jean-Pierre Serre3", ["Doe, Jane", "Serre, Jean-Pierre"]),
        (
            "Y. K. Wahba1 · X. C. Mi2,3 · C. B. Kiyanda4 · A. J. Higgins1",
            ["Wahba, Y. K.", "Mi, X. C.", "Kiyanda, C. B.", "Higgins, A. J."],
        ),
        ("ORIGINAL ARTICLE", []),
        ("wcohen@research.att.com", []),
        ("Department of Physics, University of Nowhere", []),
        ("Under Axial Compression", ["Compression, Under Axial"]),  # see note below
    ],
)
def test_parse_authors(line, expected):
    # The last case documents a known limit: three capitalised words are
    # indistinguishable from a name, so title detection must run first.
    assert parse_authors(line) == expected


def test_initials_alone_are_not_a_name():
    assert not looks_like_name("A. B.")


def test_single_word_is_kept_as_surname():
    assert to_last_first("Aristotle") == "Aristotle"
