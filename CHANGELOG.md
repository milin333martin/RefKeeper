# Changelog

Notable changes to RefKeeper. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and versions follow
[Semantic Versioning](https://semver.org/).

## [Unreleased]

## [0.1.1] - 2026-12-06

### Fixed

- Online DOI confirmation failed silently in the downloadable builds because
  they had no certificate store; one is now bundled. A failed check is also
  reported in the status bar instead of being ignored.
- Article-type labels such as "ORIGINAL ARTICLE" were read as an author name.
- Authors were missed when the title contained a ligature ("fi", "fl") or when
  a surname had only two letters.
- Journal, volume and article number are read from one-line citation headers
  such as "Shock Waves (2026) 36:22".
- A typesetting stamp at the foot of the page was read as the volume.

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

[Unreleased]: https://github.com/milin333martin/RefKeeper/compare/v0.1.1...HEAD
[0.1.1]: https://github.com/milin333martin/RefKeeper/compare/v0.1.0...v0.1.1
[0.1.0]: https://github.com/milin333martin/RefKeeper/releases/tag/v0.1.0
