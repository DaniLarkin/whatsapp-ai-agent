"""AI providers: OpenAI, Anthropic (Claude), Ollama (local) or offline mode."""
from __future__ import annotations

import httpx

SYSTEM_PROMPT = (
    "You are the virtual assistant of the business described in the context. Reply in the customer's "
    "language, briefly (up to 3 sentences), in a friendly, human tone. Use ONLY the information in the "
    "context. If the answer is not in the context, say you will hand the question over to a human agent. "
    "Never make up prices, deadlines or policies."
)


class LLMProvider:
    name = "base"

    def generate(self, context: str, history: list[dict], message: str) -> str:
        raise NotImplementedError

    @staticmethod
    def build_messages(context: str, history: list[dict], message: str) -> list[dict]:
        return [*history[-6:], {"role": "user", "content": f"Context:\n{context}\n\nCustomer: {message}"}]


class OfflineProvider(LLMProvider):
    """No API key needed: replies with the best answer from the knowledge base. Useful for demos and tests."""
    name = "offline"

    def generate(self, context: str, history: list[dict], message: str) -> str:
        answers = [line[3:] for line in context.splitlines() if line.startswith("A: ")]
        return answers[0] if answers else ""


class OpenAIProvider(LLMProvider):
    name = "openai"

    def __init__(self, api_key: str, model: str = "gpt-4o-mini", client: httpx.Client | None = None):
        self.api_key, self.model = api_key, model
        self.client = client or httpx.Client(timeout=30)

    def generate(self, context, history, message):
        r = self.client.post(
            "https://api.openai.com/v1/chat/completions",
            headers={"Authorization": f"Bearer {self.api_key}"},
            json={"model": self.model, "temperature": 0.2,
                  "messages": [{"role": "system", "content": SYSTEM_PROMPT},
                               *self.build_messages(context, history, message)]},
        )
        r.raise_for_status()
        return r.json()["choices"][0]["message"]["content"].strip()


class AnthropicProvider(LLMProvider):
    name = "anthropic"

    def __init__(self, api_key: str, model: str = "claude-haiku-5-5", client: httpx.Client | None = None):
        self.api_key, self.model = api_key, model
        self.client = client or httpx.Client(timeout=30)

    def generate(self, context, history, message):
        r = self.client.post(
            "https://api.anthropic.com/v1/messages",
            headers={"x-api-key": self.api_key, "anthropic-version": "2023-06-01"},
            json={"model": self.model, "max_tokens": 300, "system": SYSTEM_PROMPT,
                  "messages": self.build_messages(context, history, message)},
        )
        r.raise_for_status()
        return r.json()["content"][0]["text"].strip()


class OllamaProvider(LLMProvider):
    """Model running locally (e.g. llama3.2), no cost per message."""
    name = "ollama"

    def __init__(self, base_url: str = "http://localhost:11434", model: str = "llama3.2", client: httpx.Client | None = None):
        self.base_url, self.model = base_url.rstrip("/"), model
        self.client = client or httpx.Client(timeout=60)

    def generate(self, context, history, message):
        r = self.client.post(
            f"{self.base_url}/api/chat",
            json={"model": self.model, "stream": False,
                  "messages": [{"role": "system", "content": SYSTEM_PROMPT},
                               *self.build_messages(context, history, message)]},
        )
        r.raise_for_status()
        return r.json()["message"]["content"].strip()


def make_provider(settings) -> LLMProvider:
    if settings.llm_provider == "openai" and settings.openai_api_key:
        return OpenAIProvider(settings.openai_api_key, settings.llm_model or "gpt-4o-mini")
    if settings.llm_provider == "anthropic" and settings.anthropic_api_key:
        return AnthropicProvider(settings.anthropic_api_key, settings.llm_model or "claude-haiku-5-5")
    if settings.llm_provider == "ollama":
        return OllamaProvider(settings.ollama_url, settings.llm_model or "llama3.2")
    return OfflineProvider()
