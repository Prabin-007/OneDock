"""Ingest job: download the FastAPI docs, chunk them, embed them, store them.

Run with: docker compose run --rm ingest
Re-running is safe: point IDs are deterministic, so chunks are overwritten.
"""

import io
import tarfile
import tempfile
from pathlib import Path

import httpx

from .chunking import chunk_document, is_excluded, path_to_url, point_id, resolve_includes
from .clients import DependencyError, ollama_embed, qdrant_ensure_collection, qdrant_upsert
from .config import get_settings

BATCH = 32  # points per Qdrant upsert


def download_docs(repo: str, commit: str, work_dir: Path) -> Path:
    """Fetch the repo archive at a pinned commit and return its folder.

    Why an archive and not git: the runtime image has no git, and an archive is
    a single download. The commit is fixed, so results are reproducible.
    """
    url = f"https://codeload.github.com/{repo}/tar.gz/{commit}"
    response = httpx.get(url, follow_redirects=True, timeout=120)
    response.raise_for_status()
    with tarfile.open(fileobj=io.BytesIO(response.content)) as archive:
        # filter="data" refuses absolute paths and links that escape the folder.
        archive.extractall(work_dir, filter="data")
    # The archive has one top-level folder, named after the repo and commit.
    return next(p for p in work_dir.iterdir() if p.is_dir())


def make_file_reader(repo_root: Path):
    """Return a function that reads an include path such as '../../docs_src/x.py'.

    Includes are written relative to the docs site, not the Markdown file, so
    the leading '../' parts are dropped and the path is taken from the repo root.
    Checked in Phase 2: this resolves all 451 include lines in the pinned docs.
    """

    def read(include_path: str) -> str | None:
        relative = include_path
        while relative.startswith("../"):
            relative = relative[3:]
        target = repo_root / relative
        if target.is_file():
            return target.read_text(encoding="utf-8")
        return None

    return read


def main() -> None:
    settings = get_settings()
    print(f"Downloading {settings.docs_repo} at {settings.docs_commit[:10]} ...")

    with tempfile.TemporaryDirectory() as tmp:
        repo_root = download_docs(settings.docs_repo, settings.docs_commit, Path(tmp))
        docs_root = repo_root / "docs" / "en" / "docs"
        reader = make_file_reader(repo_root)

        try:
            qdrant_ensure_collection(settings)
        except DependencyError as exc:
            raise SystemExit(f"Cannot reach {exc.dependency}: {exc.detail}") from exc

        pages = chunks_total = 0
        batch: list[dict] = []
        for md_file in sorted(docs_root.rglob("*.md")):
            rel = md_file.relative_to(docs_root).as_posix()
            if is_excluded(rel):
                continue
            text = resolve_includes(md_file.read_text(encoding="utf-8"), reader)
            url = path_to_url(rel)
            pages += 1

            for index, chunk in enumerate(chunk_document(text)):
                # Embed the heading path together with the text, so the search
                # can match on the section title as well as the body.
                vector = ollama_embed(settings, f"{chunk.heading_path}\n{chunk.text}")
                batch.append(
                    {
                        "id": point_id(url, index),
                        "vector": vector,
                        "payload": {
                            "url": url,
                            "title": chunk.heading_path.split(" > ")[0] if chunk.heading_path else url,
                            "heading_path": chunk.heading_path,
                            "text": chunk.text,
                        },
                    }
                )
                chunks_total += 1
                if len(batch) >= BATCH:
                    qdrant_upsert(settings, batch)
                    batch.clear()

        if batch:
            qdrant_upsert(settings, batch)

    print(f"Done: {pages} pages, {chunks_total} chunks indexed in '{settings.collection}'.")


if __name__ == "__main__":
    main()
