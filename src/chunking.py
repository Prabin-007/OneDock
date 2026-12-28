"""Turn FastAPI Markdown docs into clean, searchable chunks.

Pure functions only: no network and no file access here, so they are easy to
test. ingest.py does the reading and writing.
"""

import re
import uuid
from dataclasses import dataclass
from pathlib import PurePosixPath

SITE = "https://fastapi.tiangolo.com/"

# Pages that add noise and hurt retrieval (see CLAUDE.md section 7).
EXCLUDE_FILES = {
    "release-notes.md",
    "fastapi-people.md",
    "external-links.md",
    "management.md",
    "newsletter.md",
    "contributing.md",
    "help-fastapi.md",
    "_llm-test.md",
    "agent-banner.md",
}
EXCLUDE_DIRS = {"about"}

CHUNK_WORDS = 250  # target size per chunk
OVERLAP_WORDS = 40  # words repeated between neighbouring chunks
MAX_CHARS = 1500  # hard cap per chunk: keeps every chunk well under the 2048-token embedding limit
INTRO_CARRY_WORDS = 30  # longest section intro that may move into its first child's chunk


@dataclass
class Chunk:
    text: str
    heading_path: str  # e.g. "Tutorial > First Steps"


def path_to_url(rel_path: str) -> str:
    """Map a docs file path to its public page URL.

    tutorial/first-steps.md -> https://fastapi.tiangolo.com/tutorial/first-steps/
    tutorial/index.md       -> https://fastapi.tiangolo.com/tutorial/
    index.md                -> https://fastapi.tiangolo.com/
    """
    path = rel_path.replace("\\", "/")
    if path.endswith(".md"):
        path = path[:-3]
    if path == "index":
        return SITE
    if path.endswith("/index"):
        path = path[: -len("/index")]
    return SITE + path.strip("/") + "/"


def is_excluded(rel_path: str) -> bool:
    """True if this docs file should not be indexed."""
    parts = PurePosixPath(rel_path.replace("\\", "/")).parts
    if not parts:
        return True
    if parts[-1] in EXCLUDE_FILES:
        return True
    # Only reference/index.md has prose. The other reference pages hold only
    # mkdocstrings directives (e.g. "::: fastapi.FastAPI"), which give no text.
    if parts[0] == "reference" and parts[-1] != "index.md":
        return True
    return any(part in EXCLUDE_DIRS for part in parts[:-1])


def point_id(url: str, chunk_index: int) -> str:
    """Deterministic Qdrant ID: the same page and chunk always give the same UUID.

    Why: re-running ingest overwrites existing points instead of duplicating them.
    """
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"{url}#{chunk_index}"))


# Matches an include line such as: {* ../../docs_src/first_steps/tutorial001.py hl[2] *}
_INCLUDE = re.compile(r"^\{\*\s*(\S+?)(?:\s+[^*]*)?\s*\*\}\s*$", re.MULTILINE)


def resolve_includes(text: str, read_file) -> str:
    """Replace include lines with the Python source they point to.

    `read_file(path)` returns the file text, or None if it does not exist.
    A missing file drops the line instead of failing ingest.
    Why: 94 docs pages use includes; without this, the code examples are
    missing from the index.
    """

    def replace(match: re.Match) -> str:
        code = read_file(match.group(1))
        if code is None:
            return ""
        return f"```python\n{code.rstrip()}\n```"

    return _INCLUDE.sub(replace, text)


def clean_markdown(text: str) -> str:
    """Remove the Markdown and HTML that hurts retrieval. Include lines are handled
    separately by resolve_includes, before this runs.
    """
    # 1. YAML front matter at the very top, between two '---' lines.
    if text.startswith("---\n"):
        end = text.find("\n---\n", 4)
        if end != -1:
            text = text[end + len("\n---\n") :]

    # 2. Heading anchors such as "# First Steps { #first-steps }".
    text = re.sub(r"\s*\{\s*#[\w-]+\s*\}\s*$", "", text, flags=re.MULTILINE)

    # 3. Terminal demo blocks (HTML from the docs site). Drop them whole.
    text = re.sub(r'<div class="termy">.*?</div>', "", text, flags=re.DOTALL)

    # 4. Stray presentation tags left over elsewhere.
    text = re.sub(r"</?(?:font|span)[^>]*>", "", text)

    # 5. Admonition markers ("/// tip"). Keep the text inside them, drop the marker lines.
    text = re.sub(r"^\s*///.*$\n?", "", text, flags=re.MULTILINE)

    return text


def split_sections(text: str) -> list[tuple[str, str]]:
    """Split into (heading_path, body) pairs.

    Headings inside fenced code blocks (for example a Python '# comment') are
    not treated as headings, so code is not cut in the wrong place.
    """
    sections: list[tuple[str, str]] = []
    stack: list[tuple[int, str]] = []  # (level, title) for the current heading path
    body: list[str] = []
    in_fence = False
    intro_carried = False  # True once the current body holds an intro carried from above

    def flush():
        content = "\n".join(body).strip()
        if content:
            path = " > ".join(title for _, title in stack)
            sections.append((path, content))
        body.clear()

    for line in text.split("\n"):
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
        heading = None if in_fence else re.match(r"^(#{1,6})\s+(.*\S)\s*$", line)
        if heading:
            level = len(heading.group(1))
            title = heading.group(2)
            own_text = "\n".join(body).strip()
            is_child = bool(stack) and level > stack[-1][0]
            # A short intro above a child heading moves into that child's chunk, so it
            # is never left alone. Only one step: an intro that already moved is not
            # carried again, and a long intro stays separate.
            keep_intro = (
                is_child
                and own_text != ""
                and len(own_text.split()) <= INTRO_CARRY_WORDS
                and not intro_carried
            )
            if keep_intro:
                intro_carried = True
            else:
                flush()
                intro_carried = False
            # Drop headings at the same or deeper level, then push this one.
            while stack and stack[-1][0] >= level:
                stack.pop()
            stack.append((level, title))
        else:
            body.append(line)
    flush()
    return sections


def pack_lines(lines: list[str], size: int = CHUNK_WORDS, overlap: int = OVERLAP_WORDS) -> list[str]:
    """Group lines into chunks of about `size` words, repeating `overlap` words.

    Works on whole lines, not single words, so code keeps its indentation.

    Why a character cap too: a line with no spaces (a long string or a base64
    blob) counts as one word but many tokens, and Ollama's embedding input is
    limited to 2048 tokens. So long lines are cut into pieces of MAX_CHARS, and
    chunks are also closed when they reach MAX_CHARS.
    """
    # Cut any single line longer than MAX_CHARS into pieces first.
    pieces: list[str] = []
    for line in lines:
        if len(line) <= MAX_CHARS:
            pieces.append(line)
        else:
            pieces.extend(line[i : i + MAX_CHARS] for i in range(0, len(line), MAX_CHARS))

    chunks: list[str] = []
    current: list[str] = []
    count = 0  # words in current
    chars = 0  # characters in current
    for line in pieces:
        words = len(line.split())
        # +1 for the newline that joins this line to the previous one.
        if current and (count + words > size or chars + len(line) + 1 > MAX_CHARS):
            chunks.append("\n".join(current))
            # Carry the last few lines forward so context is not lost at the cut.
            carry: list[str] = []
            carried = 0
            for prev in reversed(current):
                w = len(prev.split())
                if carried + w > overlap:
                    break
                carry.insert(0, prev)
                carried += w
            # Drop the carry if it would push the next chunk over the character cap.
            if sum(len(c) + 1 for c in carry) + len(line) > MAX_CHARS:
                carry, carried = [], 0
            current = carry
            count = carried
            chars = sum(len(c) + 1 for c in carry)
        current.append(line)
        count += words
        chars += len(line) + 1
    if current:
        chunks.append("\n".join(current))
    return [c for c in chunks if c.strip()]


def chunk_document(markdown: str) -> list[Chunk]:
    """Full pipeline for one already-resolved document: clean, split, pack."""
    chunks: list[Chunk] = []
    for heading_path, body in split_sections(clean_markdown(markdown)):
        for piece in pack_lines(body.split("\n")):
            chunks.append(Chunk(text=piece, heading_path=heading_path))
    return chunks
