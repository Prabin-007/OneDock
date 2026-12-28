"""FastAPI app: /health (process alive), /ready (can serve), /ask (the RAG answer).

Failure rules (see decisions.md):
- A dead Qdrant or Ollama gives 503 naming the dependency.
- A Claude API failure gives 502.
- The app keeps no "dependency is down" state, so it recovers without a restart.
"""

from fastapi import FastAPI
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from .clients import DependencyError, ollama_has_model, qdrant_point_count
from .config import get_settings
from .rag import ClaudeError, answer_question

app = FastAPI(title="OneDock", description="Answers questions about the FastAPI docs.")


class AskRequest(BaseModel):
    question: str


@app.get("/health")
def health() -> dict:
    """Liveness only: the process is up. Checks no other service.

    Why separate from /ready: a failing /health means restart the container.
    A failing /ready only means stop sending it traffic.
    """
    return {"status": "ok"}


@app.get("/ready")
def ready():
    """Readiness: every dependency and the index must be usable."""
    settings = get_settings()
    checks: dict[str, str] = {}

    try:
        points = qdrant_point_count(settings)
        if points is None:
            checks["qdrant"] = "collection missing (run ingest)"
        elif points == 0:
            checks["qdrant"] = "collection empty (run ingest)"
        else:
            checks["qdrant"] = "ok"
    except DependencyError as exc:
        checks["qdrant"] = f"down: {exc.detail}"

    try:
        checks["ollama"] = "ok" if ollama_has_model(settings) else "embedding model not pulled yet"
    except DependencyError as exc:
        checks["ollama"] = f"down: {exc.detail}"

    all_ok = all(status == "ok" for status in checks.values())
    return JSONResponse(
        status_code=200 if all_ok else 503,
        content={"ready": all_ok, "checks": checks},
    )


@app.post("/ask")
def ask(request: AskRequest):
    """Answer a question from the docs, with numbered sources."""
    settings = get_settings()
    try:
        return answer_question(settings, request.question)
    except DependencyError as exc:
        return JSONResponse(
            status_code=503,
            content={"error": "A dependency is unavailable", "dependency": exc.dependency, "detail": exc.detail},
        )
    except ClaudeError as exc:
        return JSONResponse(
            status_code=502,
            content={"error": "The Claude API call failed", "detail": str(exc)},
        )
