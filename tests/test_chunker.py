"""Chunker tests. The key promise: a chunk's line numbers match the real file."""

from pathlib import Path

import pytest

from repoguide import chunker
from repoguide.scanner import ScanError
from repoguide.chunker import (
    MAX_CHUNK_CHARS, MAX_CHUNK_LINES, MAX_CHUNKS_PER_FILE, OVERLAP_LINES,
    chunk_repository, chunk_text,
)


def numbered(count, width=10):
    return "".join(f"line{n}".ljust(width, "x") + "\n" for n in range(1, count + 1))


def assert_matches(text, chunks):
    """Every chunk is exactly those lines, and no line with content is missing."""
    lines = text.split("\n")
    covered = set()
    for chunk in chunks:
        assert chunk.text == "\n".join(lines[chunk.start_line - 1:chunk.end_line])
        covered.update(range(chunk.start_line, chunk.end_line + 1))
    assert covered >= {n for n, line in enumerate(lines, 1) if line.strip()}


def test_a_short_file_is_one_chunk():
    [chunk] = chunk_text("a.py", "x = 1\ny = 2\n")

    assert (chunk.path, chunk.start_line, chunk.end_line, chunk.text) == ("a.py", 1, 2, "x = 1\ny = 2")


@pytest.mark.parametrize("text", ["", "\n\n\n", "   \n\t\n"])
def test_empty_and_blank_files_have_no_chunks(text):
    assert chunk_text("a.py", text) == []


@pytest.mark.parametrize("text", [
    numbered(200),                      # many short lines: the line limit applies
    numbered(60, width=90),             # long lines: the character limit applies
    ("def f():\n    return 1\n\n" * 60),  # blank lines to break at
    numbered(5, width=450),             # hardly any room to overlap
])
def test_chunks_match_the_file_and_respect_the_limits(text):
    chunks = chunk_text("a.py", text)

    assert_matches(text, chunks)
    for chunk in chunks:
        assert len(chunk.text) <= MAX_CHUNK_CHARS
        assert chunk.end_line - chunk.start_line + 1 <= MAX_CHUNK_LINES
    for before, after in zip(chunks, chunks[1:]):
        assert after.start_line > before.start_line
        assert after.end_line > before.end_line
        assert 0 <= before.end_line - after.start_line + 1 <= OVERLAP_LINES


def test_neighbouring_chunks_overlap():
    first, second = chunk_text("a.py", numbered(60))[:2]

    assert (first.start_line, first.end_line) == (1, 40)
    assert second.start_line == 36


def test_breaks_at_a_blank_line_when_it_can():
    text = numbered(30) + "\n" + numbered(30)

    assert chunk_text("a.py", text)[0].end_line == 31


def test_a_very_long_line_is_cut_but_keeps_its_line_number():
    long = "a" * (MAX_CHUNK_CHARS * 2 + 10)

    chunks = chunk_text("a.txt", f"first\n{long}\nlast\n")

    pieces = [c for c in chunks if c.start_line == 2]
    assert [c.end_line for c in pieces] == [2, 2, 2]
    assert "".join(c.text for c in pieces) == long
    assert (chunks[0].text, chunks[-1].text, chunks[-1].start_line) == ("first", "last", 3)


@pytest.mark.parametrize("newline", ["\r\n", "\r"])
def test_windows_and_old_mac_line_endings(newline):
    [chunk] = chunk_text("a.py", newline.join(["a", "b", "c"]))

    assert (chunk.end_line, chunk.text) == (3, "a\nb\nc")


def test_a_form_feed_does_not_start_a_new_line():
    [chunk] = chunk_text("a.py", "a\x0cb\nc\n")

    assert chunk.end_line == 2


def test_chunks_a_repository_and_leaves_out_secrets(tmp_path):
    (tmp_path / "app.py").write_bytes(b"\xef\xbb\xbfx = 1\r\ny = 2\r\n")
    (tmp_path / ".env").write_text("TOKEN=fake-value\n", encoding="utf-8")

    result = chunk_repository(tmp_path)

    assert result.files == ["app.py"]
    assert [(c.path, c.start_line, c.end_line, c.text) for c in result.chunks] == [
        ("app.py", 1, 2, "x = 1\ny = 2")
    ]
    assert [(s.path, s.reason) for s in result.skipped] == [(".env", "possible secret")]


def test_a_file_needing_too_many_chunks_is_skipped_whole(tmp_path):
    (tmp_path / "big.txt").write_text("a" * (MAX_CHUNK_CHARS * MAX_CHUNKS_PER_FILE + 1))

    result = chunk_repository(tmp_path)

    assert (result.files, result.chunks) == ([], [])
    assert [(s.path, s.reason) for s in result.skipped] == [("big.txt", "too large to chunk")]


def test_a_file_that_becomes_a_secret_after_the_scan_is_not_chunked(tmp_path, monkeypatch):
    (tmp_path / "a.txt").write_text("hello\n")
    real_scan = chunker.scan

    def scan_then_change(folder):
        result = real_scan(folder)
        (tmp_path / "a.txt").write_text("-----BEGIN PRIVATE KEY-----\n")
        return result

    monkeypatch.setattr(chunker, "scan", scan_then_change)

    result = chunk_repository(tmp_path)

    assert (result.files, result.chunks) == ([], [])
    assert [(s.path, s.reason) for s in result.skipped] == [("a.txt", "possible secret")]


def test_sample_repo_line_numbers_match_the_real_files():
    root = Path(__file__).resolve().parent.parent / "sample_repo"

    result = chunk_repository(root)

    for path in result.files:
        text = (root / path).read_text(encoding="utf-8")
        assert_matches(text, [c for c in result.chunks if c.path == path])


def test_refuses_a_folder_with_too_many_chunks(tmp_path, monkeypatch):
    monkeypatch.setattr(chunker, "MAX_TOTAL_CHUNKS", 2)
    (tmp_path / "a.py").write_text("x = 1\n")
    (tmp_path / "b.py").write_text("x = 2\n")

    assert len(chunk_repository(tmp_path).chunks) == 2

    (tmp_path / "c.py").write_text("x = 3\n")
    with pytest.raises(ScanError, match="too much text"):
        chunk_repository(tmp_path)
