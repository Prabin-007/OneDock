# OneDock: Analysis of the one-command RAG stack brief

## Project name

**Recommended: Dockside.** Short, suggests Docker and "dock your AI app here", easy to say in an interview.

Alternatives:
- **Tessera**: many chunks assembled into one picture. Strong story, but a common word.
- **OneDock**: states the one-command idea directly. (This folder's name.)
- **RagBox**: clear but generic.
- **Hearth**: "runs anywhere, feels like home".

Check GitHub, PyPI and Docker Hub for name collisions before committing to one.
The name should describe what the project does for its users, not how it will look on a CV.

## Goal

Make a RAG app that a new engineer can run on any machine with one command (`docker compose up`), with no Python setup, and ask questions about the FastAPI docs within minutes.

**Problem:** AI prototypes usually only run on the machine they were built on. Setup breaks on other machines, the model downloads on every start, and a dead dependency crashes the app. This project solves those three problems and shows how it does so.

**Audience:** a new team member, or anyone who wants to try the stack without installing anything.

## Requirements

**Functional**
- Startup order: Ollama, then the one-shot model pull (`ollama-init`), then Qdrant (health-checked), then the FastAPI app.
- `POST /ask`: embed the question, fetch the top 5 chunks from Qdrant, have Claude answer only from those chunks, return the answer with source URLs attached by code.
- `GET /health`: process is alive. Checks nothing else.
- `GET /ready`: Qdrant reachable, collection non-empty, Ollama reachable, embedding model present. Returns 503 with per-dependency status when something fails.
- Failure handling: short timeouts and one retry. Dead Qdrant or Ollama gives 503 naming the dependency. Claude API failure gives 502. The app never hangs or crashes, and recovers without a restart.
- Ingest (compose profile `ingest`): fetch the FastAPI docs at a pinned commit, clean the Markdown, chunk, embed, upsert with deterministic UUID5 IDs so re-runs do not duplicate.

**Non-functional**
- Pinned versions for Python deps, the Qdrant image and the Ollama image.
- Multi-stage build, non-root user, no secrets in any layer. `.env` and `.git` stay out of the image.
- The model lives in a named volume, not the image. `down` keeps data; only `down -v` deletes it.
- Model name and settings come from environment variables. Verify the model ID before using it as a default.
- Every number in `results.md` comes from a real run, with hardware recorded.

**Prerequisites**
- Windows 11 with Docker Desktop on WSL2, Git, Python 3.12 for local tests.
- A small Anthropic API credit balance.
- Disk space for the model (about 0.3 GB for `nomic-embed-text`, plus images).
- A cloud VM with Docker for the second-machine test, deleted afterwards.

## Phases

| # | Phase | Output / check |
|---|---|---|
| 0 | Hygiene: `.gitignore`, `.dockerignore`, `.env.example`, pinned `requirements.txt`, `.gitattributes` (LF for `*.sh`) | Secrets cannot reach an image |
| 1 | Spike: plain `docker run` of Qdrant and Ollama; embed one sentence, upsert, search | Confirm 768-dim vectors and working versions |
| 2 | App code: config, chunking (pure, tested), httpx clients, RAG, routes, ingest, tests. Tests cover the failure paths too: Qdrant down, Ollama down, Claude error | pytest passes with mocked clients, including the 503/502 cases |
| 3 | Naive Dockerfile ("before") | Image size recorded |
| 4 | Multi-stage Dockerfile ("after") | Size, rebuild time after a one-line change, Trivy/scout counts, non-root check, `docker history` check |
| 5 | Compose: health checks, `service_completed_successfully`, named volumes, ingest profile | `/ready` returns 200 |
| 6 | Run ingest to populate the volume | Collection count recorded |
| 7 | Failure drill: kill Qdrant, call `/ask` and `/ready`, restart Qdrant | Clean 503, red `/ready`, recovery with no app restart |
| 8 | Measurements: cold vs warm start, memory after 50 questions, rebuild time, image sizes | Real numbers plus hardware |
| 9 | Eval: about 20 questions, hit-rate@5 (retrieval only, no Claude cost) | One number for the README |
| 10 | Ship: GitHub Actions CI (tests on every push; build and GHCR push on tags, tagged with commit SHA), second-machine test, 3-minute demo video | Green CI check; proof on a second machine |
| 11 | Docs: README (problem, quick start, architecture diagram, eval score), `decisions.md` (engineering trade-offs, written for a reader of the code), `results.md` (measurements) | Filled only with real measurements; a stranger can follow the README without help |

## After the project is complete (kept outside the repo)

Interview notes and résumé bullets are written from the finished project's real numbers. They are not part of the repo, and the repo does not mention them.

## Status (as of 2026-12-30)

| Phase | Status |
|---|---|
| 0 Hygiene | Done |
| 1 Spike | Done |
| 2 App code and tests | Done: 25 offline tests pass |
| 3 Naive image | Done: 1.72 GB; rebuild timed on a copy |
| 4 Multi-stage image | Done: Alpine, 177 MB, 0 critical and 0 high in the scan |
| 5 Compose | Done |
| 6 Ingest | Done: 128 pages, 1,353 chunks |
| 7 Failure drill | Done |
| 8 Measurements | Done: startup, memory, rebuild, image sizes, 50-question load test |
| 9 Eval | Retrieval done: hit@5 24 of 24, MRR 0.910. Answer quality not yet measured |
| 10 Ship | CI done (green). GHCR publish fixed and reported working. Second-machine test next, on the user's spare PC. Demo video not started |
| 11 Docs | README and results done. Learning notes done |

The numbers and their caveats are in `results.md`. The reasons for each choice are in `decisions.md`.

## Out of scope for now

- **Permanent live demo link.** It would keep a VM running, let anyone spend Anthropic credit through `/ask`, and needs authentication and rate limiting that the plan does not include. Revisit later as a separate phase. For now the second-machine test and demo video cover the "it runs elsewhere" proof.

## Issues to settle early

- The Qdrant health probe assumes `bash` exists in the image. Check on first pull.
- `ollama list` can pass before the model exists, so keep both `ollama-init` and the `/ready` model check.
- Check whether the `reference/` doc pages are empty stubs before indexing them.
- Confirm the `docs_src` includes resolve inside the clone.
- CPU embedding in Docker can take minutes; use a pre-populated volume for the demo.
- Only `/ask` calls spend Claude credit. Ingest and eval do not.
- Docker Desktop's storage (images, volumes, the Ollama model) lives on the drive you set in its settings, separate from the project folder. Check that drive has room.
