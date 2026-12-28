"""Cliente da WhatsApp Cloud API (Meta) e leitura do webhook."""
from __future__ import annotations

from dataclasses import dataclass

import httpx

GRAPH_URL = "https://graph.facebook.com/v21.0"


@dataclass
class IncomingMessage:
    sender: str
    text: str
    message_id: str


def parse_webhook(payload: dict) -> list[IncomingMessage]:
    """Extrai só as mensagens de texto; ignora status de entrega, áudio etc."""
    messages = []
    for entry in payload.get("entry", []):
        for change in entry.get("changes", []):
            for msg in change.get("value", {}).get("messages", []):
                if msg.get("type") == "text":
                    messages.append(IncomingMessage(msg["from"], msg["text"]["body"], msg["id"]))
    return messages


class WhatsAppClient:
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
