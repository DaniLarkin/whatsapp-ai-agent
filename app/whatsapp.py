"""Messaging channel: WhatsApp Cloud API (real) or simulator (demo, connects to nothing).

To use another provider (Z-API, Twilio, Evolution API...), create a class with
`send_text(to, text)` and a function that reads that provider's webhook. The agent does not change.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Protocol

import httpx

log = logging.getLogger(__name__)
GRAPH_URL = "https://graph.facebook.com/v21.0"


@dataclass
class IncomingMessage:
    sender: str
    text: str
    message_id: str


class Messenger(Protocol):
    def send_text(self, to: str, text: str) -> dict: ...


def parse_webhook(payload: dict) -> list[IncomingMessage]:
    """Reads Meta's webhook format. Keeps text messages only (ignores statuses, audio, etc.)."""
    messages = []
    for entry in payload.get("entry", []):
        for change in entry.get("changes", []):
            for msg in change.get("value", {}).get("messages", []):
                if msg.get("type") == "text":
                    messages.append(IncomingMessage(msg["from"], msg["text"]["body"], msg["id"]))
    return messages


class CloudApiWhatsApp:
    """Official Meta WhatsApp. Requires WHATSAPP_TOKEN and WHATSAPP_PHONE_NUMBER_ID."""

    def __init__(self, token: str, phone_number_id: str, client: httpx.Client | None = None):
        self.token, self.phone_number_id = token, phone_number_id
        self.client = client or httpx.Client(timeout=15)

    def send_text(self, to: str, text: str) -> dict:
        r = self.client.post(
            f"{GRAPH_URL}/{self.phone_number_id}/messages",
            headers={"Authorization": f"Bearer {self.token}"},
            json={"messaging_product": "whatsapp", "to": to, "type": "text", "text": {"body": text}},
        )
        r.raise_for_status()
        return r.json()


class MockWhatsApp:
    """Simulator: stores and logs the messages that would be sent. Nothing leaves the machine."""

    def __init__(self):
        self.outbox: list[tuple[str, str]] = []

    def send_text(self, to: str, text: str) -> dict:
        self.outbox.append((to, text))
        log.info("[SIMULATED] message to %s: %s", to, text)
        return {"messages": [{"id": f"mock.{len(self.outbox)}"}]}


def make_messenger(settings) -> Messenger:
    if settings.whatsapp_mode == "cloud_api":
        return CloudApiWhatsApp(settings.whatsapp_token, settings.phone_number_id)
    return MockWhatsApp()
