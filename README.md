# 🤖 WhatsApp AI Agent

An AI customer-support agent for WhatsApp that answers customers **using only the business's own knowledge base**.
When the customer asks for a person, or the answer isn't in the knowledge base, the chat is handed over to a human agent.

![CI](../../actions/workflows/ci.yml/badge.svg)

![Demo](docs/demo.gif)

*Demo of the project running. Full-quality video: [docs/demo.mp4](docs/demo.mp4)*

## Features

- Receives messages from the **WhatsApp Cloud API** (Meta) through a webhook (FastAPI).
- Looks up answers in a **YAML knowledge base** that anyone can edit without coding.
- Writes natural replies with **OpenAI, Claude (Anthropic) or Ollama** (a local model, no cost per message).
- **Never makes things up**: if the information isn't in the knowledge base, a human takes over.
- **Human handoff** when the customer asks ("I want to talk to an agent"). The bot stays silent until it is reactivated.
- **Per-customer memory**: each conversation keeps its own history.
- **Robust**: ignores duplicate Meta events, audio and read receipts. If the AI fails, it tells the customer and hands off.

## Architecture

```
WhatsApp ──► Meta Cloud API ──► POST /webhook (FastAPI)
                                     │
                                     ▼
                              SupportAgent
                     ┌───────────┼──────────────┐
                     ▼           ▼              ▼
            asked for a     YAML knowledge   AI (OpenAI / Claude / Ollama)
              human?            base            │
                     └───────────┴──── reply ───┴──► WhatsApp
```

## Run it in 1 minute (no API keys)

```bash
pip install -r requirements.txt
python cli.py                              # chat in the terminal, offline mode
python examples/simulate_conversation.py   # full webhook → agent → reply demo
```

```
👤 2222: Hi! Are you open on Saturday?
🤖 We are open Monday to Friday from 9am to 7pm, and on Saturdays from 9am to 1pm.

👤 4444: Do you do tattoos?
🤖 I couldn't find that information here. I'll forward your question to a human agent, who will reply shortly.

👤 6666: I'd like to talk to an agent, please
🤖 Sure! I'm passing you to a human agent now. Someone will continue here in a moment. 🙂
```

The demo posts messages to the API **in the exact format of Meta's webhook**. It is the same path a real message
takes; only the final send is simulated (`MockWhatsApp`).

## Demo mode vs. real APIs

By default everything runs **100% simulated**: no account, key or internet needed. To use the real platforms,
change a few variables in `.env`. The agent code stays the same.

| Part | Demo (default) | Real | Where |
|---|---|---|---|
| WhatsApp | `WHATSAPP_MODE=mock` | `WHATSAPP_MODE=cloud_api` + `WHATSAPP_TOKEN` + `WHATSAPP_PHONE_NUMBER_ID` | `app/whatsapp.py` |
| AI | `LLM_PROVIDER=offline` | `openai`, `anthropic` or `ollama` + key | `app/llm.py` |
| Content | sample `knowledge_base.yaml` | the same file, with the client's data | `knowledge_base.yaml` |

### Going live with WhatsApp

```bash
cp .env.example .env          # fill in the tokens and set WHATSAPP_MODE=cloud_api
export $(cat .env | xargs)
uvicorn app.main:app --port 8000
```

1. In [Meta for Developers](https://developers.facebook.com/), create an app with the **WhatsApp** product.
2. Point the webhook to `https://YOUR-DOMAIN/webhook` using the same `WHATSAPP_VERIFY_TOKEN`.
3. Pick the AI in `LLM_PROVIDER`.
4. Edit `knowledge_base.yaml` with the business information.

To hand a conversation back to the bot after a human finishes: `POST /handoff/{phone}/release`.

### Another WhatsApp provider (Z-API, Twilio, Evolution API...)

Add a class with a `send_text(to, text)` method to `app/whatsapp.py`, plus a function that reads that provider's
webhook, and register it in `make_messenger()`. The agent, knowledge base and tests don't change.

## Tests

```bash
pytest -q
```

22 automated tests cover **answer quality** (the right price for each service, no mixed-up information),
human handoff, AI failures, per-customer history, Meta verification, duplicate events and non-text messages.
They run on GitHub Actions on every push.

## Stack

Python 3.11+ · FastAPI · httpx · PyYAML · pytest · GitHub Actions

---
Built by **Danielli Larkin**: QA & AI Engineer with 10 years of experience in software quality and AI agents.
