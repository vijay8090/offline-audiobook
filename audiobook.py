"""offline-audiobook: turn a .txt, .md, .pdf or .epub you own into chapter MP3s, on your own CPU.

Speech comes from Gradium's Phonon 31m model (Apache-2.0) through the ptts runtime.
Nothing is sent to a server; the model downloads once from Hugging Face and is cached.
"""
from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np

from extract import chunk, load_chapters
from indian_text import normalize_indian

DEFAULT_MODEL = "hf://gradium/phonon-31m-en"


def load_engine(model: str, voice: str | None, threads: int | None):
    import ptts  # imported here so tests and --dry-run need no model

    if threads:
        ptts.set_num_threads(threads)
    return ptts.TTS(model, lang="en", voice=voice)


def slug(title: str, n: int) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:40]
    return f"{n:02d}-{s or 'chapter'}"


def write_wav(path: Path, audio: np.ndarray, sample_rate: int) -> None:
    pcm = (np.clip(audio, -1.0, 1.0) * 32767).astype("<i2")
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sample_rate)
        w.writeframes(pcm.tobytes())


def to_mp3(wav: Path, bitrate: str = "64k") -> Path | None:
    if not shutil.which("ffmpeg"):
        return None
    mp3 = wav.with_suffix(".mp3")
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav), "-ac", "1", "-b:a", bitrate, str(mp3)],
        check=True,
    )
    wav.unlink()
    return mp3


def render_chapter(engine, text: str, sample_rate: int, pause: float = 0.35) -> np.ndarray:
    gap = np.zeros(int(pause * sample_rate), dtype=np.float32)
    parts = []
    for piece in chunk(normalize_indian(text)):
        parts.append(np.asarray(engine.synth(piece), dtype=np.float32))
        parts.append(gap)
    return np.concatenate(parts) if parts else np.zeros(0, dtype=np.float32)


def build(source: str, out_dir: str, engine=None, *, model=DEFAULT_MODEL, voice=None,
          threads=None, mp3=True, dry_run=False, log=print) -> list[Path]:
    chapters = load_chapters(source)
    if not chapters:
        raise SystemExit("No text found.")
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    if dry_run:
        for n, (title, body) in enumerate(chapters, 1):
            log(f"{slug(title, n)}: {len(body.split())} words, {len(chunk(body))} pieces")
        return []
    engine = engine or load_engine(model, voice, threads)
    rate = engine.sample_rate
    files = []
    for n, (title, body) in enumerate(chapters, 1):
        audio = render_chapter(engine, body, rate)
        wav = out / f"{slug(title, n)}.wav"
        write_wav(wav, audio, rate)
        final = (to_mp3(wav) if mp3 else None) or wav
        files.append(final)
        log(f"{final.name}: {len(audio) / rate / 60:.1f} min")
    return files


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("source", help="a .txt, .md, .pdf or .epub file you own or may use")
    p.add_argument("-o", "--out", default="audiobook", help="output folder (default: audiobook)")
    p.add_argument("-v", "--voice", help="a built-in voice name (see: ptts --list-voices)")
    p.add_argument("-m", "--model", default=DEFAULT_MODEL)
    p.add_argument("--threads", type=int, help="CPU threads for ptts")
    p.add_argument("--wav", action="store_true", help="keep WAV, skip MP3 conversion")
    p.add_argument("--dry-run", action="store_true", help="show the chapter split, make no audio")
    a = p.parse_args(argv)
    build(a.source, a.out, model=a.model, voice=a.voice, threads=a.threads,
          mp3=not a.wav, dry_run=a.dry_run)
    return 0


if __name__ == "__main__":
    sys.exit(main())
