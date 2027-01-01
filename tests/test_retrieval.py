"""Vector store tests, using a fake model so they stay fast."""

import pytest

from repoguide.chunker import Chunk
from repoguide.embeddings import ModelError
from repoguide.vector_store import NotIndexed, VectorStore

LOGIN = Chunk("auth.py", 1, 2, "def login(user, password):\n    check password")
PRICE = Chunk("pricing.py", 5, 6, "def delivery_fee(total):\n    free delivery")


def test_returns_the_closest_chunk_first_with_its_lines(store, tmp_path):
    store.replace(tmp_path, [PRICE, LOGIN])

    assert store.search(tmp_path, "login password") == [LOGIN, PRICE]


def test_returns_at_most_the_limit(store, tmp_path):
    store.replace(tmp_path, [Chunk("a.py", n, n, f"word {n}") for n in range(1, 10)])

    assert len(store.search(tmp_path, "word")) == 5


def test_reindexing_removes_chunks_that_are_gone(store, tmp_path):
    store.replace(tmp_path, [PRICE, LOGIN])
    store.replace(tmp_path, [PRICE])

    assert store.search(tmp_path, "login password") == [PRICE]


def test_folders_do_not_mix(store, tmp_path):
    store.replace(tmp_path / "one", [LOGIN])
    store.replace(tmp_path / "two", [PRICE])

    assert store.search(tmp_path / "one", "delivery") == [LOGIN]


def test_a_folder_with_no_chunks_returns_nothing(store, tmp_path):
    store.replace(tmp_path, [])

    assert store.search(tmp_path, "anything") == []


def test_searching_before_scanning_is_refused(store, tmp_path):
    with pytest.raises(NotIndexed, match="Scan"):
        store.search(tmp_path, "anything")


def test_the_index_survives_a_restart(tmp_path):
    from conftest import fake_embed

    VectorStore(tmp_path / "db", fake_embed).replace(tmp_path, [LOGIN])

    assert VectorStore(tmp_path / "db", fake_embed).search(tmp_path, "login") == [LOGIN]


def test_a_failed_reindex_leaves_no_old_results(tmp_path):
    from conftest import fake_embed

    VectorStore(tmp_path / "db", fake_embed).replace(tmp_path, [LOGIN])

    def broken(texts):
        raise ModelError("no model")

    with pytest.raises(ModelError):
        VectorStore(tmp_path / "db", broken).replace(tmp_path, [PRICE])
    with pytest.raises(NotIndexed):
        VectorStore(tmp_path / "db", fake_embed).search(tmp_path, "login")
