"""Search with the real model on sample_repo. Needs the model to be downloaded."""

import json
from pathlib import Path

from repoguide.chunker import chunk_repository
from repoguide.embeddings import embed
from repoguide.vector_store import VectorStore

ROOT = Path(__file__).resolve().parent.parent


def test_the_expected_file_is_in_the_top_3(tmp_path):
    questions = json.loads((ROOT / "tests" / "search_questions.json").read_text(encoding="utf-8"))
    repository = chunk_repository(ROOT / "sample_repo")
    store = VectorStore(tmp_path, embed)
    store.replace(repository.root, repository.chunks)

    hits = 0
    for item in questions:
        paths = [c.path for c in store.search(repository.root, item["question"], limit=3)]
        found = item["expected_file"] in paths
        hits += found
        print("hit " if found else "MISS", item["question"], paths)
    print(f"{hits} of {len(questions)}")

    assert hits >= 9
