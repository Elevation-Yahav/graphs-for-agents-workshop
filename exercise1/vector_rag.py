"""Baseline vector RAG. Provided complete: you compare against it, you don't build it.

Each corpus document is one chunk (they are short). Retrieval = cosine similarity, top k.
"""
from __future__ import annotations

import numpy as np

from common import llm

ANSWER_SYSTEM = (
    "Answer the question using only the context. If the context does not contain the answer, "
    "say what is missing instead of guessing. Be brief and name your sources."
)


def answer(question: str, context: str) -> str:
    """Shared by both retrievers so the comparison only varies the context."""
    return llm.chat(f"Context:\n{context}\n\nQuestion: {question}", system=ANSWER_SYSTEM, max_tokens=400)


class VectorRAG:
    def __init__(self, docs: list[dict], k: int = 3):
        self.docs = docs
        self.k = k
        self.embedder = llm.Embedder().fit([d["text"] for d in docs])
        self.vectors = self.embedder.embed([d["text"] for d in docs])

    def retrieve(self, question: str) -> str:
        scores = self.vectors @ self.embedder.embed([question])[0]
        top = np.argsort(scores)[::-1][: self.k]
        return "\n\n".join(f"[{self.docs[i]['id']}]\n{self.docs[i]['text']}" for i in top)
