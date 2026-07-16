"""Step Functions task Lambda: invokes the Bedrock Supervisor Agent (which
internally fans out to its 5 collaborators via native multi-agent
collaboration), assembles the streamed completion, and persists the decision
+ per-step audit trail to DynamoDB.

Runs as a long-lived async task (Step Functions, not the public API's Lambda)
specifically because a full 5-agent collaboration can take well beyond API
Gateway's ~30s integration timeout.
"""
import json
import os
import time
import uuid

import boto3

bedrock_runtime = boto3.client("bedrock-agent-runtime")
dynamodb = boto3.resource("dynamodb")

AGENT_ID = os.environ["SUPERVISOR_AGENT_ID"]
AGENT_ALIAS_ID = os.environ["SUPERVISOR_AGENT_ALIAS_ID"]
APPLICATIONS_TABLE = os.environ["APPLICATIONS_TABLE"]
AUDIT_TABLE = os.environ["AUDIT_TABLE"]

applications_table = dynamodb.Table(APPLICATIONS_TABLE)
audit_table = dynamodb.Table(AUDIT_TABLE)


def _now_iso():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def _write_audit_trail(application_id, trace_events):
    for idx, trace in enumerate(trace_events):
        event_key = f"{_now_iso()}#trace-{idx:04d}-{uuid.uuid4().hex[:8]}"
        audit_table.put_item(
            Item={
                "applicationId": application_id,
                "eventKey": event_key,
                # DynamoDB item size guard - traces can be verbose.
                "trace": json.dumps(trace, default=str)[:38000],
            }
        )


def lambda_handler(event, context):
    application_id = event["applicationId"]
    prompt = event["prompt"]

    applications_table.update_item(
        Key={"applicationId": application_id},
        UpdateExpression="SET #s = :s, updatedAt = :u",
        ExpressionAttributeNames={"#s": "status"},
        ExpressionAttributeValues={":s": "PROCESSING", ":u": _now_iso()},
    )

    response = bedrock_runtime.invoke_agent(
        agentId=AGENT_ID,
        agentAliasId=AGENT_ALIAS_ID,
        sessionId=application_id,
        inputText=prompt,
        enableTrace=True,
    )

    completion_text = ""
    trace_events = []
    for chunk_event in response["completion"]:
        if "chunk" in chunk_event:
            completion_text += chunk_event["chunk"]["bytes"].decode("utf-8")
        elif "trace" in chunk_event:
            trace_events.append(chunk_event["trace"])

    _write_audit_trail(application_id, trace_events)

    applications_table.update_item(
        Key={"applicationId": application_id},
        UpdateExpression="SET #s = :s, decision = :d, updatedAt = :u",
        ExpressionAttributeNames={"#s": "status"},
        ExpressionAttributeValues={":s": "DECISIONED", ":d": completion_text, ":u": _now_iso()},
    )

    return {
        "applicationId": application_id,
        "status": "DECISIONED",
        "decision": completion_text,
        "traceEventCount": len(trace_events),
    }
