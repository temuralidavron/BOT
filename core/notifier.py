"""Synchronous Telegram sender used by the Django admin panel."""
import json
import logging
import urllib.error
import urllib.request

from django.conf import settings

logger = logging.getLogger(__name__)
API_URL = "https://api.telegram.org/bot{token}/{method}"


def call(method: str, payload: dict) -> dict | None:
    token = getattr(settings, "BOT_TOKEN", "")
    if not token:
        logger.warning("BOT_TOKEN is empty, skipping %s", method)
        return None
    data = json.dumps(payload).encode()
    req = urllib.request.Request(
        API_URL.format(token=token, method=method),
        data=data,
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return json.loads(resp.read().decode())
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        logger.warning("Telegram %s failed: %s", method, exc)
        return None


def send_message(chat_id: int, text: str, reply_markup: dict | None = None) -> dict | None:
    payload = {"chat_id": chat_id, "text": text, "parse_mode": "HTML"}
    if reply_markup:
        payload["reply_markup"] = reply_markup
    return call("sendMessage", payload)
