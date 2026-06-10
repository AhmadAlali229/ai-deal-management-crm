import json
import os
import traceback
from urllib.request import Request, urlopen


class SlackNotifier:
    CHUNK_SIZE = 1000
    MAX_MESSAGES = 10

    def __init__(self):
        self.webhook_url = os.environ.get("NOTIFICATION_SLACK_WEB_HOOK")
        

    def send_message_to_slack(self, title, text):
        if not self.webhook_url:
            return

        chunks = self._split_text(text)

        for index, chunk in enumerate(chunks, start=1):
            payload = self._build_payload(
                title=f"{index}_{title}",
                text=chunk,
            )

            self._send_payload(payload)

    def notify_exception(self, title, error):
        error_text = (
            f"Error: {str(error)}\n\n"
            f"Traceback:\n{traceback.format_exc()}"
        )

        self.send_message_to_slack(
            title=title,
            text=error_text,
        )

    def _split_text(self, text):
        text = str(text)

        chunks = [
            text[index:index + self.CHUNK_SIZE]
            for index in range(0, len(text), self.CHUNK_SIZE)
        ]

        return chunks[:self.MAX_MESSAGES] or [""]

    def _build_payload(self, title, text):
        return {
            "blocks": [
                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": (
                            f"\n*Title:* {title}"
                            f"\n```{text}```"
                        ),
                    },
                }
            ]
        }

    def _send_payload(self, payload):
        try:
            json_data = json.dumps(payload)

            request = Request(
                self.webhook_url,
                data=json_data.encode("utf-8"),
                headers={"Content-Type": "application/json"},
            )

            urlopen(request, timeout=5)
        except Exception:
            # Slack failure should not break the API flow.
            pass


def send_message_to_slack(title, text):
    SlackNotifier().send_message_to_slack(title, text)


def notify_exception(title, error):
    SlackNotifier().notify_exception(title, error)