"""Base de conhecimento simples em YAML, com busca por similaridade de palavras."""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path

import yaml

STOPWORDS = {
    "a", "o", "as", "os", "de", "da", "do", "das", "dos", "e", "em", "no", "na",
    "um", "uma", "para", "pra", "por", "com", "que", "qual", "quais", "voces",
    "vcs", "eu", "me", "meu", "minha", "se", "tem", "ter", "é", "e", "ou", "oi",
    "ola", "bom", "boa", "dia", "tarde", "noite", "como", "posso", "gostaria",
}


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFKD", text.lower())
    text = "".join(c for c in text if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9 ]+", " ", text)


def tokens(text: str) -> set[str]:
    return {t for t in normalize(text).split() if t not in STOPWORDS and len(t) > 1}


@dataclass
class FAQ:
    question: str
    answer: str
    keywords: list[str]

    def score(self, message: str) -> float:
        msg = tokens(message)
        if not msg:
            return 0.0
        target = tokens(self.question) | tokens(" ".join(self.keywords))
        overlap = msg & target
        # prefix match helps with plurals and verb forms ("horarios" ~ "horario")
        fuzzy = {m for m in msg - overlap for t in target if len(m) > 3 and (m.startswith(t[:4]) or t.startswith(m[:4]))}
        return (len(overlap) + 0.5 * len(fuzzy)) / len(msg)


class KnowledgeBase:
    def __init__(self, business: dict, faqs: list[FAQ], handoff_keywords: list[str]):
        self.business = business
        self.faqs = faqs
        self.handoff_keywords = [normalize(k) for k in handoff_keywords]

    @classmethod
    def load(cls, path: str | Path) -> "KnowledgeBase":
        data = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
        faqs = [FAQ(f["question"], f["answer"], f.get("keywords", [])) for f in data["faqs"]]
        return cls(data["business"], faqs, data.get("handoff_keywords", []))

    def search(self, message: str, top_k: int = 3, min_score: float = 0.25) -> list[FAQ]:
        ranked = sorted(self.faqs, key=lambda f: f.score(message), reverse=True)
        return [f for f in ranked[:top_k] if f.score(message) >= min_score]

    def wants_human(self, message: str) -> bool:
        msg = normalize(message)
        return any(k in msg for k in self.handoff_keywords)

    def as_context(self, faqs: list[FAQ]) -> str:
        lines = [f"Empresa: {self.business['name']}", f"Sobre: {self.business['description']}"]
        lines += [f"P: {f.question}\nR: {f.answer}" for f in faqs]
        return "\n".join(lines)
