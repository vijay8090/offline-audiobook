import wave
import zipfile

import numpy as np
import pytest

import audiobook
from extract import chunk, load_chapters, split_chapters


class FakeTTS:
    """Stands in for ptts.TTS: 0.01 s of tone per character, records what it was asked to say."""

    sample_rate = 24000

    def __init__(self):
        self.said = []

    def synth(self, text):
        self.said.append(text)
        n = int(0.01 * self.sample_rate * len(text))
        return 0.1 * np.sin(np.linspace(0, 440 * 2 * np.pi, n)).astype(np.float32)


def test_split_markdown_chapters():
    text = "Intro line.\n\n# One\nAlpha text.\n\n# Two\nBeta text."
    assert split_chapters(text) == [("Opening", "Intro line."), ("One", "Alpha text."), ("Two", "Beta text.")]


def test_split_chapter_word():
    text = "Chapter 1\nFirst.\nChapter 2\nSecond."
    assert [t for t, _ in split_chapters(text)] == ["Chapter 1", "Chapter 2"]


def test_chunk_never_exceeds_limit_or_splits_sentences():
    text = " ".join(f"Sentence number {i} is here." for i in range(50))
    pieces = chunk(text, max_chars=120)
    assert all(len(p) <= 120 for p in pieces)
    assert " ".join(pieces) == text


def test_build_writes_one_wav_per_chapter(tmp_path):
    src = tmp_path / "book.md"
    src.write_text("# A\nCall 9876543210 today.\n\n# B\nIt costs 1,00,000 rupees.", encoding="utf-8")
    fake = FakeTTS()
    files = audiobook.build(str(src), str(tmp_path / "out"), engine=fake, mp3=False, log=lambda *_: None)
    assert [f.name for f in files] == ["01-a.wav", "02-b.wav"]
    with wave.open(str(files[0])) as w:
        assert w.getframerate() == 24000 and w.getnframes() > 0
    assert "Call +91 98765 43210 today." in fake.said
    assert "It costs 1 lakh rupees." in fake.said


def test_build_makes_mp3_when_ffmpeg_present(tmp_path):
    if not audiobook.shutil.which("ffmpeg"):
        pytest.skip("ffmpeg not installed")
    src = tmp_path / "note.txt"
    src.write_text("Hello there. This is a short note.", encoding="utf-8")
    files = audiobook.build(str(src), str(tmp_path / "out"), engine=FakeTTS(), log=lambda *_: None)
    assert files[0].suffix == ".mp3" and files[0].stat().st_size > 0


def test_epub_reading(tmp_path):
    p = tmp_path / "t.epub"
    with zipfile.ZipFile(p, "w") as z:
        z.writestr("mimetype", "application/epub+zip")
        z.writestr("META-INF/container.xml", '<?xml version="1.0"?><container xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles><rootfile full-path="OEBPS/c.opf"/></rootfiles></container>')
        z.writestr("OEBPS/c.opf", '<package xmlns="http://www.idpf.org/2007/opf"><manifest><item id="c1" href="c1.xhtml"/></manifest><spine><itemref idref="c1"/></spine></package>')
        z.writestr("OEBPS/c1.xhtml", "<html><body><h1>Chapter One</h1><p>It was a calm and quiet evening in town.</p><script>x()</script></body></html>")
    chapters = load_chapters(p)
    assert chapters[0][0] == "Chapter One"
    assert "calm and quiet evening" in chapters[0][1] and "x()" not in chapters[0][1]


def test_pdf_reading(tmp_path):
    pypdf = pytest.importorskip("pypdf")
    from pypdf import PdfWriter
    from pypdf.generic import NameObject, DecodedStreamObject, DictionaryObject

    w = PdfWriter()
    page = w.add_blank_page(width=300, height=200)
    font = DictionaryObject({NameObject("/Type"): NameObject("/Font"), NameObject("/Subtype"): NameObject("/Type1"), NameObject("/BaseFont"): NameObject("/Helvetica")})
    page[NameObject("/Resources")] = DictionaryObject({NameObject("/Font"): DictionaryObject({NameObject("/F1"): w._add_object(font)})})
    stream = DecodedStreamObject()
    stream.set_data(b"BT /F1 12 Tf 20 100 Td (Hello from a PDF page.) Tj ET")
    page[NameObject("/Contents")] = w._add_object(stream)
    path = tmp_path / "x.pdf"
    with open(path, "wb") as f:
        w.write(f)
    assert "Hello from a PDF page." in load_chapters(path)[0][1]


def test_dry_run_makes_no_files(tmp_path):
    src = tmp_path / "a.txt"
    src.write_text("Just one line.", encoding="utf-8")
    lines = []
    assert audiobook.build(str(src), str(tmp_path / "o"), dry_run=True, log=lines.append) == []
    assert lines and not any((tmp_path / "o").iterdir())


def test_unsupported_type(tmp_path):
    bad = tmp_path / "a.docx"
    bad.write_text("x")
    with pytest.raises(ValueError):
        load_chapters(bad)
