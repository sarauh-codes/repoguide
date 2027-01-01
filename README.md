# RepoGuide

An AI assistant that helps developers understand an unfamiliar Python repository by
answering plain-English questions with evidence from the repository's files.

## Status

**Implemented**

- Flask backend with a status route (`/api/status`)
- A simple web page that shows whether the backend is running
- Scanning a local folder: lists supported files and shows what was skipped and why
- Chunking: splits files into small pieces that keep their path and line numbers
- Semantic search: ask a question and see the closest matching code with its line numbers
- Scanner, chunker, search and route tests, plus a small `sample_repo/` to try it on

**Planned, not built yet**

- LLM answers with file and line citations

Search uses an embedding model on your computer. No LLM is called and no API key is needed.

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

The dependencies include PyTorch, so the download is large. The first scan also downloads the
search model (`all-MiniLM-L6-v2`, about 90 MB) from Hugging Face.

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
Then type a question and press **Search** to see the five closest pieces of code.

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

- A chunk is at most 500 characters and 40 lines, and ends at a blank line where it can.
- Neighbouring chunks share up to 5 lines.
- A line longer than 500 characters is cut into pieces with the same line number.
- A file needing more than 200 chunks is skipped as too large to chunk.
- A folder with more than 5,000 files (ignored folders not counted) or 5,000 chunks is
  refused. Choose a smaller folder.

## How search works

Each chunk is turned into a vector (a list of numbers) that reflects its meaning, and stored in
a local Chroma database. Your question is turned into a vector the same way, and the chunks with
the closest vectors are shown. Scanning a folder again rebuilds its index.

- Your code is not sent anywhere. `chroma_db/` keeps a copy of the chunk text on your disk;
  delete that folder to remove it.
- Search always returns the closest chunks, even if none of them really answers the question.
- Results are as of the last scan.
- The model reads about 256 tokens. Unusually dense chunks may be cut off when indexed.

`tests/search_questions.json` lists 10 questions about `sample_repo/` and the file that answers
each one. On 2027-01-01 the right file was in the top 3 for all 10. The sample is very small, so
this does not show how well search works on a large repository.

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
repoguide/embeddings.py  Turns text into vectors
repoguide/vector_store.py  Stores and searches chunks with Chroma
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
