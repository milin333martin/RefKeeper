# Contributing

## Setup

```bash
git clone https://github.com/milin333martin/RefKeeper.git
cd RefKeeper
python -m venv .venv && source .venv/bin/activate    # Windows: .venv\Scripts\activate
pip install -e ".[dev,ocr]"
```

## Before opening a pull request

```bash
ruff check . && ruff format .
pytest
```

## Improving extraction

Most contributions will be extraction fixes. The rules live in three places:

| File | Responsibility |
| --- | --- |
| `src/refkeeper/metadata.py` | finding each field in title-page text |
| `src/refkeeper/names.py` | recognising and normalising author names |
| `src/refkeeper/classifier.py` | cue patterns and weights per entry type |

The interface lives in `gui.py` (layout and behaviour), `theme.py` (colours,
fonts, widget styles) and `citation.py` (the typeset preview).

The AI summary is split the same way: `fulltext.py` and `search.py` choose the
passages, `summarize.py` builds the prompt, `llm.py` talks to the service. Its
tests run against a local stand-in server (`FakeModelServer` in
`tests/conftest.py`), so no API key is needed to run them.

A fix should come with a test that reproduces the problem. Published PDFs are
copyrighted, so do not add them to the repository: describe the title page as a
list of `(font size, text)` lines in `tests/conftest.py`, as the existing
samples do, or test the rule directly with a few `TextLine` values.

When a rule is ambiguous, prefer leaving a field empty over guessing. Empty
fields are visible to the user; wrong ones end up in bibliographies.

## Releasing

1. Update `__version__` in `src/refkeeper/__init__.py` and `CHANGELOG.md`.
2. Commit, then tag: `git tag v0.2.0 && git push origin main --tags`.
3. The Release workflow builds the installers and publishes the GitHub Release.
