<p align="center">
  <img src="docs/logo.png" width="112" alt="RefKeeper logo">
</p>

<h1 align="center">RefKeeper</h1>

<p align="center">
  A small, offline reference manager. Drop in a PDF, get a typed BibTeX entry.
</p>

<p align="center">
  <a href="https://github.com/milin333martin/RefKeeper/actions/workflows/ci.yml"><img src="https://github.com/milin333martin/RefKeeper/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="https://github.com/milin333martin/RefKeeper/releases/latest"><img src="https://img.shields.io/github/v/release/milin333martin/RefKeeper" alt="Latest release"></a>
  <img src="https://img.shields.io/badge/python-3.10%2B-blue" alt="Python 3.10+">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-green" alt="MIT license"></a>
</p>

![RefKeeper main window](docs/screenshot.png)

<details>
<summary>Dark mode</summary>

![RefKeeper in dark mode](docs/screenshot-dark.png)

</details>

RefKeeper does one part of what Zotero and Mendeley do: it keeps your PDFs in one
folder and maintains the `.bib` file that goes with them. It is a single window,
needs no account, and works without a network connection.

## Features

- **Import** one PDF or a whole folder. Each file is copied into the library and
  renamed to its citation key.
- **Metadata extraction** of author, title, year, journal or proceedings,
  publisher, volume, number, pages and DOI, plus school or institution for
  theses and reports.
- **Type detection**: `article`, `inproceedings`, `techreport`, `phdthesis`,
  `mastersthesis`, `book` or `misc`.
- **Citation keys** such as `shannon1948mathematical`, de-duplicated
  automatically and editable.
- **Old papers**: scanned PDFs without a text layer are read with OCR when
  Tesseract is installed.
- **Optional DOI confirmation** against Crossref. It can be switched off, and a
  DOI whose online title does not match the PDF is ignored.
- **Editor** that shows each reference typeset as it will read in a
  bibliography, next to its BibTeX, and offers only the fields that apply to the
  entry type.
- **Export what you need**: select references and export just those to a `.bib`
  file, or export the whole library.
- **AI summaries (optional)**: ask what your papers say about a topic and get a
  short literature summary with `\cite{}` commands pointing at your own
  references. Uses your OpenAI API key or a local model.
- **Search**, copy to clipboard, light and dark mode.
- **Honest about uncertainty**: references the engine is unsure of carry an
  amber ribbon until you have checked and saved them.

## Install

### Download

Get the file for your system from the
[latest release](https://github.com/milin333martin/RefKeeper/releases/latest).

| System | File | How to start |
| --- | --- | --- |
| Windows 10/11 | `RefKeeper-x.y.z-windows-x64.zip` | Unzip, run `RefKeeper.exe` |
| macOS, Apple silicon | `RefKeeper-x.y.z-macos-arm64.zip` | Unzip, move `RefKeeper.app` to Applications |
| macOS, Intel | `RefKeeper-x.y.z-macos-x64.zip` | Unzip, move `RefKeeper.app` to Applications |
| Linux x86-64 | `RefKeeper-x.y.z-linux-x64.tar.gz` | `tar xzf`, then `./RefKeeper` |

The downloads are not code-signed, so the first start needs one extra step:

- **Windows** shows "Windows protected your PC". Choose *More info*, then
  *Run anyway*.
- **macOS** refuses to open the app. Open *System Settings > Privacy & Security*
  and choose *Open Anyway*, or run
  `xattr -dr com.apple.quarantine /Applications/RefKeeper.app`.

### With pip (any platform)

```bash
pip install "refkeeper @ git+https://github.com/milin333martin/RefKeeper.git"
refkeeper
```

On Linux the Tk toolkit is a separate system package: `sudo apt install python3-tk`.

### OCR for scanned papers (optional)

Install [Tesseract](https://tesseract-ocr.github.io/tessdoc/Installation.html).
The downloadable builds already contain the Python side of the OCR support; with
pip, install `refkeeper[ocr]`. Without Tesseract, scanned PDFs are still stored,
with the file name as title and a review flag.

## Usage

1. **Add PDFs…** or **Add folder…**.
2. Select a reference to see its fields and BibTeX. Fix anything that is wrong
   and press **Save changes**. An amber ribbon marks the references worth
   checking.
3. **Copy** the BibTeX of the selected references, or use **Export .bib** to
   write a file with either the selected references or the whole library.
   Select several with Shift-click or Ctrl/Cmd-click; Ctrl/Cmd + A selects all.

Double-click a reference to open its PDF.

| Shortcut (Ctrl, or Cmd on macOS) | Action |
| --- | --- |
| O | Add PDFs |
| S | Save changes |
| F | Search |
| E | Export library |
| A | Select all references |

The library lives in `~/RefKeeper`
(`library.db` and a `pdfs` folder); set `REFKEEPER_HOME` to move it.

### AI summaries

**Write summary…** opens a window where you describe a topic, for example
"effect of boundary layers on detonation quenching". RefKeeper searches the
full text of your papers for the passages that bear on it, sends those passages
to a language model, and shows a summary in which every statement carries a
`\cite{key}` to one of your references. **Export cited .bib…** then writes a
`.bib` file with exactly the papers the summary cites.

#### Getting an API key

The key comes from OpenAI's developer site, not from the ChatGPT app. ChatGPT's
own settings page has no API keys.

1. Go to [platform.openai.com/api-keys](https://platform.openai.com/api-keys)
   and sign in. A ChatGPT login works. On a first visit you may be asked to
   create an organization; any name will do.
2. Choose **Create new secret key**, name it, and copy the key straight away.
   OpenAI shows the full key only once.
3. In RefKeeper open **Write summary… → AI settings…**, paste the key, press
   **Load list** and pick a model, then **Save**. Load list also confirms that
   the key works.

The key is kept in your RefKeeper folder (`~/RefKeeper/api_key`) in a file only
your user account can read. The `OPENAI_API_KEY` environment variable also
works. Never put the key in a repository or share it.

#### Paying for it

API use is billed separately from ChatGPT. **A ChatGPT subscription does not by
itself pay for API requests.**

- With ChatGPT Free or Plus, add credit under
  [Billing](https://platform.openai.com/settings/organization/billing) on the
  developer site. A summary sends about 12,000 tokens, so a small amount lasts
  a long time; the exact cost depends on the model.
- Some subscriptions include monthly API credit that has to be claimed before
  it can be used. See OpenAI's page on
  [API credits for ChatGPT subscribers](https://developers.openai.com/api/docs/guides/chatgpt-api-credits)
  for which plans qualify and how to claim it.
- You can set a spending limit on the key in the developer site.

#### Using a local model instead

Any service that implements the OpenAI chat interface can be used, which makes
the feature free and keeps your papers on your machine. With
[Ollama](https://ollama.com), for example:

1. Install Ollama and download a model with `ollama pull <model name>`.
2. In **AI settings…** set the service address to `http://localhost:11434/v1`
   and leave the key empty.
3. Press **Load list**, pick the model, and **Save**.

Expect weaker summaries than from a large hosted model, and slower ones on a
laptop.

#### If something goes wrong

RefKeeper shows the service's answer in the summary window.

| Message | Meaning | What to do |
| --- | --- | --- |
| The API key was rejected | The key is mistyped, deleted, or from another service | Create a new key and paste it into AI settings |
| Rate limit reached or no credit left on the account | The key is valid but the account has no API credit | Add or claim credit under Billing, wait a minute, try again |
| The model or address was not found | The model name does not exist for this account | Press **Load list** and pick a model from the list |
| Could not reach … | No connection, or a local server that is not running | Check the network, or start the local server |
| No passage in these papers mentions this topic | The search found nothing to send | Reword the topic, or check that the papers are not scans |

#### Things to know before relying on it

- **It is not offline.** Passages from your papers (about 12,000 tokens per
  summary) are sent to the service you configured, and the window names that
  service. Everything else in RefKeeper stays on your computer.
- **It can be wrong.** The model is told to use only the supplied passages and
  to cite each claim, and RefKeeper flags citation keys that are not in your
  library, but a summary can still misread a paper or miss one. Treat it as a
  first draft and check it against the papers.
- **Scanned papers are skipped** because they have no searchable text; the
  window says how many.

### Command line

```bash
refkeeper extract paper.pdf            # print BibTeX, store nothing
refkeeper add *.pdf --online           # import, confirming via Crossref
refkeeper export -o references.bib     # write the whole library
refkeeper summarize "boundary layer effects on quenching" -o summary.tex
```

## How it works

RefKeeper does not ship a language model. A model capable of reading title
pages would add gigabytes to a program whose point is to be small. The engine is
a set of layout and text rules, each of which can be read and tested:

1. **Text with font sizes** is read from the first pages
   ([`pdftext.py`](src/refkeeper/pdftext.py)). Scans go through OCR, where line
   height stands in for font size.
2. **The title** is the largest-font line near the top that is not a running
   head, joined with the lines that continue it. **Authors** are the name-shaped
   lines that follow ([`metadata.py`](src/refkeeper/metadata.py),
   [`names.py`](src/refkeeper/names.py)).
3. **The year** comes from a copyright or publication statement, else the
   journal header, else the latest year on the first page. Download stamps are
   ignored, which matters for old papers obtained from archives.
4. **The entry type** is decided by weighted cues, such as "submitted in partial
   fulfillment" or "Proceedings of", adjusted for document length
   ([`classifier.py`](src/refkeeper/classifier.py)).
5. If a DOI is present and online confirmation is enabled, the Crossref record
   replaces the guess, provided its title agrees with the one on the page.
6. For an AI summary, the stored PDFs are split into passages, ranked against
   the topic on your computer ([`search.py`](src/refkeeper/search.py)), and
   only the best passages go to the model
   ([`summarize.py`](src/refkeeper/summarize.py)).

## Limitations

- The rules were tuned on common English-language layouts. Unusual title pages,
  two-column mastheads and non-Latin scripts will produce more mistakes.
- A journal name is found only if it appears in the first page's header or
  footer.
- `book` and `incollection` detection is weak; expect to set those by hand.
- OCR quality bounds everything for scanned documents.

Reports of wrong extractions are welcome. There is an
[issue form](https://github.com/milin333martin/RefKeeper/issues/new/choose) for them.

## Development

```bash
git clone https://github.com/milin333martin/RefKeeper.git
cd RefKeeper
pip install -e ".[dev,ocr]"
pytest
```

Building the standalone application for the current platform:

```bash
pip install ".[build,ocr]"
pyinstaller --noconfirm packaging/refkeeper.spec
```

See [CONTRIBUTING.md](CONTRIBUTING.md) for the layout of the extraction rules
and the release procedure.

## License

[MIT](LICENSE)
