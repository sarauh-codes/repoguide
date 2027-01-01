"""Web routes: the layer between the browser and the rest of the application."""

from dataclasses import asdict
from pathlib import Path

from flask import Flask, jsonify, render_template, request

from repoguide.chunker import chunk_repository
from repoguide.embeddings import ModelError, embed
from repoguide.scanner import ScanError, resolve_folder
from repoguide.vector_store import NotIndexed, VectorStore

PROJECT_ROOT = Path(__file__).resolve().parent.parent
MAX_QUESTION_CHARS = 500


def create_app(store=None):
    """Build a new Flask app.

    This "app factory" lets each test create its own fresh app, with its own store.
    """
    if store is None:
        store = VectorStore(PROJECT_ROOT / "chroma_db", embed)
    app = Flask(
        __name__,
        template_folder=str(PROJECT_ROOT / "templates"),
        static_folder=str(PROJECT_ROOT / "static"),
    )
    # Refuse requests addressed to any other host name. This stops a website from
    # pointing its own domain at this computer to reach the app.
    app.config["TRUSTED_HOSTS"] = ["127.0.0.1", "localhost"]

    @app.get("/")
    def index():
        return render_template("index.html")

    @app.get("/api/status")
    def status():
        return jsonify(status="ok")

    @app.post("/api/scan")
    def scan_folder():
        # get_json only accepts a JSON content type, which other websites cannot
        # send here without permission.
        body = request.get_json(silent=True)
        path = body.get("path") if isinstance(body, dict) else None
        if not isinstance(path, str):
            return jsonify(error="Enter a folder path."), 400
        try:
            result = chunk_repository(path)
        except ScanError as error:
            return jsonify(error=str(error)), 400
        # The file list is still useful if the search model cannot be loaded.
        search_error = None
        try:
            store.replace(result.root, result.chunks)
        except ModelError as error:
            search_error = str(error)
        return jsonify(
            search_error=search_error,
            files=result.files,
            skipped=[asdict(item) for item in result.skipped],
            chunks=[
                {"path": c.path, "start_line": c.start_line, "end_line": c.end_line}
                for c in result.chunks
            ],
        )

    @app.post("/api/search")
    def search():
        body = request.get_json(silent=True)
        body = body if isinstance(body, dict) else {}
        path, question = body.get("path"), body.get("question")
        if not isinstance(path, str):
            return jsonify(error="Enter a folder path."), 400
        if not isinstance(question, str) or not question.strip():
            return jsonify(error="Enter a question."), 400
        if len(question) > MAX_QUESTION_CHARS:
            return jsonify(error=f"Keep the question under {MAX_QUESTION_CHARS} characters."), 400
        try:
            chunks = store.search(resolve_folder(path), question.strip())
        except (ScanError, NotIndexed) as error:
            return jsonify(error=str(error)), 400
        except ModelError as error:
            return jsonify(error=str(error)), 503
        return jsonify(results=[asdict(c) for c in chunks])

    return app
