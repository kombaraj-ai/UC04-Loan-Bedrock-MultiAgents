"""Risk & Underwriting Agent tool - Function Schema Action Group.

Computes the Debt Service Coverage Ratio (DSCR) and applies the risk-tier
thresholds from the lending policy (see kb_documents/underwriting_guidelines.md):
  DSCR >= 1.75            -> PREMIUM
  DSCR >= 1.25             -> STANDARD
  DSCR >= 1.00             -> MANUAL_REVIEW
  DSCR <  1.00             -> REJECTED
High-volatility industry sectors (hospitality, seasonal agriculture,
crypto-asset services) require a minimum DSCR of 1.40 regardless of tier.
"""
import json

HIGH_VOLATILITY_SECTORS = {"hospitality", "seasonal agriculture", "crypto-asset services"}
HIGH_VOLATILITY_MIN_DSCR = 1.40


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


def calculate_dscr(net_operating_income: float, annual_debt_obligations: float, industry_sector: str = ""):
    if annual_debt_obligations <= 0:
        dscr = 0.0
    else:
        dscr = round(net_operating_income / annual_debt_obligations, 2)

    sector_key = (industry_sector or "").strip().lower()
    min_required = HIGH_VOLATILITY_MIN_DSCR if sector_key in HIGH_VOLATILITY_SECTORS else 1.00

    if dscr < min_required:
        risk_tier = "REJECTED" if dscr < 1.00 else "MANUAL_REVIEW"
    elif dscr < 1.25:
        risk_tier = "MANUAL_REVIEW"
    elif dscr < 1.75:
        risk_tier = "STANDARD"
    else:
        risk_tier = "PREMIUM"

    return {
        "dscr": dscr,
        "riskTier": risk_tier,
        "minimumRequiredDscr": min_required,
        "highVolatilitySector": sector_key in HIGH_VOLATILITY_SECTORS,
    }


def lambda_handler(event, context):
    function = event.get("function", "")
    params = parse_function_params(event)

    if function == "calculate_dscr":
        result = calculate_dscr(
            net_operating_income=float(params.get("netOperatingIncome", 0) or 0),
            annual_debt_obligations=float(params.get("annualDebtObligations", 0) or 0),
            industry_sector=params.get("industrySector", ""),
        )
        return function_response(event, result)

    return function_response(event, {"error": f"Unknown function: {function}"})
