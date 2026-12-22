"""Pull plain text out of .txt, .md, .pdf and .epub files, split into chapters."""
from __future__ import annotations

import re
import zipfile
from html.parser import HTMLParser
from pathlib import Path
from posixpath import dirname, join, normpath
from xml.etree import ElementTree as ET


class _TextParser(HTMLParser):
    BLOCKS = {"p", "div", "br", "li", "h1", "h2", "h3", "h4", "h5", "h6", "tr", "section"}

    def __init__(self):
        super().__init__()
        self.parts: list[str] = []
        self._skip = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self._skip += 1
        elif tag in self.BLOCKS:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in ("script", "style") and self._skip:
            self._skip -= 1
        elif tag in self.BLOCKS:
            self.parts.append("\n")

    def handle_data(self, data):
        if not self._skip:
            self.parts.append(data)


def html_to_text(html: str) -> str:
    p = _TextParser()
    p.feed(html)
    return tidy("".join(p.parts))


def tidy(text: str) -> str:
    text = re.sub(r"[ \t\u00a0]+", " ", text)
    text = re.sub(r" *\n *", "\n", text)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


_HEADING = re.compile(r"^(#{1,2} .+|chapter\s+[\w\d]+.*)$", re.IGNORECASE | re.MULTILINE)


def split_chapters(text: str) -> list[tuple[str, str]]:
    """Split on Markdown '#'/'##' headings or lines starting with 'Chapter'."""
    marks = list(_HEADING.finditer(text))
    if not marks:
        return [("Part 1", text.strip())] if text.strip() else []
    chapters = []
    if text[: marks[0].start()].strip():
        chapters.append(("Opening", text[: marks[0].start()].strip()))
    for i, m in enumerate(marks):
        end = marks[i + 1].start() if i + 1 < len(marks) else len(text)
        title = m.group(0).lstrip("#").strip()
        body = text[m.end():end].strip()
        if body:
            chapters.append((title, body))
    return chapters


def read_epub(path: Path) -> list[tuple[str, str]]:
    ns = {"c": "urn:oasis:names:tc:opendocument:xmlns:container", "o": "http://www.idpf.org/2007/opf"}
    with zipfile.ZipFile(path) as z:
        container = ET.fromstring(z.read("META-INF/container.xml"))
        opf_path = container.find(".//c:rootfile", ns).get("full-path")
        opf = ET.fromstring(z.read(opf_path))
        items = {i.get("id"): i.get("href") for i in opf.findall(".//o:manifest/o:item", ns)}
        chapters = []
        for n, ref in enumerate(opf.findall(".//o:spine/o:itemref", ns), 1):
            href = items.get(ref.get("idref"))
            if not href:
                continue
            text = html_to_text(z.read(normpath(join(dirname(opf_path), href))).decode("utf-8", "replace"))
            if len(text.split()) >= 5:
                first = text.split("\n", 1)[0][:60]
                chapters.append((first or f"Chapter {n}", text))
        return chapters


def read_pdf(path: Path) -> str:
    from pypdf import PdfReader  # optional dependency, only for PDFs

    return tidy("\n\n".join((page.extract_text() or "") for page in PdfReader(str(path)).pages))


def load_chapters(path: str | Path) -> list[tuple[str, str]]:
    path = Path(path)
    suffix = path.suffix.lower()
    if suffix == ".epub":
        return read_epub(path)
    if suffix == ".pdf":
        return split_chapters(read_pdf(path))
    if suffix in (".txt", ".md"):
        return split_chapters(tidy(path.read_text(encoding="utf-8")))
    raise ValueError(f"Unsupported file type: {suffix} (use .txt, .md, .pdf or .epub)")


def chunk(text: str, max_chars: int = 600) -> list[str]:
    """Group paragraphs/sentences into pieces of at most max_chars, never splitting a sentence."""
    sentences = re.split(r"(?<=[.!?])\s+|\n+", text)
    pieces, cur = [], ""
    for s in (s.strip() for s in sentences):
        if not s:
            continue
        if cur and len(cur) + 1 + len(s) > max_chars:
            pieces.append(cur)
            cur = s
        else:
            cur = f"{cur} {s}".strip()
    if cur:
        pieces.append(cur)
    return pieces
