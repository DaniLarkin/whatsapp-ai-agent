"""API tests: Meta verification, incoming messages and outgoing replies."""
import pytest
from fastapi.testclient import TestClient

from app.agent import SupportAgent
from app.config import Settings
from app.knowledge import KnowledgeBase
from app.llm import OfflineProvider
from app.main import create_app


class FakeWhatsApp:
    def __init__(self):
        self.sent = []

    def send_text(self, to, text):
        self.sent.append((to, text))


def payload(text, sender="5511988887777", msg_id="wamid.1", msg_type="text"):
    msg = {"from": sender, "id": msg_id, "type": msg_type}
    if msg_type == "text":
        msg["text"] = {"body": text}
    return {"entry": [{"changes": [{"value": {"messages": [msg]}}]}]}


@pytest.fixture
def setup():
    wa = FakeWhatsApp()
    agent = SupportAgent(KnowledgeBase.load("knowledge_base.yaml"), OfflineProvider())
    app = create_app(Settings(verify_token="secret"), agent=agent, whatsapp=wa)
    return TestClient(app), wa


def test_meta_verification_ok(setup):
    client, _ = setup
    r = client.get("/webhook", params={"hub.mode": "subscribe", "hub.verify_token": "secret", "hub.challenge": "123"})
    assert r.status_code == 200 and r.text == "123"


def test_meta_verification_rejects_wrong_token(setup):
    client, _ = setup
    r = client.get("/webhook", params={"hub.mode": "subscribe", "hub.verify_token": "wrong", "hub.challenge": "1"})
    assert r.status_code == 403


def test_message_gets_reply(setup):
    client, wa = setup
    assert client.post("/webhook", json=payload("what are your opening hours?")).status_code == 200
    assert wa.sent and wa.sent[0][0] == "5511988887777" and "9am" in wa.sent[0][1]


def test_duplicate_events_are_answered_once(setup):
    client, wa = setup
    client.post("/webhook", json=payload("what are your opening hours?", msg_id="wamid.X"))
    client.post("/webhook", json=payload("what are your opening hours?", msg_id="wamid.X"))
    assert len(wa.sent) == 1


def test_non_text_messages_are_ignored(setup):
    client, wa = setup
    client.post("/webhook", json=payload(None, msg_type="audio"))
    client.post("/webhook", json={"entry": [{"changes": [{"value": {"statuses": [{"status": "read"}]}}]}]})
    assert wa.sent == []


def test_health(setup):
    client, _ = setup
    assert client.get("/health").json() == {"status": "ok", "llm": "offline", "whatsapp": "FakeWhatsApp"}


def test_default_mode_is_simulator_and_sends_nothing_out():
    from app.whatsapp import MockWhatsApp
    app = create_app(Settings())
    assert isinstance(app.state.whatsapp, MockWhatsApp)
    TestClient(app).post("/webhook", json=payload("what is the address?"))
    assert "123 Flores Street" in app.state.whatsapp.outbox[0][1]
