"""Support rules: human handoff, knowledge-base search, AI reply and per-customer memory."""
from __future__ import annotations

import logging
from collections import defaultdict, deque
from dataclasses import dataclass

from .knowledge import KnowledgeBase
from .llm import LLMProvider

log = logging.getLogger(__name__)

HANDOFF_REPLY = "Sure! I'm passing you to a human agent now. Someone will continue here in a moment. 🙂"
FALLBACK_REPLY = (
    "I couldn't find that information here. I'll forward your question to a human agent, "
    "who will reply shortly."
)
ERROR_REPLY = "I had a small technical problem. The team has been notified and an agent will reply soon."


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
            return None  # a human took over the conversation: the bot stays silent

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
        except Exception:  # noqa: BLE001 - an AI failure must never take the support channel down
            log.exception("LLM failure for %s", user_id)
            self.human_mode.add(user_id)
            return Reply(ERROR_REPLY, handoff=True, source="error")

        self.history[user_id].extend([{"role": "user", "content": message},
                                      {"role": "assistant", "content": text}])
        return Reply(text)

    def release(self, user_id: str) -> None:
        """A human agent hands the conversation back to the bot."""
        self.human_mode.discard(user_id)
