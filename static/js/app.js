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
  message.textContent = "Scanning…";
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
    results.hidden = false;
  } catch (error) {
    message.textContent = "The scan failed. Is the server still running?";
  } finally {
    button.disabled = false;
  }
}

document.getElementById("scan-form").addEventListener("submit", scanFolder);
checkStatus();
