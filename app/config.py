import os
from dataclasses import dataclass, field


@dataclass
class Settings:
    # mock = simulador (padrão, não conecta em nada) | cloud_api = WhatsApp oficial da Meta
    whatsapp_mode: str = field(default_factory=lambda: os.getenv("WHATSAPP_MODE", "mock"))
    verify_token: str = field(default_factory=lambda: os.getenv("WHATSAPP_VERIFY_TOKEN", "meu-token-de-verificacao"))
    whatsapp_token: str = field(default_factory=lambda: os.getenv("WHATSAPP_TOKEN", ""))
    phone_number_id: str = field(default_factory=lambda: os.getenv("WHATSAPP_PHONE_NUMBER_ID", ""))
    llm_provider: str = field(default_factory=lambda: os.getenv("LLM_PROVIDER", "offline"))
    llm_model: str = field(default_factory=lambda: os.getenv("LLM_MODEL", ""))
    openai_api_key: str = field(default_factory=lambda: os.getenv("OPENAI_API_KEY", ""))
    anthropic_api_key: str = field(default_factory=lambda: os.getenv("ANTHROPIC_API_KEY", ""))
    ollama_url: str = field(default_factory=lambda: os.getenv("OLLAMA_URL", "http://localhost:11434"))
    knowledge_base: str = field(default_factory=lambda: os.getenv("KNOWLEDGE_BASE", "knowledge_base.yaml"))
