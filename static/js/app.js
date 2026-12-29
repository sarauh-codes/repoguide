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

checkStatus();
