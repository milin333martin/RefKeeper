"""Command-line entry point. Without a subcommand the GUI is started."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from refkeeper import __version__


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="refkeeper", description="Offline reference manager: PDFs in, BibTeX out."
    )
    parser.add_argument("--version", action="version", version=f"RefKeeper {__version__}")
    commands = parser.add_subparsers(dest="command")

    commands.add_parser("gui", help="open the application window (default)")

    extract = commands.add_parser("extract", help="print BibTeX for PDFs without storing them")
    extract.add_argument("pdf", nargs="+", type=Path)
    extract.add_argument("--online", action="store_true", help="confirm metadata via Crossref")

    add = commands.add_parser("add", help="import PDFs into the library")
    add.add_argument("pdf", nargs="+", type=Path)
    add.add_argument("--online", action="store_true", help="confirm metadata via Crossref")

    export = commands.add_parser("export", help="write the library as BibTeX")
    export.add_argument("-o", "--output", type=Path, help="output file (default: stdout)")

    summary = commands.add_parser(
        "summarize", help="write a cited summary of what the library says about a topic"
    )
    summary.add_argument("topic")
    summary.add_argument("--length", choices=["Short", "Medium", "Long"], default="Medium")
    summary.add_argument("-o", "--output", type=Path, help="output file (default: stdout)")

    commands.add_parser("selfcheck", help="open and close the window once (used by release builds)")
    return parser


def _cmd_extract(args: argparse.Namespace) -> int:
    from refkeeper.bibtex import make_key, to_bibtex
    from refkeeper.extractor import extract

    for pdf in args.pdf:
        result = extract(pdf, online=args.online)
        print(to_bibtex(make_key(result.fields), result.entry_type, result.fields))
        for note in result.notes:
            print(f"% {note}")
        print()
    return 0


def _cmd_add(args: argparse.Namespace) -> int:
    from refkeeper.library import Library

    library = Library()
    for pdf in args.pdf:
        entry, message = library.import_pdf(pdf, online=args.online)
        label = entry.key if entry else "skipped"
        print(f"{pdf.name}: {label} ({message})")
    return 0


def _cmd_export(args: argparse.Namespace) -> int:
    from refkeeper.library import Library, export_bibtex

    text = export_bibtex(Library().entries())
    if args.output:
        args.output.write_text(text, encoding="utf-8")
    else:
        sys.stdout.write(text)
    return 0


def _cmd_summarize(args: argparse.Namespace) -> int:
    from refkeeper import settings
    from refkeeper.library import Library
    from refkeeper.llm import ChatClient, LLMError
    from refkeeper.summarize import summarize

    library = Library()
    prefs = settings.load(library.home)
    client = ChatClient(
        settings.load_api_key(library.home), str(prefs["ai_model"]), str(prefs["ai_base_url"])
    )
    try:
        result = summarize(
            library,
            library.entries(),
            args.topic,
            client,
            args.length,
            progress=lambda message: print(f"{message}…", file=sys.stderr),
        )
    except LLMError as error:
        print(error, file=sys.stderr)
        return 1
    if args.output:
        args.output.write_text(result.text + "\n", encoding="utf-8")
    else:
        print(result.text)
    return 0


def _cmd_selfcheck(_args: argparse.Namespace) -> int:
    """Verify that the GUI toolkit and bundled data work in this build."""
    import tempfile

    from refkeeper.gui import create_app
    from refkeeper.library import Library
    from refkeeper.net import bundled_ca_context

    bundled_ca_context()  # fails if the certificate bundle was not packaged
    with tempfile.TemporaryDirectory() as home:
        library = Library(home)
        root, _app = create_app(library)
        root.update()
        root.destroy()
        library.close()
    print("selfcheck ok")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    if args.command == "extract":
        return _cmd_extract(args)
    if args.command == "add":
        return _cmd_add(args)
    if args.command == "export":
        return _cmd_export(args)
    if args.command == "summarize":
        return _cmd_summarize(args)
    if args.command == "selfcheck":
        return _cmd_selfcheck(args)

    from refkeeper.gui import run

    run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
