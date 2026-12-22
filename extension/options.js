const urlInput = document.getElementById("api-url");
const thresholdInput = document.getElementById("threshold");
const result = document.getElementById("result");

function show(cls, text) {
  result.className = "message " + cls;
  result.textContent = text;
  result.hidden = false;
}

function readForm() {
  const apiUrl = cleanUrl(urlInput.value);
  if (!isLocalUrl(apiUrl)) {
    show("error", "Enter a valid address on this computer.");
    return null;
  }
  let threshold = null;
  if (thresholdInput.value.trim() !== "") {
    threshold = Number(thresholdInput.value);
    if (!(threshold > 0 && threshold < 1)) {
      show("error", "The cut-off must be between 0 and 1.");
      return null;
    }
  }
  return { apiUrl: apiUrl, threshold: threshold };
}

function fill(s) {
  urlInput.value = s.apiUrl;
  thresholdInput.value = s.threshold === null ? "" : s.threshold;
  urlInput.placeholder = DEFAULT_SETTINGS.apiUrl;
  thresholdInput.placeholder = "Default";
}

async function testConnection() {
  const s = readForm();
  if (!s) return;
  show("loading", "Connecting...");
  try {
    const r = await fetch(s.apiUrl + "/health");
    if (r.status === 503) throw new Error("models");
    if (!r.ok) throw new Error("status " + r.status);
    show("good", "Connected.");
  } catch (e) {
    show("error", e.message === "models" ? "Models not loaded." : "API unreachable.");
  }
}

document.getElementById("form").addEventListener("submit", async function (e) {
  e.preventDefault();
  const s = readForm();
  if (!s) return;
  await saveSettings(s);
  fill(s);
  show("good", "Saved.");
});

document.getElementById("test").addEventListener("click", testConnection);

document.getElementById("reset").addEventListener("click", async function () {
  await saveSettings(Object.assign({}, DEFAULT_SETTINGS));
  fill(DEFAULT_SETTINGS);
  show("good", "Settings reset.");
});

loadSettings().then(fill);
