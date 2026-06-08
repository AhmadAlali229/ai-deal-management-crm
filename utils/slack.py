import json
import os
import urllib.request


def send_slack_message(message):
    webhook_url = os.environ.get("SLACK_WEBHOOK_URL")

    if not webhook_url:
        return

    payload = {
        "text": message,
    }

    request = urllib.request.Request(
        webhook_url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
        },
        method="POST",
    )

    try:
        urllib.request.urlopen(request, timeout=5)
    except Exception:
        # Do not break the app if Slack fails.
        pass