#!/usr/bin/env python3
"""End-to-end smoke test against a deployed SmartLoan environment.

Submits three representative applications (clear approve, clear reject, and
a manual-review boundary case) through the real, Cognito-authenticated HTTP
API, polls for a decision, and reports pass/fail per scenario. The Loan
Orchestrator's final synthesized recommendation is natural language (not
strictly deterministic), so this only asserts that each application reaches
a terminal DECISIONED status within the timeout - the printed decision text
is for human review of correctness.

Usage:
    python run_smoke_test.py \
        --api-endpoint https://xxxx.execute-api.us-east-1.amazonaws.com \
        --cognito-domain smartloan-dev-auth-123456789012 \
        --cognito-region us-east-1 \
        --client-id <service_client_id> \
        --client-secret <service_client_secret>

Credentials can also be supplied via environment variables:
    SMARTLOAN_API_ENDPOINT, SMARTLOAN_COGNITO_DOMAIN, SMARTLOAN_COGNITO_REGION,
    SMARTLOAN_CLIENT_ID, SMARTLOAN_CLIENT_SECRET
"""
import argparse
import os
import sys
import time

import requests

POLL_INTERVAL_SECONDS = 5
POLL_TIMEOUT_SECONDS = 240

SCENARIOS = [
    {
        "name": "clear-approve",
        "payload": {
            "businessName": "Acme Professional Services LLC",
            "applicantName": "Jordan Smith",
            "tin": "12-3456789",
            "requestedAmount": 150000,
            "netOperatingIncome": 300000,
            "annualDebtObligations": 100000,
            "industrySector": "Professional Services",
            "isReturningBorrower": True,
        },
    },
    {
        "name": "clear-reject",
        "payload": {
            "businessName": "Struggling Retail Co",
            "applicantName": "Casey Lee",
            "tin": "98-7654321",
            "requestedAmount": 100000,
            "netOperatingIncome": 50000,
            "annualDebtObligations": 100000,
            "industrySector": "Retail",
            "isReturningBorrower": False,
        },
    },
    {
        "name": "manual-review-boundary",
        "payload": {
            "businessName": "Borderline Hospitality Group",
            "applicantName": "Riley Chen",
            "tin": "55-1122334",
            "requestedAmount": 200000,
            "netOperatingIncome": 110000,
            "annualDebtObligations": 100000,
            "industrySector": "Hospitality",
            "isReturningBorrower": False,
        },
    },
]


def get_access_token(cognito_domain, cognito_region, client_id, client_secret):
    token_url = f"https://{cognito_domain}.auth.{cognito_region}.amazoncognito.com/oauth2/token"
    response = requests.post(
        token_url,
        data={"grant_type": "client_credentials", "scope": "loan-api/applications.readwrite"},
        auth=(client_id, client_secret),
        timeout=15,
    )
    response.raise_for_status()
    return response.json()["access_token"]


def submit_application(api_endpoint, token, payload):
    response = requests.post(
        f"{api_endpoint}/applications",
        json=payload,
        headers={"Authorization": f"Bearer {token}"},
        timeout=15,
    )
    response.raise_for_status()
    return response.json()["applicationId"]


def poll_for_decision(api_endpoint, token, application_id):
    deadline = time.time() + POLL_TIMEOUT_SECONDS
    while time.time() < deadline:
        response = requests.get(
            f"{api_endpoint}/applications/{application_id}",
            headers={"Authorization": f"Bearer {token}"},
            timeout=15,
        )
        response.raise_for_status()
        item = response.json()
        if item.get("status") in ("DECISIONED", "FAILED"):
            return item
        time.sleep(POLL_INTERVAL_SECONDS)
    raise TimeoutError(f"Application {application_id} did not reach a terminal status within {POLL_TIMEOUT_SECONDS}s")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--api-endpoint", default=os.environ.get("SMARTLOAN_API_ENDPOINT"))
    parser.add_argument("--cognito-domain", default=os.environ.get("SMARTLOAN_COGNITO_DOMAIN"))
    parser.add_argument("--cognito-region", default=os.environ.get("SMARTLOAN_COGNITO_REGION", "us-east-1"))
    parser.add_argument("--client-id", default=os.environ.get("SMARTLOAN_CLIENT_ID"))
    parser.add_argument("--client-secret", default=os.environ.get("SMARTLOAN_CLIENT_SECRET"))
    args = parser.parse_args()

    missing = [name for name in ["api_endpoint", "cognito_domain", "client_id", "client_secret"] if not getattr(args, name)]
    if missing:
        parser.error(f"Missing required arguments/env vars: {', '.join(missing)}")

    print("Requesting Cognito access token...")
    token = get_access_token(args.cognito_domain, args.cognito_region, args.client_id, args.client_secret)

    failures = []
    for scenario in SCENARIOS:
        print(f"\n=== Scenario: {scenario['name']} ===")
        application_id = submit_application(args.api_endpoint, token, scenario["payload"])
        print(f"Submitted applicationId={application_id}, polling for a decision...")

        try:
            result = poll_for_decision(args.api_endpoint, token, application_id)
        except TimeoutError as exc:
            print(f"FAIL: {exc}")
            failures.append(scenario["name"])
            continue

        if result["status"] != "DECISIONED":
            print(f"FAIL: application ended in status {result['status']}")
            failures.append(scenario["name"])
            continue

        print(f"PASS: reached DECISIONED status.\nDecision text:\n{result.get('decision', '')}")

    print("\n=== Summary ===")
    if failures:
        print(f"{len(failures)}/{len(SCENARIOS)} scenario(s) failed: {', '.join(failures)}")
        sys.exit(1)

    print(f"All {len(SCENARIOS)} scenarios reached a decision.")


if __name__ == "__main__":
    main()
