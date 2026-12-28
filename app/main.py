"""FastAPI app that receives the WhatsApp webhook and replies through the agent."""
from __future__ import annotations

import logging

from fastapi import BackgroundTasks, FastAPI, HTTPException, Query, Request
from fastapi.responses import PlainTextResponse

from .agent import SupportAgent
from .config import Settings
from .knowledge import KnowledgeBase
from .llm import make_provider
from .whatsapp import Messenger, make_messenger, parse_webhook

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("whatsapp-ai-agent")


def create_app(settings: Settings | None = None, agent: SupportAgent | None = None,
               whatsapp: Messenger | None = None) -> FastAPI:
    settings = settings or Settings()
    agent = agent or SupportAgent(KnowledgeBase.load(settings.knowledge_base), make_provider(settings))
    whatsapp = whatsapp or make_messenger(settings)
    seen_ids: set[str] = set()  # Meta may resend the same event; avoid replying twice

    app = FastAPI(title="WhatsApp AI Agent")
    app.state.agent = agent

    app.state.whatsapp = whatsapp

    @app.get("/health")
    def health():
        return {"status": "ok", "llm": agent.llm.name, "whatsapp": type(whatsapp).__name__}

    @app.get("/webhook", response_class=PlainTextResponse)
    def verify(mode: str = Query(alias="hub.mode"), token: str = Query(alias="hub.verify_token"),
               challenge: str = Query(alias="hub.challenge")):
        if mode == "subscribe" and token == settings.verify_token:
            return challenge
        raise HTTPException(status_code=403, detail="invalid verify token")

    def process(sender: str, text: str):
        reply = agent.handle(sender, text)
        if reply:
            log.info("reply to %s (%s): %s", sender, reply.source, reply.text)
            whatsapp.send_text(sender, reply.text)

    @app.post("/webhook")
    async def receive(request: Request, background: BackgroundTasks):
        payload = await request.json()
        for msg in parse_webhook(payload):
            if msg.message_id in seen_ids:
                continue
            seen_ids.add(msg.message_id)
            background.add_task(process, msg.sender, msg.text)
        return {"status": "received"}  # reply fast: Meta expects a 200 within a few seconds

    @app.post("/handoff/{user_id}/release")
    def release(user_id: str):
        agent.release(user_id)
        return {"status": "bot reactivated", "user": user_id}

    return app


app = create_app()  # uvicorn app.main:app
