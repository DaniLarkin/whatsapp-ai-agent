"""Canal de mensagens: WhatsApp Cloud API (real) ou simulador (demo, sem conectar em nada).

Para usar outro provedor (Z-API, Twilio, Evolution API...), crie uma classe com
`send_text(to, text)` e uma função que leia o webhook dele. O agente não muda.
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
    """Lê o formato de webhook da Meta. Extrai só mensagens de texto (ignora status, áudio etc.)."""
    messages = []
    for entry in payload.get("entry", []):
        for change in entry.get("changes", []):
            for msg in change.get("value", {}).get("messages", []):
                if msg.get("type") == "text":
                    messages.append(IncomingMessage(msg["from"], msg["text"]["body"], msg["id"]))
    return messages


class CloudApiWhatsApp:
    """WhatsApp oficial da Meta. Precisa de WHATSAPP_TOKEN e WHATSAPP_PHONE_NUMBER_ID."""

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
    """Simulador: guarda e mostra no log as mensagens que seriam enviadas. Nada sai da máquina."""

    def __init__(self):
        self.outbox: list[tuple[str, str]] = []

    def send_text(self, to: str, text: str) -> dict:
        self.outbox.append((to, text))
        log.info("[SIMULADO] mensagem para %s: %s", to, text)
        return {"messages": [{"id": f"mock.{len(self.outbox)}"}]}


def make_messenger(settings) -> Messenger:
    if settings.whatsapp_mode == "cloud_api":
        return CloudApiWhatsApp(settings.whatsapp_token, settings.phone_number_id)
    return MockWhatsApp()


# compatibilidade com o nome antigo
WhatsAppClient = CloudApiWhatsApp
