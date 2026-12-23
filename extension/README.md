# Browser extension

A Chrome and Firefox extension (Manifest V3) that checks the page you are on for dark patterns and
audits privacy policies. It uses the local API of this repository, so the models run on your own
machine. Setting up the project itself is described in the [main README](../README.md).

## What it does

The popup has a status badge, a Settings button and two tabs.

The badge says Connected when the local API answers. When it does not, the popup shows "API
unreachable" with a Retry button, and the action buttons stay disabled. If the API runs but its models
could not be loaded, the card says "Models not loaded" instead.

Dark patterns tab:

- Scan this page reads the short visible texts on the page (buttons, banners, timers, labels), sends
  them to the API and outlines the likely dark patterns in red. Each one is listed with its type
  (Urgency, Scarcity, Social proof or Confirmshaming) and the model's confidence. Hovering over an
  outlined text shows the same information.
- Clicking an item scrolls the page to it.
- Texts the model scores high without any known cue are listed under Needs review and are not
  outlined. Prices, product details and single words are skipped before the model sees them.
- Clear highlights removes the outlines.

Privacy policy tab:

- On a privacy policy page, Audit privacy policy sends the policy text to the API. The popup shows how
  many sections were read, the topics covered (click one to see its evidence sentence; each topic
  has a short description) and the topics not mentioned.
- On any other page it says the page does not look like a privacy policy and lists the privacy links it
  found. Clicking a link opens it in the same tab. "Audit this page anyway" skips the check.

Results are kept for each tab, so closing and reopening the popup shows them again.

## Settings

Open them with the gear button in the popup, or from the extension's options on the browser's
extensions page.

| Setting | Default | What it does |
| --- | --- | --- |
| API address | http://127.0.0.1:8000 | Where the local API runs. Only 127.0.0.1 or localhost addresses are accepted |
| Dark pattern cut-off | empty | Empty uses the API's own cut-off. A number between 0 and 1 overrides it |

Test connection checks that the API answers at that address. Reset goes back to the defaults.

Everything else the popup needs comes from the API's /health answer: the cut-off, how many texts to read
from a page, the shortest text worth auditing, the words that mark a privacy page, how many links to
offer and the category descriptions. They are set once in `auditor/config.py` and not copied into the
extension.

## How it handles your data

- Page text is sent only to the API on your own computer. The Settings page refuses any address other
  than 127.0.0.1 or localhost.
- It reads a page only when you click a button, using the `activeTab` permission. It has no access to
  your other tabs and does not run in the background.
- The last results for each tab are kept in session storage and deleted when the browser closes. The
  two settings are kept in local storage.
- The API accepts requests only from browser extensions, so ordinary web pages cannot use it.
- Page text is shown in the popup as plain text, never as HTML, so a page cannot inject anything into it.

Permissions:

| Permission | Why |
| --- | --- |
| activeTab | read the current page, only after a click |
| scripting | run content.js in that page to collect texts and draw outlines |
| storage | keep results per tab and the two settings |
| http://127.0.0.1/* and http://localhost/* | talk to the local API on any port |

## Install

Start the API first (see the main README) and leave it running.

Chrome, Edge or Brave:

1. Open `chrome://extensions` (Edge: `edge://extensions`, Brave: `brave://extensions`).
2. Turn on Developer mode (top right).
3. Click Load unpacked and choose this `extension` folder.
4. Pin the extension from the puzzle-piece menu so its icon stays in the toolbar.

Chrome may show an "Unrecognized manifest key 'browser_specific_settings'" warning. That key is for
Firefox and the warning can be ignored.

Firefox:

1. Open `about:debugging#/runtime/this-firefox`.
2. Click Load Temporary Add-on.
3. Choose the `manifest.json` file in this folder.

A temporary add-on is removed when Firefox closes, so load it again after a restart. The first time,
Firefox may ask you to allow the extension to access the page; allow it.

Firefox, permanently: Firefox keeps only extensions signed by Mozilla. Signing is free and the extension
does not have to be public:

1. Make the zip, from the `extension` folder:

       cd extension
       zip -r ../privacy-policy-auditor.zip . -x ".*"

2. Sign in at addons.mozilla.org/developers, choose Submit a New Add-on, then "On your own" (this keeps
   it unlisted: it is signed but not shown in the store). Upload the zip. The automatic checks run, and
   the signed `.xpi` file can be downloaded once they pass.
3. In Firefox open `about:addons`, click the gear button, choose Install Add-on From File and pick the
   `.xpi`. It stays installed after restarts.

For a new version, raise `version` in `manifest.json` and repeat the steps; installing the new `.xpi`
replaces the old one. The manifest declares `data_collection_permissions` as `none`, which Mozilla
requires for new extensions: page text goes only to the API address in Settings, which is on your own
computer by default. If the extension ever sends data to a server you run, this must change before
signing.

After changing any extension file, click the reload button on the extension's card (Chrome) or Reload
(Firefox).

## Verify it on the test pages

The test pages, what each one tests and the expected result for each are listed in the
[Test pages](../README.md#test-pages) section of the main README. In short:

| Tab | Pages | Pass when |
| --- | --- | --- |
| Dark patterns | test_shop, shop_clean, shop_urgency_scarcity, shop_social_proof, checkout_misdirection, cookie_banner | every outlined text is a real dark pattern with the right type, and shop_clean has nothing outlined |
| Privacy policy | test_privacy, policy_full, policy_partial, policy_div_layout | the topics covered and not mentioned match the ground truth |

Then the extension checks: Not a policy page, Offline and Retry, Saved results, Jump to item, Clear
highlights, Protected page, Settings and Dark mode, also described in the main README.

The dark pattern and policy results can also be scored without the browser with
`python -m auditor.evaluate` (see Automatic evaluation in the main README). The extension checks still
need a person.

The model will not always match the ground truth, which is what the pages are for. For each page, note
the items outlined, the items under Needs review and the ground-truth items missed. Comparing these notes
before and after a change to the rules or the model shows whether the change helped. The run of
22 Dec 2026 is in `results/test_run_2026-12-22.md`.

## Files

    manifest.json      permissions and settings for Chrome and Firefox
    popup.html/css     the window that opens from the toolbar icon (the CSS is shared with the Settings page)
    popup.js           talks to the API and shows the results
    content.js         injected into the page on click: collects texts, draws outlines, reads the policy
    settings.js        the default API address and the saved user settings
    options.html/js    the Settings page
    icons/             toolbar and store icons
