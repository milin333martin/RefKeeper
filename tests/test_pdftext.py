from refkeeper.pdftext import _squash


def test_ligatures_and_whitespace_are_normalised():
    assert _squash("weakly  con\ufb01ned\x00 \ufb02ows") == "weakly confined flows"
