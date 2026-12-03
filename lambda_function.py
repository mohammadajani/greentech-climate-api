import json

from climate import summarize


def lambda_handler(event, context):
    query = event.get("queryStringParameters") or {}
    status, result = summarize(query.get("city"))
    return {
        "statusCode": status,
        "headers": {"content-type": "application/json"},
        "body": json.dumps(result),
    }
