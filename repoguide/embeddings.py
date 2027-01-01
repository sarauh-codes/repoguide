"""Turn text into vectors, using a model that runs on this computer.

Texts with similar meanings get vectors that point in similar directions.
"""

import os
from functools import lru_cache

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"


class ModelError(RuntimeError):
    """The model cannot be used. The message is safe to show to the user."""


@lru_cache(maxsize=1)
def load_model():
    """Load the model once. The first ever run downloads it from Hugging Face."""
    # Must be set before the library is imported.
    os.environ.setdefault("HF_HUB_DISABLE_TELEMETRY", "1")
    # Imported here because it takes several seconds, and most tests do not need it.
    from sentence_transformers import SentenceTransformer

    try:
        try:
            # Use the downloaded copy without asking Hugging Face about updates.
            return SentenceTransformer(MODEL_NAME, local_files_only=True)
        except Exception:
            return SentenceTransformer(MODEL_NAME)
    except Exception as error:
        raise ModelError(
            "The search model could not be loaded. The first run needs an internet "
            "connection to download it."
        ) from error


def embed(texts):
    """Return one vector (a list of numbers) for each text."""
    # Normalised vectors all have length 1, so only their direction is compared.
    return load_model().encode(list(texts), normalize_embeddings=True).tolist()
