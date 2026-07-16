"""POST /applications - HTTP API (Cognito-authenticated) handler.

Validates the submitted loan application, writes the initial DynamoDB record,
and starts the Step Functions execution that invokes the Bedrock Supervisor
Agent asynchronously. Returns 202 immediately with the applicationId so the
caller can poll GET /applications/{id} for the eventual decision - a full
5-collaborator agent pass can take well beyond what API Gateway will hold a
synchronous connection open for.
"""
import json
import os
import time
import uuid

import boto3

dynamodb = boto3.resource("dynamodb")
sfn = boto3.client("stepfunctions")

APPLICATIONS_TABLE = os.environ["APPLICATIONS_TABLE"]
STATE_MACHINE_ARN = os.environ["STATE_MACHINE_ARN"]

applications_table = dynamodb.Table(APPLICATIONS_TABLE)

REQUIRED_FIELDS = ["businessName", "applicantName", "tin", "requestedAmount"]


def _now_iso():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def _response(status_code, body):
    return {
        "statusCode": status_code,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps(body),
    }


def _build_prompt(application_id, payload):
    document_keys = payload.get("documentKeys") or []
    lines = [
        f"New small-business loan application (applicationId={application_id}).",
        f"Business name: {payload['businessName']}",
        f"Applicant name: {payload['applicantName']}",
        f"Tax ID (TIN): {payload['tin']}",
        f"Requested amount: {payload['requestedAmount']}",
    ]
    if payload.get("industrySector"):
        lines.append(f"Industry sector: {payload['industrySector']}")
    if payload.get("isReturningBorrower") is not None:
        lines.append(f"Returning borrower: {payload['isReturningBorrower']}")
    if document_keys:
        lines.append(f"Uploaded document keys for OCR extraction: {', '.join(document_keys)}")
    if payload.get("netOperatingIncome") is not None:
        lines.append(f"Stated net operating income: {payload['netOperatingIncome']}")
    if payload.get("annualDebtObligations") is not None:
        lines.append(f"Stated annual debt obligations: {payload['annualDebtObligations']}")
    if payload.get("statedAnnualRevenue") is not None:
        lines.append(f"Stated annual revenue: {payload['statedAnnualRevenue']}")
    if payload.get("bankDeposits12mo") is not None:
        lines.append(f"Verified trailing-12-month bank deposits: {payload['bankDeposits12mo']}")

    lines.append(
        "Please run the full underwriting pipeline (document intake, KYB verification, "
        "risk & underwriting, compliance/AML screening, then pricing) and produce a final "
        "recommendation citing the relevant lending policy."
    )
    return "\n".join(lines)


def lambda_handler(event, context):
    try:
        payload = json.loads(event.get("body") or "{}")
    except json.JSONDecodeError:
        return _response(400, {"error": "Request body must be valid JSON."})

    missing = [f for f in REQUIRED_FIELDS if not payload.get(f)]
    if missing:
        return _response(400, {"error": f"Missing required fields: {', '.join(missing)}"})

    application_id = str(uuid.uuid4())
    now = _now_iso()

    applications_table.put_item(
        Item={
            "applicationId": application_id,
            "status": "RECEIVED",
            "createdAt": now,
            "updatedAt": now,
            **{k: v for k, v in payload.items() if k != "documentKeys"},
            "documentKeys": payload.get("documentKeys") or [],
        }
    )

    sfn.start_execution(
        stateMachineArn=STATE_MACHINE_ARN,
        name=application_id,
        input=json.dumps(
            {
                "applicationId": application_id,
                "prompt": _build_prompt(application_id, payload),
            }
        ),
    )

    return _response(202, {"applicationId": application_id, "status": "RECEIVED"})
