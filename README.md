# 🤖 WhatsApp AI Agent: atendimento automático com IA

Agente de atendimento para WhatsApp que responde clientes com IA **usando somente a base de conhecimento do negócio**.
Quando o cliente pede, ou quando a resposta não está na base, a conversa passa para um atendente humano.

![CI](../../actions/workflows/ci.yml/badge.svg)

## O que ele faz

- Recebe mensagens pela **WhatsApp Cloud API** (Meta) via webhook (FastAPI).
- Busca a resposta numa **base de conhecimento em YAML**, fácil de editar sem programar.
- Gera respostas humanizadas com **OpenAI, Claude (Anthropic) ou Ollama** (modelo local, sem custo por mensagem).
- **Não inventa**: se a informação não está na base, encaminha para um humano.
- **Passagem para humano** quando o cliente pede ("quero falar com um atendente"). O bot fica em silêncio até ser reativado.
- **Memória por cliente**: cada conversa tem o seu próprio histórico.
- **Robusto**: ignora eventos duplicados da Meta, áudios e confirmações de leitura. Se a IA cair, avisa o cliente e passa para um humano.

## Arquitetura

```
WhatsApp ──► Meta Cloud API ──► POST /webhook (FastAPI)
                                     │
                                     ▼
                              SupportAgent
                     ┌───────────┼──────────────┐
                     ▼           ▼              ▼
            pediu humano?   base YAML    IA (OpenAI / Claude / Ollama)
                     │           │              │
                     └───────────┴──── resposta ┴──► WhatsApp
```

## Rodando em 1 minuto (sem chave de API)

```bash
pip install -r requirements.txt
python cli.py          # conversa no terminal, modo offline
```

```
Você: quanto custa a limpeza de pele?
Bot: A limpeza de pele custa R$ 150 e dura cerca de 1h10.
Você: quero falar com um atendente
Bot: Claro! Vou te passar para um atendente humano agora...
```

### Demonstração completa (webhook → agente → resposta)

```bash
python examples/simular_conversa.py
```

Esse script envia para a API mensagens **no mesmo formato do webhook da Meta** e mostra as respostas.
É o mesmo caminho de uma mensagem real; só o envio final é simulado (`MockWhatsApp`).

## Modo demonstração x APIs reais

Por padrão o projeto roda **100% simulado**: não precisa de conta, chave ou internet. Para usar as plataformas
reais, basta mudar variáveis no `.env`. O código do agente continua o mesmo.

| Peça | Demonstração (padrão) | Real | Onde fica |
|---|---|---|---|
| WhatsApp | `WHATSAPP_MODE=mock` | `WHATSAPP_MODE=cloud_api` + `WHATSAPP_TOKEN` + `WHATSAPP_PHONE_NUMBER_ID` | `app/whatsapp.py` |
| IA | `LLM_PROVIDER=offline` | `openai`, `anthropic` ou `ollama` + chave | `app/llm.py` |
| Conteúdo | `knowledge_base.yaml` de exemplo | o mesmo arquivo, com os dados do cliente | `knowledge_base.yaml` |

### Passo a passo para o WhatsApp real

```bash
cp .env.example .env          # preencha os tokens e mude WHATSAPP_MODE=cloud_api
export $(cat .env | xargs)
uvicorn app.main:app --port 8000
```

1. No [Meta for Developers](https://developers.facebook.com/), crie um app com o produto **WhatsApp**.
2. Configure o webhook para `https://SEU-DOMINIO/webhook` com o mesmo `WHATSAPP_VERIFY_TOKEN`.
3. Escolha a IA em `LLM_PROVIDER`.
4. Edite o `knowledge_base.yaml` com as informações do negócio.

### Outro provedor de WhatsApp (Z-API, Twilio, Evolution API...)

Crie em `app/whatsapp.py` uma classe com o método `send_text(to, text)` e uma função que leia o webhook desse
provedor. Depois registre a classe em `make_messenger()`. O agente, a base e os testes não mudam.

Para devolver a conversa ao bot depois do atendimento humano: `POST /handoff/{numero}/release`.

## Testes

```bash
pytest -q
```

22 testes automatizados cobrem **a qualidade das respostas** (preço certo para cada serviço, sem misturar
informações), a passagem para humano, a falha da IA, o histórico por cliente, a verificação da Meta,
os eventos duplicados e as mensagens que não são texto. Eles rodam no GitHub Actions a cada push.

## Stack

Python 3.11+ · FastAPI · httpx · PyYAML · pytest · GitHub Actions

---
Feito por **Danielli Larkin**: QA & AI Engineer com 10 anos de experiência em qualidade de software e agentes de IA.
