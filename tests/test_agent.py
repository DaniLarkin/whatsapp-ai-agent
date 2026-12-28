"""Testes de qualidade das respostas: o bot responde certo, não inventa e sabe passar para um humano."""
import pytest

from app.agent import SupportAgent
from app.knowledge import KnowledgeBase
from app.llm import OfflineProvider, LLMProvider


@pytest.fixture
def kb():
    return KnowledgeBase.load("knowledge_base.yaml")


@pytest.fixture
def agent(kb):
    return SupportAgent(kb, OfflineProvider())


@pytest.mark.parametrize("message, expected", [
    ("Que horas vocês abrem no sábado?", "sábados das 9h"),
    ("qual o endereço?", "Rua das Flores"),
    ("quanto custa a limpeza de pele", "R$ 150"),
    ("Quanto é a massagem?", "R$ 130"),
    ("vocês aceitam pix?", "Pix"),
    ("Preciso remarcar minha sessão", "24 horas"),
    ("QUAIS SERVIÇOS VOCÊS FAZEM", "drenagem"),
])
def test_answers_from_knowledge_base(agent, message, expected):
    reply = agent.handle("5511999990000", message)
    assert expected in reply.text
    assert reply.handoff is False


def test_price_question_does_not_mix_services(agent):
    reply = agent.handle("u1", "quanto custa a massagem relaxante")
    assert "R$ 130" in reply.text and "R$ 150" not in reply.text


def test_unknown_question_goes_to_human_instead_of_inventing(agent):
    reply = agent.handle("u2", "vocês vendem passagem aérea para Lisboa?")
    assert reply.handoff and reply.source == "fallback"


def test_customer_can_ask_for_human(agent):
    reply = agent.handle("u3", "quero falar com um atendente")
    assert reply.handoff and reply.source == "handoff"


def test_bot_stays_silent_after_handoff_until_released(agent):
    agent.handle("u4", "quero falar com um humano")
    assert agent.handle("u4", "qual o horário?") is None
    agent.release("u4")
    assert "9h" in agent.handle("u4", "qual o horário?").text


def test_empty_message_is_ignored(agent):
    assert agent.handle("u5", "   ") is None


def test_llm_failure_hands_off_gracefully(kb):
    class BrokenLLM(LLMProvider):
        name = "broken"

        def generate(self, *args):
            raise TimeoutError("api down")

    reply = SupportAgent(kb, BrokenLLM()).handle("u6", "qual o horário?")
    assert reply.handoff and reply.source == "error"


def test_conversation_history_is_sent_to_llm(kb):
    seen = []

    class SpyLLM(LLMProvider):
        name = "spy"

        def generate(self, context, history, message):
            seen.append(list(history))
            return "ok"

    agent = SupportAgent(kb, SpyLLM())
    agent.handle("u7", "qual o horário?")
    agent.handle("u7", "e o endereço?")
    assert seen[1][0]["content"] == "qual o horário?"


def test_histories_are_separated_per_customer(kb):
    agent = SupportAgent(kb, OfflineProvider())
    agent.handle("a", "qual o horário?")
    assert len(agent.history["b"]) == 0
