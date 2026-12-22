# offline-audiobook

Turn a `.txt`, `.md`, `.pdf` or `.epub` that you own into chapter-by-chapter MP3 files, on your own laptop's CPU, with no account, no API key and no monthly fee.

Speech comes from **Phonon 31m** by Gradium (open weights, Apache 2.0, about 64 MB in q8) through its **ptts** runtime (`pip install ptts`, no PyTorch). This project adds the small pieces around it: reading the file, splitting it into chapters, fixing Indian number formats, joining the audio and saving MP3s.

## What it costs (as of 22 Dec 2026)

| Piece | Price | Notes |
|---|---|---|
| Phonon 31m (gradium/phonon-31m-en) | ₹0 | Apache 2.0, commercial use allowed; English only |
| ptts 0.10.0 (PyPI, 18 Dec 2026) | ₹0 | MIT OR Apache-2.0; runs on CPU |
| pypdf (only for PDFs) | ₹0 | BSD |
| ffmpeg (WAV to MP3) | ₹0 | optional; without it you get WAV |
| **Total** | **₹0 a month** | your own electricity and CPU time |

For comparison, ElevenLabs' Pro plan is $99 a month with 600,000 credits, about 600 minutes of text-to-speech in its web app, at 1 credit per character (elevenlabs.io/pricing, read 22 Dec 2026). Offers change, so check the official page before you pay.

Speed: Gradium's own benchmark gives Phonon 31m 11.6x real time on one CPU core of a MacBook Air M5 (about 5 minutes of compute per hour of audio) and 29.9x on 4 threads. These are the vendor's figures and have not been measured for this project (see "How far this was tested").

## Set up

```bash
python -m pip install ptts pypdf      # Python 3.9+
# optional, for MP3 output: install ffmpeg from your OS package manager
git clone <this repo> && cd offline-audiobook
```

The first real run downloads the model (about 64 MB) from Hugging Face and caches it. After that it works offline.

## Use

```bash
python audiobook.py mybook.epub -o mybook-audio            # chapter MP3s in mybook-audio/
python audiobook.py notes.md --dry-run                     # just show the chapter split
python audiobook.py report.pdf -v <voice> --threads 4      # pick a voice; list them with: ptts --list-voices
```

Chapters are split on Markdown `#`/`##` headings, lines starting with "Chapter", or the EPUB's own spine. Long chapters are sent to the model in sentence-safe pieces of up to 600 characters.

## The Indian-number fix

Phonon's English text normaliser reads numbers the Western way, as checked with `ptts.normalize` (ptts 0.10.0):

| You write | ptts alone says | After `indian_text.py` |
|---|---|---|
| `9876543210` | "9 billion 876 million 543 thousand 210" | `+91 98765 43210`, read digit by digit |
| `1,00,000` | "100 thousand" | "1 lakh" |
| `PIN code 600040` | "600 thousand 40" | "6 0 0 0 4 0" |
| `Rs. 450` | "Rs. 450" | "₹450", read as rupees |

## How far this was tested

- **Tested in a Linux sandbox:** text extraction (txt, md, epub, pdf), chapter splitting, chunking, the Indian-number rules, WAV writing and MP3 conversion with ffmpeg, all with a stand-in speech engine; and the Indian-number rules against ptts 0.10.0's real normaliser. 20 automated tests pass (`python -m pytest`).
- **Not tested:** real speech synthesis with the Phonon weights. The sandbox could not reach huggingface.co, so the model never downloaded. The call used (`ptts.TTS(model, lang="en", voice=...)`, `.synth(text)`, `.sample_rate`) follows the ptts 0.10.0 type stubs. If something breaks on first real run, please open an issue.
- Speed and quality figures are Gradium's own.

## Limits and honest trade-offs

- English only for this Apache-licensed model. Gradium also publishes Hindi and nine other languages (Phonon 40m), but those are CC BY-NC 4.0: personal and research use only.
- It is less expressive than paid studio voices; for an audiobook you will sell, a paid service may still be worth it.
- Very long text is spoken sentence by sentence, so tone does not carry across a whole chapter (Phonon model card).
- Only convert text you own, public-domain text, or text you have permission to use.
- Privacy: everything runs on your machine after the one-time model download.
- Do not use any TTS to impersonate a real person. This project uses built-in voices only and has no voice cloning.

## Sources (read 22 Dec 2026)

- Gradium, "Open-Sourcing Phonon" (20 Oct 2026): gradium.ai/blog/release-phonon-open-weight
- Phonon 31m model card: huggingface.co/gradium/phonon-31m-en
- ptts on PyPI: pypi.org/project/ptts ; source: github.com/gradium-ai/xn-ptts
- ElevenLabs pricing: elevenlabs.io/pricing

## Licence

MIT, Copyright (c) 2026 Vijay Anbu. Phonon weights and ptts keep their own licences (Apache 2.0; MIT OR Apache-2.0).
