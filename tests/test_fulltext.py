from refkeeper.fulltext import read_full_text, split_passages, strip_references


def test_reads_every_page(topic_pdfs):
    text = read_full_text(topic_pdfs["channel"])
    assert "Viscous boundary layers" in text
    assert "Body text of page 2" in text


def test_damaged_file_gives_empty_text(tmp_path):
    broken = tmp_path / "broken.pdf"
    broken.write_bytes(b"not a pdf")
    assert read_full_text(broken) == ""


def test_reference_list_is_removed():
    body = "Results. " * 200
    text = f"Contents\nReferences\n{body}\nReferences\n[1] Someone, A paper, 1999."
    stripped = strip_references(text)
    assert "Someone" not in stripped
    assert stripped.count("References") == 1  # the early contents entry is kept


def test_text_without_reference_heading_is_unchanged():
    assert strip_references("No heading here.") == "No heading here."


def test_passages_break_at_sentences_and_respect_size():
    text = " ".join(f"Sentence number {number} ends here." for number in range(200))
    passages = split_passages(text, size=300)
    assert len(passages) > 10
    assert all(len(passage) <= 300 for passage in passages)
    assert all(passage.endswith(".") for passage in passages)
    assert " ".join(passages) == text


def test_unbroken_text_is_still_split():
    assert max(map(len, split_passages("x" * 5000, size=500))) <= 1000
