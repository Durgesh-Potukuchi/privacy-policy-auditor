# Browser extension

A Chrome and Firefox extension (Manifest V3) that uses the local API to check the page you are on.

The popup has two tabs, **Dark patterns** and **Privacy policy**, and a status badge that shows whether the
local API is connected. If it is offline, the popup shows the command to start it.

- **Scan this page**: reads the short visible texts on the page (buttons, banners, timers,
  labels), sends them to the API and outlines the likely dark patterns in red, each with its type
  (Urgency, Scarcity, Social proof or Confirmshaming). Click an item in the list to scroll to it.
  **Clear highlights** removes the outlines.

  The model alone also scores ordinary text such as prices and product details as dark patterns, so the
  API combines it with simple rules (auditor/rules.py): prices, product details and single words are
  skipped, and a text is reported as a dark pattern only when the model is confident and it contains a
  known cue. Texts the model scores high without any cue are listed under "Needs review" and are not
  outlined.
- **Audit privacy policy**: on a privacy policy page, sends the policy text to the API and lists the
  practice categories it covers, each with a plain-language description and the best supporting
  sentence, and the ones it never mentions. On any other page it shows the privacy links it found, so you can open the policy first.

## How it handles your data

- Page text is sent only to the API on your own machine (http://127.0.0.1:8000). Nothing goes to any
  other server.
- It reads a page only when you click a button, using the `activeTab` permission. It has no access to
  your other tabs and does not run in the background.
- The last results for each tab are kept in session storage (the `storage` permission), so they are still
  there when you reopen the popup. They are deleted when the browser closes.
- The API accepts requests only from browser extensions, so ordinary web pages cannot use it.
- Page text is shown in the popup as plain text, never as HTML, so a page cannot inject anything into it.

## Install

First start the API from the repository root:

    source .venv/bin/activate
    uvicorn api.server:app --port 8000

**Chrome, Edge, Brave**

1. Open `chrome://extensions`
2. Turn on **Developer mode** (top right)
3. Click **Load unpacked** and choose this `extension` folder
4. Pin the extension from the puzzle-piece menu so its icon stays in the toolbar

Chrome may show an "Unrecognized manifest key 'browser_specific_settings'" warning. That key is for
Firefox and the warning can be ignored.

**Firefox**

1. Open `about:debugging#/runtime/this-firefox`
2. Click **Load Temporary Add-on**
3. Choose the `manifest.json` file in this folder

A temporary add-on is removed when Firefox closes, so load it again after a restart. The first time,
Firefox may ask you to allow the extension to access the page; allow it.

After changing any extension file, click the reload button on the extension's card (Chrome) or
**Reload** (Firefox).

## Try it on the test pages

The `samples` folder has a made-up shop page with known dark patterns and a matching privacy policy page.
Extensions cannot read `file://` pages by default, so serve them locally from the repository root:

    python -m http.server 8765 --bind 127.0.0.1

Then open http://127.0.0.1:8765/samples/test_shop.html and click the extension icon.

More test pages, each with its ground truth, are listed at http://127.0.0.1:8765/samples/pages/ : an honest
shop page (nothing should be flagged), urgency and scarcity, social proof, checkout tricks
(confirmshaming, sneaking, pre-ticked add-ons), a cookie consent banner, and three privacy policies
(full coverage, a thin notice, and a page built only from div tags). The ground truth is also in
samples/pages/expected.json.

| Text on the test shop | Expected |
| --- | --- |
| Hurry! Winter sale ends in 09:59 minutes | dark pattern, Urgency |
| Only 2 left in stock - order soon! | dark pattern, Scarcity |
| 18 people are looking at this item right now | dark pattern, Social proof |
| No thanks, I don't like saving money | dark pattern, Confirmshaming |
| Get 10% off your first order..., Yes, sign me up | needs review at most |
| Rs 2,499, Cable length: 1.5 metres, Warranty: one year | skipped |
| Add to cart, Buy now, product name | not flagged |

On the shop page, **Audit privacy policy** offers the "Privacy Policy" link. Open it and click
**Audit privacy policy** again: the policy has 8 segments.

## Files

    manifest.json    permissions and settings for Chrome and Firefox
    popup.html/css   the window that opens from the toolbar icon
    popup.js         talks to the API and shows the results
    content.js       injected into the page on click: collects texts, highlights, reads the policy
    icons/           toolbar and store icons
