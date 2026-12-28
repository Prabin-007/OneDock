"""Unit tests for the pure chunking functions. No network, no Docker needed."""

from src.chunking import (
    chunk_document,
    clean_markdown,
    is_excluded,
    pack_lines,
    path_to_url,
    point_id,
    resolve_includes,
    split_sections,
)


def test_path_to_url_regular_page():
    assert (
        path_to_url("tutorial/first-steps.md")
        == "https://fastapi.tiangolo.com/tutorial/first-steps/"
    )


def test_path_to_url_index_pages():
    assert path_to_url("index.md") == "https://fastapi.tiangolo.com/"
    assert path_to_url("tutorial/index.md") == "https://fastapi.tiangolo.com/tutorial/"


def test_excluded_files_and_folders():
    assert is_excluded("release-notes.md")
    assert is_excluded("about/index.md")
    assert is_excluded("reference/apirouter.md")  # directive-only page
    assert not is_excluded("reference/index.md")  # has real prose
    assert not is_excluded("tutorial/first-steps.md")


def test_point_id_is_deterministic():
    url = "https://fastapi.tiangolo.com/tutorial/first-steps/"
    assert point_id(url, 0) == point_id(url, 0)
    assert point_id(url, 0) != point_id(url, 1)


def test_clean_removes_front_matter_and_anchors():
    text = "---\nhide: true\n---\n# First Steps { #first-steps }\nBody text."
    cleaned = clean_markdown(text)
    assert "hide: true" not in cleaned
    assert "{ #first-steps }" not in cleaned
    assert "# First Steps" in cleaned


def test_clean_drops_termy_blocks_and_html_tags():
    text = 'Intro\n<div class="termy"><span>$</span> <font>run</font></div>\nAfter'
    cleaned = clean_markdown(text)
    assert "termy" not in cleaned
    assert "run" not in cleaned
    assert "Intro" in cleaned and "After" in cleaned


def test_clean_keeps_admonition_text_but_drops_marker():
    text = "/// tip\nUse uvicorn to run it.\n///\n"
    cleaned = clean_markdown(text)
    assert "///" not in cleaned
    assert "Use uvicorn to run it." in cleaned


def test_resolve_includes_inlines_code_and_strips_highlight_args():
    files = {"../../docs_src/first_steps/tutorial001.py": "from fastapi import FastAPI\n"}
    text = "Example:\n{* ../../docs_src/first_steps/tutorial001.py hl[2] *}\nDone"
    result = resolve_includes(text, files.get)
    assert "```python\nfrom fastapi import FastAPI\n```" in result
    assert "hl[2]" not in result


def test_resolve_includes_drops_missing_file():
    result = resolve_includes("A\n{* ../../docs_src/missing.py *}\nB", lambda p: None)
    assert "missing.py" not in result


def test_headings_inside_code_blocks_are_not_split():
    text = "# Title\nIntro\n```python\n# not a heading\nx = 1\n```\nMore"
    sections = split_sections(text)
    assert len(sections) == 1
    assert sections[0][0] == "Title"
    assert "# not a heading" in sections[0][1]


def test_heading_path_nests_correctly():
    text = "# Tutorial\nA\n## First Steps\nB\n### Run it\nC\n## Next\nD"
    paths = [path for path, _ in split_sections(text)]
    assert paths == ["Tutorial", "Tutorial > First Steps", "Tutorial > First Steps > Run it", "Tutorial > Next"]


def test_pack_lines_respects_size_and_overlaps():
    lines = [f"line {i} " + "word " * 9 for i in range(60)]  # ~12 words per line
    chunks = pack_lines(lines, size=50, overlap=12)
    assert len(chunks) > 1
    for chunk in chunks:
        assert len(chunk.split()) <= 50 + 12  # size plus one line of slack
    # The end of one chunk should reappear at the start of the next (overlap).
    last_line_of_first = chunks[0].split("\n")[-1]
    assert last_line_of_first in chunks[1]


def test_chunk_document_attaches_heading_path():
    doc = "# Tutorial\n## Body\n" + "\n".join(f"sentence number {i} here" for i in range(5))
    chunks = chunk_document(doc)
    assert chunks
    assert all(c.heading_path == "Tutorial > Body" for c in chunks)
