"""Tkinter user interface."""

from __future__ import annotations

import math
import os
import subprocess
import sys
import tkinter as tk
from importlib import resources
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from refkeeper import __version__, crossref, settings, theme
from refkeeper.bibtex import make_key, sanitize_key, to_bibtex
from refkeeper.citation import format_citation, short_authors
from refkeeper.library import DuplicateKeyError, Library, export_bibtex
from refkeeper.models import ENTRY_TYPES, FIELDS, Entry

APP_NAME = "RefKeeper"
PAD = 20
DETAIL_WIDTH = 500
CITATION_MAX_LINES = 6

COLUMNS = (
    # name, heading, width, stretches
    ("author", "Authors", 190, False),
    ("year", "Year", 56, False),
    ("title", "Title", 300, True),
    ("type", "Type", 140, False),
)
FIELD_LABELS = {
    "author": "Authors",
    "title": "Title",
    "year": "Year",
    "journal": "Journal",
    "booktitle": "Book or proceedings",
    "publisher": "Publisher",
    "school": "School",
    "institution": "Institution",
    "volume": "Volume",
    "number": "Number",
    "pages": "Pages",
    "doi": "DOI",
    "url": "URL",
    "note": "Note",
}
TYPE_LABELS = {
    "article": "Article",
    "inproceedings": "Conference paper",
    "techreport": "Report",
    "phdthesis": "PhD thesis",
    "mastersthesis": "Master's thesis",
    "book": "Book",
    "incollection": "Book chapter",
    "unpublished": "Unpublished",
    "misc": "Other",
}

# The form shows the fields that apply to the entry type, plus any other field
# that already has a value, so nothing is ever hidden with data in it.
ALWAYS_SHOWN = ("author", "title", "year", "doi")
FIELDS_BY_TYPE = {
    "article": ("journal", "volume", "number", "pages", "publisher"),
    "inproceedings": ("booktitle", "pages", "publisher"),
    "incollection": ("booktitle", "pages", "publisher"),
    "techreport": ("institution", "number"),
    "phdthesis": ("school",),
    "mastersthesis": ("school",),
    "book": ("publisher", "volume"),
    "unpublished": ("note", "url"),
    "misc": ("note", "url"),
}
WIDE_FIELDS = ("author", "title", "journal", "booktitle", "school", "institution")
NARROW_FIELDS = ("year", "volume", "number", "pages")
HALF_FIELDS = ("publisher", "doi", "url", "note")
FORM_COLUMNS = 4


def open_with_default_app(path: Path) -> None:
    """Open ``path`` in the viewer the operating system associates with it."""
    if sys.platform.startswith("win"):
        os.startfile(path)  # type: ignore[attr-defined]
    elif sys.platform == "darwin":
        subprocess.Popen(["open", str(path)])
    else:
        subprocess.Popen(["xdg-open", str(path)])


def _plural(count: int, noun: str) -> str:
    return f"{count} {noun}" + ("" if count == 1 else "s")


class App(ttk.Frame):
    """Main window: toolbar, reference list and detail pane."""

    def __init__(self, master: tk.Tk, library: Library) -> None:
        super().__init__(master)
        self.library = library
        self.current_id: int | None = None
        self.fonts = theme.make_fonts(master)
        self.prefs = settings.load(library.home)
        self.palette = theme.PALETTES.get(str(self.prefs["theme"]), theme.LIGHT)
        self._marker: tk.PhotoImage | None = None
        self._shown = self._to_check = 0

        self.online = tk.BooleanVar(value=bool(self.prefs["online"]))
        self.search = tk.StringVar()
        self.status = tk.StringVar()
        self.key = tk.StringVar()
        self.entry_type = tk.StringVar()
        self.type_label = tk.StringVar()
        self.field_vars = {name: tk.StringVar() for name in FIELDS}

        self._build_toolbar()
        self._build_status_bar()
        self._build_body()
        self._bind_shortcuts(master)
        self.apply_theme()

        self.search.trace_add("write", lambda *_: self.refresh())
        self.online.trace_add("write", lambda *_: self._save_prefs())
        self.entry_type.trace_add("write", lambda *_: self._on_type_changed())
        for variable in (self.key, *self.field_vars.values()):
            variable.trace_add("write", lambda *_: self._update_previews())
        self.refresh()
        self._show_detail(False)

    # -- layout -----------------------------------------------------------
    def _build_toolbar(self) -> None:
        bar = ttk.Frame(self, padding=(PAD, 14, PAD, 12))
        bar.pack(fill="x")
        ttk.Button(bar, text="Add PDFs…", style="Primary.TButton", command=self.import_files).pack(
            side="left"
        )
        ttk.Button(
            bar, text="Add folder…", style="Toolbar.TButton", command=self.import_folder
        ).pack(side="left", padx=(8, 0))
        self.export_button = ttk.Menubutton(bar, text="Export .bib", style="Toolbar.TMenubutton")
        self.export_menu = tk.Menu(
            self.export_button, tearoff=False, postcommand=self._fill_export_menu
        )
        self.export_button.configure(menu=self.export_menu)
        self.export_button.pack(side="left", padx=(8, 0))
        ttk.Button(
            bar, text="Write summary…", style="Toolbar.TButton", command=self.open_summary
        ).pack(side="left", padx=(8, 0))

        self.theme_button = ttk.Button(bar, style="Toolbar.TButton", command=self.toggle_theme)
        self.theme_button.pack(side="right")
        ttk.Checkbutton(bar, text="Check DOIs online", variable=self.online).pack(
            side="right", padx=(0, 14)
        )
        self.search_box = ttk.Entry(bar, textvariable=self.search, width=30)
        self.search_box.pack(side="right", padx=(0, 18))
        ttk.Label(bar, text="Search", style="Muted.TLabel").pack(side="right", padx=(0, 8))

    def _build_body(self) -> None:
        body = ttk.Frame(self)
        body.pack(fill="both", expand=True, padx=PAD)
        detail = self._build_detail(body)
        detail.configure(width=DETAIL_WIDTH)
        detail.pack_propagate(False)
        detail.pack(side="right", fill="y", padx=(12, 0))
        self._build_list(body).pack(side="left", fill="both", expand=True)

    def _build_list(self, parent: ttk.Frame) -> ttk.Frame:
        frame = ttk.Frame(parent, style="Surface.TFrame")
        names = [name for name, *_ in COLUMNS]
        self.table = ttk.Treeview(frame, columns=names, show="tree headings")
        self.table.column("#0", width=30, minwidth=30, stretch=False, anchor="center")
        for name, heading, width, stretch in COLUMNS:
            self.table.heading(name, text=heading, anchor="w")
            self.table.column(name, width=width, minwidth=50, stretch=stretch, anchor="w")
        self.table.pack(fill="both", expand=True, padx=6, pady=(4, 6))
        self._scrollbar = ttk.Scrollbar(frame, command=self.table.yview)
        self.table.configure(yscrollcommand=self._on_table_scrolled)
        self.table.bind("<<TreeviewSelect>>", lambda _event: self._on_selection_changed())
        modifier = "Command" if sys.platform == "darwin" else "Control"
        self.table.bind(f"<{modifier}-a>", lambda _event: self.select_all())
        self.table.bind("<Double-1>", lambda _event: self.open_pdf())
        self.table.bind("<Delete>", lambda _event: self.delete())

        # Shown instead of an empty table.
        self.empty = ttk.Frame(frame, style="Surface.TFrame")
        self.empty_title = ttk.Label(self.empty, style="Heading.TLabel")
        self.empty_title.pack()
        self.empty_hint = ttk.Label(self.empty, style="Hint.TLabel", justify="center")
        self.empty_hint.pack(pady=(6, 14))
        self.empty_action = ttk.Button(
            self.empty, text="Add PDFs…", style="Primary.TButton", command=self.import_files
        )
        return frame

    def _on_table_scrolled(self, first: str, last: str) -> None:
        """Show the scrollbar only while the list is longer than the pane."""
        self._scrollbar.set(first, last)
        if float(first) <= 0.0 and float(last) >= 1.0:
            self._scrollbar.pack_forget()
        else:
            self._scrollbar.pack(side="right", fill="y", before=self.table)

    def _build_detail(self, parent: ttk.Frame) -> ttk.Frame:
        frame = ttk.Frame(parent, style="Surface.TFrame")
        self.detail = ttk.Frame(frame, style="Surface.TFrame", padding=PAD)
        self.detail.columnconfigure(0, weight=1)
        self.detail_hint = ttk.Label(
            frame, text="Select a reference to see and edit it.", style="Hint.TLabel"
        )

        # The reference as it will read in a bibliography.
        self.citation = tk.Text(self.detail, height=4, wrap="word", cursor="arrow", padx=0, pady=0)
        self.citation.grid(row=0, column=0, sticky="ew")
        self.citation.tag_configure("italic", font=self.fonts["serif_italic"])
        self.citation.configure(font=self.fonts["serif"], spacing2=3, state="disabled")
        self.citation.bind("<Configure>", lambda _event: self._fit_citation())

        ttk.Frame(self.detail, style="Rule.TFrame", height=1).grid(
            row=1, column=0, sticky="ew", pady=(14, 12)
        )

        identity = ttk.Frame(self.detail, style="Surface.TFrame")
        identity.grid(row=2, column=0, sticky="ew")
        identity.columnconfigure(0, weight=3)
        identity.columnconfigure(2, weight=2)
        ttk.Label(identity, text="Citation key", style="Field.TLabel").grid(
            row=0, column=0, sticky="w"
        )
        ttk.Label(identity, text="Type", style="Field.TLabel").grid(
            row=0, column=2, sticky="w", padx=(10, 0)
        )
        ttk.Entry(
            identity, textvariable=self.key, style="Key.TEntry", font=self.fonts["mono"]
        ).grid(row=1, column=0, sticky="ew")
        ttk.Button(
            identity, text="Regenerate", style="Quiet.TButton", command=self.regenerate_key
        ).grid(row=1, column=1, padx=(4, 0))
        self.type_box = ttk.Combobox(
            identity,
            textvariable=self.type_label,
            values=[TYPE_LABELS[name] for name in ENTRY_TYPES],
            state="readonly",
            width=16,
        )
        self.type_box.grid(row=1, column=2, sticky="ew", padx=(10, 0))
        self.type_box.bind("<<ComboboxSelected>>", lambda _event: self._on_type_picked())

        self.form = ttk.Frame(self.detail, style="Surface.TFrame")
        self.form.grid(row=3, column=0, sticky="ew", pady=(6, 0))
        for column in range(FORM_COLUMNS):
            self.form.columnconfigure(column, weight=1, uniform="form")
        self.field_cells: dict[str, ttk.Frame] = {}
        for name in FIELDS:
            cell = ttk.Frame(self.form, style="Surface.TFrame")
            ttk.Label(cell, text=FIELD_LABELS[name], style="Field.TLabel").pack(anchor="w")
            ttk.Entry(cell, textvariable=self.field_vars[name]).pack(fill="x")
            self.field_cells[name] = cell

        code_header = ttk.Frame(self.detail, style="Surface.TFrame")
        code_header.grid(row=4, column=0, sticky="ew", pady=(14, 4))
        ttk.Label(code_header, text="BibTeX", style="Field.TLabel").pack(side="left")
        ttk.Button(code_header, text="Copy", style="Quiet.TButton", command=self.copy_bibtex).pack(
            side="right"
        )
        self.preview = tk.Text(self.detail, height=6, wrap="none", padx=12, pady=10)
        self.preview.configure(font=self.fonts["mono"])
        self.preview.grid(row=5, column=0, sticky="nsew")
        self.detail.rowconfigure(5, weight=1)

        actions = ttk.Frame(self.detail, style="Surface.TFrame")
        actions.grid(row=6, column=0, sticky="ew", pady=(14, 0))
        ttk.Button(actions, text="Save changes", style="Primary.TButton", command=self.save).pack(
            side="left"
        )
        ttk.Button(actions, text="Open PDF", command=self.open_pdf).pack(side="left", padx=(8, 0))
        ttk.Button(actions, text="Look up DOI", command=self.lookup_doi).pack(
            side="left", padx=(8, 0)
        )
        ttk.Button(actions, text="Delete", style="Danger.TButton", command=self.delete).pack(
            side="right"
        )
        return frame

    def _build_status_bar(self) -> None:
        bar = ttk.Frame(self, padding=(PAD, 8, PAD, 10))
        bar.pack(side="bottom", fill="x")
        ttk.Label(bar, textvariable=self.status, style="Muted.TLabel", anchor="w").pack(
            side="left", fill="x", expand=True
        )
        self.count_label = ttk.Label(bar, style="Muted.TLabel")
        self.count_label.pack(side="right")

    def _bind_shortcuts(self, root: tk.Tk) -> None:
        modifier = "Command" if sys.platform == "darwin" else "Control"
        root.bind(f"<{modifier}-o>", lambda _event: self.import_files())
        root.bind(f"<{modifier}-s>", lambda _event: self.save())
        root.bind(f"<{modifier}-f>", lambda _event: self.search_box.focus_set())
        root.bind(f"<{modifier}-e>", lambda _event: self.export_library())

    # -- appearance -------------------------------------------------------
    def apply_theme(self) -> None:
        palette = self.palette
        # The returned images back the checkbox style and must stay referenced.
        self._theme_images = theme.apply(self.winfo_toplevel(), palette, self.fonts)
        theme.style_text(self.citation, palette, palette.surface)
        theme.style_text(self.preview, palette, palette.code)
        theme.style_menu(self.export_menu, palette, self.fonts)
        self._marker = theme.bookmark_image(self, palette.review)
        self.theme_button.configure(text="Light mode" if palette.name == "dark" else "Dark mode")
        self.winfo_toplevel().configure(background=palette.background)
        self.refresh(keep_selection=True)

    def toggle_theme(self) -> None:
        self.palette = theme.LIGHT if self.palette.name == "dark" else theme.DARK
        self.apply_theme()
        self._save_prefs()

    def _save_prefs(self) -> None:
        self.prefs.update(theme=self.palette.name, online=self.online.get())
        settings.save(self.library.home, self.prefs)

    def _show_detail(self, visible: bool) -> None:
        if visible:
            self.detail_hint.place_forget()
            self.detail.pack(fill="both", expand=True)
        else:
            self.detail.pack_forget()
            self.detail_hint.place(relx=0.5, rely=0.45, anchor="center")

    def _show_empty_state(self, total: int, shown: int) -> None:
        if shown:
            self.empty.place_forget()
            return
        if total:
            self.empty_title.configure(text="No matches")
            self.empty_hint.configure(text=f"Nothing in the library matches “{self.search.get()}”.")
            self.empty_action.pack_forget()
        else:
            self.empty_title.configure(text="No references yet")
            self.empty_hint.configure(
                text="Add a PDF and RefKeeper reads its title page\nto fill in the reference."
            )
            self.empty_action.pack()
        self.empty.place(relx=0.5, rely=0.42, anchor="center")

    def _layout_form(self) -> None:
        """Show the fields that apply to the current type or hold a value."""
        relevant = set(ALWAYS_SHOWN) | set(FIELDS_BY_TYPE.get(self.entry_type.get(), ()))
        visible = [
            name for name in FIELDS if name in relevant or self.field_vars[name].get().strip()
        ]
        for cell in self.field_cells.values():
            cell.grid_forget()

        row = 0
        for name in (n for n in WIDE_FIELDS if n in visible):
            self.field_cells[name].grid(
                row=row, column=0, columnspan=FORM_COLUMNS, sticky="ew", pady=(8, 0)
            )
            row += 1
        for column, name in enumerate(n for n in NARROW_FIELDS if n in visible):
            self.field_cells[name].grid(
                row=row, column=column, sticky="ew", pady=(8, 0), padx=(0 if column == 0 else 8, 0)
            )
        row += 1
        for index, name in enumerate(n for n in HALF_FIELDS if n in visible):
            column = (index % 2) * 2
            self.field_cells[name].grid(
                row=row + index // 2,
                column=column,
                columnspan=2,
                sticky="ew",
                pady=(8, 0),
                padx=(0 if column == 0 else 8, 0),
            )

    # -- state ------------------------------------------------------------
    def _form_fields(self) -> dict[str, str]:
        return {name: variable.get().strip() for name, variable in self.field_vars.items()}

    def _selected(self) -> list[Entry]:
        entries = (self.library.get(int(item)) for item in self.table.selection())
        return [entry for entry in entries if entry]

    def _on_type_picked(self) -> None:
        by_label = {label: name for name, label in TYPE_LABELS.items()}
        self.entry_type.set(by_label[self.type_label.get()])
        self.type_box.selection_clear()

    def _on_type_changed(self) -> None:
        self.type_label.set(TYPE_LABELS.get(self.entry_type.get(), self.entry_type.get()))
        self._layout_form()
        self._update_previews()

    def _update_previews(self) -> None:
        if self.current_id is None:
            return
        fields = self._form_fields()
        self.citation.configure(state="normal")
        self.citation.delete("1.0", "end")
        for text, italic in format_citation(self.entry_type.get(), fields):
            self.citation.insert("end", text, ("italic",) if italic else ())
        self.citation.configure(state="disabled")
        self._fit_citation()

        self.preview.delete("1.0", "end")
        self.preview.insert("1.0", to_bibtex(self.key.get().strip(), self.entry_type.get(), fields))

    def _fit_citation(self) -> None:
        """Size the typeset reference to its wrapped text, within limits."""
        # Measured in pixels: wrapped lines carry extra spacing that a plain
        # line count would miss.
        counted = self.citation.count("1.0", "end", "update", "ypixels")
        pixels = counted[0] if isinstance(counted, tuple) else counted
        line_height = self.fonts["serif"].metrics("linespace")
        height = max(2, min(math.ceil(int(pixels or 0) / line_height), CITATION_MAX_LINES))
        if int(self.citation.cget("height")) != height:
            self.citation.configure(height=height)

    def refresh(self, select_key: str | None = None, keep_selection: bool = False) -> None:
        """Reload the list, optionally selecting the entry with ``select_key``."""
        selected = set(self.table.selection()) if keep_selection else set()
        self.table.delete(*self.table.get_children())
        entries = self.library.entries(self.search.get())
        for entry in entries:
            item = str(entry.id)
            values = (
                short_authors(entry.fields.get("author", "")),
                entry.fields.get("year", ""),
                entry.fields.get("title", ""),
                TYPE_LABELS.get(entry.entry_type, entry.entry_type),
            )
            image = self._marker if entry.needs_review and self._marker else ""
            self.table.insert("", "end", iid=item, values=values, image=image)
            if entry.key == select_key or item in selected:
                self.table.selection_add(item)
                self.table.see(item)

        total = len(entries) if not self.search.get() else len(self.library.entries())
        self._show_empty_state(total, len(entries))
        self._shown = len(entries)
        self._to_check = sum(entry.needs_review for entry in entries)
        self._update_count()

    def _update_count(self) -> None:
        summary = _plural(self._shown, "reference")
        if self._to_check:
            summary += f", {self._to_check} to check"
        selected = len(self.table.selection())
        if selected > 1:
            summary += f", {selected} selected"
        self.count_label.configure(text=summary)

    def _on_selection_changed(self) -> None:
        self._update_count()
        self._load_selection()

    def select_all(self) -> str:
        self.table.selection_set(self.table.get_children())
        return "break"  # keep the platform's own handling of the shortcut from running

    def _load_selection(self) -> None:
        selected = self._selected()
        if not selected:
            return
        entry = selected[0]
        self.current_id = entry.id
        self.key.set(entry.key)
        for name in FIELDS:
            self.field_vars[name].set(entry.fields.get(name, ""))
        self.entry_type.set(entry.entry_type)
        self._show_detail(True)

    # -- actions ----------------------------------------------------------
    def import_paths(self, paths: list[str]) -> None:
        added, problems, remarks, last_key = 0, [], [], None
        for number, path in enumerate(paths, start=1):
            name = os.path.basename(path)
            self.status.set(f"Reading {number} of {len(paths)}: {name}")
            self.update_idletasks()
            try:
                entry, message = self.library.import_pdf(path, online=self.online.get())
            except OSError as error:
                entry, message = None, str(error)
            if entry:
                added, last_key = added + 1, entry.key
                if message != "ok":
                    remarks.append(message)
            else:
                problems.append(f"{name}: {message}")
        self.refresh(last_key)
        self._load_selection()
        summary = f"Added {added} of {_plural(len(paths), 'PDF')}."
        if problems:
            summary += "  Skipped " + "; ".join(problems)
        elif len(paths) == 1 and remarks:
            summary += "  " + remarks[0].capitalize() + "."
        else:
            confirmed = sum("confirmed online" in remark for remark in remarks)
            if confirmed:
                summary += f"  {confirmed} confirmed online."
        self.status.set(summary[:240])

    def import_files(self) -> None:
        paths = filedialog.askopenfilenames(title="Add PDFs", filetypes=[("PDF", "*.pdf")])
        if paths:
            self.import_paths(list(paths))

    def import_folder(self) -> None:
        folder = filedialog.askdirectory(title="Add every PDF in a folder")
        if not folder:
            return
        paths = sorted(str(path) for path in Path(folder).rglob("*.pdf"))
        if paths:
            self.import_paths(paths)
        else:
            self.status.set("That folder contains no PDFs.")

    def save(self) -> None:
        if self.current_id is None:
            return
        key = sanitize_key(self.key.get())
        if not key:
            messagebox.showerror(APP_NAME, "Give the reference a citation key before saving.")
            return
        try:
            self.library.update(self.current_id, key, self.entry_type.get(), self._form_fields())
        except DuplicateKeyError:
            messagebox.showerror(
                APP_NAME, f"Another reference already uses the key “{key}”. Choose a different one."
            )
            return
        self.refresh(key)
        self.status.set(f"Saved {key}.")

    def regenerate_key(self) -> None:
        if self.current_id is not None:
            taken = self.library.keys(exclude_id=self.current_id)
            self.key.set(make_key(self._form_fields(), taken))

    def lookup_doi(self) -> None:
        doi = self.field_vars["doi"].get().strip()
        if self.current_id is None:
            return
        if not doi:
            messagebox.showinfo(APP_NAME, "Enter the DOI first, then look it up.")
            return
        found = crossref.lookup(doi)
        if not found:
            messagebox.showwarning(
                APP_NAME, "Crossref has no record for that DOI, or there is no connection."
            )
            return
        entry_type, fields = found
        for name, value in fields.items():
            self.field_vars[name].set(value)
        if entry_type:
            self.entry_type.set(entry_type)
        self.regenerate_key()
        self.status.set("Filled in from Crossref. Save changes to keep them.")

    def delete(self) -> None:
        selected = self._selected()
        if not selected:
            return
        what = "this reference" if len(selected) == 1 else f"these {len(selected)} references"
        if not messagebox.askyesno(APP_NAME, f"Delete {what} and the stored PDF?"):
            return
        for entry in selected:
            self.library.delete(entry.id)
        self.current_id = None
        self._show_detail(False)
        self.refresh()
        self.status.set(f"Deleted {_plural(len(selected), 'reference')}.")

    def copy_bibtex(self) -> None:
        selected = self._selected()
        if not selected:
            return
        self.clipboard_clear()
        self.clipboard_append(export_bibtex(selected))
        self.status.set(f"Copied BibTeX for {_plural(len(selected), 'reference')}.")

    def _fill_export_menu(self) -> None:
        """Rebuild the export menu so that it states how many references each choice covers."""
        selected, total = len(self.table.selection()), len(self.library.entries())
        self.export_menu.delete(0, "end")
        self.export_menu.add_command(
            label=f"Selected references ({selected})…",
            command=self.export_selected,
            state="normal" if selected else "disabled",
        )
        self.export_menu.add_command(
            label=f"Whole library ({total})…",
            command=self.export_library,
            state="normal" if total else "disabled",
        )

    def export_selected(self) -> None:
        self._export(self._selected(), "selection.bib")

    def export_library(self) -> None:
        self._export(self.library.entries(), "references.bib")

    def _export(self, entries: list[Entry], suggested_name: str) -> None:
        if not entries:
            self.status.set("There is nothing to export yet.")
            return
        target = filedialog.asksaveasfilename(
            title=f"Export {_plural(len(entries), 'reference')}",
            defaultextension=".bib",
            initialfile=suggested_name,
            filetypes=[("BibTeX", "*.bib")],
        )
        if target:
            self.write_bib(entries, Path(target))

    def write_bib(self, entries: list[Entry], target: Path) -> None:
        target.write_text(export_bibtex(entries), encoding="utf-8")
        self.status.set(f"Exported {_plural(len(entries), 'reference')} to {target}.")

    def open_summary(self) -> None:
        """Open the AI summary window for the selection, or for the whole library."""
        from refkeeper.summary_window import SummaryWindow

        if not self.library.entries():
            self.status.set("Add some PDFs first; the summary is written from your library.")
            return
        SummaryWindow(self, self._selected())

    def open_pdf(self) -> None:
        selected = self._selected()
        path = self.library.pdf_path(selected[0]) if selected else None
        if not path:
            return
        try:
            open_with_default_app(path)
        except OSError as error:
            messagebox.showerror(APP_NAME, f"The PDF could not be opened: {error}")


def _set_icon(root: tk.Tk) -> None:
    try:
        data = resources.files("refkeeper").joinpath("assets/icon.png").read_bytes()
        root.iconphoto(True, tk.PhotoImage(data=data))
    except (OSError, tk.TclError):
        pass  # a missing icon must never stop the application


def create_app(library: Library | None = None) -> tuple[tk.Tk, App]:
    """Build the main window without entering the event loop."""
    root = tk.Tk()
    root.title(f"{APP_NAME} {__version__}")
    root.geometry("1280x820")
    root.minsize(1000, 640)
    _set_icon(root)
    app = App(root, library or Library())
    app.pack(fill="both", expand=True)
    return root, app


def run() -> None:
    root, _app = create_app()
    root.mainloop()
