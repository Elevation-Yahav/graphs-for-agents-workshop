"""Step 4: run every question through both retrievers and print what each one saw and said.

  python -m exercise1.compare                           # your exercise1/graph_rag.py
  python -m exercise1.compare --question q3             # one question
  python -m exercise1.compare --show-context            # also print the retrieved context
  python -m exercise1.compare --vector-only --question q3   # opening experiment: no graph code needed
"""
from __future__ import annotations

import argparse
import importlib
import re

from common import llm
from common.data import load_corpus, load_questions
from exercise1.vector_rag import VectorRAG, answer


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--solution", action="store_true", help="use solutions/exercise1/graph_rag.py (instructors)")
    parser.add_argument("--vector-only", action="store_true", help="run only the vector retriever")
    parser.add_argument("--question", help="run one question id, e.g. q3")
    parser.add_argument("--hops", type=int, default=2)
    parser.add_argument("--show-context", action="store_true")
    args = parser.parse_args()

    docs = load_corpus()
    retrievers = [("vector", VectorRAG(docs))]
    if not args.vector_only:
        module = importlib.import_module("solutions.exercise1.graph_rag" if args.solution else "exercise1.graph_rag")
        graph = module.GraphRAG(docs, hops=args.hops)
        retrievers.append(("graph", graph))
        print(f"Graph: {graph.stats}\n")

    rows = []
    for q in load_questions():
        if args.question and q["id"] != args.question:
            continue
        print("=" * 80)
        print(f"{q['id']} ({q['type']}): {q['question']}")
        sizes = {}
        for name, retriever in retrievers:
            context = retriever.retrieve(q["question"])
            sizes[name] = llm.approx_tokens(context)
            print(f"\n--- {name} RAG ({sizes[name]} context tokens) ---")
            if name == "vector":
                print("Retrieved: " + ", ".join(re.findall(r"^\[(.+)\]$", context, re.M)))
            if args.show_context:
                print(context, "\n")
            print(answer(q["question"], context))
        print(f"\nExpected: {q['expected'].strip()}\n")
        rows.append((q["id"], q["type"], sizes.get("vector", ""), sizes.get("graph", "")))

    print("=" * 80)
    print("Fill in 'correct?' yourself:\n")
    print("| Question | Type | Vector correct? | Graph correct? | Vector tokens | Graph tokens |")
    print("| --- | --- | --- | --- | --- | --- |")
    for qid, qtype, v_tok, g_tok in rows:
        print(f"| {qid} | {qtype} | | | {v_tok} | {g_tok} |")
    print(f"\nLLM usage this run: {llm.USAGE}")


if __name__ == "__main__":
    main()
