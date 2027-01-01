"""Split files into small pieces that remember their path and line numbers.

Later phases turn each piece into an embedding, and cite its lines in answers.
"""

from dataclasses import dataclass
from pathlib import Path

from repoguide.scanner import ScanError, Skipped, UnsafeFile, read_safe, scan

# The embedding model reads only 256 tokens, so pieces are kept small. 500
# characters fit on the code measured so far; unusually dense text may not.
MAX_CHUNK_CHARS = 500
MAX_CHUNK_LINES = 40
OVERLAP_LINES = 5
MAX_CHUNKS_PER_FILE = 200
MAX_TOTAL_CHUNKS = 5_000


@dataclass
class Chunk:
    path: str  # relative to the repository
    start_line: int  # the first line of a file is 1
    end_line: int  # included in the chunk
    text: str


@dataclass
class RepositoryChunks:
    files: list
    chunks: list
    skipped: list
    root: Path  # the resolved folder


def _lines(text):
    """Split the way code editors number lines.

    str.splitlines() is not used: it also breaks at form feeds and other
    characters, which would shift every later line number.
    """
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    if lines[-1] == "":
        lines.pop()
    return lines


def _fits(lines):
    return len(lines) <= MAX_CHUNK_LINES and len("\n".join(lines)) <= MAX_CHUNK_CHARS


def chunk_text(path, text):
    """Split one file's text into chunks."""
    lines = _lines(text)
    chunks = []

    def add(start, end, piece):
        if piece.strip():
            chunks.append(Chunk(path, start + 1, end, piece))

    start = 0  # index of the first line of the next chunk
    done = 0  # how many lines earlier chunks have reached
    while done < len(lines):
        if len(lines[start]) > MAX_CHUNK_CHARS:
            # One huge line: cut it up. Every piece keeps its line number.
            for offset in range(0, len(lines[start]), MAX_CHUNK_CHARS):
                add(start, start + 1, lines[start][offset:offset + MAX_CHUNK_CHARS])
            start = done = start + 1
            continue

        end = start + 1
        while end < len(lines) and _fits(lines[start:end + 1]):
            end += 1

        if end < len(lines):
            # Prefer to stop after a blank line in the second half of the chunk,
            # as long as the chunk still reaches past the previous one.
            earliest = max(start + (end - start) // 2, done + 1)
            for cut in range(end, earliest - 1, -1):
                if not lines[cut - 1].strip():
                    end = cut
                    break

        add(start, end, "\n".join(lines[start:end]))
        done = end
        if end == len(lines):
            break

        # Repeat the last few lines, but only if the next line still fits too.
        overlap = min(OVERLAP_LINES, (end - start) // 2)
        while overlap and not _fits(lines[end - overlap:end + 1]):
            overlap -= 1
        start = end - overlap

    return chunks


def chunk_repository(folder):
    """Scan `folder` and chunk every safe file in it."""
    found = scan(folder)
    result = RepositoryChunks(files=[], chunks=[], skipped=list(found.skipped), root=found.root)
    for path in found.files:
        try:
            chunks = chunk_text(path, read_safe(found.root, path))
        except UnsafeFile as reason:
            result.skipped.append(Skipped(path, str(reason)))
            continue
        if len(chunks) > MAX_CHUNKS_PER_FILE:
            result.skipped.append(Skipped(path, "too large to chunk"))
            continue
        result.files.append(path)
        result.chunks.extend(chunks)
        if len(result.chunks) > MAX_TOTAL_CHUNKS:
            raise ScanError("That folder has too much text. Choose a smaller folder.")
    result.skipped.sort(key=lambda item: item.path)
    return result
