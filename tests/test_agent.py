"""Answer-quality tests: the bot answers correctly, never makes things up, and knows when to hand off."""
import pytest

from app.agent import SupportAgent
from app.knowledge import KnowledgeBase
from app.llm import LLMProvider, OfflineProvider


@pytest.fixture
def kb():
    return KnowledgeBase.load("knowledge_base.yaml")


@pytest.fixture
def agent(kb):
    return SupportAgent(kb, OfflineProvider())


@pytest.mark.parametrize("message, expected", [
    ("Are you open on Saturday?", "Saturdays from 9am"),
    ("what's the address?", "123 Flores Street"),
    ("how much is the facial cleansing", "R$ 150"),
    ("How much does the massage cost?", "R$ 130"),
    ("do you accept pix?", "Pix"),
    ("I need to reschedule my session", "24 hours"),
    ("WHICH SERVICES DO YOU OFFER", "drainage"),
])
def test_answers_from_knowledge_base(agent, message, expected):
    reply = agent.handle("5511999990000", message)
    assert expected in reply.text
    assert reply.handoff is False


def test_price_question_does_not_mix_services(agent):
    reply = agent.handle("u1", "how much is the relaxing massage")
    assert "R$ 130" in reply.text and "R$ 150" not in reply.text


def test_unknown_question_goes_to_human_instead_of_inventing(agent):
    reply = agent.handle("u2", "do you sell plane tickets to Lisbon?")
    assert reply.handoff and reply.source == "fallback"


def test_customer_can_ask_for_human(agent):
    reply = agent.handle("u3", "I want to talk to an agent")
    assert reply.handoff and reply.source == "handoff"


def test_bot_stays_silent_after_handoff_until_released(agent):
    agent.handle("u4", "can I speak to a human?")
    assert agent.handle("u4", "what are your opening hours?") is None
    agent.release("u4")
    assert "9am" in agent.handle("u4", "what are your opening hours?").text


def test_empty_message_is_ignored(agent):
    assert agent.handle("u5", "   ") is None


def test_llm_failure_hands_off_gracefully(kb):
    class BrokenLLM(LLMProvider):
        name = "broken"

        def generate(self, *args):
            raise TimeoutError("api down")

    reply = SupportAgent(kb, BrokenLLM()).handle("u6", "what are your opening hours?")
    assert reply.handoff and reply.source == "error"


def test_conversation_history_is_sent_to_llm(kb):
    seen = []

    class SpyLLM(LLMProvider):
        name = "spy"

        def generate(self, context, history, message):
            seen.append(list(history))
            return "ok"

    agent = SupportAgent(kb, SpyLLM())
    agent.handle("u7", "what are your opening hours?")
    agent.handle("u7", "and the address?")
    assert seen[1][0]["content"] == "what are your opening hours?"


def test_histories_are_separated_per_customer(kb):
    agent = SupportAgent(kb, OfflineProvider())
    agent.handle("a", "what are your opening hours?")
    assert len(agent.history["b"]) == 0
