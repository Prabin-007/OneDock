# Results

Every number here comes from a real run on the machine listed below. Nothing is estimated. Empty cells are filled in the phase named in the table.

## Hardware

| Item | Value |
|---|---|
| CPU | Intel Core i5-12450H (12th gen), 8 cores, 12 threads |
| RAM | 15.7 GB (Docker's VM was given about 7.6 GiB) |
| OS | Windows 11 Home (build 26300) |
| Docker | Docker Desktop 29.10.1, WSL2 backend |

## Second machine (Phase 10)

| Item | Value |
|---|---|
| CPU | Intel Core i5, 7th gen, 3.0 GHz, 4 logical processors |
| RAM | 24 GB (one 16 GB and one 8 GB module, both on channel A) |
| Memory available to Docker | 11.66 GiB (main laptop: about 7.6 GiB) |
| OS | Windows 10 |
| GPU | NVIDIA GeForce GTX 1050 Ti (not used: the compose file does not request GPU access, so all runs were CPU-only) |
| Age | About 10 years old |
| Docker | Docker Desktop 4.102, Docker Engine 29.10.1, WSL2 backend |
| Pull from GHCR | Worked after the PC's clock was corrected (an expired-certificate error came from a wrong date) |
| Stack and readiness | `/ready` false before ingest, true after ingest |
| Ask a question | Answered; checked in the browser at `/docs` |
| Answer check: 8 questions with a known correct page | 8 of 8 cited the expected page (manual check, one run) |
| Off-topic check: "What is the capital of France?" | The app said it did not know, instead of inventing an answer (manual check, one run) |
| Failure drill | Matched the main machine: 503 naming Qdrant, `/ready` red, then recovered after restart |
| Ingest, full run (`Measure-Command`) | 9 min 40 s (579.5 s), one run (earlier run) |
| Warm start: `ollama-init` (model already in volume) | 0.3 s (11:46:30.8 to 11:46:31.1). The app started 0.4 s later (earlier run) |

**Clean test run, second machine (all images removed first, volumes deleted first, one run each)**

| Step | Result |
|---|---|
| Clone the repo | 1.6 s |
| Pull the images (`docker compose pull`, three images in parallel) | 14.1 min (845.8 s). Qdrant 102 s, app 61 s, Ollama 846 s |
| First `docker compose up -d` (includes the model download) | 12.5 s. A second value, 12.7 s, was also reported; not yet confirmed which run it belongs to |
| Ingest (`Measure-Command`) | 9.4 min (566.2 s) |
| Warm start to `/ready` 200 (model in volume, index kept) | 21.0 s |
| Cold start to `/ready` 200 (model volume deleted, index kept) | 81.3 s |
| Naive image build | 2 min 0 s (119.1 s) |
| Naive image size | 1.72 GB disk usage (437 MB content) |

Memory at idle on this run: app 100.8 MiB, Qdrant 23.0 MiB, Ollama 134.8 MiB. The Docker VM reported 11.66 GiB available for this run.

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
| Naive (`docker/Dockerfile.naive`) | 1.72 GB | `docker images` |
| Multi-stage on Debian slim (earlier build) | 278 MB | `docker images` |
| Multi-stage on Alpine (current `Dockerfile`) | 177 MB | `docker images` |

Alpine build, one run: 33.7 s, with the base image already downloaded.

The naive image is about 6 times larger. Part of the gap comes from the full `python:3.12` base image and part from copying the whole project before installing. The two changes are not separated here.

First build time, from a cold start: naive 2 min 2 s, multi-stage 46 s. These are not a fair comparison, because the naive build downloads its larger base image. The fair comparison is the rebuild after a one-line code change, measured below.

## Rebuild after a one-line code change (Phase 4, measured on a copy of the project)

| Build | Time |
|---|---|
| Multi-stage, first build (warm cache) | 2.9 s |
| Multi-stage, rebuild after one-line change | 1.5 s |
| Naive, first build (warm cache) | 20.0 s |
| Naive, rebuild after one-line change | 19.2 s |

Caveats: one run each, with Docker's layer cache warm from earlier builds. The naive rebuild downloads its packages again from the network, so it depends on the connection speed. The timing is for the copy in `D:\Dev\_scratch\rebuild`, not the project folder.

## Start time (Phase 8, main laptop)

Timer starts before `docker compose up -d` and stops when `/ready` returns 200. One run each.

| Scenario | Seconds until `/ready` returns 200 |
|---|---|
| Cold (model volume deleted, so the 274 MB model re-downloads) | 81 s |
| Warm (model volume kept) | 17 s |

Note: a first attempt started the timer after `compose up` had returned, so it under-counted (3 s warm, 4 s cold). The numbers above are the corrected run.

## Memory per container (Phase 8, measured)

| Container | Idle after `/ready` | After 50 questions |
|---|---|---|
| app | 100 MiB | 118 MiB |
| qdrant | 60 MiB | 67 MiB |
| ollama | 138 MiB | 678 MiB |

The 50-question run (`scripts/ask_50.py --confirm`, saved to `results/ask_50.txt`, git-ignored) sent the 24 eval questions, repeated to make 50. All 50 returned HTTP 200. Response time: median 2.8 s, min 1.2 s, max 4.8 s, total 147 s. The Ollama jump is the embedding model being loaded into memory for the first time. The run used the Claude API, so it cost a small amount of credit.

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

## Security scan (Phase 4, measured on this machine with Docker Scout 1.28.0)

Image: `rag-stack-app:latest`, base `python:3.12-slim` (Debian trixie). 153 packages.

| Scope | Critical | High | Medium | Low |
|---|---|---|---|---|
| Whole image | 2 | 1 | 12 | 28 |
| Our own packages | 0 | 0 | 0 | 0 |

All three critical and high findings were in one package, `perl` 5.40.1, from the Debian base image. Docker Scout lists no fixed version for any of them. Our app code does not install `perl`.

**Decision: moved the app image to `python:3.12-alpine`.** Rescan of the Alpine image: 0 critical, 0 high, 5 medium, 1 low. Our packages still install and import, the eval gives the same result (24 of 24, MRR 0.910), and the non-root check still passes.

Policy check: 5 of 7 met. The two not met are "copyleft licensed packages found" (363 packages) and "required supply chain attestations missing" (2 items). Neither is a security hole. Both need a decision about how the image is built and published.

## Secrets and user checks (Phase 4, measured)

| Check | Result |
|---|---|
| User inside the container | `app`, uid 1000 (not root) |
| `.env` file inside the image | none |
| Secret-like text in the image's build history | none found |
| `ANTHROPIC` variables set inside the container | none |

## Retrieval quality (Phase 9)

| Metric | Value |
|---|---|
| hit-rate@5 | 24 of 24 (100%) |
| MRR | 0.910 |
| Questions evaluated | 24 |
