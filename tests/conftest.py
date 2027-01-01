"""Shared test helpers."""

import hashlib
import math
import re

import pytest

from repoguide.vector_store import VectorStore


def fake_embed(texts):
    """A stand-in for the real model: texts sharing words get similar vectors."""
    vectors = []
    for text in texts:
        vector = [0.0] * 64
        for word in re.findall(r"[a-z]+", text.lower()):
            vector[hashlib.sha256(word.encode()).digest()[0] % 64] += 1.0
        length = math.sqrt(sum(value * value for value in vector)) or 1.0
        vectors.append([value / length for value in vector])
    return vectors


@pytest.fixture
def store(tmp_path_factory):
    return VectorStore(tmp_path_factory.mktemp("chroma"), fake_embed)
