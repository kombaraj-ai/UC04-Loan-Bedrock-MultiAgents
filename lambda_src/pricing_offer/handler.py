"""Loan Pricing & Offer Agent tool - Function Schema Action Group.

Deterministic pricing engine keyed off the risk tier produced by the Risk &
Underwriting Agent. Rates/terms are illustrative, not real underwriting
economics - tune to your actual pricing sheet before any real use.
"""
import json

BASE_RATE_PCT = 6.5

RISK_TIER_PREMIUMS = {
    "PREMIUM": 0.0,
    "STANDARD": 2.25,
    "MANUAL_REVIEW": None,  # pricing withheld pending human underwriter review
    "REJECTED": None,
}

MAX_TERM_MONTHS = {
    "PREMIUM": 84,
    "STANDARD": 60,
}

FIRST_TIME_BORROWER_CAP = 250_000
RETURNING_BORROWER_CAP = 1_000_000


def parse_function_params(event):
    return {p["name"]: p.get("value") for p in event.get("parameters", []) or []}


def function_response(event, body):
    return {
        "messageVersion": "1.0",
        "response": {
            "actionGroup": event.get("actionGroup"),
            "function": event.get("function"),
            "functionResponse": {
                "responseBody": {"TEXT": {"body": json.dumps(body)}}
            },
        },
        "sessionAttributes": event.get("sessionAttributes", {}),
        "promptSessionAttributes": event.get("promptSessionAttributes", {}),
    }


def monthly_payment(principal: float, annual_rate_pct: float, term_months: int) -> float:
    monthly_rate = (annual_rate_pct / 100) / 12
    if monthly_rate == 0:
        return round(principal / term_months, 2)
    payment = principal * (monthly_rate * (1 + monthly_rate) ** term_months) / ((1 + monthly_rate) ** term_months - 1)
    return round(payment, 2)


def generate_loan_offer(risk_tier: str, requested_amount: float, is_returning_borrower: bool = False):
    premium = RISK_TIER_PREMIUMS.get(risk_tier)
    if premium is None:
        return {
            "offerAvailable": False,
            "reason": f"Risk tier '{risk_tier}' requires manual underwriter decisioning before pricing.",
        }

    exposure_cap = RETURNING_BORROWER_CAP if is_returning_borrower else FIRST_TIME_BORROWER_CAP
    approved_amount = min(requested_amount, exposure_cap)

    interest_rate = round(BASE_RATE_PCT + premium, 2)
    term_months = MAX_TERM_MONTHS.get(risk_tier, 60)
    payment = monthly_payment(approved_amount, interest_rate, term_months)

    return {
        "offerAvailable": True,
        "approvedAmount": approved_amount,
        "requestedAmount": requested_amount,
        "exposureCapApplied": approved_amount < requested_amount,
        "interestRatePct": interest_rate,
        "termMonths": term_months,
        "estimatedMonthlyPayment": payment,
    }


def lambda_handler(event, context):
    function = event.get("function", "")
    params = parse_function_params(event)

    if function == "generate_loan_offer":
        result = generate_loan_offer(
            risk_tier=params.get("riskTier", "MANUAL_REVIEW"),
            requested_amount=float(params.get("requestedAmount", 0) or 0),
            is_returning_borrower=str(params.get("isReturningBorrower", "false")).lower() == "true",
        )
        return function_response(event, result)

    return function_response(event, {"error": f"Unknown function: {function}"})
