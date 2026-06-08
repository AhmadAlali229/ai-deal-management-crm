import logging
import traceback

from .slack import send_slack_message

logger = logging.getLogger(__name__)


def log_exception(message, error=None):
    """
    Central error logger.
    Sends errors to Django logs and Slack.
    """
    if error:
        logger.exception("%s: %s", message, error)

        slack_message = (
            f":rotating_light: *Backend Error*\n"
            f"*Message:* {message}\n"
            f"*Error:* {str(error)}\n"
            f"*Traceback:*\n```{traceback.format_exc()}```"
        )
    else:
        logger.exception(message)

        slack_message = (
            f":rotating_light: *Backend Error*\n"
            f"*Message:* {message}"
        )

    send_slack_message(slack_message)