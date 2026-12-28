"""Regras do atendimento: encaminhamento humano, busca na base, IA e memória da conversa."""
from __future__ import annotations

import logging
from collections import defaultdict, deque
from dataclasses import dataclass

from .knowledge import KnowledgeBase
from .llm import LLMProvider

log = logging.getLogger(__name__)

HANDOFF_REPLY = "Claro! Vou te passar para um atendente humano agora. Em instantes alguém continua por aqui. 🙂"
FALLBACK_REPLY = (
    "Não encontrei essa informação aqui. Vou encaminhar sua pergunta para um atendente humano, "
    "que te responde em breve."
)
ERROR_REPLY = "Tive um probleminha técnico agora. Já avisei a equipe e um atendente vai te responder em breve."


@dataclass
class Reply:
    text: str
    handoff: bool = False
    source: str = "ai"  # ai | handoff | fallback | error


class SupportAgent:
    def __init__(self, kb: KnowledgeBase, llm: LLMProvider, history_size: int = 10):
        self.kb, self.llm = kb, llm
        self.history: dict[str, deque] = defaultdict(lambda: deque(maxlen=history_size))
        self.human_mode: set[str] = set()

    def handle(self, user_id: str, message: str) -> Reply | None:
        message = (message or "").strip()
        if not message:
            return None
        if user_id in self.human_mode:
            return None  # um humano assumiu a conversa: o bot fica em silêncio

        if self.kb.wants_human(message):
            self.human_mode.add(user_id)
            return Reply(HANDOFF_REPLY, handoff=True, source="handoff")

        faqs = self.kb.search(message)
        if not faqs:
            self.human_mode.add(user_id)
            return Reply(FALLBACK_REPLY, handoff=True, source="fallback")

        history = list(self.history[user_id])
        try:
            text = self.llm.generate(self.kb.as_context(faqs), history, message) or FALLBACK_REPLY
        except Exception:  # noqa: BLE001 - qualquer falha da IA não pode derrubar o atendimento
            log.exception("LLM failure for %s", user_id)
            self.human_mode.add(user_id)
            return Reply(ERROR_REPLY, handoff=True, source="error")

        self.history[user_id].extend([{"role": "user", "content": message},
                                      {"role": "assistant", "content": text}])
        return Reply(text)

    def release(self, user_id: str) -> None:
        """Atendente humano devolve a conversa para o bot."""
        self.human_mode.discard(user_id)
