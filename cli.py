"""Terminal chat simulator: try the agent without setting up WhatsApp.

Usage:  python cli.py            (offline mode, no API key)
        LLM_PROVIDER=ollama python cli.py
"""
from app.agent import SupportAgent
from app.config import Settings
from app.knowledge import KnowledgeBase
from app.llm import make_provider


def main():
    settings = Settings()
    agent = SupportAgent(KnowledgeBase.load(settings.knowledge_base), make_provider(settings))
    print(f"Agent ready (AI: {agent.llm.name}). Type 'exit' to quit, '/bot' to reactivate the bot.\n")
    while True:
        msg = input("You: ").strip()
        if msg.lower() in {"exit", "quit"}:
            break
        if msg == "/bot":
            agent.release("terminal")
            print("(bot reactivated)\n")
            continue
        reply = agent.handle("terminal", msg)
        if reply is None:
            print("(a human agent is handling this chat; the bot stays silent)\n")
            continue
        print(f"Bot: {reply.text}\n")


if __name__ == "__main__":
    main()
