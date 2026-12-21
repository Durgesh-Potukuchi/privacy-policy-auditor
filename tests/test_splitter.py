from auditor.splitter import split_policy, clean_page_text, MAX_LEN
from tests.helpers import sample_policy


def test_headings_join_the_next_paragraph():
    segs = split_policy("Data we collect\n\nWe collect your email address.\n\nSecurity\n\nWe use encryption.")
    assert segs == ["Data we collect We collect your email address.", "Security We use encryption."]


def test_long_paragraph_is_cut_at_sentence_ends():
    text = " ".join(["We collect information about your device."] * 60)
    segs = split_policy(text)
    assert len(segs) > 1
    assert all(len(s) <= MAX_LEN for s in segs)
    assert all(s.endswith(".") for s in segs)


def test_page_furniture_is_removed():
    text = "Back to top\nWe share data with partners.\n\nPrint\n\nWe keep data for a year."
    cleaned = clean_page_text(text)
    assert "Back to top" not in cleaned and "Print" not in cleaned


def test_sample_policy_segments():
    segs = split_policy(clean_page_text(sample_policy()))
    assert len(segs) == 8
    assert segs[0].startswith("Notely Privacy Policy")
