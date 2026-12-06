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


def test_export_selected_writes_only_the_selection(app, pdfs, tmp_path):
    app.import_paths([str(pdfs[name]) for name in ("old_journal", "report", "conference")])
    wanted = [e for e in app.library.entries() if e.key in ("cohen1995fast", "klumpp1968lunar")]
    app.table.selection_set([str(entry.id) for entry in wanted])
    app.update()
    assert app.count_label.cget("text") == "3 references, 2 selected"

    target = tmp_path / "selection.bib"
    app.write_bib(app._selected(), target)
    text = target.read_text()
    assert "@inproceedings{cohen1995fast," in text and "@techreport{klumpp1968lunar," in text
    assert "shannon1948mathematical" not in text


def test_select_all_and_export_menu_counts(app, pdfs):
    app.import_paths([str(pdfs["old_journal"]), str(pdfs["report"])])
    app.select_all()
    app._fill_export_menu()
    assert app.export_menu.entrycget(0, "label") == "Selected references (2)…"
    assert app.export_menu.entrycget(1, "label") == "Whole library (2)…"


def test_theme_change_keeps_ai_settings(app):
    app.prefs["ai_model"] = "my-model"
    app.toggle_theme()
    from refkeeper import settings

    assert settings.load(app.library.home)["ai_model"] == "my-model"


def test_summary_window_end_to_end(app, topic_pdfs, model_server, tmp_path):
    import time

    from refkeeper import settings
    from refkeeper.summary_window import SummaryWindow

    app.import_paths([str(path) for path in topic_pdfs.values()])
    app.prefs.update(ai_model="model-a", ai_base_url=model_server.base_url)
    settings.save_api_key(app.library.home, "sk-test")

    window = SummaryWindow(app, [])
    window.start()
    assert window.status.get() == "Type a topic first."

    window.topic.insert("1.0", "boundary layer effects on detonation quenching")
    window.start()
    deadline = time.time() + 20
    while window._busy and time.time() < deadline:
        app.update()
        time.sleep(0.02)

    assert window.summary is not None
    assert "quench the detonation" in window.output.get("1.0", "end")
    assert window.status.get() == "Cites 2 of 2 papers consulted."
    assert sorted(window.summary.cited) == ["reed2021quenching", "stone2019detonation"]
    window.destroy()


def test_summary_window_shows_service_errors(app, topic_pdfs, model_server):
    import time

    from refkeeper import settings
    from refkeeper.summary_window import SummaryWindow

    app.import_paths([str(topic_pdfs["channel"])])
    app.prefs.update(ai_model="model-a", ai_base_url=model_server.base_url)
    settings.save_api_key(app.library.home, "bad-key")
    model_server.status = 401

    window = SummaryWindow(app, [])
    window.topic.insert("1.0", "quenching")
    window.start()
    deadline = time.time() + 20
    while window._busy and time.time() < deadline:
        app.update()
        time.sleep(0.02)
    assert "API key was rejected" in window.output.get("1.0", "end")
    assert window.summary is None
    window.destroy()
