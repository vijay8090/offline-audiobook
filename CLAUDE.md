# offline-audiobook

Small Python CLI: file (.txt/.md/.pdf/.epub) -> chapters -> Indian-number rewrite -> Phonon 31m via ptts -> chapter WAV/MP3.

- `audiobook.py` CLI and pipeline; `extract.py` reading/splitting/chunking; `indian_text.py` number rules.
- Run tests with `python -m pytest`. Tests use a fake engine; never require the model or network in tests.
- Keep it dependency-light (ptts, numpy; pypdf only for PDFs). No voice cloning features.
