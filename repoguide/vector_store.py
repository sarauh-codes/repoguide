"""Store chunks and their vectors in a local Chroma database, and search them.

The database keeps a copy of the chunk text on this computer's disk.
"""

import hashlib
import threading

from repoguide.chunker import Chunk

BATCH = 500  # chunks given to the model and the database at a time


class NotIndexed(ValueError):
    """The folder has no index yet. The message is safe to show to the user."""


class VectorStore:
    """One Chroma collection for each scanned folder."""

    def __init__(self, directory, embed):
        self.directory = directory
        self.embed = embed  # a function: list of texts -> list of vectors
        self._client = None
        # The web server handles requests in parallel; a search must not see
        # a half-built index.
        self._lock = threading.Lock()

    def _database(self):
        if self._client is None:
            # Imported here because it is slow to import.
            import chromadb
            from chromadb.config import Settings

            self._client = chromadb.PersistentClient(
                path=str(self.directory), settings=Settings(anonymized_telemetry=False)
            )
        return self._client

    @staticmethod
    def _name(root):
        return "repo-" + hashlib.sha256(str(root).encode()).hexdigest()[:32]

    def _existing(self, root):
        name = self._name(root)
        if name not in [collection.name for collection in self._database().list_collections()]:
            return None
        return self._database().get_collection(name, embedding_function=None)

    def _delete(self, root):
        if self._existing(root) is not None:
            self._database().delete_collection(self._name(root))

    def replace(self, root, chunks):
        """Index `chunks` as the whole content of the folder `root`."""
        with self._lock:
            # Delete first: if indexing fails, old results (perhaps from files
            # that are now secret or gone) must not stay searchable.
            self._delete(root)
            collection = self._database().create_collection(
                self._name(root),
                embedding_function=None,  # vectors come from self.embed
                configuration={"hnsw": {"space": "cosine"}},
            )
            try:
                for first in range(0, len(chunks), BATCH):
                    batch = chunks[first:first + BATCH]
                    collection.add(
                        ids=[str(first + n) for n in range(len(batch))],
                        # The path often says what the code is about, so embed it too.
                        embeddings=self.embed([f"{c.path}\n{c.text}" for c in batch]),
                        documents=[c.text for c in batch],
                        metadatas=[
                            {"path": c.path, "start_line": c.start_line, "end_line": c.end_line}
                            for c in batch
                        ],
                    )
            except BaseException:
                self._delete(root)
                raise

    def search(self, root, question, limit=5):
        """Return the chunks of `root` closest in meaning to `question`, best first."""
        with self._lock:
            collection = self._existing(root)
            if collection is None:
                raise NotIndexed("Scan this folder before searching it.")
            if collection.count() == 0:
                return []
            found = collection.query(
                query_embeddings=self.embed([question]),
                n_results=min(limit, collection.count()),
                include=["documents", "metadatas"],
            )
            return [
                Chunk(meta["path"], meta["start_line"], meta["end_line"], text)
                for meta, text in zip(found["metadatas"][0], found["documents"][0])
            ]
