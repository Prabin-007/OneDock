# Results

Every number here comes from a real run on the machine listed below. Nothing is estimated. Empty cells are filled in the phase named in the table.

## Hardware

| Item | Value |
|---|---|
| CPU | to record |
| RAM | to record |
| OS | Windows 11 (version to record) |
| Docker | Docker Desktop, WSL2 backend (version to record) |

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
