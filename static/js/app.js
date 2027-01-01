// Ask the backend if it is running, and show the result on the page.
async function checkStatus() {
  const box = document.getElementById("status");
  try {
    const response = await fetch("/api/status");
    if (!response.ok) {
      throw new Error(`HTTP ${response.status}`);
    }
    box.textContent = "Backend is running.";
    box.classList.add("ok");
  } catch (error) {
    box.textContent = "Cannot reach the backend. Is the server still running?";
    box.classList.add("error");
  }
}

// Show a list of strings. textContent keeps odd file names from being read as HTML.
function fillList(id, lines) {
  const items = lines.map((line) => {
    const item = document.createElement("li");
    item.textContent = line;
    return item;
  });
  document.getElementById(id).replaceChildren(...items);
}

// "app.py: 2 chunks, lines 1-40, 36-60"
function describeFile(path, chunks) {
  const ranges = chunks
    .filter((chunk) => chunk.path === path)
    .map((chunk) => `${chunk.start_line}-${chunk.end_line}`);
  if (ranges.length === 0) {
    return `${path}: 0 chunks`;
  }
  const word = ranges.length === 1 ? "chunk" : "chunks";
  return `${path}: ${ranges.length} ${word}, lines ${ranges.join(", ")}`;
}

async function scanFolder(event) {
  event.preventDefault();
  const message = document.getElementById("scan-message");
  const results = document.getElementById("results");
  const button = event.target.querySelector("button");
  results.hidden = true;
  button.disabled = true;
  message.textContent = "Scanning and indexing…";
  // Old matches may belong to another folder.
  document.getElementById("matches").replaceChildren();
  document.getElementById("search-message").textContent = "";
  try {
    const response = await fetch("/api/scan", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ path: document.getElementById("folder").value }),
    });
    const data = await response.json();
    if (!response.ok) {
      message.textContent = data.error;
      return;
    }
    fillList("files", data.files.map((path) => describeFile(path, data.chunks)));
    fillList("skipped", data.skipped.map((item) => `${item.path} (${item.reason})`));
    document.getElementById("files-title").textContent = `Files found (${data.files.length})`;
    document.getElementById("skipped-title").textContent = `Skipped (${data.skipped.length})`;
    message.textContent = data.files.length ? "Scan finished." : "No supported files found.";
    if (data.search_error) {
      message.textContent += ` Search is not available: ${data.search_error}`;
    }
    results.hidden = false;
  } catch (error) {
    message.textContent = "The scan failed. Is the server still running?";
  } finally {
    button.disabled = false;
  }
}

// One search result: where it is, then the code.
function describeMatch(match) {
  const item = document.createElement("li");
  const place = document.createElement("p");
  place.className = "place";
  place.textContent = `${match.path}, lines ${match.start_line}-${match.end_line}`;
  const code = document.createElement("pre");
  code.textContent = match.text;
  item.append(place, code);
  return item;
}

async function searchCode(event) {
  event.preventDefault();
  const message = document.getElementById("search-message");
  const matches = document.getElementById("matches");
  const button = event.target.querySelector("button");
  matches.replaceChildren();
  button.disabled = true;
  message.textContent = "Searching…";
  try {
    const response = await fetch("/api/search", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        path: document.getElementById("folder").value,
        question: document.getElementById("question").value,
      }),
    });
    const data = await response.json();
    if (!response.ok) {
      message.textContent = data.error;
      return;
    }
    matches.replaceChildren(...data.results.map(describeMatch));
    message.textContent = data.results.length ? "Closest matches, best first." : "Nothing to search in this folder.";
  } catch (error) {
    message.textContent = "The search failed. Is the server still running?";
  } finally {
    button.disabled = false;
  }
}

document.getElementById("scan-form").addEventListener("submit", scanFolder);
document.getElementById("search-form").addEventListener("submit", searchCode);
checkStatus();
