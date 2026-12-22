// Injected into the current page when the popup asks for it. Runs only on a click, never on its own.
if (!window.__ppa) {
  window.__ppa = (function () {
    const SKIP = "script, style, noscript, svg, iframe, template, .ppa-flag-tip";
    const PAGE_PARTS = "nav, header, footer, form, aside";
    const BLOCKS = "h1, h2, h3, h4, h5, h6, p, li, td, dt, dd, blockquote";
    let elementsByText = new Map();

    function clean(t) {
      return (t || "").replace(/\s+/g, " ").trim();
    }

    function visible(el) {
      const r = el.getBoundingClientRect();
      if (r.width === 0 || r.height === 0) return false;
      const s = getComputedStyle(el);
      return s.visibility !== "hidden" && s.display !== "none" && s.opacity !== "0";
    }

    function hasOwnText(el) {
      for (const n of el.childNodes) {
        if (n.nodeType === Node.TEXT_NODE && /[A-Za-z0-9]/.test(n.textContent)) return true;
      }
      return false;
    }

    // short visible texts such as buttons, banners, timers and labels
    function collectStrings(limit) {
      elementsByText = new Map();
      const out = [];
      for (const el of document.body.querySelectorAll("*")) {
        if (out.length >= limit) break;
        if (el.closest(SKIP) || !hasOwnText(el)) continue;
        const t = clean(el.innerText);
        if (t.length < 3 || t.length > 200 || !visible(el)) continue;
        const key = t.toLowerCase();
        if (!elementsByText.has(key)) {
          elementsByText.set(key, []);
          out.push(t);
        }
        elementsByText.get(key).push(el);
      }
      return out;
    }

    function addStyle() {
      if (document.getElementById("ppa-style")) return;
      const style = document.createElement("style");
      style.id = "ppa-style";
      style.textContent =
        ".ppa-flag { outline: 3px solid #d93025 !important; outline-offset: 2px !important;" +
        " background-color: rgba(217, 48, 37, 0.08) !important; }" +
        ".ppa-flash { outline-color: #f9ab00 !important; }";
      document.head.appendChild(style);
    }

    function highlight(items) {
      clear();
      addStyle();
      let count = 0;
      for (const item of items) {
        for (const el of elementsByText.get(item.text.toLowerCase()) || []) {
          el.classList.add("ppa-flag");
          el.dataset.ppaOldTitle = el.getAttribute("title") || "";
          el.setAttribute("title", "Possible dark pattern" + (item.type ? ": " + item.type : "") +
            " (" + Math.floor(item.probability * 100) + "%)");
          count++;
        }
      }
      return count;
    }

    function clear() {
      for (const el of document.querySelectorAll(".ppa-flag")) {
        el.classList.remove("ppa-flag", "ppa-flash");
        if (el.dataset.ppaOldTitle) el.setAttribute("title", el.dataset.ppaOldTitle);
        else el.removeAttribute("title");
        delete el.dataset.ppaOldTitle;
      }
    }

    function scrollTo(text) {
      const els = elementsByText.get(text.toLowerCase()) || [];
      if (!els.length) return false;
      els[0].scrollIntoView({ behavior: "smooth", block: "center" });
      els[0].classList.add("ppa-flash");
      setTimeout(function () { els[0].classList.remove("ppa-flash"); }, 1500);
      return true;
    }

    // the same steps as html_to_policy_text in auditor/web.py
    function policyText() {
      const blocks = [];
      for (const el of document.body.querySelectorAll(BLOCKS)) {
        if (el.closest(PAGE_PARTS) || el.closest(SKIP)) continue;
        if (el.querySelector(BLOCKS)) continue;
        const t = clean(el.innerText);
        if (t) blocks.push(t);
      }
      const all = clean(document.body.innerText);
      if (blocks.join(" ").length < 0.3 * all.length) {
        return document.body.innerText.split("\n").map(clean).filter(Boolean).join("\n\n");
      }
      return blocks.join("\n\n");
    }

    function mentionsPolicy(text, keywords) {
      text = (text || "").toLowerCase();
      return keywords.some(function (k) { return text.includes(k); });
    }

    function privacyLinks(keywords, maxLinks) {
      const links = [];
      for (const a of document.querySelectorAll("a[href]")) {
        const label = clean(a.innerText).toLowerCase();
        const href = a.href;
        if (!href.startsWith("http")) continue;
        if (mentionsPolicy(label, keywords) || mentionsPolicy(href, keywords)) {
          if (!links.some(function (l) { return l.url === href; })) {
            links.push({ url: href, label: clean(a.innerText) || href });
          }
        }
        if (links.length >= maxLinks) break;
      }
      return links;
    }

    function policyInfo(keywords, maxLinks) {
      const h1 = document.querySelector("h1");
      const heading = document.title + " " + location.href + " " + (h1 ? h1.innerText : "");
      return {
        url: location.href,
        title: document.title,
        text: policyText(),
        links: privacyLinks(keywords, maxLinks),
        looksLikePolicy: mentionsPolicy(heading, keywords)
      };
    }

    return { collectStrings: collectStrings, highlight: highlight, clear: clear, scrollTo: scrollTo, policyInfo: policyInfo };
  })();
}
