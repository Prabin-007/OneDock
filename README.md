# OneDock

A question-answering assistant over the FastAPI documentation. It runs the same way on any machine: one command, no Python setup.

## Why this exists

AI prototypes often only run on the machine they were built on. Setup breaks elsewhere, the embedding model downloads on every start, and a dead dependency crashes the app. OneDock packages a RAG stack so it starts reliably and recovers when a dependency fails.

## Architecture

```
docker compose up
├─ ollama        embedding model server            volume: ollama_models
├─ ollama-init   one-shot: pull nomic-embed-text if missing, then exit
├─ qdrant        vector store (health-checked)     volume: qdrant_data
├─ app           FastAPI: POST /ask, GET /health, GET /ready   :8000
└─ ingest        profile "ingest" only: docs -> chunks -> embeddings -> index, then exits
```

- **Embeddings:** Ollama runs `nomic-embed-text`, which turns text into 768 numbers.
- **Search:** Qdrant stores the chunks and returns the 5 closest to a question.
- **Answers:** Claude writes the answer from those chunks only, and the app attaches the source links itself.

## Quick start

You need Docker Desktop, Git, and an Anthropic API key.

```powershell
git clone https://github.com/Prabin-007/OneDock.git
cd OneDock
Copy-Item .env.example .env
```

Open `.env` in a text editor and set `ANTHROPIC_API_KEY` to your key. Keep this file private, and never commit it.

```powershell
docker compose up -d
```

The first start downloads the embedding model (about 274 MB). Wait until the app is ready:

```powershell
curl.exe -s localhost:8000/ready
```

When it returns `"ready":false`, the index isn't built yet. Build it once (about 8 to 10 minutes on the two measured machines; it depends on your CPU):

```powershell
docker compose run --rm ingest
```

Ask a question:

```powershell
Invoke-RestMethod -Method Post -Uri http://localhost:8000/ask -ContentType 'application/json' -Body '{"question":"What is FastAPI?"}' | Format-List
```

PowerShell shows only the first few sources. To see all of them, open http://localhost:8000/docs and try `POST /ask` there.

Each `/ask` call uses Claude and costs a small amount of credit. Ingest and the eval do not.

To stop the stack and keep the model and the index, run `docker compose down`. Do not add `-v`, because that deletes them.

## Evaluation

A retrieval check with 24 questions about the FastAPI docs. It asks whether the right docs page is in the top 5 results, and it uses no Claude credit.

| Metric | Result |
|---|---|
| hit@5 (right page in the top 5) | 24 of 24 (100%) |
| MRR (how high the right page ranks) | 0.910 |

Run it yourself with:

```powershell
docker compose run --rm -v "${PWD}/eval:/app/eval" ingest python -m eval.run_eval
```

The question set is small, and the expected pages were chosen after reading the docs, so treat these numbers as an early signal.

## Measured on two machines

One run each. Full numbers and their caveats are in [results.md](results.md).

| Item | Main laptop (i5-12450H, 15.7 GB, Windows 11) | Second machine (i5 7th gen, 24 GB, Windows 10, about 10 years old; GPU not used) |
|---|---|---|
| App image size (Alpine, multi-stage) | 177 MB | 177 MB (pulled from GHCR) |
| Naive image size (for comparison) | 1.72 GB | 1.72 GB |
| Image pull, first time (all three images) | not measured | 14.1 min |
| Start until ready, warm (model kept) | 17 s | 21 s |
| Start until ready, cold (model re-downloaded) | 81 s | 81 s |
| Ingest (CPU) | 8 min 19 s | 9.4 min (clean run); 9 min 40 s (earlier run) |
| Failure drill | Passed | Passed |

The second machine pulled the published image from GHCR and ran the same steps as the README, including the failure drill. The main laptop's first-time image pull was not recorded. Full numbers and their caveats are in [results.md](results.md).

## Documentation

- [decisions.md](decisions.md): why each design choice was made
- [results.md](results.md): every measured number
- [PLAN.md](PLAN.md): the phases
