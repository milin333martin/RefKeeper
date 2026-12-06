"""GUI tests. Skipped where Tk or a display is unavailable."""

import pytest

tk = pytest.importorskip("tkinter")


@pytest.fixture
def app(tmp_path):
    from refkeeper.gui import create_app
    from refkeeper.library import Library

    try:
        root, application = create_app(Library(tmp_path / "home"))
    except tk.TclError as error:
        pytest.skip(f"no display: {error}")
    application.online.set(False)
    yield application
    root.destroy()


def select(app, key):
    entry = next(e for e in app.library.entries() if e.key == key)
    app.table.selection_set(str(entry.id))
    app.update()


def test_empty_library_invites_adding(app):
    app.update()
    assert app.empty.winfo_ismapped()
    assert app.empty_title.cget("text") == "No references yet"
    assert not app.detail.winfo_ismapped()


def test_import_select_edit_save(app, pdfs):
    app.import_paths([str(pdfs["old_journal"]), str(pdfs["report"])])
    assert len(app.table.get_children()) == 2
    assert not app.empty.winfo_ismapped()

    select(app, "shannon1948mathematical")
    assert app.key.get() == "shannon1948mathematical"
    assert "@article{shannon1948mathematical," in app.preview.get("1.0", "end")
    assert app.citation.get("1.0", "end").startswith("C. E. Shannon (1948). A Mathematical")

    app.field_vars["year"].set("1949")
    app.regenerate_key()
    app.save()
    assert [e.key for e in app.library.entries("shannon")] == ["shannon1949mathematical"]


def test_form_shows_fields_for_the_type(app, pdfs):
    app.import_paths([str(pdfs["masters"])])
    select(app, "shannon1940symbolic")
    assert app.field_cells["school"].winfo_manager() == "grid"
    assert app.field_cells["journal"].winfo_manager() == ""

    app.entry_type.set("article")
    app.update()
    assert app.field_cells["journal"].winfo_manager() == "grid"
    # School still holds a value, so it stays visible.
    assert app.field_cells["school"].winfo_manager() == "grid"


def test_search_filters_table_and_reports_no_matches(app, pdfs):
    app.import_paths([str(pdfs["old_journal"]), str(pdfs["report"])])
    app.search.set("lunar")
    app.update()
    assert len(app.table.get_children()) == 1
    app.search.set("zzzz")
    app.update()
    assert app.empty_title.cget("text") == "No matches"


def test_theme_choice_is_remembered(app):
    from refkeeper import settings

    app.toggle_theme()
    assert app.palette.name == "dark"
    assert settings.load(app.library.home)["theme"] == "dark"
    app.toggle_theme()
    assert settings.load(app.library.home)["theme"] == "light"
