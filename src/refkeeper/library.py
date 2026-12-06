"""Persistent library: an SQLite index plus a folder of PDFs named by key."""

from __future__ import annotations

import datetime
import hashlib
import json
import os
import shutil
import sqlite3
from collections.abc import Iterable
from pathlib import Path

from refkeeper.bibtex import make_key, to_bibtex
from refkeeper.extractor import extract
from refkeeper.fulltext import read_full_text
from refkeeper.models import Entry

_SCHEMA = """
CREATE TABLE IF NOT EXISTS entries (
    id      INTEGER PRIMARY KEY,
    key     TEXT UNIQUE NOT NULL,
    type    TEXT NOT NULL,
    fields  TEXT NOT NULL,
    pdf     TEXT,
    sha1    TEXT,
    added   TEXT,
    review  INTEGER DEFAULT 0
)
"""
# Extracted document text, cached because reading a long PDF takes seconds.
_TEXT_SCHEMA = """
CREATE TABLE IF NOT EXISTS texts (
    entry_id  INTEGER PRIMARY KEY,
    text      TEXT NOT NULL
)
"""


class DuplicateKeyError(ValueError):
    """Raised when an entry would get a key that another entry already has."""


def default_home() -> Path:
    """Library folder: ``$REFKEEPER_HOME`` if set, otherwise ``~/RefKeeper``."""
    return Path(os.environ.get("REFKEEPER_HOME") or Path.home() / "RefKeeper")


class Library:
    """A reference library stored under one folder."""

    def __init__(self, home: str | Path | None = None) -> None:
        self.home = Path(home) if home else default_home()
        self.pdf_dir = self.home / "pdfs"
        self.pdf_dir.mkdir(parents=True, exist_ok=True)
        self._db = sqlite3.connect(str(self.home / "library.db"))
        self._db.execute(_SCHEMA)
        self._db.execute(_TEXT_SCHEMA)
        self._db.commit()

    def close(self) -> None:
        self._db.close()

    # -- queries ----------------------------------------------------------
    @staticmethod
    def _row_to_entry(row: tuple) -> Entry:
        entry_id, key, entry_type, fields_json, pdf_name, review = row
        return Entry(
            entry_id, key, entry_type, json.loads(fields_json), pdf_name or "", bool(review)
        )

    def entries(self, query: str = "") -> list[Entry]:
        """Return entries whose text contains every word of ``query``."""
        rows = self._db.execute(
            "SELECT id, key, type, fields, pdf, review FROM entries ORDER BY key"
        ).fetchall()
        words = query.lower().split()
        result = []
        for row in rows:
            entry = self._row_to_entry(row)
            haystack = " ".join([entry.key, entry.entry_type, *entry.fields.values()]).lower()
            if all(word in haystack for word in words):
                result.append(entry)
        return result

    def get(self, entry_id: int) -> Entry | None:
        row = self._db.execute(
            "SELECT id, key, type, fields, pdf, review FROM entries WHERE id = ?", (entry_id,)
        ).fetchone()
        return self._row_to_entry(row) if row else None

    def keys(self, exclude_id: int | None = None) -> set[str]:
        rows = self._db.execute("SELECT key FROM entries WHERE id IS NOT ?", (exclude_id,))
        return {row[0] for row in rows}

    def pdf_path(self, entry: Entry) -> Path | None:
        path = self.pdf_dir / entry.pdf_name if entry.pdf_name else None
        return path if path and path.exists() else None

    def full_text(self, entry: Entry) -> str:
        """Text of the stored PDF, extracted on first use. ``""`` for scans."""
        row = self._db.execute("SELECT text FROM texts WHERE entry_id = ?", (entry.id,)).fetchone()
        if row:
            return row[0]
        path = self.pdf_path(entry)
        text = read_full_text(path) if path else ""
        self._db.execute("INSERT OR REPLACE INTO texts VALUES (?, ?)", (entry.id, text))
        self._db.commit()
        return text

    # -- changes ----------------------------------------------------------
    def import_pdf(self, source: str | Path, online: bool = False) -> tuple[Entry | None, str]:
        """Add a PDF. Returns ``(entry, message)``; entry is None for a duplicate."""
        source = Path(source)
        digest = hashlib.sha1(source.read_bytes()).hexdigest()
        existing = self._db.execute("SELECT key FROM entries WHERE sha1 = ?", (digest,)).fetchone()
        if existing:
            return None, f"already in library as '{existing[0]}'"

        result = extract(source, online=online)
        key = make_key(result.fields, self.keys())
        pdf_name = f"{key}.pdf"
        shutil.copy2(source, self.pdf_dir / pdf_name)
        cursor = self._db.execute(
            "INSERT INTO entries (key, type, fields, pdf, sha1, added, review) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                key,
                result.entry_type,
                json.dumps(result.fields),
                pdf_name,
                digest,
                datetime.datetime.now().isoformat(timespec="seconds"),
                int(result.needs_review),
            ),
        )
        self._db.commit()
        entry = Entry(
            cursor.lastrowid, key, result.entry_type, result.fields, pdf_name, result.needs_review
        )
        return entry, "; ".join(result.notes) or "ok"

    def update(self, entry_id: int, key: str, entry_type: str, fields: dict[str, str]) -> None:
        """Save edits. Renames the stored PDF if the key changed."""
        current = self.get(entry_id)
        if current is None:
            raise KeyError(entry_id)
        if key in self.keys(exclude_id=entry_id):
            raise DuplicateKeyError(f"key '{key}' already exists")
        pdf_name = current.pdf_name
        old_path = self.pdf_path(current)
        if key != current.key and old_path:
            pdf_name = f"{key}.pdf"
            old_path.rename(self.pdf_dir / pdf_name)
        self._db.execute(
            "UPDATE entries SET key = ?, type = ?, fields = ?, pdf = ?, review = 0 WHERE id = ?",
            (key, entry_type, json.dumps(fields), pdf_name, entry_id),
        )
        self._db.commit()

    def delete(self, entry_id: int) -> None:
        """Remove an entry and its stored PDF."""
        entry = self.get(entry_id)
        if entry is None:
            return
        path = self.pdf_path(entry)
        if path:
            path.unlink()
        self._db.execute("DELETE FROM entries WHERE id = ?", (entry_id,))
        self._db.execute("DELETE FROM texts WHERE entry_id = ?", (entry_id,))
        self._db.commit()


def export_bibtex(entries: Iterable[Entry]) -> str:
    """Serialise entries as the contents of a ``.bib`` file."""
    blocks = [to_bibtex(entry.key, entry.entry_type, entry.fields) for entry in entries]
    return "\n\n".join(blocks) + "\n"
