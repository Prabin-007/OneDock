# OneDock: project plan

## Goal

A question-answering assistant over the FastAPI documentation. A new engineer can run the whole stack on any machine with one command (`docker compose up`), with no Python setup, and ask questions within minutes.

**Problem:** AI prototypes often run only on the machine they were built on. Setup breaks on other machines, the embedding model downloads on every start, and a dead dependency crashes the app. OneDock addresses all three.

**Audience:** a new team member, or anyone who wants to try the stack without installing anything.

## Requirements

**Functional**
- Startup order: Ollama, then the one-shot model pull (`ollama-init`), then Qdrant (health-checked), then the FastAPI app.
- `POST /ask`: embed the question, fetch the top 5 chunks from Qdrant, have Claude answer only from those chunks, and return the answer with source URLs attached by the code.
- `GET /health`: reports that the process is alive. Checks nothing else.
- `GET /ready`: checks that Qdrant is reachable, the collection is not empty, Ollama is reachable, and the embedding model is present. Returns 503 with per-dependency status when something fails.
- Failure handling: short timeouts and one retry. A dead Qdrant or Ollama returns 503 naming the dependency. A Claude API failure returns 502. The app never hangs or crashes, and it recovers without a restart.
- Ingest (compose profile `ingest`): fetch the FastAPI docs at a pinned commit, clean the Markdown, chunk it, embed it, and upsert it with deterministic UUID5 IDs so re-runs do not create duplicates.

**Non-functional**
- Pinned versions for Python dependencies, the Qdrant image and the Ollama image.
- Multi-stage build, non-root user, and no secrets in any image layer. `.env` and `.git` stay out of the image.
- The model lives in a named volume, not in the image. `down` keeps data; only `down -v` deletes it.
- Model name and settings come from environment variables.
- Every number in `results.md` comes from a real run, with the hardware recorded.

**Prerequisites**
- Docker Desktop with WSL2 (Windows) or Docker Engine (Linux), and Git.
- Python 3.12 for running the tests locally.
- An Anthropic API key with a small credit balance. Only `/ask` calls use it.
- Disk space for the model (about 0.3 GB) and the images.

## Phases

| # | Phase | Check |
|---|---|---|
| 0 | Hygiene: `.gitignore`, `.dockerignore`, `.env.example`, pinned requirements, `.gitattributes` | Secrets cannot reach an image |
| 1 | Spike: run Qdrant and Ollama directly; embed one sentence, store it, search it | 768-dimension vectors confirmed |
| 2 | App code and tests: config, chunking, HTTP clients, RAG flow, routes, ingest, tests | Offline tests pass, including the 503 and 502 cases |
| 3 | Naive Dockerfile, for comparison | Image size recorded |
| 4 | Multi-stage Dockerfile | Size, rebuild time, non-root check, secrets check, security scan |
| 5 | Compose file: health checks, startup order, volumes, ingest profile | `/ready` returns 200 |
| 6 | Ingest populates the index | Page and chunk counts recorded |
| 7 | Failure drill: stop Qdrant, call `/ask` and `/ready`, restart Qdrant | Clean 503, red readiness, recovery without restart |
| 8 | Measurements: startup, memory, rebuild time, image sizes, load test | Real numbers with hardware |
| 9 | Evaluation: retrieval check (hit@5 and MRR) | Recorded in the README |
| 10 | Ship: CI on every push; GHCR image on version tags; second-machine test; demo video | Green CI; image pulled and run on a second machine |
| 11 | Documentation: README, `decisions.md`, `results.md` | A reader can follow the README without help |

## Status

| Phase | Status |
|---|---|
| 0 Hygiene | Done |
| 1 Spike | Done |
| 2 App code and tests | Done: 25 offline tests pass |
| 3 Naive image | Done: 1.72 GB |
| 4 Multi-stage image | Done: Alpine base, 177 MB, no critical or high findings in the scan |
| 5 Compose | Done |
| 6 Ingest | Done: 128 pages, 1,353 chunks |
| 7 Failure drill | Done, on two machines |
| 8 Measurements | Done |
| 9 Evaluation | Retrieval done: hit@5 24 of 24, MRR 0.910. Answer quality checked by hand on 9 questions |
| 10 Ship | Done: CI green, image `v0.1.0` published and pulled, second-machine test passed, demo video recorded |
| 11 Documentation | Done |

The numbers and their caveats are in `results.md`. The reasons for each choice are in `decisions.md`.

## Out of scope for now

- **A permanent public demo.** It would keep a server running, and anyone could spend Anthropic credit through `/ask`. It needs authentication and rate limiting first.
