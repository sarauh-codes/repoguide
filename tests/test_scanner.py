"""Scanner tests. Each one builds its own tiny repository in a temporary folder.

Fake secrets are created here at test time, because .gitignore would keep
committed .env and key files out of the repository.
"""

import os
import subprocess

import pytest

from repoguide import scanner
from repoguide.scanner import MAX_FILE_BYTES, ScanError, UnsafeFile, read_safe, scan


def write(root, relative, content="hello\n"):
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(content, bytes):
        path.write_bytes(content)
    else:
        path.write_text(content, encoding="utf-8")
    return path


def reasons(result):
    return {item.path: item.reason for item in result.skipped}


def test_lists_supported_files_with_relative_paths(tmp_path):
    for name in ["app.py", "README.md", "notes.txt", "pyproject.toml", "a.yaml", "pkg/b.yml"]:
        write(tmp_path, name)

    result = scan(tmp_path)

    assert result.files == [
        "README.md", "a.yaml", "app.py", "notes.txt", "pkg/b.yml", "pyproject.toml",
    ]
    assert result.skipped == []


def test_skips_unsupported_types(tmp_path):
    write(tmp_path, "page.html")

    result = scan(tmp_path)

    assert result.files == []
    assert reasons(result) == {"page.html": "unsupported type"}


@pytest.mark.parametrize("folder", [
    ".git", ".venv", "venv", "__pycache__", ".pytest_cache", "node_modules",
    "build", "dist", "demo.egg-info", "chroma_db",
])
def test_does_not_enter_ignored_folders(tmp_path, folder):
    write(tmp_path, f"{folder}/inside.py")

    result = scan(tmp_path)

    assert result.files == []
    assert reasons(result) == {f"{folder}/": "ignored folder"}


def test_recognises_a_virtual_environment_with_any_name(tmp_path):
    write(tmp_path, "myenv/pyvenv.cfg")
    write(tmp_path, "myenv/lib.py")

    result = scan(tmp_path)

    assert result.files == []
    assert reasons(result) == {"myenv/": "ignored folder"}


@pytest.mark.parametrize("name", [
    ".env", ".env.local", "prod.env", "server.pem", "private.key", "cert.pfx",
    "id_rsa", "id_ed25519", ".netrc", ".pypirc", "secrets.py", "secrets.toml",
    "credentials.yaml", "Credentials.txt", "client_secret_123.txt",
])
def test_skips_files_named_like_secrets(tmp_path, name):
    write(tmp_path, name, "TOKEN=fake\n")

    result = scan(tmp_path)

    assert result.files == []
    assert reasons(result) == {name: "possible secret"}


@pytest.mark.parametrize("folder", [".ssh", ".aws"])
def test_does_not_enter_secret_folders(tmp_path, folder):
    write(tmp_path, f"{folder}/config.txt")

    assert reasons(scan(tmp_path)) == {f"{folder}/": "possible secret"}


@pytest.mark.parametrize("content", [
    "-----BEGIN RSA PRIVATE KEY-----\nfake\n",
    "key: |\n  -----BEGIN PRIVATE KEY-----\n",
    'KEY = """-----BEGIN OPENSSH PRIVATE KEY-----\n',
    'private_key: "-----BEGIN PRIVATE KEY-----\\nfake"\n',
    '    "private_key": "-----BEGIN PRIVATE KEY-----\\nfake",\n',
    "\ufeff-----BEGIN PRIVATE KEY-----\nfake\n",
])
def test_skips_files_containing_a_private_key(tmp_path, content):
    write(tmp_path, "innocent.txt", content)

    assert reasons(scan(tmp_path)) == {"innocent.txt": "possible secret"}


def test_keeps_a_file_that_only_mentions_private_keys(tmp_path):
    write(tmp_path, "docs.md", "A key starts with -----BEGIN PRIVATE KEY----- on its own line.\n")

    assert scan(tmp_path).files == ["docs.md"]


@pytest.mark.parametrize("content", [b"abc\0def", b"\xff\xfe\xfa"])
def test_skips_binary_files_even_with_a_supported_extension(tmp_path, content):
    write(tmp_path, "data.txt", content)

    assert reasons(scan(tmp_path)) == {"data.txt": "binary file"}


def test_size_limit(tmp_path):
    write(tmp_path, "ok.txt", b"a" * MAX_FILE_BYTES)
    write(tmp_path, "big.txt", b"a" * (MAX_FILE_BYTES + 1))

    result = scan(tmp_path)

    assert result.files == ["ok.txt"]
    assert reasons(result) == {"big.txt": "too large"}


def test_does_not_follow_a_folder_link(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    write(tmp_path, "outside/private.py")
    link = repo / "linked"
    if os.name == "nt":
        # A junction is Windows' folder link; creating one needs no admin rights.
        subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(tmp_path / "outside")],
                       check=True, capture_output=True)
    else:
        link.symlink_to(tmp_path / "outside", target_is_directory=True)

    result = scan(repo)

    assert result.files == []
    assert reasons(result) == {"linked/": "folder link"}


def symlink_or_skip(link, target):
    try:
        link.symlink_to(target)
    except OSError:
        pytest.skip("this account cannot create file symlinks")


@pytest.mark.parametrize("target, reason", [
    ("outside.txt", "link leaves the folder"),
    ("repo/.env", "possible secret"),
    ("repo/.git/notes.txt", "ignored folder"),
])
def test_skips_unsafe_file_links(tmp_path, target, reason):
    write(tmp_path, target)
    repo = tmp_path / "repo"
    repo.mkdir(exist_ok=True)
    symlink_or_skip(repo / "link.txt", tmp_path / target)

    result = scan(repo)

    assert "link.txt" not in result.files
    assert reasons(result)["link.txt"] == reason


@pytest.mark.parametrize("path, message", [
    ("", "Enter a folder path"),
    ("some/relative/folder", "full path"),
])
def test_rejects_unusable_paths(path, message):
    with pytest.raises(ScanError, match=message):
        scan(path)


def test_rejects_a_missing_folder_and_a_file(tmp_path):
    file = write(tmp_path, "a.py")
    for path in [tmp_path / "missing", file]:
        with pytest.raises(ScanError, match="not a folder"):
            scan(path)


def test_accepts_a_quoted_path(tmp_path):
    # Windows "Copy as path" wraps the path in quotes.
    write(tmp_path, "a.py")

    assert scan(f'"{tmp_path}"').files == ["a.py"]


def test_read_safe_returns_text_without_a_byte_order_mark(tmp_path):
    write(tmp_path, "pkg/a.py", b"\xef\xbb\xbfx = 1\n")

    assert read_safe(tmp_path.resolve(), "pkg/a.py") == "x = 1\n"


@pytest.mark.parametrize("name, content, reason", [
    (".env", "TOKEN=fake\n", "possible secret"),
    ("a.txt", "-----BEGIN PRIVATE KEY-----\n", "possible secret"),
    (".git/a.txt", "hello\n", "ignored folder"),
    (".ssh/a.txt", "hello\n", "possible secret"),
])
def test_read_safe_refuses_unsafe_files(tmp_path, name, content, reason):
    write(tmp_path, name, content)

    with pytest.raises(UnsafeFile, match=reason):
        read_safe(tmp_path.resolve(), name)


def test_read_safe_refuses_a_path_outside_the_folder(tmp_path):
    write(tmp_path, "outside.txt")
    (tmp_path / "repo").mkdir()

    with pytest.raises(UnsafeFile, match="leaves the folder"):
        read_safe((tmp_path / "repo").resolve(), "../outside.txt")


def test_refuses_a_folder_with_too_many_files(tmp_path, monkeypatch):
    monkeypatch.setattr(scanner, "MAX_FILES", 3)
    for name in ["a.py", "b.html", "pkg/c.py"]:
        write(tmp_path, name)
    write(tmp_path, ".git/ignored.py")  # ignored folders do not count

    assert scan(tmp_path).files == ["a.py", "pkg/c.py"]

    write(tmp_path, "d.html")  # skipped files count too: they still cost time
    with pytest.raises(ScanError, match="too many files"):
        scan(tmp_path)
