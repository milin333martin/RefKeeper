import pytest

from refkeeper.library import Library
from refkeeper.llm import ChatClient, LLMError
from refkeeper.summarize import cited_keys, summarize

TOPIC = "Effect of boundary layers on detonation quenching"


@pytest.fixture
def library(tmp_path, topic_pdfs):
    lib = Library(tmp_path / "home")
    for path in topic_pdfs.values():
        lib.import_pdf(path)
    yield lib
    lib.close()


def test_cited_keys_in_order_without_repeats():
    text = r"A \cite{b2020x, a2019y}. B \citep{a2019y}. C \cite{c2021z}."
    assert cited_keys(text) == ["b2020x", "a2019y", "c2021z"]


def test_summary_uses_only_relevant_papers(library, model_server):
    client = ChatClient("k", "model-a", model_server.base_url)
    steps = []
    result = summarize(library, library.entries(), TOPIC, client, progress=steps.append)

    assert sorted(result.cited) == ["reed2021quenching", "stone2019detonation"]
    assert sorted(result.consulted) == sorted(result.cited)
    assert result.unknown == [] and result.unreadable == []
    assert steps[0].startswith("Reading paper 1 of 3")

    expand, write = model_server.requests
    assert "search terms" in expand["body"]["messages"][0]["content"]
    prompt = write["body"]["messages"][1]["content"]
    assert f"Topic: {TOPIC}" in prompt
    assert "[stone2019detonation] Ada B. Stone (2019)." in prompt
    assert "Rule Induction" not in prompt  # the unrelated paper is never sent
    assert "about 350 words" in write["body"]["messages"][0]["content"]


def test_invented_citation_keys_are_reported(library, model_server):
    model_server.summary = r"Claim \\cite{KEYS}. Another \\cite{ghost1999paper}."
    client = ChatClient("k", "model-a", model_server.base_url)
    result = summarize(library, library.entries(), TOPIC, client)
    assert result.unknown == ["ghost1999paper"]
    assert "ghost1999paper" not in result.cited


def test_scanned_papers_are_listed_as_unreadable(library, model_server, tmp_path):
    scan = tmp_path / "scan.pdf"
    scan.write_bytes(b"not a pdf")
    entry, _ = library.import_pdf(scan)
    client = ChatClient("k", "model-a", model_server.base_url)
    result = summarize(library, library.entries(), TOPIC, client)
    assert result.unreadable == [entry.key]


def test_topic_absent_from_library(library, model_server):
    client = ChatClient("k", "model-a", model_server.base_url)
    unrelated = [entry for entry in library.entries() if entry.key.startswith("young")]
    with pytest.raises(LLMError, match="No passage"):
        summarize(library, unrelated, "zebrafish neurogenesis", client)


def test_text_is_cached_and_removed_with_the_entry(library):
    entry = library.entries()[0]
    assert library.full_text(entry)
    library.pdf_path(entry).unlink()
    assert library.full_text(entry)  # served from the cache
    library.delete(entry.id)
    assert (
        library._db.execute(
            "SELECT COUNT(*) FROM texts WHERE entry_id = ?", (entry.id,)
        ).fetchone()[0]
        == 0
    )
