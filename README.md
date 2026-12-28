# OneDock

A question-answering assistant over the FastAPI documentation. It runs the same way on any machine: one command, no Python setup.

> Status: under construction. This README will be completed as the project is built. Measurements and the eval score are added only after real runs.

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

## Quick start

To be written in Phase 11, once the stack runs end to end.

## Evaluation

To be filled in Phase 9 with the hit-rate@5 result from `eval/run_eval.py`.
