"""Windows for the AI summary: the summary itself and the connection settings."""

from __future__ import annotations

import queue
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from urllib.parse import urlparse

from refkeeper import settings, theme
from refkeeper.library import Library, export_bibtex
from refkeeper.llm import ChatClient, LLMError
from refkeeper.models import Entry
from refkeeper.summarize import LENGTHS, Summary, summarize

PAD = 20
POLL_MILLISECONDS = 120


def _plural(count: int, noun: str) -> str:
    return f"{count} {noun}" + ("" if count == 1 else "s")


def make_client(home: Path, prefs: dict[str, object]) -> ChatClient:
    return ChatClient(
        api_key=settings.load_api_key(home),
        model=str(prefs["ai_model"]),
        base_url=str(prefs["ai_base_url"]),
    )


class AISettingsDialog(tk.Toplevel):
    """Where the model runs, which model, and the key for it."""

    def __init__(self, parent: tk.Misc, home: Path, prefs: dict[str, object], palette) -> None:
        super().__init__(parent)
        self.title("AI settings")
        self.configure(background=palette.surface, padx=PAD, pady=PAD)
        self.resizable(False, False)
        self.transient(parent)
        self.home, self.prefs = home, prefs
        self.saved = False

        self.key = tk.StringVar(value=settings.load_api_key(home))
        self.model = tk.StringVar(value=str(prefs["ai_model"]))
        self.base_url = tk.StringVar(value=str(prefs["ai_base_url"]))
        self.note = tk.StringVar(
            value="The key is stored on this computer only, in your RefKeeper folder."
        )

        ttk.Label(self, text="API key", style="Field.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Entry(self, textvariable=self.key, show="•", width=52).grid(
            row=1, column=0, columnspan=2, sticky="ew"
        )
        ttk.Label(self, text="Model", style="Field.TLabel").grid(
            row=2, column=0, sticky="w", pady=(12, 0)
        )
        self.model_box = ttk.Combobox(self, textvariable=self.model)
        self.model_box.grid(row=3, column=0, sticky="ew")
        ttk.Button(self, text="Load list", command=self.load_models).grid(
            row=3, column=1, padx=(8, 0)
        )
        ttk.Label(self, text="Service address", style="Field.TLabel").grid(
            row=4, column=0, sticky="w", pady=(12, 0)
        )
        ttk.Entry(self, textvariable=self.base_url).grid(row=5, column=0, columnspan=2, sticky="ew")
        ttk.Label(self, textvariable=self.note, style="Hint.TLabel", wraplength=430).grid(
            row=6, column=0, columnspan=2, sticky="w", pady=(12, 0)
        )
        buttons = ttk.Frame(self, style="Surface.TFrame")
        buttons.grid(row=7, column=0, columnspan=2, sticky="e", pady=(16, 0))
        ttk.Button(buttons, text="Cancel", command=self.destroy).pack(side="left")
        ttk.Button(buttons, text="Save", style="Primary.TButton", command=self.save).pack(
            side="left", padx=(8, 0)
        )
        self.columnconfigure(0, weight=1)

    def _client(self) -> ChatClient:
        return ChatClient(self.key.get().strip(), self.model.get().strip(), self.base_url.get())

    def load_models(self) -> None:
        """Fill the model list from the service; doubles as a connection test."""
        self.note.set("Contacting the service…")
        self.update_idletasks()
        try:
            names = self._client().list_models()
        except LLMError as error:
            self.note.set(str(error))
            return
        self.model_box.configure(values=names)
        self.note.set(
            f"Connected. {_plural(len(names), 'model')} available; pick one from the list."
        )

    def save(self) -> None:
        if not self.model.get().strip():
            self.note.set("Enter a model name.")
            return
        self.prefs["ai_model"] = self.model.get().strip()
        self.prefs["ai_base_url"] = self.base_url.get().strip().rstrip("/")
        settings.save(self.home, self.prefs)
        settings.save_api_key(self.home, self.key.get())
        self.saved = True
        self.destroy()


class SummaryWindow(tk.Toplevel):
    """Ask for a topic, show the cited summary the model writes."""

    def __init__(self, app, selected: list[Entry]) -> None:
        super().__init__(app)
        self.app = app
        self.library: Library = app.library
        self.palette = app.palette
        self.title("Write a summary")
        self.geometry("860x720")
        self.minsize(640, 520)
        self.configure(background=self.palette.background)

        self._selected_ids = [entry.id for entry in selected]
        self._all_ids = [entry.id for entry in self.library.entries()]
        self._queue: queue.Queue = queue.Queue()
        self._busy = False
        self.summary: Summary | None = None

        scopes = [f"Whole library ({len(self._all_ids)})"]
        if len(selected) > 1:
            scopes.insert(0, f"Selected references ({len(selected)})")
        self.scope = tk.StringVar(value=scopes[0])
        self.length = tk.StringVar(value="Medium")
        self.status = tk.StringVar()
        self.notice = tk.StringVar()

        frame = ttk.Frame(self, style="Surface.TFrame", padding=PAD)
        frame.pack(fill="both", expand=True, padx=PAD, pady=PAD)
        frame.columnconfigure(0, weight=1)
        frame.rowconfigure(4, weight=1)

        ttk.Label(frame, text="What should the summary be about?", style="Field.TLabel").grid(
            row=0, column=0, sticky="w"
        )
        self.topic = tk.Text(frame, height=3, wrap="word", padx=8, pady=6)
        self.topic.configure(font=app.fonts["ui"])
        self.topic.grid(row=1, column=0, sticky="ew", pady=(2, 10))

        options = ttk.Frame(frame, style="Surface.TFrame")
        options.grid(row=2, column=0, sticky="ew")
        ttk.Label(options, text="Papers", style="Field.TLabel").pack(side="left")
        ttk.Combobox(
            options, textvariable=self.scope, values=scopes, state="readonly", width=26
        ).pack(side="left", padx=(6, 16))
        ttk.Label(options, text="Length", style="Field.TLabel").pack(side="left")
        ttk.Combobox(
            options, textvariable=self.length, values=list(LENGTHS), state="readonly", width=9
        ).pack(side="left", padx=(6, 0))
        self.write_button = ttk.Button(
            options, text="Write summary", style="Primary.TButton", command=self.start
        )
        self.write_button.pack(side="right")
        ttk.Button(options, text="AI settings…", command=self.open_settings).pack(
            side="right", padx=(0, 8)
        )

        ttk.Label(frame, textvariable=self.notice, style="Hint.TLabel", wraplength=780).grid(
            row=3, column=0, sticky="w", pady=(10, 6)
        )

        output = ttk.Frame(frame, style="Surface.TFrame")
        output.grid(row=4, column=0, sticky="nsew")
        self.output = tk.Text(output, wrap="word", padx=14, pady=12, spacing2=3, spacing3=8)
        self.output.configure(font=app.fonts["serif"], state="disabled")
        scrollbar = ttk.Scrollbar(output, command=self.output.yview)
        self.output.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        self.output.pack(fill="both", expand=True)

        actions = ttk.Frame(frame, style="Surface.TFrame")
        actions.grid(row=5, column=0, sticky="ew", pady=(12, 0))
        self.result_buttons = [
            ttk.Button(actions, text="Copy", command=self.copy),
            ttk.Button(actions, text="Save as…", command=self.save),
            ttk.Button(actions, text="Export cited .bib…", command=self.export_cited),
        ]
        for index, button in enumerate(self.result_buttons):
            button.pack(side="left", padx=(0 if index == 0 else 8, 0))
            button.state(["disabled"])
        ttk.Label(actions, textvariable=self.status, style="Hint.TLabel").pack(side="right")

        theme.style_text(self.topic, self.palette, self.palette.code)
        theme.style_text(self.output, self.palette, self.palette.code)
        self._update_notice()
        self.topic.focus_set()

    # -- helpers ----------------------------------------------------------
    def _update_notice(self) -> None:
        host = urlparse(str(self.app.prefs["ai_base_url"])).hostname or "the model service"
        self.notice.set(
            f"Passages from your papers are sent to {host} ({self.app.prefs['ai_model']}). "
            "Check the summary against the papers before you use it."
        )

    def _show(self, text: str) -> None:
        self.output.configure(state="normal")
        self.output.delete("1.0", "end")
        self.output.insert("1.0", text)
        self.output.configure(state="disabled")

    def open_settings(self) -> None:
        dialog = AISettingsDialog(self, self.library.home, self.app.prefs, self.palette)
        self.wait_window(dialog)
        self._update_notice()

    # -- running ----------------------------------------------------------
    def start(self) -> None:
        topic = " ".join(self.topic.get("1.0", "end").split())
        if self._busy:
            return
        if not topic:
            self.status.set("Type a topic first.")
            return
        client = make_client(self.library.home, self.app.prefs)
        is_openai = "openai.com" in client.base_url
        if is_openai and not client.api_key:
            self.status.set("Add your OpenAI API key in AI settings first.")
            return
        ids = self._selected_ids if self.scope.get().startswith("Selected") else self._all_ids
        if not ids:
            self.status.set("The library is empty. Add some PDFs first.")
            return

        self._busy = True
        self.write_button.state(["disabled"])
        for button in self.result_buttons:
            button.state(["disabled"])
        self.status.set("Starting…")
        worker = threading.Thread(
            target=self._work,
            args=(self.library.home, ids, topic, client, self.length.get()),
            daemon=True,
        )
        worker.start()
        self.after(POLL_MILLISECONDS, self._poll)

    def _work(
        self, home: Path, ids: list[int], topic: str, client: ChatClient, length: str
    ) -> None:
        """Runs off the interface thread; talks back only through the queue."""
        library = Library(home)  # SQLite connections cannot be shared across threads
        try:
            entries = [entry for entry in map(library.get, ids) if entry]
            result = summarize(
                library,
                entries,
                topic,
                client,
                length,
                progress=lambda message: self._queue.put(("progress", message)),
            )
            self._queue.put(("done", result))
        except LLMError as error:
            self._queue.put(("error", str(error)))
        except Exception as error:  # never leave the window stuck on "working"
            self._queue.put(("error", f"Something went wrong: {error}"))
        finally:
            library.close()

    def _poll(self) -> None:
        if not self.winfo_exists():
            return
        try:
            while True:
                kind, value = self._queue.get_nowait()
                if kind == "progress":
                    self.status.set(f"{value}…")
                elif kind == "error":
                    self._finish()
                    self.status.set("")
                    self._show(value)
                else:
                    self._finish()
                    self._show_summary(value)
        except queue.Empty:
            pass
        if self._busy:
            self.after(POLL_MILLISECONDS, self._poll)

    def _finish(self) -> None:
        self._busy = False
        self.write_button.state(["!disabled"])

    def _show_summary(self, summary: Summary) -> None:
        self.summary = summary
        text = summary.text
        if summary.unknown:
            text += (
                "\n\nNote: the model used citation keys that are not in your library "
                f"({', '.join(summary.unknown)}). Check the sentences that carry them."
            )
        self._show(text)
        for button in self.result_buttons:
            button.state(["!disabled"])
        status = (
            f"Cites {len(summary.cited)} of {_plural(len(summary.consulted), 'paper')} consulted."
        )
        if summary.unreadable:
            status += f" {_plural(len(summary.unreadable), 'scanned paper')} skipped."
        self.status.set(status)

    # -- results ----------------------------------------------------------
    def copy(self) -> None:
        if self.summary:
            self.clipboard_clear()
            self.clipboard_append(self.summary.text)
            self.status.set("Copied the summary.")

    def save(self) -> None:
        if not self.summary:
            return
        target = filedialog.asksaveasfilename(
            parent=self,
            title="Save summary",
            defaultextension=".tex",
            initialfile="summary.tex",
            filetypes=[("LaTeX", "*.tex"), ("Text", "*.txt")],
        )
        if target:
            Path(target).write_text(self.summary.text + "\n", encoding="utf-8")
            self.status.set(f"Saved to {target}.")

    def export_cited(self) -> None:
        """Write a .bib file holding exactly the papers the summary cites."""
        if not self.summary:
            return
        by_key = {entry.key: entry for entry in self.library.entries()}
        entries = [by_key[key] for key in self.summary.cited if key in by_key]
        if not entries:
            messagebox.showinfo("RefKeeper", "The summary does not cite any paper.", parent=self)
            return
        target = filedialog.asksaveasfilename(
            parent=self,
            title="Export cited references",
            defaultextension=".bib",
            initialfile="summary.bib",
            filetypes=[("BibTeX", "*.bib")],
        )
        if target:
            Path(target).write_text(export_bibtex(entries), encoding="utf-8")
            self.status.set(f"Exported {_plural(len(entries), 'reference')} to {target}.")
