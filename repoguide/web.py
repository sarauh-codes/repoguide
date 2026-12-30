"""Web routes: the layer between the browser and the rest of the application."""

from dataclasses import asdict
from pathlib import Path

from flask import Flask, jsonify, render_template, request

from repoguide.scanner import ScanError, scan

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def create_app():
    """Build a new Flask app.

    This "app factory" lets each test create its own fresh app.
    """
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
            result = scan(path)
        except ScanError as error:
            return jsonify(error=str(error)), 400
        return jsonify(asdict(result))

    return app
