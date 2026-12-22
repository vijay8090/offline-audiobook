"""Rewrite Indian number formats so an English TTS model reads them the way Indians say them.

Phonon's English normaliser (ptts) reads "9876543210" as "9 billion 876 million ..."
and "1,00,000" as "100 thousand". These rules run before it.
"""
import re

_INDIAN_GROUPED = re.compile(r"(?<![\d,.])(\d{1,2}(?:,\d{2})+,\d{3})(?![\d,]|\.\d)")
_MOBILE = re.compile(r"(?<![\d+])(?:0)?([6-9]\d{9})(?!\d)")
_PIN = re.compile(r"(?i)\b(pin(?:\s*code)?|pincode)(\s*[:\-]?\s*)(\d{6})\b")
_RS = re.compile(r"\bRs\.?\s?(?=\d)")


def _lakh_crore(match: re.Match) -> str:
    n = int(match.group(1).replace(",", ""))
    crore, rest = divmod(n, 10_000_000)
    lakh, rest = divmod(rest, 100_000)
    parts = []
    if crore:
        parts.append(f"{crore} crore")
    if lakh:
        parts.append(f"{lakh} lakh")
    if rest:
        parts.append(str(rest))
    return " ".join(parts)


def _mobile(match: re.Match) -> str:
    d = match.group(1)
    return f"+91 {d[:5]} {d[5:]}"


def _pin(match: re.Match) -> str:
    return f"{match.group(1)}{match.group(2)}{' '.join(match.group(3))}"


def normalize_indian(text: str) -> str:
    """Return text with Indian mobile numbers, PIN codes, lakh/crore figures and 'Rs.' rewritten."""
    text = _RS.sub("₹", text)
    text = _PIN.sub(_pin, text)
    text = _MOBILE.sub(_mobile, text)
    text = _INDIAN_GROUPED.sub(_lakh_crore, text)
    return text
