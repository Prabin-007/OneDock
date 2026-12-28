"""Small HTTP helpers for Ollama (embeddings) and Qdrant (vector store).

Why httpx and not the Qdrant client library: fewer dependencies, a smaller
image, and every call is visible here. See decisions.md.

Each call retries once on a network error, then raises DependencyError.
The app catches DependencyError and returns 503, so it never crashes.
"""

import httpx

from .config import Settings


class DependencyError(Exception):
    """Raised when Ollama or Qdrant cannot be reached or returns an error.

    `dependency` names the failing service so the 503 message can say which one.
    """

    def __init__(self, dependency: str, detail: str):
        super().__init__(f"{dependency}: {detail}")
        self.dependency = dependency
        self.detail = detail


def _request(
    settings: Settings, dependency: str, method: str, url: str, **kwargs
) -> httpx.Response:
    """Send one request, retry once on a network error, and return the response."""
    last_error = None
    for _attempt in range(2):  # one try, one retry
        try:
            with httpx.Client(timeout=settings.http_timeout_seconds) as client:
                response = client.request(method, url, **kwargs)
            if response.status_code >= 500:
                # Server-side failure: treat it like a dead dependency.
                raise DependencyError(dependency, f"HTTP {response.status_code}")
            return response
        except httpx.TransportError as exc:  # connect, timeout, read errors
            last_error = exc
    raise DependencyError(dependency, f"unreachable ({type(last_error).__name__})")


# ---------- Ollama ----------

def ollama_embed(settings: Settings, text: str) -> list[float]:
    """Turn one piece of text into an embedding vector."""
    response = _request(
        settings,
        "ollama",
        "POST",
        f"{settings.ollama_url}/api/embeddings",
        json={"model": settings.embed_model, "prompt": text},
    )
    return response.json()["embedding"]


def ollama_has_model(settings: Settings) -> bool:
    """True if the embedding model is actually downloaded.

    Why: `ollama list` can succeed before the model exists, so /ready checks
    the model itself (see decisions.md).
    """
    response = _request(settings, "ollama", "GET", f"{settings.ollama_url}/api/tags")
    names = [m["name"] for m in response.json().get("models", [])]
    # Names look like "nomic-embed-text:latest", so compare the part before ":".
    return any(name.split(":")[0] == settings.embed_model for name in names)


# ---------- Qdrant ----------

def qdrant_ensure_collection(settings: Settings) -> None:
    """Create the collection with cosine distance if it does not exist yet."""
    url = f"{settings.qdrant_url}/collections/{settings.collection}"
    existing = _request(settings, "qdrant", "GET", url)
    if existing.status_code == 404:
        _request(
            settings,
            "qdrant",
            "PUT",
            url,
            json={"vectors": {"size": settings.embed_dim, "distance": "Cosine"}},
        )


def qdrant_point_count(settings: Settings) -> int | None:
    """Number of stored chunks, or None if the collection does not exist."""
    response = _request(
        settings, "qdrant", "GET", f"{settings.qdrant_url}/collections/{settings.collection}"
    )
    if response.status_code == 404:
        return None
    return response.json()["result"]["points_count"]


def qdrant_upsert(settings: Settings, points: list[dict]) -> None:
    """Insert or overwrite points. Each point is {id, vector, payload}.

    Why: IDs are deterministic (see chunking.point_id), so re-running ingest
    overwrites instead of duplicating.
    """
    _request(
        settings,
        "qdrant",
        "PUT",
        f"{settings.qdrant_url}/collections/{settings.collection}/points?wait=true",
        json={"points": points},
    )


def qdrant_search(settings: Settings, vector: list[float], limit: int) -> list[dict]:
    """Return the closest chunks as dicts with 'score' and 'payload'."""
    response = _request(
        settings,
        "qdrant",
        "POST",
        f"{settings.qdrant_url}/collections/{settings.collection}/points/query",
        json={"query": vector, "limit": limit, "with_payload": True},
    )
    return response.json()["result"]["points"]
