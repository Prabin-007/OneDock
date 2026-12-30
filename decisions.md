# Decisions

Short records of the engineering choices in OneDock, and why. Each entry is added when the decision is made.

## Model lives in a volume, not the image

The embedding model is downloaded into the `ollama_models` volume. A large model in the image would slow builds and pushes, and would make swapping models harder. The trade-off is that the first start downloads the model.

## HTTP calls with httpx, not the Qdrant client library

The app calls Qdrant and Ollama over plain HTTP. This keeps the image smaller, reduces dependencies, and makes the actual calls easy to read.

## Sources attached by code

Citation URLs come from the retrieved chunk metadata, not from the model's output. The model cannot invent a source link.

## Health check and depends_on

`depends_on` with only `service_started` means the process was launched. A health check means it answers requests. Services are ordered by health checks, and the app still returns 503 instead of crashing if a dependency fails later.

## Separate /health and /ready

`/health` says the process is alive, so a failure means restart. `/ready` says it can serve traffic, so a failure means stop routing requests. Mixing them causes restart loops.

## No failure state inside the app

Each request retries its dependencies. Recovery after a Qdrant outage therefore needs no app restart.

## Model-pull gap fixed with ollama-init

`ollama list` can pass before the model is downloaded. A one-shot `ollama-init` service pulls the model, and `/ready` checks that the model is present.

## Ingest as a compose profile

Ingest runs only when asked (`docker compose run --rm ingest`). `docker compose up` stays focused on serving.

## Deterministic point IDs

Qdrant point IDs are UUID5 of the page URL and chunk index. Re-running ingest overwrites existing points instead of duplicating them.

## Compose pulls the published image; local builds use a separate file

`docker-compose.yml` now pulls `ghcr.io/prabin-007/onedock:v0.1.0` for the app and the ingest job. A machine needs only that file and a `.env` to run the stack, which is the goal in the brief. Local builds from source are in `docker-compose.build.yml`, used with `docker compose -f docker-compose.yml -f docker-compose.build.yml up -d --build`.

The trade-off: a pulled image can lag behind the source. Each release needs a new tag before the compose file is updated to use it.

## Alpine base image for the app (Phase 4 security decision)

The Debian slim base had 2 critical and 1 high vulnerability, all in the `perl` package, with no fix available. Alpine's base had none. We switched the app image to `python:3.12-alpine`. Result: 177 MB (down from 278 MB), 0 critical and 0 high in the rescan, and the same eval score.

The trade-off: Alpine uses the musl C library, not glibc. Most Python packages have pre-built wheels for it. The build confirmed that our packages install. If a future package needs compiling, it could fail on Alpine, and the fix would be to go back to slim.

The Alpine user is created with `adduser -D app`, because Alpine has no `useradd`.

## Chunks are capped by characters as well as words (found in the first ingest run)

The first ingest run failed: Ollama returned HTTP 500 for one chunk with 4,894 tokens, while the embedding context is 2,048 tokens. The chunker counted words, and a line with no spaces (in `advanced/stream-data.md`, up to 11,085 characters) counted as one word. Fix: lines longer than 1,500 characters are cut into pieces, and chunks close at 1,500 characters (newlines included). The largest chunk is now 1,500 characters, and this is checked by tests.

## Include lines resolve from the repo root (checked in Phase 2)

Include lines such as `{* ../../docs_src/x.py *}` do not resolve relative to the Markdown file. Checked against the pinned FastAPI commit: 0 of 451 resolve from the page's folder, and all 451 resolve from the repo root after stripping the leading `../`. Ingest uses the repo-root rule.

## Reference pages excluded except the index (checked in Phase 2)

19 of the 20 pages in `docs/en/docs/reference/` contain only mkdocstrings directives such as `::: fastapi.FastAPI`, with no prose. They would produce empty or name-only chunks, so only `reference/index.md` is indexed.

## Pinned image tags (chosen in Phase 1)

Qdrant `v1.21.0` and Ollama `0.40.26` were chosen as the newest version tags listed on Docker Hub on the day of the spike, and were verified to start and answer on the user's machine. Qdrant includes `bash`, which the TCP health check needs. Re-check tags before bumping.

## Test packages kept out of the runtime image

`pytest` lives in `requirements-dev.txt`, so the runtime image stays smaller.
