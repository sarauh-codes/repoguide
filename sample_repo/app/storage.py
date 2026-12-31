"""Save and load user records in a JSON file."""

import json
from pathlib import Path


def save_users(path, users):
    """Write every user's salt and password hash to disk."""
    data = {name: [salt.hex(), digest.hex()] for name, (salt, digest) in users.items()}
    Path(path).write_text(json.dumps(data), encoding="utf-8")


def load_users(path):
    """Read users back. A missing file means there are no users yet."""
    file = Path(path)
    if not file.exists():
        return {}
    data = json.loads(file.read_text(encoding="utf-8"))
    return {name: (bytes.fromhex(salt), bytes.fromhex(digest))
            for name, (salt, digest) in data.items()}
