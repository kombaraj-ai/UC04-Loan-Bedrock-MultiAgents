"""KYB / Financial Verification Agent tool - OpenAPI Schema Action Group.

Mocks an external business-registry + bank-data aggregator (stand-in for a
real Secretary-of-State registry API / Plaid-style bank verification, per the
project's "mocked internal APIs" decision - no third-party credentials
required). Responses are deterministic (hashed off the TIN / inputs) so the
same request always yields the same mock result, which keeps the smoke tests
reproducible.
"""
import hashlib
import json

REGISTRATION_STATUSES = ["ACTIVE", "ACTIVE", "ACTIVE", "INACTIVE", "DISSOLVED"]
REVENUE_VARIANCE_MANUAL_REVIEW_THRESHOLD_PCT = 15.0


def parse_openapi_params(event):
    params = {}
    for p in event.get("parameters", []) or []:
        params[p["name"]] = p.get("value")

    body = (event.get("requestBody") or {}).get("content", {}).get("application/json", {})
    for p in body.get("properties", []) or []:
        params[p["name"]] = p.get("value")

    return params


def openapi_response(event, body, status_code=200):
    return {
        "messageVersion": "1.0",
        "response": {
            "actionGroup": event.get("actionGroup"),
            "apiPath": event.get("apiPath"),
            "httpMethod": event.get("httpMethod"),
            "httpStatusCode": status_code,
            "responseBody": {"application/json": {"body": json.dumps(body)}},
        },
        "sessionAttributes": event.get("sessionAttributes", {}),
        "promptSessionAttributes": event.get("promptSessionAttributes", {}),
    }


def _hash_int(value: str) -> int:
    return int(hashlib.sha256(value.encode("utf-8")).hexdigest(), 16)


def verify_registration(tin: str):
    digest = _hash_int(tin)
    status = REGISTRATION_STATUSES[digest % len(REGISTRATION_STATUSES)]
    year = 1998 + (digest % 26)
    month = 1 + (digest % 12)
    day = 1 + (digest % 28)
    return {
        "tin": tin,
        "legalName": f"Registrant {tin[-4:]} Holdings LLC",
        "status": status,
        "incorporationDate": f"{year:04d}-{month:02d}-{day:02d}",
    }


def verify_revenue(stated_annual_revenue: float, bank_deposits_12mo: float):
    if stated_annual_revenue <= 0:
        variance_pct = 100.0
    else:
        variance_pct = round(abs(stated_annual_revenue - bank_deposits_12mo) / stated_annual_revenue * 100, 2)

    return {
        "statedAnnualRevenue": stated_annual_revenue,
        "bankDeposits12mo": bank_deposits_12mo,
        "variancePercentage": variance_pct,
        "verified": variance_pct <= REVENUE_VARIANCE_MANUAL_REVIEW_THRESHOLD_PCT,
    }


def lambda_handler(event, context):
    api_path = event.get("apiPath", "")
    params = parse_openapi_params(event)

    if api_path.startswith("/business/registration"):
        tin = params.get("tin", "")
        return openapi_response(event, verify_registration(tin))

    if api_path.startswith("/business/revenue-verification"):
        result = verify_revenue(
            stated_annual_revenue=float(params.get("statedAnnualRevenue", 0) or 0),
            bank_deposits_12mo=float(params.get("bankDeposits12mo", 0) or 0),
        )
        return openapi_response(event, result)

    return openapi_response(event, {"error": f"Unknown apiPath: {api_path}"}, status_code=404)
