"""Demonstração completa sem conectar em nada.

Envia para a API mensagens no MESMO formato que a Meta envia (webhook) e mostra as respostas.
É exatamente o caminho que uma mensagem real faz; só o envio final é simulado.

Uso:  python examples/simular_conversa.py
"""
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
logging.disable(logging.INFO)

from fastapi.testclient import TestClient  # noqa: E402

from app.config import Settings  # noqa: E402
from app.main import create_app  # noqa: E402

CONVERSA = [
    ("5511911112222", "Oi! Vocês abrem no sábado?"),
    ("5511911112222", "e quanto custa a limpeza de pele?"),
    ("5511911112222", "aceitam pix?"),
    ("5511933334444", "Vocês fazem tatuagem?"),
    ("5511955556666", "quero falar com um atendente, por favor"),
    ("5511955556666", "alô?"),
]


def webhook(sender: str, text: str, n: int) -> dict:
    return {"object": "whatsapp_business_account", "entry": [{"changes": [{"value": {
        "messaging_product": "whatsapp",
        "messages": [{"from": sender, "id": f"wamid.demo{n}", "type": "text", "text": {"body": text}}],
    }}]}]}


def main():
    app = create_app(Settings())
    client, outbox = TestClient(app), app.state.whatsapp.outbox
    print(f"IA: {app.state.agent.llm.name} | WhatsApp: {type(app.state.whatsapp).__name__}\n")
    for n, (sender, text) in enumerate(CONVERSA):
        before = len(outbox)
        client.post("/webhook", json=webhook(sender, text, n))
        print(f"👤 {sender[-4:]}: {text}")
        print(f"🤖 {outbox[-1][1]}\n" if len(outbox) > before else "🤖 (em silêncio: atendente humano assumiu)\n")


if __name__ == "__main__":
    main()
