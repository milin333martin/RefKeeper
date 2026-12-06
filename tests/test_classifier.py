import pytest

from refkeeper.classifier import classify


@pytest.mark.parametrize(
    ("text", "pages", "expected"),
    [
        ("Journal of Physics, Vol. 3. Received 1 May; accepted 2 June", 8, "article"),
        ("Proceedings of the Tenth Symposium on Operating Systems", 12, "inproceedings"),
        (
            "A dissertation submitted in partial fulfillment ... Doctor of Philosophy",
            180,
            "phdthesis",
        ),
        ("Thesis submitted for the degree of Master of Science", 90, "mastersthesis"),
        ("Technical Report No. 42. Prepared for the Office of Naval Research", 50, "techreport"),
        ("ISBN 0-123-45678-9. Second edition. Library of Congress Cataloging", 400, "book"),
        ("Proceedings of the National Academy of Sciences, Vol. 12", 6, "article"),
    ],
)
def test_types(text, pages, expected):
    assert classify(text, pages)[0] == expected


def test_no_evidence_gives_zero_confidence():
    assert classify("plain words", 10) == ("article", 0.0)
    assert classify("plain words", 300) == ("misc", 0.0)
