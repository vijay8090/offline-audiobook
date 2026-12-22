"""Runs ptts's real text normaliser (no model download needed) on our rewritten text."""
import pytest

from indian_text import normalize_indian

ptts = pytest.importorskip("ptts")


def say(text):
    return ptts.normalize(normalize_indian(text), lang="en")


def test_mobile_read_digit_by_digit():
    raw = ptts.normalize("Call 9876543210 now.", lang="en")
    assert "billion" in raw  # the problem this project fixes
    fixed = say("Call 9876543210 now.")
    assert "billion" not in fixed and "nine eight seven six five" in fixed


def test_lakh_kept():
    assert "1 lakh" in say("It costs 1,00,000 rupees.")


def test_pin_not_read_as_thousands():
    assert "thousand" not in say("PIN code 600040")
