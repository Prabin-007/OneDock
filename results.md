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

## Ingest and eval (Phases 6 and 9, measured on this machine)

| Item | Result |
|---|---|
| Ingest (full run, CPU embedding) | 8 min 19 s; 128 pages, 1,401 chunks |
| Retrieval eval, hit-rate@5 | 21 / 21 (100%), 21 questions |
| Retrieval eval, MRR (baseline, current chunking) | 0.909 on the original 21 questions; 0.899 on 24 questions after adding 3 features-page questions. Four questions rank the right page 2nd to 4th, not 1st. |
| Baseline hit@5 with the 24 questions | 24 / 24 (100%) |
| Narrowed intro rule (one heading step, intros of 30 words or fewer): hit@5 / MRR | 24 / 24 (100%) / 0.910, up from 0.899. The four questions that had dropped are back at rank 1. The editor-support question is at rank 2, the same as the baseline. 1,353 chunks, down from 1,401. |
| First intro-carry version (no limit, cascades down): hit@5 / MRR | 24 / 24 (100%) / 0.830, down from 0.899. Editor-support question improved from rank 2 to 1. Four others got worse: rank 1 to 4 (email after response), rank 1 to 2 (HTTP Basic), rank 1 to 3 (worker processes), rank 1 to 2 (startup and shutdown). Two improved: rank 4 to 3 (minimal app), rank 3 to 2 (dependency on dependency). |
| Caveat | Small question set, and expected pages were chosen after reading the docs. Treat as an early signal. |

Earlier ingest runs failed twice, and both failures were fixed before the run above. See `decisions.md`.

## Failure drill (Phase 7, measured on this machine)

| Step | Result |
|---|---|
| `/ready` before the drill | 200 |
| Qdrant stopped with `docker compose kill qdrant`, then `POST /ask` | 503, `"dependency": "qdrant"` |
| `/ready` while Qdrant is down | 503, `qdrant: down`, `ollama: ok` |
| Qdrant restarted, health check | healthy |
| `/ready` after restart | 200 |
| `/ask` after restart | 200. One real question ("What is FastAPI?") answered, with 5 numbered sources from the docs. The answer was partial: the matching chunk ended mid-list, so the model said the context was incomplete. Chunk boundary to investigate. |

## Security scan (Phase 4)

| Tool | Critical | High | Medium | Low |
|---|---|---|---|---|
| to record | to record | to record | to record | to record |

## Retrieval quality (Phase 9)

| Metric | Value |
|---|---|
| hit-rate@5 | to record |
| Questions evaluated | to record |
