# RepoGuide

An AI assistant that helps developers understand an unfamiliar Python repository by
answering plain-English questions with evidence from the repository's files.

## Status

**Implemented**

- Flask backend with a status route (`/api/status`)
- A simple web page that shows whether the backend is running
- Scanning a local folder: lists supported files and shows what was skipped and why
- Chunking: splits files into small pieces that keep their path and line numbers
- Scanner, chunker and route tests, plus a small `sample_repo/` to try it on

**Planned, not built yet**

- Embeddings and a local Chroma store
- Semantic search and LLM answers with file and line citations

There are no AI features yet, so no API key is needed.

## Requirements

- Python 3.12 (the version this was tested with)
- Git

## Install

These commands are for Windows PowerShell. Run them in the project folder.

Create a virtual environment, which keeps this project's packages separate:

```powershell
py -3.12 -m venv .venv
```

Install the dependencies into it:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Optional: create your own settings file. The defaults work without it.

```powershell
Copy-Item .env.example .env
```

On macOS or Linux, use `python3 -m venv .venv`, then `.venv/bin/python` in place of
`.\.venv\Scripts\python.exe`, and `cp` in place of `Copy-Item`.

## Run

```powershell
.\.venv\Scripts\python.exe app.py
```

Open http://127.0.0.1:5000. Press `Ctrl+C` in the terminal to stop the server.

To try the scanner, paste the full path of a folder, such as this project's
`sample_repo`, and press **Scan**. Each file is listed with its chunk count and line ranges.

Calling the virtual environment's Python directly means you do not have to activate
it first.

## What the scanner reads

- **Listed:** `.py`, `.md`, `.txt`, `.toml`, `.yaml` and `.yml` files up to 1 MB of UTF-8 text.
- **Not entered:** `.git`, virtual environments, caches, `node_modules`, `build`, `dist`,
  and folder links.
- **Skipped as possible secrets:** `.env` files, key files, files named like secrets or
  credentials, and files containing a private key block.

Secret detection is not complete. A password or API key typed into an ordinary source
file **will not** be detected.

## How files are split

- A chunk is at most 800 characters and 40 lines, and ends at a blank line where it can.
- Neighbouring chunks share up to 5 lines.
- A line longer than 800 characters is cut into pieces with the same line number.
- A file needing more than 200 chunks is skipped as too large to chunk.
- A folder with more than 5,000 files (ignored folders not counted) or 5,000 chunks is
  refused. Choose a smaller folder.

`tests/search_questions.json` lists questions about `sample_repo/` and the file that answers
each one. Search will be measured against it once it is built.

## Test

```powershell
.\.venv\Scripts\python.exe -m pytest
```

## Project layout

```text
app.py            Starts the server
config.py         Settings from environment variables
repoguide/web.py  Web routes
repoguide/scanner.py  Finds the files that are safe to read
repoguide/chunker.py  Splits files into chunks with line numbers
sample_repo/      Small project for trying the scanner
templates/        HTML
static/           CSS and JavaScript
tests/            Automated tests
```

## Settings

| Variable | Default | Meaning |
|---|---|---|
| `PORT` | `5000` | Port for the local server |
| `FLASK_DEBUG` | `0` | `1` enables auto-reload and detailed errors (local use only) |
