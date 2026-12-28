"""Retrieval-only evaluation: hit-rate@5 over eval/questions.json.

No Claude calls, so this costs nothing. For each question we embed it with
Ollama, search Qdrant, and check whether the expected docs page is in the top 5.

Run from the project root:  python -m eval.run_eval
"""

import json
import sys
from pathlib import Path

from src.clients import DependencyError, ollama_embed, qdrant_search
from src.config import get_settings

# The question list sits in the same folder as this file.
QUESTIONS_FILE = Path(__file__).resolve().parent / "questions.json"


def main() -> int:
    settings = get_settings()
    questions = json.loads(QUESTIONS_FILE.read_text(encoding="utf-8"))
    k = settings.top_k  # 5 by default
    hits = 0
    # Reciprocal rank per question: 1/rank of the first correct page, or 0 if missed.
    # MRR is the average of these. It rewards ranking the right page first, not just finding it.
    reciprocal_ranks: list[float] = []

    try:
        for i, item in enumerate(questions, start=1):
            question = item["question"]
            expected = item["expected_url"]

            # Turn the question into a vector, then fetch the k closest chunks.
            vector = ollama_embed(settings, question)
            results = qdrant_search(settings, vector, k)

            # Each chunk stores the URL of its docs page in its payload.
            # Rank is 1-based: the first chunk is rank 1.
            urls = [r["payload"].get("url") for r in results]
            if expected in urls:
                hits += 1
                rank = urls.index(expected) + 1
                reciprocal_ranks.append(1.0 / rank)
                print(f"[{i:2}] HIT  rank {rank}: {question}")
            else:
                reciprocal_ranks.append(0.0)
                print(f"[{i:2}] MISS          : {question}")
    except DependencyError as exc:
        # Qdrant or Ollama is down. Say so clearly and stop with exit code 1.
        print(f"Qdrant or Ollama is not reachable: {exc}", file=sys.stderr)
        print("Start the stack (docker compose up) and build the index first.", file=sys.stderr)
        return 1

    total = len(questions)
    percent = (100 * hits / total) if total else 0.0
    mrr = sum(reciprocal_ranks) / total if total else 0.0
    print(f"hit-rate@{k}: {hits}/{total} ({percent:.0f}%)")
    print(f"MRR: {mrr:.3f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
