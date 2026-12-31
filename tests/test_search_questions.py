"""Questions Phase 4 search will be judged on. Each names the file that answers it."""

import json
from pathlib import Path

from repoguide.chunker import chunk_repository

ROOT = Path(__file__).resolve().parent.parent


def test_every_question_expects_a_file_that_gets_chunked():
    questions = json.loads((ROOT / "tests" / "search_questions.json").read_text(encoding="utf-8"))
    chunked = {chunk.path for chunk in chunk_repository(ROOT / "sample_repo").chunks}

    assert len(questions) >= 10
    for item in questions:
        assert item["question"].strip()
        assert item["expected_file"] in chunked, item
