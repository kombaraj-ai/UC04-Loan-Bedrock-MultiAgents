from _load_handler import load_handler

_handler = load_handler("pricing_offer")
generate_loan_offer = _handler.generate_loan_offer
monthly_payment = _handler.monthly_payment


def test_premium_tier_gets_base_rate():
    offer = generate_loan_offer(risk_tier="PREMIUM", requested_amount=100_000)
    assert offer["offerAvailable"] is True
    assert offer["interestRatePct"] == 6.5
    assert offer["termMonths"] == 84


def test_standard_tier_gets_premium_added_to_base_rate():
    offer = generate_loan_offer(risk_tier="STANDARD", requested_amount=100_000)
    assert offer["offerAvailable"] is True
    assert offer["interestRatePct"] == 8.75
    assert offer["termMonths"] == 60


def test_manual_review_tier_withholds_pricing():
    offer = generate_loan_offer(risk_tier="MANUAL_REVIEW", requested_amount=100_000)
    assert offer["offerAvailable"] is False


def test_rejected_tier_withholds_pricing():
    offer = generate_loan_offer(risk_tier="REJECTED", requested_amount=100_000)
    assert offer["offerAvailable"] is False


def test_first_time_borrower_exposure_cap_applied():
    offer = generate_loan_offer(risk_tier="PREMIUM", requested_amount=500_000, is_returning_borrower=False)
    assert offer["approvedAmount"] == 250_000
    assert offer["exposureCapApplied"] is True


def test_returning_borrower_higher_exposure_cap():
    offer = generate_loan_offer(risk_tier="PREMIUM", requested_amount=500_000, is_returning_borrower=True)
    assert offer["approvedAmount"] == 500_000
    assert offer["exposureCapApplied"] is False


def test_monthly_payment_is_positive_and_amortizes():
    payment = monthly_payment(principal=100_000, annual_rate_pct=8.75, term_months=60)
    assert payment > 0
    assert payment * 60 > 100_000  # interest means total repayment exceeds principal
