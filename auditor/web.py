import re
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin
from auditor import config

BLOCK_TAGS = ["h1", "h2", "h3", "h4", "h5", "h6", "p", "li", "td", "dt", "dd", "blockquote"]


def fetch_html(url):
    if not url.startswith(("http://", "https://")):
        url = "https://" + url
    r = requests.get(url, headers={"User-Agent": config.USER_AGENT}, timeout=config.FETCH_TIMEOUT)
    r.raise_for_status()
    return r.url, r.text


def html_to_policy_text(html):
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "noscript", "nav", "footer", "header", "form", "svg"]):
        tag.decompose()
    blocks = []
    for tag in soup.find_all(BLOCK_TAGS):
        # a block with smaller blocks inside is skipped, the inner ones are read on their own
        if tag.find(BLOCK_TAGS):
            continue
        t = tag.get_text(" ", strip=True)
        if t:
            blocks.append(t)
    # pages built only from div tags have few block tags, so every line of the page is read instead
    body = soup.body or soup
    all_text = body.get_text(" ", strip=True)
    if len(" ".join(blocks)) < 0.3 * len(all_text):
        blocks = [l.strip() for l in body.get_text("\n").split("\n") if l.strip()]
    title = soup.title.get_text(strip=True) if soup.title else ""
    return title, "\n\n".join(blocks)


SKIP_TAGS = ["script", "style", "noscript", "svg", "iframe", "template"]


def hidden(tag):
    style = (tag.get("style") or "").replace(" ", "").lower()
    return tag.has_attr("hidden") or "display:none" in style or "visibility:hidden" in style


def html_to_interface_strings(html, limit=None):
    # short visible texts such as buttons, banners, timers and labels. Same steps as collectStrings in
    # extension/content.js: every element with text of its own gives its whole text, once.
    limit = limit or config.MAX_PAGE_STRINGS
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(SKIP_TAGS):
        tag.decompose()
    body = soup.body or soup
    seen = set()
    out = []
    for tag in body.find_all(True):
        if hidden(tag) or any(hidden(p) for p in tag.parents if p.name):
            continue
        own = "".join(c for c in tag.find_all(string=True, recursive=False))
        if not re.search(r"[A-Za-z0-9]", own):
            continue
        t = " ".join(tag.get_text(" ").split())
        if 3 <= len(t) <= 200 and t.lower() not in seen:
            seen.add(t.lower())
            out.append(t)
        if len(out) >= limit:
            break
    return out


def looks_like_policy(text):
    text = text.lower()
    return any(k in text for k in config.POLICY_KEYWORDS)


def find_privacy_links(html, base_url):
    soup = BeautifulSoup(html, "html.parser")
    links = []
    for a in soup.find_all("a", href=True):
        if looks_like_policy(a.get_text(" ", strip=True)) or looks_like_policy(a["href"]):
            full = urljoin(base_url, a["href"])
            if full not in links and full.startswith("http"):
                links.append(full)
    return links[:config.MAX_LINKS]
