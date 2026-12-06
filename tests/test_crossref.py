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


def test_certificate_failure_retries_with_bundled_store(monkeypatch):
    import io
    import ssl
    import urllib.error

    from refkeeper import crossref, net

    contexts = []

    def fake_urlopen(request, timeout, context=None):
        contexts.append(context)
        if context is None:
            raise urllib.error.URLError(ssl.SSLCertVerificationError("no local issuer"))
        return io.BytesIO(b'{"message": {"type": "journal-article", "title": ["T"]}}')

    monkeypatch.setattr(net.urllib.request, "urlopen", fake_urlopen)
    assert crossref.lookup("10.1/x") == ("article", {"title": "T"})
    assert contexts[0] is None and isinstance(contexts[1], ssl.SSLContext)


def test_lookup_returns_none_when_offline(monkeypatch):
    import urllib.error

    from refkeeper import crossref, net

    def fake_urlopen(request, timeout, context=None):
        raise urllib.error.URLError(OSError("network unreachable"))

    monkeypatch.setattr(net.urllib.request, "urlopen", fake_urlopen)
    assert crossref.lookup("10.1/x") is None
