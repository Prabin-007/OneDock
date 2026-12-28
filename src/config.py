"""All settings come from environment variables (or a local .env file).

Why: the same image must run anywhere, so nothing is hardcoded. Compose sets
the service addresses, and the API key is read only at runtime.
"""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Claude (answer generation). The key is never stored in the image.
    anthropic_api_key: str = ""
    # Cheap, fast Haiku-class model. Verified against the Anthropic docs
    # (claude-haiku-5-5). Override with CLAUDE_MODEL if needed.
    claude_model: str = "claude-haiku-5-5"

    # Service addresses as seen from inside the compose network.
    ollama_url: str = "http://ollama:11434"
    qdrant_url: str = "http://qdrant:6333"

    # Vector index and embedding model. Dimension 768 matches nomic-embed-text.
    collection: str = "fastapi_docs"
    embed_model: str = "nomic-embed-text"
    embed_dim: int = 768

    # Retrieval and timeouts.
    top_k: int = 5
    http_timeout_seconds: float = 10.0

    # Docs source for ingest: a pinned commit, so results are reproducible.
    docs_repo: str = "fastapi/fastapi"
    docs_commit: str = "be154114d8e42cb8700f6da5e674581ee45acca0"


def get_settings() -> Settings:
    # Read fresh each call so tests can change environment variables.
    return Settings()
