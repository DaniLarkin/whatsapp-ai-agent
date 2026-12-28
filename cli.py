"""Simulador de conversa no terminal: teste o agente sem configurar o WhatsApp.

Uso:  python cli.py            (modo offline, sem chave de API)
      LLM_PROVIDER=ollama python cli.py
"""
from app.agent import SupportAgent
from app.config import Settings
from app.knowledge import KnowledgeBase
from app.llm import make_provider


def main():
    settings = Settings()
    agent = SupportAgent(KnowledgeBase.load(settings.knowledge_base), make_provider(settings))
    print(f"Agente pronto (IA: {agent.llm.name}). Digite 'sair' para encerrar.\n")
    while True:
        msg = input("Você: ").strip()
        if msg.lower() in {"sair", "exit", "quit"}:
            break
        reply = agent.handle("terminal", msg)
        if reply is None:
            print("(conversa com atendente humano; bot em silêncio. Digite /bot para reativar)")
            continue
        print(f"Bot: {reply.text}\n")
        if msg == "/bot":
            agent.release("terminal")


if __name__ == "__main__":
    main()
