"""Thin, provider-agnostic LLM helpers shared by every exercise.

Configuration (environment variables):
  ANTHROPIC_API_KEY or OPENAI_API_KEY   picks the provider automatically
  LLM_PROVIDER    force "anthropic", "openai" or "mock"
  LLM_MODEL       override the default model for the provider
  EMBEDDINGS      "openai" or "tfidf" (default: openai if OPENAI_API_KEY is set, else tfidf)

Nothing here is the point of the workshop. Students call chat(), chat_json() and Embedder.
"""
from __future__ import annotations

import json
import math
import os
import re
from collections import Counter
from typing import Callable

import numpy as np

DEFAULT_MODELS = {"anthropic": "claude-haiku-5-5", "openai": "gpt-4.1-mini"}


def _detect_provider() -> str | None:
    if os.getenv("LLM_PROVIDER"):
        return os.getenv("LLM_PROVIDER")
    if os.getenv("ANTHROPIC_API_KEY"):
        return "anthropic"
    if os.getenv("OPENAI_API_KEY"):
        return "openai"
    return None


PROVIDER = _detect_provider()
MODEL = os.getenv("LLM_MODEL") or DEFAULT_MODELS.get(PROVIDER or "", "")

# Running totals, so exercises can report cost. Providers report real token counts.
USAGE = {"calls": 0, "input_tokens": 0, "output_tokens": 0}

_client = None
_mock_handler: Callable[[str, str | None], str] | None = None


def set_mock(handler: Callable[[str, str | None], str]) -> None:
    """Route every chat() call to handler(prompt, system). Used for offline dry runs and tests."""
    global PROVIDER, _mock_handler
    PROVIDER = "mock"
    _mock_handler = handler


def approx_tokens(text: str) -> int:
    """Rough token count (about 4 characters per token). Good enough to compare prompt sizes."""
    return max(1, len(text) // 4)


def _get_client():
    global _client
    if _client is None:
        if PROVIDER == "anthropic":
            import anthropic

            _client = anthropic.Anthropic()
        elif PROVIDER == "openai":
            import openai

            _client = openai.OpenAI()
        else:
            raise RuntimeError(
                "No LLM provider configured. Set ANTHROPIC_API_KEY or OPENAI_API_KEY (see README)."
            )
    return _client


def chat(prompt: str, system: str | None = None, max_tokens: int = 1500) -> str:
    """Send one user message and return the model's text reply."""
    USAGE["calls"] += 1
    if PROVIDER == "mock":
        if _mock_handler is None:
            raise RuntimeError("LLM_PROVIDER=mock but no handler set; call llm.set_mock(fn).")
        reply = _mock_handler(prompt, system)
        USAGE["input_tokens"] += approx_tokens(prompt + (system or ""))
        USAGE["output_tokens"] += approx_tokens(reply)
        return reply

    client = _get_client()
    if PROVIDER == "anthropic":
        kwargs = {"model": MODEL, "max_tokens": max_tokens, "messages": [{"role": "user", "content": prompt}]}
        if system:
            kwargs["system"] = system
        resp = client.messages.create(**kwargs)
        USAGE["input_tokens"] += resp.usage.input_tokens
        USAGE["output_tokens"] += resp.usage.output_tokens
        return "".join(block.text for block in resp.content if getattr(block, "type", "") == "text")

    messages = ([{"role": "system", "content": system}] if system else []) + [{"role": "user", "content": prompt}]
    resp = client.chat.completions.create(model=MODEL, messages=messages, max_completion_tokens=max_tokens)
    USAGE["input_tokens"] += resp.usage.prompt_tokens
    USAGE["output_tokens"] += resp.usage.completion_tokens
    return resp.choices[0].message.content or ""


def parse_json(text: str):
    """Pull the first JSON object or array out of a model reply (tolerates code fences and chatter)."""
    text = re.sub(r"```(?:json)?", "", text).strip()
    starts = [i for i in (text.find("{"), text.find("[")) if i != -1]
    if not starts:
        raise ValueError(f"No JSON found in reply: {text[:200]!r}")
    start = min(starts)
    closer = "}" if text[start] == "{" else "]"
    end = text.rfind(closer)
    return json.loads(text[start : end + 1])


def chat_json(prompt: str, system: str | None = None, max_tokens: int = 2000, retries: int = 1):
    """Like chat(), but parses the reply as JSON and retries once with the parse error."""
    reply = chat(prompt, system, max_tokens)
    for attempt in range(retries + 1):
        try:
            return parse_json(reply)
        except (ValueError, json.JSONDecodeError) as err:
            if attempt == retries:
                raise
            reply = chat(
                f"{prompt}\n\nYour previous reply was not valid JSON ({err}). Reply with JSON only.",
                system,
                max_tokens,
            )


# ---------------------------------------------------------------- embeddings

_WORD = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")


def _tokens(text: str) -> list[str]:
    return _WORD.findall(text.lower())


class Embedder:
    """Embeds texts as unit vectors. Call fit() on the corpus once, then embed() anything.

    Backends: OpenAI embeddings when an OpenAI key is present, otherwise a local TF-IDF model
    (no key, no download). TF-IDF is weaker but fine for this corpus and keeps setup trivial.
    """

    def __init__(self, backend: str | None = None):
        default = "openai" if os.getenv("OPENAI_API_KEY") else "tfidf"
        self.backend = backend or os.getenv("EMBEDDINGS") or default
        self.vocab: dict[str, int] = {}
        self.idf: np.ndarray | None = None

    def fit(self, texts: list[str]) -> "Embedder":
        if self.backend == "tfidf":
            docs = [set(_tokens(t)) for t in texts]
            words = sorted(set().union(*docs))
            self.vocab = {w: i for i, w in enumerate(words)}
            df = np.array([sum(w in d for d in docs) for w in words], dtype=float)
            self.idf = np.log((1 + len(docs)) / (1 + df)) + 1
        return self

    def embed(self, texts: list[str]) -> np.ndarray:
        if self.backend == "openai":
            import openai

            resp = openai.OpenAI().embeddings.create(model="text-embedding-3-small", input=texts)
            vecs = np.array([d.embedding for d in resp.data])
        else:
            if self.idf is None:
                raise RuntimeError("Call fit(corpus_texts) before embed() with the tfidf backend.")
            vecs = np.zeros((len(texts), len(self.vocab)))
            for row, text in enumerate(texts):
                for word, count in Counter(_tokens(text)).items():
                    col = self.vocab.get(word)
                    if col is not None:
                        vecs[row, col] = (1 + math.log(count)) * self.idf[col]
        norms = np.linalg.norm(vecs, axis=1, keepdims=True)
        return vecs / np.where(norms == 0, 1, norms)
