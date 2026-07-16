"""Document Intake & OCR Agent tool - Function Schema Action Group.

Runs Amazon Textract's synchronous AnalyzeDocument (FORMS) against an
applicant-uploaded document (bank statement, tax return, etc.) already sitting
in the applicant-docs S3 bucket, and returns extracted key/value form fields
for the downstream Risk & Underwriting agent to reason over.
"""
import json
import os

import boto3

textract = boto3.client("textract")

APPLICANT_DOCS_BUCKET = os.environ["APPLICANT_DOCS_BUCKET"]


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


def _text_from_block(block, block_map):
    if not block:
        return ""
    words = []
    for rel in block.get("Relationships", []):
        if rel["Type"] != "CHILD":
            continue
        for child_id in rel["Ids"]:
            child = block_map.get(child_id)
            if not child:
                continue
            if child["BlockType"] == "WORD":
                words.append(child["Text"])
            elif child["BlockType"] == "SELECTION_ELEMENT" and child.get("SelectionStatus") == "SELECTED":
                words.append("X")
    return " ".join(words)


def _value_block_for_key(key_block, block_map):
    for rel in key_block.get("Relationships", []):
        if rel["Type"] == "VALUE":
            for value_id in rel["Ids"]:
                return block_map.get(value_id)
    return None


def extract_key_value_pairs(blocks):
    block_map = {b["Id"]: b for b in blocks}
    fields = {}
    for block in blocks:
        if block["BlockType"] != "KEY_VALUE_SET" or "KEY" not in block.get("EntityTypes", []):
            continue
        key_text = _text_from_block(block, block_map).strip().rstrip(":")
        if not key_text:
            continue
        value_block = _value_block_for_key(block, block_map)
        fields[key_text] = _text_from_block(value_block, block_map).strip()
    return fields


def extract_financial_document(document_key: str):
    response = textract.analyze_document(
        Document={"S3Object": {"Bucket": APPLICANT_DOCS_BUCKET, "Name": document_key}},
        FeatureTypes=["FORMS"],
    )
    return {
        "documentKey": document_key,
        "extractedFields": extract_key_value_pairs(response["Blocks"]),
    }


def lambda_handler(event, context):
    function = event.get("function", "")
    params = parse_function_params(event)

    if function == "extract_financial_document":
        result = extract_financial_document(document_key=params.get("documentKey"))
        return function_response(event, result)

    return function_response(event, {"error": f"Unknown function: {function}"})
