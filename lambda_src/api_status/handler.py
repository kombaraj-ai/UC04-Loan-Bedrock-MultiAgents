"""GET /applications/{id} - HTTP API (Cognito-authenticated) handler.

Returns the current status (and decision, once ready) for a loan application
by reading the DynamoDB record the Step Functions pipeline keeps updated.
"""
import json
import os

import boto3

dynamodb = boto3.resource("dynamodb")

APPLICATIONS_TABLE = os.environ["APPLICATIONS_TABLE"]
applications_table = dynamodb.Table(APPLICATIONS_TABLE)


def _response(status_code, body):
    return {
        "statusCode": status_code,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps(body),
    }


def lambda_handler(event, context):
    application_id = (event.get("pathParameters") or {}).get("id")
    if not application_id:
        return _response(400, {"error": "Missing path parameter: id"})

    result = applications_table.get_item(Key={"applicationId": application_id})
    item = result.get("Item")
    if not item:
        return _response(404, {"error": f"No application found with id {application_id}"})

    return _response(200, item)
