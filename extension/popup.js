const API = "http://127.0.0.1:8000";
const THRESHOLD = 0.5;
const ext = typeof browser !== "undefined" ? browser : chrome;

const CATEGORY_INFO = {
  "First Party Collection/Use": "What the site itself collects and why",
  "Third Party Sharing/Collection": "Sharing with, or collection by, other companies",
  "User Choice/Control": "Opt-outs and choices you have",
  "User Access, Edit and Deletion": "Seeing, correcting or deleting your data",
  "Data Retention": "How long your data is kept",
  "Data Security": "How your data is protected",
  "Policy Change": "How you are told about changes",
  "Do Not Track": "Response to Do Not Track signals",
  "International and Specific Audiences": "Children, EU users and other groups",
  "Other": "Introductions, contact details and general text"
};

const $ = function (id) { return document.getElementById(id); };
const darkOut = $("dark-out");
const policyOut = $("policy-out");
let tab = null;
let apiReady = false;

// page text is always added with textContent, never as HTML, so a page cannot inject markup into the popup
function el(tag, cls, text) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text !== undefined && text !== null) e.textContent = text;
  return e;
}

function message(cls, text) {
  return el("p", "message " + cls, text);
}

function loading(text) {
  const box = el("div", "message loading");
  box.append(el("span", "spinner"), el("span", "", text));
  return box;
}

function stat(value, label, alert) {
  const s = el("div", "stat" + (alert ? " alert" : ""));
  s.append(el("b", "", String(value)), el("span", "", label));
  return s;
}

function sectionTitle(text, right) {
  const t = el("div", "section-title");
  t.append(el("span", "", text));
  if (right) t.append(el("span", "", right));
  return t;
}

function pageLine(title, url) {
  const line = el("div", "page-line");
  const span = el("span", "", title || url);
  span.title = url;
  line.append(el("span", "", "Page:"), span);
  line.firstChild.style.flex = "none";
  return line;
}

// rounded down, so 0.9997 shows as 99% and never as a certain 100%
function percent(p) {
  return Math.floor(p * 100) + "%";
}

// ---- API status ----

function setButtons() {
  $("scan").disabled = !apiReady;
  $("clear").disabled = !apiReady;
  $("audit").disabled = !apiReady;
}

async function checkApi() {
  const pill = $("status");
  pill.className = "pill checking";
  $("status-text").textContent = "Checking";
  try {
    const r = await fetch(API + "/health");
    if (!r.ok) throw new Error("status " + r.status);
    const d = await r.json();
    apiReady = true;
    pill.className = "pill ok";
    $("status-text").textContent = "Connected";
    pill.title = "Local API running on " + d.device;
    $("offline").hidden = true;
  } catch (e) {
    apiReady = false;
    pill.className = "pill bad";
    $("status-text").textContent = "Offline";
    $("offline").hidden = false;
  }
  setButtons();
}

$("retry").addEventListener("click", checkApi);
$("copy").addEventListener("click", async function () {
  try {
    await navigator.clipboard.writeText($("cmd").textContent);
    $("copy").textContent = "Copied";
    setTimeout(function () { $("copy").textContent = "Copy"; }, 1500);
  } catch (e) {}
});

// ---- tabs ----

function showTab(name) {
  for (const t of document.querySelectorAll(".tab")) t.classList.toggle("active", t.dataset.tab === name);
  $("panel-dark").hidden = name !== "dark";
  $("panel-policy").hidden = name !== "policy";
}

for (const t of document.querySelectorAll(".tab")) {
  t.addEventListener("click", function () {
    showTab(t.dataset.tab);
    saveState({ activeTab: t.dataset.tab });
  });
}

// ---- results are kept per browser tab, so reopening the popup shows them again ----

function stateKey() {
  return "tab-" + (tab ? tab.id : 0);
}

async function loadState() {
  try {
    const store = ext.storage && ext.storage.session;
    if (!store) return {};
    const data = await store.get(stateKey());
    const s = data[stateKey()] || {};
    return s.url === tab.url ? s : {};
  } catch (e) {
    return {};
  }
}

async function saveState(part) {
  try {
    const store = ext.storage && ext.storage.session;
    if (!store) return;
    const s = await loadState();
    const next = Object.assign({}, s, part, { url: tab.url });
    const obj = {};
    obj[stateKey()] = next;
    await store.set(obj);
  } catch (e) {}
}

// ---- talking to the page and the API ----

async function postJson(path, body) {
  const r = await fetch(API + path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body)
  });
  if (!r.ok) {
    let detail = "status " + r.status;
    try { detail = (await r.json()).detail || detail; } catch (e) {}
    throw new Error(detail);
  }
  return r.json();
}

async function runInPage(func, args) {
  await ext.scripting.executeScript({ target: { tabId: tab.id }, files: ["content.js"] });
  const res = await ext.scripting.executeScript({ target: { tabId: tab.id }, func: func, args: args || [] });
  return res[0].result;
}

function friendlyError(e) {
  const m = String(e && e.message ? e.message : e);
  if (/cannot|access|permission|scripting|chrome:|about:|extensions gallery|webstore/i.test(m)) {
    return "This page cannot be read. Browser pages, settings and add-on stores are protected.";
  }
  if (/fetch|network|failed/i.test(m)) {
    return "Could not reach the local API. Check that it is still running.";
  }
  return "Something went wrong: " + m;
}

// ---- dark patterns ----

async function scanPage() {
  darkOut.replaceChildren(loading("Reading the page..."));
  $("scan").disabled = true;
  try {
    const strings = await runInPage(function () { return window.__ppa.collectStrings(500); });
    if (!strings || !strings.length) {
      darkOut.replaceChildren(message("", "No short texts were found on this page."));
      return;
    }
    darkOut.replaceChildren(loading("Checking " + strings.length + " texts..."));
    const data = await postJson("/dark-patterns", { texts: strings, threshold: THRESHOLD });
    const byScore = function (a, b) { return b.probability - a.probability; };
    const flagged = data.results.filter(function (r) { return r.status === "dark"; }).sort(byScore);
    const review = data.results.filter(function (r) { return r.status === "review"; }).sort(byScore);
    await runInPage(function (items) { return window.__ppa.highlight(items); }, [flagged]);
    const result = { checked: data.n_checked, skipped: data.n_skipped || 0, flagged: flagged, review: review };
    renderDark(result);
    saveState({ dark: result, activeTab: "dark" });
  } catch (e) {
    darkOut.replaceChildren(message("error", friendlyError(e)));
  } finally {
    setButtons();
  }
}

function jumpTo(text) {
  runInPage(function (t) { return window.__ppa.scrollTo(t); }, [text]).catch(function () {});
}

function patternRow(f, review) {
  const row = el("button", "row");
  row.title = "Show on the page";
  const left = el("span", "row-text");
  left.append(el("span", "", f.text));
  if (f.type) {
    left.append(el("br"));
    left.append(el("span", "type", f.type));
  }
  row.append(left, el("span", "badge" + (review ? " review" : ""), percent(f.probability)));
  row.addEventListener("click", function () { jumpTo(f.text); });
  return row;
}

function renderDark(result) {
  const review = result.review || [];
  const stats = el("div", "stats");
  stats.append(stat(result.checked, "texts on page"),
    stat(result.flagged.length, "dark patterns", result.flagged.length > 0),
    stat(review.length, "need review"));

  const parts = [stats];
  if (!result.flagged.length) {
    parts.push(message("good", "No likely dark patterns found on this page."));
  } else {
    parts.push(sectionTitle("Dark patterns found", "confidence"));
    const list = el("div", "list");
    for (const f of result.flagged) list.append(patternRow(f, false));
    parts.push(list);
    parts.push(el("p", "note", "Outlined in red on the page. Click an item to jump to it."));
  }

  if (review.length) {
    const box = el("details", "review-box");
    box.append(el("summary", "", "Needs review (" + review.length + ")"));
    box.append(el("p", "note", "The model scored these high, but they have none of the usual signs of a dark pattern. Usually ordinary marketing text."));
    const list = el("div", "list");
    for (const f of review) list.append(patternRow(f, true));
    box.append(list);
    parts.push(box);
  }

  parts.push(el("p", "note", (result.skipped ? result.skipped + " prices, product details and single words were skipped. " : "") +
    "These are model predictions for a person to review."));
  darkOut.replaceChildren.apply(darkOut, parts);
}

async function clearHighlights() {
  try {
    await runInPage(function () { return window.__ppa.clear(); });
    darkOut.replaceChildren();
    saveState({ dark: null });
  } catch (e) {
    darkOut.replaceChildren(message("error", friendlyError(e)));
  }
}

// ---- privacy policy ----

async function auditPolicy(force) {
  policyOut.replaceChildren(loading("Reading the page..."));
  $("audit").disabled = true;
  try {
    const info = await runInPage(function () { return window.__ppa.policyInfo(); });
    if (!force && !info.looksLikePolicy) {
      renderLinks(info);
      return;
    }
    if (info.text.length < 300) {
      policyOut.replaceChildren(message("error", "There is too little text on this page to audit."));
      return;
    }
    policyOut.replaceChildren(loading("Analysing the policy. Long policies can take a few seconds..."));
    const r = await postJson("/analyse", { text: info.text });
    const result = summarise(info, r);
    renderPolicy(result);
    saveState({ policy: result, activeTab: "policy" });
  } catch (e) {
    policyOut.replaceChildren(message("error", friendlyError(e)));
  } finally {
    setButtons();
  }
}

function renderLinks(info) {
  const parts = [message("", "This page does not look like a privacy policy.")];
  if (info.links.length) {
    parts.push(el("p", "note", "Privacy links on this page. Open one, then click Audit privacy policy again."));
    for (const l of info.links) {
      const b = el("button", "link");
      b.append(el("span", "", l.label), el("small", "", l.url));
      b.addEventListener("click", function () {
        ext.tabs.update(tab.id, { url: l.url });
        window.close();
      });
      parts.push(b);
    }
  } else {
    parts.push(el("p", "note", "No privacy link was found. Open the site's privacy policy and try again."));
  }
  const anyway = el("button", "ghost", "Audit this page anyway");
  anyway.style.marginTop = "10px";
  anyway.style.width = "100%";
  anyway.addEventListener("click", function () { auditPolicy(true); });
  parts.push(anyway);
  policyOut.replaceChildren.apply(policyOut, parts);
}

// keep only what the popup shows, so the saved state stays small
function summarise(info, r) {
  const best = {};
  for (const s of r.segments) {
    for (const l of s.labels) {
      if (!best[l.category] || l.probability > best[l.category].probability) best[l.category] = l;
    }
  }
  const found = Object.keys(r.category_counts)
    .filter(function (c) { return r.category_counts[c] > 0; })
    .sort(function (a, b) { return r.category_counts[b] - r.category_counts[a]; })
    .map(function (c) { return { name: c, count: r.category_counts[c], evidence: best[c] ? best[c].evidence : "" }; });
  return {
    title: info.title,
    url: info.url,
    segments: r.n_segments,
    total: Object.keys(r.category_counts).length,
    seconds: r.seconds,
    found: found,
    missing: r.categories_missing
  };
}

function renderPolicy(p) {
  const parts = [pageLine(p.title, p.url)];

  const stats = el("div", "stats");
  stats.append(stat(p.segments, "sections read"),
    stat(p.found.length + " of " + p.total, "topics covered"),
    stat(p.missing.length, "not mentioned", p.missing.length > 0));
  parts.push(stats);

  if (p.found.length) {
    parts.push(sectionTitle("Covered", "sections"));
    const list = el("div", "list");
    for (const c of p.found) {
      const d = el("details", "cat");
      const s = el("summary");
      const name = el("span");
      name.append(el("span", "cat-name", c.name), el("span", "cat-desc", CATEGORY_INFO[c.name] || ""));
      s.append(name, el("span", "badge neutral", String(c.count)));
      d.append(s);
      if (c.evidence) {
        const q = el("div", "quote");
        q.append(el("span", "quote-label", "Best supporting sentence"), el("span", "", c.evidence));
        d.append(q);
      }
      list.append(d);
    }
    parts.push(list);
  }

  if (p.missing.length) {
    const t = sectionTitle("Not mentioned");
    t.style.marginTop = "14px";
    parts.push(t);
    const chips = el("div", "chips");
    for (const m of p.missing) {
      const c = el("span", "chip", m);
      c.title = CATEGORY_INFO[m] || "";
      chips.append(c);
    }
    parts.push(chips);
  }

  parts.push(el("p", "note", "Click a topic to see the sentence behind it. A topic that is not found may still be present. Model predictions, not legal advice. Took " + p.seconds + " s."));
  policyOut.replaceChildren.apply(policyOut, parts);
}

// ---- start ----

$("scan").addEventListener("click", scanPage);
$("clear").addEventListener("click", clearHighlights);
$("audit").addEventListener("click", function () { auditPolicy(false); });

(async function start() {
  const tabs = await ext.tabs.query({ active: true, currentWindow: true });
  tab = tabs[0];
  const s = await loadState();
  if (s.dark) renderDark(s.dark);
  if (s.policy) renderPolicy(s.policy);
  if (s.activeTab) showTab(s.activeTab);
  checkApi();
})();
