# Results

Every number here comes from a real run on the machine listed below. Nothing is estimated. Empty cells are filled in the phase named in the table.

## Hardware

| Item | Value |
|---|---|
| CPU | to record |
| RAM | to record |
| OS | Windows 11 (version to record) |
| Docker | Docker Desktop, WSL2 backend (version to record) |

## Phase 1 spike findings (measured)

| Item | Result |
|---|---|
| Qdrant image | `qdrant/qdrant:v1.21.0`, 290 MB; reports version 1.21.0 |
| Qdrant has `bash` (needed for the TCP health probe) | Yes |
| Ollama image | `ollama/ollama:0.40.26`, 8.65 GB (before any model) |
| Ollama has `ollama` binary and `bash` | Yes |
| `nomic-embed-text` model size | 274,302,450 bytes (about 274 MB) |
| Embedding dimension | 768 |
| Qdrant collection | created with 768 dims, cosine distance |
| Round trip | one sentence embedded, stored, and found; top score 0.79 for a related question |

## Image sizes (Phases 3 and 4)

| Image | Size | Source |
|---|---|---|
| Naive (`docker/Dockerfile.naive`) | to record | `docker images` |
| Multi-stage (`Dockerfile`) | to record | `docker images` |

## Rebuild after a one-line code change (Phase 4)

| Build | Time |
|---|---|
| Multi-stage, code change only | to record |

## Start time (Phase 8)

| Scenario | Seconds until `/ready` returns 200 |
|---|---|
| Cold (empty model volume) | to record |
| Warm (model volume kept) | to record |

## Memory per container after 50 questions (Phase 8)

| Container | Memory |
|---|---|
| to record | to record |

## Failure drill (Phase 7)

To record the commands and output of: stop Qdrant, `/ask`, `/ready`, restart Qdrant, `/ask`, `/ready`.

## Security scan (Phase 4)

| Tool | Critical | High | Medium | Low |
|---|---|---|---|---|
| to record | to record | to record | to record | to record |

## Retrieval quality (Phase 9)

| Metric | Value |
|---|---|
| hit-rate@5 | to record |
| Questions evaluated | to record |
