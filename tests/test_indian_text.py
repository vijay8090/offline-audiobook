from indian_text import normalize_indian


def test_bare_mobile_gets_country_code():
    assert normalize_indian("Call 9876543210 now.") == "Call +91 98765 43210 now."


def test_mobile_with_leading_zero():
    assert normalize_indian("Ring 09876543210") == "Ring +91 98765 43210"


def test_existing_plus91_untouched():
    assert normalize_indian("Call +91 98765 43210.") == "Call +91 98765 43210."


def test_lakh_and_crore():
    assert normalize_indian("Price 1,00,000 rupees") == "Price 1 lakh rupees"
    assert normalize_indian("Budget 2,50,00,000") == "Budget 2 crore 50 lakh"
    assert normalize_indian("Salary 12,50,500") == "Salary 12 lakh 50500"


def test_western_grouping_untouched():
    assert normalize_indian("Population 1,250,000") == "Population 1,250,000"
    assert normalize_indian("Pay 1,250 today") == "Pay 1,250 today"


def test_pin_code_spelled_digit_by_digit():
    assert normalize_indian("PIN code 600040") == "PIN code 6 0 0 0 4 0"


def test_rs_prefix():
    assert normalize_indian("Rs. 450 only") == "₹450 only"


def test_other_numbers_untouched():
    assert normalize_indian("Chapter 12 has 4500 words") == "Chapter 12 has 4500 words"
