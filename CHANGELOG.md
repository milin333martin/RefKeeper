# Changelog

Notable changes to RefKeeper. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and versions follow
[Semantic Versioning](https://semver.org/).

## [Unreleased]

## [0.1.0] - 2026-12-06

### Added

- Import of single PDFs or whole folders into a local library.
- Offline extraction of author, title, year, journal or proceedings, publisher,
  volume, number, pages, DOI, school and institution.
- Classification into article, inproceedings, techreport, phdthesis,
  mastersthesis, book and misc.
- Citation keys of the form `surname` + `year` + `first title word`.
- Optional confirmation of metadata through Crossref when a DOI is found.
- Optional OCR of scanned PDFs through Tesseract.
- Editor with a typeset preview of the reference, live BibTeX, type-specific
  fields, search, clipboard copy and `.bib` export.
- Light and dark themes; the choice is remembered.
- Command line: `refkeeper extract`, `add` and `export`.

[Unreleased]: https://github.com/milin333martin/RefKeeper/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/milin333martin/RefKeeper/releases/tag/v0.1.0
