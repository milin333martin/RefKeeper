import pytest

from refkeeper.library import DuplicateKeyError, Library, export_bibtex


@pytest.fixture
def library(tmp_path):
    lib = Library(tmp_path / "home")
    yield lib
    lib.close()


def test_import_copies_pdf_under_its_key(library, pdfs):
    entry, message = library.import_pdf(pdfs["old_journal"])
    assert entry.key == "shannon1948mathematical"
    assert message == "ok"
    assert (library.pdf_dir / "shannon1948mathematical.pdf").exists()


def test_same_file_is_not_imported_twice(library, pdfs):
    library.import_pdf(pdfs["report"])
    entry, message = library.import_pdf(pdfs["report"])
    assert entry is None
    assert "already in library" in message


def test_search_matches_all_words(library, pdfs):
    library.import_pdf(pdfs["old_journal"])
    library.import_pdf(pdfs["masters"])
    assert [e.key for e in library.entries("shannon 1948")] == ["shannon1948mathematical"]
    assert len(library.entries("shannon")) == 2


def test_update_renames_pdf_and_clears_review_flag(library, pdfs):
    entry, _ = library.import_pdf(pdfs["conference"])
    library.update(entry.id, "cohen95", "inproceedings", entry.fields)
    updated = library.get(entry.id)
    assert updated.key == "cohen95"
    assert library.pdf_path(updated).name == "cohen95.pdf"
    assert not updated.needs_review


def test_update_rejects_existing_key(library, pdfs):
    first, _ = library.import_pdf(pdfs["conference"])
    second, _ = library.import_pdf(pdfs["report"])
    with pytest.raises(DuplicateKeyError):
        library.update(second.id, first.key, second.entry_type, second.fields)


def test_delete_removes_entry_and_file(library, pdfs):
    entry, _ = library.import_pdf(pdfs["doctoral"])
    library.delete(entry.id)
    assert library.entries() == []
    assert list(library.pdf_dir.iterdir()) == []


def test_export_contains_every_entry(library, pdfs):
    for name in ("journal", "conference", "report"):
        library.import_pdf(pdfs[name])
    text = export_bibtex(library.entries())
    assert text.count("\n@") + text.startswith("@") == 3
