from _load_handler import load_handler

_handler = load_handler("kyb_verification")
verify_registration = _handler.verify_registration
verify_revenue = _handler.verify_revenue


def test_verify_registration_is_deterministic():
    first = verify_registration("12-3456789")
    second = verify_registration("12-3456789")
    assert first == second
    assert first["status"] in {"ACTIVE", "INACTIVE", "DISSOLVED"}


def test_verify_registration_differs_by_tin():
    a = verify_registration("11-1111111")
    b = verify_registration("99-9999999")
    assert a["legalName"] != b["legalName"]


def test_verify_revenue_within_threshold_is_verified():
    result = verify_revenue(stated_annual_revenue=100_000, bank_deposits_12mo=95_000)
    assert result["variancePercentage"] == 5.0
    assert result["verified"] is True


def test_verify_revenue_beyond_threshold_is_not_verified():
    result = verify_revenue(stated_annual_revenue=100_000, bank_deposits_12mo=70_000)
    assert result["variancePercentage"] == 30.0
    assert result["verified"] is False


def test_verify_revenue_zero_stated_revenue_does_not_divide_by_zero():
    result = verify_revenue(stated_annual_revenue=0, bank_deposits_12mo=50_000)
    assert result["variancePercentage"] == 100.0
    assert result["verified"] is False
