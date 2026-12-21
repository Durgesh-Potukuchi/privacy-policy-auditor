from auditor.evidence import check_quote, is_supported

SEG = "We keep your information for as long as your account is active. We use encryption."


def test_exact_quote():
    assert check_quote(SEG, "We use encryption.")[0] == "exact"


def test_quote_with_different_quotes_and_case():
    seg = "We don\u2019t sell your data."
    assert check_quote(seg, "we don't sell your data.")[0] == "normalized"


def test_made_up_quote_is_not_found():
    status, _ = check_quote(SEG, "We sell your data to brokers.")
    assert status == "not found"
    assert not is_supported(status)
