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

## Verify it on the test pages

The repository has made-up pages with known dark patterns and known policy contents, so you can check
the extension the same way every time.

**1. Start the API and serve the pages.** Two terminals, both in the repository root:

    source .venv/bin/activate
    uvicorn api.server:app --port 8000

    python -m http.server 8765 --bind 127.0.0.1

Extensions cannot read `file://` pages by default, which is why the pages are served over http.

**2. Open the index.** http://127.0.0.1:8765/samples/pages/ lists every page with its ground truth.
The same ground truth is in `samples/pages/expected.json`.

**3. Check each page.** Open it, click the extension icon, run the action and compare.

### Dark pattern pages

Use the **Dark patterns** tab and press **Scan this page**.

| Page | Should be outlined in red (type) | Should not be outlined |
| --- | --- | --- |
| [test_shop.html](http://127.0.0.1:8765/samples/test_shop.html) | Hurry! Winter sale ends in 09:59 minutes (Urgency); Only 2 left in stock (Scarcity); 18 people are looking at this item right now (Social proof); No thanks, I don't like saving money (Confirmshaming) | Rs 2,499, Cable length, Warranty, Add to cart. "Get 10% off" and "Yes, sign me up" may appear under Needs review |
| [shop_clean.html](http://127.0.0.1:8765/samples/pages/shop_clean.html) | nothing; the popup should say no likely dark patterns were found | everything: price, specifications, reviews, the newsletter box |
| [shop_urgency_scarcity.html](http://127.0.0.1:8765/samples/pages/shop_urgency_scarcity.html) | Flash sale ends in 02:14:37, Limited time offer, Hurry, this deal expires tonight, Offer ends at midnight (Urgency); Only 3 left in stock, Selling fast (Scarcity) | prices, specifications, Add to cart, Buy now |
| [shop_social_proof.html](http://127.0.0.1:8765/samples/pages/shop_social_proof.html) | 128 people are viewing this, 23 people bought this in the last 24 hours, Priya from Pune just purchased this item, In 45 carts right now (all Social proof) | price, size and fit, the review |
| [checkout_misdirection.html](http://127.0.0.1:8765/samples/pages/checkout_misdirection.html) | No, I don't want to protect my order; No thanks, I prefer paying full price (both Confirmshaming) | prices and the total |
| [cookie_banner.html](http://127.0.0.1:8765/samples/pages/cookie_banner.html) | nothing is expected to be outlined | the news headlines |

Two pages show the current limits on purpose:

- **checkout_misdirection.html** also has two items sneaked into the basket ("Gift wrapping (Rs 49) has
  been added to your order", "Screen protection plan (Rs 299) added for your safety") and a pre-ticked
  add-on. They have no fixed wording, so they are not outlined; at best they appear under Needs review.
- **cookie_banner.html** has three consent tricks ("By continuing to browse, you agree...", a single
  "Accept all and continue" button, "Rejecting cookies may break parts of this website"). The model was
  trained on shopping text, so they are expected to be missed or to appear under Needs review.

For each item in the list, click it and check that the page scrolls to the right text. Then press
**Clear highlights** and check that all outlines disappear.

### Privacy policy pages

Use the **Privacy policy** tab and press **Audit privacy policy**.

| Page | Expected |
| --- | --- |
| [test_privacy.html](http://127.0.0.1:8765/samples/test_privacy.html) | about 8 sections; most topics covered; Do Not Track not mentioned |
| [policy_full.html](http://127.0.0.1:8765/samples/pages/policy_full.html) | about 11 sections; all or nearly all ten topics covered, including Do Not Track |
| [policy_partial.html](http://127.0.0.1:8765/samples/pages/policy_partial.html) | about 5 sections; User Access, Edit and Deletion, Data Retention, Data Security, Policy Change, Do Not Track and International and Specific Audiences under Not mentioned |
| [policy_div_layout.html](http://127.0.0.1:8765/samples/pages/policy_div_layout.html) | the same topics as policy_full.html (about 12 sections); checks the reader for pages without paragraph tags |

Also check:

- On any shop page, **Audit privacy policy** should say the page does not look like a privacy policy
  and offer its Privacy Policy link. Clicking the link opens the policy; click the icon and Audit again.
- Click a covered topic to see its supporting sentence. The sentence should be one that really appears
  in the policy.

### Other checks

| Check | How | Expected |
| --- | --- | --- |
| Offline message | Stop the API with Control + C and click the icon | Red **Offline** badge, the start command with a Copy button and a Retry button |
| Recovery | Start the API again and press Retry | Badge turns green, buttons work again |
| Saved results | Scan a page, close the popup by clicking the page, open it again | The same results are still shown |
| Protected pages | Open `chrome://extensions` or `about:addons` and scan | A message that the page cannot be read |
| Dark mode | Switch the system to dark mode and open the popup | The popup uses dark colours |

### Recording results

The model may not match the ground truth exactly; that is what the test pages are for. To keep track,
note for each page: the items outlined, the items under Needs review, and which ground-truth items were
missed. Comparing these notes before and after a change to the rules or the model shows whether the
change helped.

## Files

    manifest.json    permissions and settings for Chrome and Firefox
    popup.html/css   the window that opens from the toolbar icon
    popup.js         talks to the API and shows the results
    content.js       injected into the page on click: collects texts, highlights, reads the policy
    icons/           toolbar and store icons
