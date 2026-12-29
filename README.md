# RepoGuide

An AI assistant that helps developers understand an unfamiliar Python repository by
answering plain-English questions with evidence from the repository's files.

The full plan is in [requirement.md](requirement.md).

## Status

**Implemented**

- Flask backend with a status route (`/api/status`)
- A simple web page that shows whether the backend is running
- Route tests

**Planned, not built yet**

- Choosing and scanning a local repository
- Chunking, embeddings and a local Chroma store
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

Calling the virtual environment's Python directly means you do not have to activate
it first.

## Test

```powershell
.\.venv\Scripts\python.exe -m pytest
```

## Project layout

```text
app.py            Starts the server
config.py         Settings from environment variables
repoguide/web.py  Web routes
templates/        HTML
static/           CSS and JavaScript
tests/            Automated tests
```

## Settings

| Variable | Default | Meaning |
|---|---|---|
| `PORT` | `5000` | Port for the local server |
| `FLASK_DEBUG` | `0` | `1` enables auto-reload and detailed errors (local use only) |
