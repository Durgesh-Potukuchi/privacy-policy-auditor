// Settings the user can change on the options page. Everything else (cut-off, limits, category names)
// comes from the API's /health answer, so it is set in one place: auditor/config.py.
const ext = typeof browser !== "undefined" ? browser : chrome;

const DEFAULT_SETTINGS = {
  apiUrl: "http://127.0.0.1:8000",
  threshold: null   // null means use the API's own cut-off
};

// the API must run on this computer, so page text never leaves it
function isLocalUrl(value) {
  try {
    const u = new URL(value);
    return u.protocol === "http:" && (u.hostname === "127.0.0.1" || u.hostname === "localhost");
  } catch (e) {
    return false;
  }
}

function cleanUrl(value) {
  return String(value || "").trim().replace(/\/+$/, "");
}

async function loadSettings() {
  try {
    const saved = await ext.storage.local.get("settings");
    return Object.assign({}, DEFAULT_SETTINGS, saved.settings || {});
  } catch (e) {
    return Object.assign({}, DEFAULT_SETTINGS);
  }
}

async function saveSettings(settings) {
  await ext.storage.local.set({ settings: settings });
}
