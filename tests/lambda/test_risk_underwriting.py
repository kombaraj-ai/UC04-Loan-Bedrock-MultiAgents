from _load_handler import load_handler

calculate_dscr = load_handler("risk_underwriting").calculate_dscr


def test_premium_tier():
    result = calculate_dscr(net_operating_income=200_000, annual_debt_obligations=100_000)
    assert result["dscr"] == 2.0
    assert result["riskTier"] == "PREMIUM"


def test_standard_tier():
    result = calculate_dscr(net_operating_income=150_000, annual_debt_obligations=100_000)
    assert result["dscr"] == 1.5
    assert result["riskTier"] == "STANDARD"


def test_manual_review_tier():
    result = calculate_dscr(net_operating_income=110_000, annual_debt_obligations=100_000)
    assert result["dscr"] == 1.1
    assert result["riskTier"] == "MANUAL_REVIEW"


def test_rejected_tier():
    result = calculate_dscr(net_operating_income=90_000, annual_debt_obligations=100_000)
    assert result["dscr"] == 0.9
    assert result["riskTier"] == "REJECTED"


def test_high_volatility_sector_requires_higher_dscr():
    # DSCR of 1.3 would normally be STANDARD, but hospitality requires >= 1.40.
    result = calculate_dscr(
        net_operating_income=130_000,
        annual_debt_obligations=100_000,
        industry_sector="Hospitality",
    )
    assert result["dscr"] == 1.3
    assert result["riskTier"] == "MANUAL_REVIEW"
    assert result["highVolatilitySector"] is True


def test_zero_debt_obligations_does_not_divide_by_zero():
    result = calculate_dscr(net_operating_income=100_000, annual_debt_obligations=0)
    assert result["dscr"] == 0.0
    assert result["riskTier"] == "REJECTED"
