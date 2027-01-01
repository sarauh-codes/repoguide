"""Find the files in a repository that are safe to read.

Nothing here runs or changes the scanned files. It only lists them.
"""

import os
import re
from dataclasses import dataclass, field
from fnmatch import fnmatch
from pathlib import Path

SUPPORTED_EXTENSIONS = {".py", ".md", ".txt", ".toml", ".yaml", ".yml"}
MAX_FILE_BYTES = 1_000_000
MAX_FILES = 5_000  # in one scan, not counting ignored folders

IGNORED_FOLDERS = {
    ".git", ".hg", ".svn", ".venv", "venv", "env", "__pycache__", ".pytest_cache",
    ".mypy_cache", ".ruff_cache", ".tox", "node_modules", "build", "dist",
    "chroma_db", "*.egg-info",
}
SECRET_FOLDERS = {".ssh", ".aws", ".gnupg"}
SECRET_FILES = [
    ".env", ".env.*", "*.env", "*.pem", "*.key", "*.pfx", "*.p12", "id_rsa*",
    "id_ed25519*", ".netrc", ".pypirc", "secret.*", "secrets.*", "credential.*",
    "credentials.*", "client_secret*",
]
# A key block at the start of a line, optionally after `name = """` or `"name": "`.
# The first group allows the invisible mark some Windows editors put first.
PRIVATE_KEY = re.compile(
    rb"""^(?:\xef\xbb\xbf)?[ \t]*(?:["']?\w+["']?[ \t]*[=:][ \t]*)?["']{0,3}"""
    rb"""-----BEGIN [A-Z ]*PRIVATE KEY-----""",
    re.MULTILINE,
)

class ScanError(ValueError):
    """The folder cannot be scanned. The message is safe to show to the user."""


class UnsafeFile(Exception):
    """A file that must not be read. The message is the reason."""


@dataclass
class Skipped:
    path: str  # relative to the repository; folders end with "/"
    reason: str


@dataclass
class ScanResult:
    files: list = field(default_factory=list)
    skipped: list = field(default_factory=list)
    root: Path = None  # the resolved folder that was scanned


def _matches(name, patterns):
    return any(fnmatch(name.lower(), pattern) for pattern in patterns)


def _folder_skip_reason(path):
    if path.is_symlink() or os.path.isjunction(path):
        return "folder link"
    if _matches(path.name, SECRET_FOLDERS):
        return "possible secret"
    if _matches(path.name, IGNORED_FOLDERS) or (path / "pyvenv.cfg").is_file():
        return "ignored folder"
    return None


def _read_checked(path, root):
    """Return the file's text, or raise UnsafeFile if it must not be read."""
    target = path
    if path.is_symlink():
        target = path.resolve()
        if not target.is_relative_to(root):
            raise UnsafeFile("link leaves the folder")
        # The rules apply to where the link points, not only to its own name.
        folders = target.relative_to(root).parts[:-1]
        if any(_matches(part, SECRET_FOLDERS) for part in folders):
            raise UnsafeFile("possible secret")
        if any(_matches(part, IGNORED_FOLDERS) for part in folders):
            raise UnsafeFile("ignored folder")

    if _matches(path.name, SECRET_FILES) or _matches(target.name, SECRET_FILES):
        raise UnsafeFile("possible secret")
    if path.suffix.lower() not in SUPPORTED_EXTENSIONS:
        raise UnsafeFile("unsupported type")

    try:
        if target.stat().st_size > MAX_FILE_BYTES:
            raise UnsafeFile("too large")
        content = target.read_bytes()
        # "utf-8-sig" also drops the invisible mark some Windows editors put first.
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise UnsafeFile("binary file")
    except OSError:
        raise UnsafeFile("unreadable")

    if b"\0" in content:
        raise UnsafeFile("binary file")
    if PRIVATE_KEY.search(content):
        raise UnsafeFile("possible secret")
    return text


def read_safe(root, relative):
    """Read one file under the resolved folder `root`, repeating every safety check.

    This is the only way other modules should get a file's text, because a file
    can change between the scan and the read.
    """
    parts = Path(relative).parts
    if Path(relative).anchor or ".." in parts:
        raise UnsafeFile("link leaves the folder")
    folder = root
    for name in parts[:-1]:
        folder = folder / name
        reason = _folder_skip_reason(folder)
        if reason:
            raise UnsafeFile(reason)
    return _read_checked(root / relative, root)


def resolve_folder(folder):
    """Turn what the user typed into one real folder path, or raise ScanError."""
    text = str(folder).strip().strip('"')
    if not text:
        raise ScanError("Enter a folder path.")
    if not Path(text).is_absolute():
        raise ScanError("Enter the full path of the folder, starting from the drive or /.")
    root = Path(text).resolve()
    if not root.is_dir():
        raise ScanError("That path is not a folder on this computer.")
    return root


def scan(folder):
    """List the readable files under `folder`, and what was skipped and why."""
    root = resolve_folder(folder)
    result = ScanResult(root=root)

    def relative(path):
        return path.relative_to(root).as_posix()

    def unreadable(error):
        if Path(error.filename) == root:
            raise ScanError("That folder cannot be read.")
        result.skipped.append(Skipped(relative(Path(error.filename)) + "/", "unreadable"))

    seen = 0
    for current, folders, files in os.walk(root, onerror=unreadable):
        current = Path(current)

        # Editing `folders` in place stops os.walk from entering the removed ones.
        keep = []
        for name in folders:
            reason = _folder_skip_reason(current / name)
            if reason:
                result.skipped.append(Skipped(relative(current / name) + "/", reason))
            else:
                keep.append(name)
        folders[:] = keep

        # Refuse outright: a partial list would look complete.
        seen += len(files)
        if seen > MAX_FILES:
            raise ScanError(
                f"That folder has too many files (more than {MAX_FILES:,}). "
                "Choose a smaller folder."
            )

        for name in files:
            try:
                _read_checked(current / name, root)
            except UnsafeFile as reason:
                result.skipped.append(Skipped(relative(current / name), str(reason)))
            else:
                result.files.append(relative(current / name))

    result.files.sort()
    result.skipped.sort(key=lambda item: item.path)
    return result
