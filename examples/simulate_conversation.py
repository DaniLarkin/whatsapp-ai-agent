"""Full end-to-end demo that connects to nothing.

Posts messages to the API in the SAME format Meta's webhook uses and prints the replies.
It is exactly the path a real message takes; only the final send is simulated.

Usage:  python examples/simulate_conversation.py
"""
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
logging.disable(logging.INFO)

from fastapi.testclient import TestClient  # noqa: E402

from app.config import Settings  # noqa: E402
from app.main import create_app  # noqa: E402

CONVERSATION = [
    ("5511911112222", "Hi! Are you open on Saturday?"),
    ("5511911112222", "and how much is the facial cleansing?"),
    ("5511911112222", "do you accept pix?"),
    ("5511933334444", "Do you do tattoos?"),
    ("5511955556666", "I'd like to talk to an agent, please"),
    ("5511955556666", "hello?"),
]


def webhook(sender: str, text: str, n: int) -> dict:
    return {"object": "whatsapp_business_account", "entry": [{"changes": [{"value": {
        "messaging_product": "whatsapp",
        "messages": [{"from": sender, "id": f"wamid.demo{n}", "type": "text", "text": {"body": text}}],
    }}]}]}


def main():
    app = create_app(Settings())
    client, outbox = TestClient(app), app.state.whatsapp.outbox
    print(f"AI: {app.state.agent.llm.name} | WhatsApp: {type(app.state.whatsapp).__name__}\n")
    for n, (sender, text) in enumerate(CONVERSATION):
        before = len(outbox)
        client.post("/webhook", json=webhook(sender, text, n))
        print(f"👤 {sender[-4:]}: {text}")
        print(f"🤖 {outbox[-1][1]}\n" if len(outbox) > before else "🤖 (silent: a human agent took over)\n")


if __name__ == "__main__":
    main()
