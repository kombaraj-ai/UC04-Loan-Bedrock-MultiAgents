"""Triggers a Bedrock Knowledge Base ingestion job whenever a policy document
lands in the source S3 bucket (invoked via an EventBridge rule on
"Object Created" events)."""
import os

import boto3

bedrock_agent = boto3.client("bedrock-agent")

KNOWLEDGE_BASE_ID = os.environ["KNOWLEDGE_BASE_ID"]
DATA_SOURCE_ID = os.environ["DATA_SOURCE_ID"]


def lambda_handler(event, context):
    response = bedrock_agent.start_ingestion_job(
        knowledgeBaseId=KNOWLEDGE_BASE_ID,
        dataSourceId=DATA_SOURCE_ID,
    )
    job = response["ingestionJob"]
    return {"ingestionJobId": job["ingestionJobId"], "status": job["status"]}
