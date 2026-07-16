"""Compliance & Fraud/AML Agent tool - OpenAPI Schema Action Group.

Mocks a sanctions/OFAC-style screening API and a light fraud heuristic (stand-
in for a real OFAC SDN list lookup service - no third-party credentials
required, per the project's "mocked internal APIs" decision). Deterministic
so smoke tests are reproducible.
"""
import hashlib
import json

# ~1-in-20 mock match rate, deterministic per (legalName, tin) pair.
SANCTIONS_MATCH_MODULUS = 20
FRAUD_RISK_MODULUS = 100
FRAUD_RISK_MANUAL_REVIEW_THRESHOLD = 80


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


def sanctions_screening(legal_name: str, tin: str):
    digest = _hash_int(f"{legal_name}|{tin}")
    match_found = digest % SANCTIONS_MATCH_MODULUS == 0
    fraud_risk_score = digest % FRAUD_RISK_MODULUS

    return {
        "legalName": legal_name,
        "tin": tin,
        "matchFound": match_found,
        "matchedList": "OFAC-SDN-MOCK" if match_found else None,
        "fraudRiskScore": fraud_risk_score,
        "requiresManualReview": match_found or fraud_risk_score >= FRAUD_RISK_MANUAL_REVIEW_THRESHOLD,
    }


def lambda_handler(event, context):
    api_path = event.get("apiPath", "")
    params = parse_openapi_params(event)

    if api_path.startswith("/compliance/sanctions-screening"):
        result = sanctions_screening(
            legal_name=params.get("legalName", ""),
            tin=params.get("tin", ""),
        )
        return openapi_response(event, result)

    return openapi_response(event, {"error": f"Unknown apiPath: {api_path}"}, status_code=404)
