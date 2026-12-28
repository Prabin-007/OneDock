"""The question-answer flow: embed -> search -> ask Claude -> attach sources.

The model is told to answer only from the retrieved chunks. Source links are
attached here by code, so the model cannot invent a URL.
"""

import anthropic

from .clients import ollama_embed, qdrant_search
from .config import Settings


class ClaudeError(Exception):
    """Raised when the Claude API call fails. /ask turns this into a 502."""


SYSTEM_PROMPT = (
    "You answer questions about the FastAPI documentation. "
    "Answer ONLY from the numbered context below. "
    "If the answer is not in the context, say you don't know. "
    "Cite the sources you used as [1], [2], and so on."
)


def build_context(hits: list[dict]) -> str:
    """Number each retrieved chunk so the model can cite it as [n]."""
    blocks = []
    for n, hit in enumerate(hits, start=1):
        payload = hit["payload"]
        blocks.append(f"[{n}] {payload['heading_path']}\n{payload['text']}")
    return "\n\n".join(blocks)


def ask_claude(settings: Settings, system: str, user_text: str) -> str:
    """Send one request to Claude and return the text of its answer.

    Why the SDK: it retries on rate limits and network errors and raises typed
    errors. We turn any API failure into ClaudeError, so the route returns 502.
    """
    client = anthropic.Anthropic(
        api_key=settings.anthropic_api_key,
        timeout=settings.http_timeout_seconds * 6,  # generation is slower than a lookup
        max_retries=1,
    )
    try:
        response = client.messages.create(
            model=settings.claude_model,
            max_tokens=1024,
            system=system,
            messages=[{"role": "user", "content": user_text}],
        )
    except anthropic.APIError as exc:
        raise ClaudeError(str(exc)) from exc
    # The response is a list of blocks. Keep the text blocks only.
    return "".join(block.text for block in response.content if block.type == "text")


def answer_question(settings: Settings, question: str) -> dict:
    """Run the whole /ask flow. Raises DependencyError or ClaudeError on failure."""
    # 1. Turn the question into a vector and find the closest chunks.
    vector = ollama_embed(settings, question)
    hits = qdrant_search(settings, vector, settings.top_k)

    # 2. Ask Claude, giving it only the retrieved context.
    context = build_context(hits)
    user_text = f"Context:\n{context}\n\nQuestion: {question}"
    answer = ask_claude(settings, SYSTEM_PROMPT, user_text)

    # 3. Sources come from our own metadata, not from the model's text.
    sources = [
        {
            "n": n,
            "url": hit["payload"]["url"],
            "title": hit["payload"]["heading_path"],
        }
        for n, hit in enumerate(hits, start=1)
    ]
    return {"answer": answer, "sources": sources}
