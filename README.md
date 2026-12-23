# Privacy Policy Auditor

[![Tests](https://github.com/Durgesh-Potukuchi/privacy-policy-auditor/actions/workflows/tests.yml/badge.svg)](https://github.com/Durgesh-Potukuchi/privacy-policy-auditor/actions/workflows/tests.yml)

Privacy Policy Auditor reads a website's privacy policy and reports which data practices it covers and
which it never mentions. It also checks shopping pages for manipulative interface text, known as dark
patterns. Everything runs on your own machine: a Streamlit web app, a local REST API and a browser
extension for Chrome and Firefox.

I built it as the working software for my research on automated privacy policy audit and dark pattern
detection. I fine-tuned and evaluated the models myself, and they are hosted on Hugging Face.

## Contents

1. [What it does](#what-it-does)
2. [How it fits together](#how-it-fits-together)
3. [Quick start](#quick-start)
4. [What happens on the first run](#what-happens-on-the-first-run)
5. [Hardware](#hardware)
6. [Streamlit app](#streamlit-app)
7. [Local API](#local-api)
8. [Run the API with Docker](#run-the-api-with-docker)
9. [Browser extension](#browser-extension)
10. [Test pages](#test-pages)
11. [Automated tests](#automated-tests)
12. [Settings](#settings)
13. [Using your own models](#using-your-own-models)
14. [How the policy audit works](#how-the-policy-audit-works)
15. [How dark pattern detection works](#how-dark-pattern-detection-works)
16. [Results](#results)
17. [Project layout](#project-layout)
18. [Troubleshooting](#troubleshooting)
19. [Limits](#limits)
20. [Licence](#licence)
21. [Roadmap](#roadmap)

## What it does

### Privacy policy audit

- Splits a policy into sections and labels each one with the ten OPP-115 data-practice categories, such
  as data collection, third-party sharing, data retention and user choice.
- Shows the sentence that best supports each label and checks that the sentence really appears in the
  policy.
- Lists the categories the policy never mentions, for example a missing retention period or no way to
  delete your data.
- Can run a TF-IDF baseline next to the transformer on the same policy for comparison.

### Dark pattern detection

- Reads the short texts on a page (buttons, banners, timers, labels) and reports dark patterns with
  their type: Urgency, Scarcity, Social proof or Confirmshaming.
- Combines the model with cue rules, so prices, product details and ordinary buttons are not reported.
- Lists texts that the model scores high but that have no known cue under "Needs review" instead of
  reporting them.

### Three ways to use it

| Part | Use it for |
| --- | --- |
| Browser extension | Scan the page you are on, with dark patterns outlined in red, or audit a site's privacy policy from its own page |
| Streamlit app | Paste a policy, upload a file, enter a web address or pick a sample policy, and compare the two models |
| REST API | The same analysis from your own scripts. The extension uses it too |

## How it fits together

    browser extension  ──>  local API (FastAPI, 127.0.0.1)  ──┐
                                                               ├──>  auditor package  ──>  models
    Streamlit app  ────────────────────────────────────────────┘     (splitter, rules,     (from Hugging Face,
                                                                      evidence check)       cached locally)

The `auditor` package holds all the logic. The app and the API are thin layers over it, and the
extension only talks to the API. Page text never leaves your computer.

## Quick start

You need Python 3.12 (3.11 and 3.13 will not work with the pinned packages), about 3 GB of free disk
space and an internet connection for the first run.

Getting Python 3.12:

- macOS: `brew install python@3.12`, or the installer from python.org
- Windows: the 3.12 installer from python.org (tick "Add python.exe to PATH")
- Ubuntu / Debian: `sudo apt install python3.12 python3.12-venv`

macOS and Linux:

    git clone https://github.com/Durgesh-Potukuchi/privacy-policy-auditor.git
    cd privacy-policy-auditor
    python3.12 -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt
    streamlit run app/streamlit_app.py

Windows (PowerShell):

    git clone https://github.com/Durgesh-Potukuchi/privacy-policy-auditor.git
    cd privacy-policy-auditor
    py -3.12 -m venv .venv
    .venv\Scripts\activate
    pip install -r requirements.txt
    streamlit run app/streamlit_app.py

On Linux and Windows, `pip install` downloads PyTorch with GPU libraries (2 to 3 GB), so the first
install can take a while. On a machine without an NVIDIA GPU you can save space by installing the
CPU-only build first:

    pip install torch==2.15.0 --index-url https://download.pytorch.org/whl/cpu
    pip install -r requirements.txt

The app opens at http://localhost:8501. Choose "Sample policy" in the Policy audit tab and press
Analyse policy to see it work.

Every later session starts the same way: open a terminal in the project folder and activate the
environment (`source .venv/bin/activate`, or `.venv\Scripts\activate` on Windows) before running any
of the commands below.

## What happens on the first run

The models are not stored in this repository. The first time the app or the API starts, it downloads
them from Hugging Face:

| Model | Hugging Face repository | Size |
| --- | --- | --- |
| Practice classifier (PrivBERT, OPP-115) and TF-IDF baseline | potukuchidurgesh/privacy-policy-auditor-practice | about 500 MB |
| Dark pattern classifier (PrivBERT, EC set) | potukuchidurgesh/privacy-policy-auditor-dark-patterns | about 500 MB |

The download takes a few minutes, depending on your connection, and is saved in the Hugging Face cache
(~/.cache/huggingface on macOS and Linux, C:\Users\<you>\.cache\huggingface on Windows). Later runs
load from the cache, start in seconds and work offline. To force offline use, set HF_HUB_OFFLINE=1.

The sidebar of the app shows where the models came from ("Hugging Face" or "local folder") and which
device they run on.

## Hardware

- Runs on any recent laptop. About 4 GB of free RAM is enough.
- Uses the GPU automatically when there is one (Apple silicon or NVIDIA), otherwise the CPU.
- A long policy of around 500 sections takes a few seconds on a GPU and up to a minute on a CPU. The
  test policies take well under a second.

## Streamlit app

    streamlit run app/streamlit_app.py

| Tab | What it does |
| --- | --- |
| Policy audit | Analyses a policy from pasted text, a .txt file, a web address or the sample list. Shows counts per category, the categories not found, each section with its labels and evidence sentence, and CSV and JSON downloads |
| Compare models | Runs the baseline and the transformer model on the same policy and puts the counts side by side. Their names come from the model files (see Using your own models) |
| Dark pattern check | Checks strings you type (one per line) or the texts of a web page (read the same way as the extension does), with a status, type, probability and reason for each |
| About | The evaluation results |

The sidebar has three controls:

- Use tuned per-category thresholds: off uses one cut-off for every category (AUDITOR_PRACTICE_THRESHOLD),
  on uses the cut-offs stored with the model.
- Dark pattern cut-off: how confident the model must be before a text counts.
- Use cue rules for dark patterns: off shows the plain model output, which is useful for seeing why the
  rules are there.

Three sample policies come with the repository in `samples/`: sample_policy.txt, full_policy.txt and
partial_policy.txt. Any .txt file you put in `samples/private/` also appears in the list and stays out
of Git.

## Local API

    python -m api

This starts the API on 127.0.0.1, port 8000, unless AUDITOR_HOST or AUDITOR_PORT say otherwise.
`uvicorn api.server:app --port 8000` does the same. Because it listens on 127.0.0.1, nothing outside
your machine can reach it. Interactive docs are at http://127.0.0.1:8000/docs. Stop it with Control + C.

| Method | Path | Body | Returns |
| --- | --- | --- | --- |
| GET | /health | | status, device, category names, and the settings the extension uses |
| POST | /analyse | {"text": "...", "tuned": false} | sections, labels, evidence, counts, missing categories |
| POST | /dark-patterns | {"texts": ["..."], "threshold": 0.5, "use_rules": true} | per text: status, type, probability; counts of dark, review and skipped |

`threshold` and `use_rules` are optional. Without a threshold the API uses its own cut-off.

Each text from /dark-patterns gets one status:

| Status | Meaning |
| --- | --- |
| dark | the model is confident and a known cue was found |
| review | the model is confident but there is no cue |
| ok | the model is not confident |
| skipped | a price, product detail or single word, not sent to the model |

With `"use_rules": false` the plain model output is returned. Requests from web pages are refused: only
browser extensions may call the API from inside a browser.

Example with curl:

    curl -s http://127.0.0.1:8000/dark-patterns -H "Content-Type: application/json" \
         -d '{"texts": ["Only 2 left in stock!", "Add to cart", "Rs 2,499"]}'

## Run the API with Docker

Instead of activating the Python environment, the API can run in a container that you start and stop
whenever you need it. This needs a Docker engine: Docker Desktop or OrbStack on macOS, Docker Desktop on
Windows, Docker Engine on Linux. OrbStack works with the same commands.

### First time

1. Start the Docker engine (open Docker Desktop or OrbStack) and wait until it is running.
2. If the model repositories on Hugging Face are private, create `.env` next to `compose.yaml` with one
   line, `HF_TOKEN=` followed by a Hugging Face read token (see Private models below).
3. In the project folder, build the image and start the API:

       docker compose up -d --build

4. Follow the log while the models download (about 1 GB, once):

       docker compose logs -f

   It is ready when the log shows `Uvicorn running on http://0.0.0.0:8000` with no "Model loading
   failed" line above it. Press Control + C to stop following the log; the API keeps running.

### Every time after that

| To | Run |
| --- | --- |
| Start the API | `docker compose up -d` (takes seconds, works offline) |
| Check it | `docker compose ps` (STATUS says healthy when the models are loaded) |
| See its output | `docker compose logs -f` (Control + C stops watching, not the API) |
| Stop the API | `docker compose stop` |
| Rebuild after changing the code | `docker compose up -d --build` |

Run each command on its own line. Control + C never stops the container, because `up -d` runs it in the
background; only `docker compose stop` (or `down`) does. The Docker engine must be running for any of
these commands; if it is not, they fail with "failed to connect to the docker API".

The API is at http://127.0.0.1:8000, the same address the extension uses by default, and only this
computer can reach it. Do not run `python -m api` at the same time, because both use port 8000.

### Details

| | |
| --- | --- |
| Image | `privacy-policy-auditor-api`, roughly 1.5 to 2 GB (Python 3.12, CPU-only PyTorch, the packages, the `auditor` and `api` code) |
| Models | downloaded on the first start into the Docker volume `hf-cache`, about 1 GB. Together with the image, about 2.5 to 3 GB in all |
| Speed | CPU only. Docker on a Mac cannot use the Apple GPU, so long policies take noticeably longer than with `python -m api` |
| Settings | put any `AUDITOR_` setting in a `.env` file next to `compose.yaml` (kept out of Git), for example `AUDITOR_PORT=9000` to use another port on this computer or `AUDITOR_DARK_THRESHOLD=0.7` |
| Private models | if the model repositories on Hugging Face are private, the container cannot download them without a login. Put a read token in `.env` as `HF_TOKEN=hf_...`. On Hugging Face, Settings, Access Tokens, a Fine-grained token with read access to only the two model repositories is the safest choice. The `.env` file is kept out of Git; never commit the token |
| Removing | `docker compose down` removes the container; add `-v` to delete the downloaded models too, and `docker image rm privacy-policy-auditor-api` to delete the image |

The Streamlit app is not in the image; run it from the Python environment as before.

## Browser extension

The extension in `extension/` works in Chrome, Edge, Brave and Firefox (Manifest V3). It needs the
local API, so start the API first and leave it running.

Install in Chrome, Edge or Brave:

1. Open `chrome://extensions` (Edge: `edge://extensions`, Brave: `brave://extensions`).
2. Turn on Developer mode (top right).
3. Click Load unpacked and choose the `extension` folder of this repository.
4. Click the puzzle-piece icon in the toolbar and pin Privacy Policy Auditor.

Chrome may show "Unrecognized manifest key 'browser_specific_settings'". That key is for Firefox and the
warning can be ignored.

Install in Firefox:

1. Open `about:debugging#/runtime/this-firefox`.
2. Click Load Temporary Add-on.
3. Choose `extension/manifest.json`.

Firefox removes temporary add-ons when it closes, so load it again after a restart. If Firefox asks for
permission to access the page, allow it. After changing any extension file, reload it from the same
page.

Using it:

- The badge at the top of the popup says Connected when the API answers. When it does not, the popup
  shows "API unreachable" with a Retry button, or "Models not loaded" when the API runs but its models
  could not be loaded.
- Dark patterns tab: Scan this page outlines the dark patterns in red, each with its type and
  confidence. Click an item to jump to it on the page. Texts the model scores high without a known cue
  are listed under Needs review and are not outlined. Clear highlights removes the outlines.
- Privacy policy tab: on a privacy policy page, Audit privacy policy shows the topics covered (click one
  to see its supporting sentence) and the topics not mentioned. On any other page it lists the privacy
  links it found, so you can open the policy first.
- The gear button opens Settings: the API address and an optional dark pattern cut-off. Everything
  else the popup uses comes from the API.
- Results stay in the popup for each tab until the browser closes.

The extension reads a page only when you click a button, sends text only to the API on 127.0.0.1 or
localhost, and shows page text as plain text so a page cannot inject anything into the popup. More
detail, including permissions and every file, is in [extension/README.md](extension/README.md).

## Test pages

The repository has made-up pages with known dark patterns and known policy contents, so the extension
can be checked the same way every time. Browsers do not let extensions read `file://` pages, so serve
the pages over http from the repository root, in a second terminal next to the API:

    python -m http.server 8765 --bind 127.0.0.1

The index at http://127.0.0.1:8765/samples/pages/ lists the pages in `samples/pages/` with their ground
truth. The same ground truth is in `samples/pages/expected.json`.

### Dark pattern pages

Open the page, click the extension icon, stay on the Dark patterns tab and press Scan this page.

| Page | What it tests | Expected |
| --- | --- | --- |
| [test_shop.html](http://127.0.0.1:8765/samples/test_shop.html) | One of each of the four types on a simple product page | 4 outlined: "Hurry! Winter sale ends in 09:59 minutes" (Urgency), "Only 2 left in stock" (Scarcity), "18 people are looking at this item right now" (Social proof), "No thanks, I don't like saving money" (Confirmshaming). The price and product details are not outlined |
| [shop_clean.html](http://127.0.0.1:8765/samples/pages/shop_clean.html) | An honest page with no dark patterns, the control for false alarms | Nothing outlined. A few ordinary texts may appear under Needs review |
| [shop_urgency_scarcity.html](http://127.0.0.1:8765/samples/pages/shop_urgency_scarcity.html) | Countdown timers, low stock and limited-time pressure | 6 outlined: four Urgency (the flash sale timer, "Limited time offer", "Hurry, this deal expires tonight", "Offer ends at midnight") and two Scarcity ("Only 3 left in stock", "Selling fast!") |
| [shop_social_proof.html](http://127.0.0.1:8765/samples/pages/shop_social_proof.html) | Activity messages that turn other shoppers' interest into pressure | 4 outlined, all Social proof: "128 people are viewing this right now", "23 people bought this in the last 24 hours", "Priya from Pune just purchased this item", "In 45 carts right now" |
| [checkout_misdirection.html](http://127.0.0.1:8765/samples/pages/checkout_misdirection.html) | Confirmshaming buttons, items sneaked into the basket and a pre-ticked add-on | 2 outlined, both Confirmshaming: "No, I don't want to protect my order" and "No thanks, I prefer paying full price". The two sneaked items and the pre-ticked add-on have no fixed wording, so at best they appear under Needs review |
| [cookie_banner.html](http://127.0.0.1:8765/samples/pages/cookie_banner.html) | A consent banner nudging towards "Accept all", to see whether the model transfers from shopping text to consent text | Nothing outlined. Its three tricks (forced consent, a single clear button, fear of loss) are a known limit |

### Privacy policy pages

Open the page, click the extension icon, switch to the Privacy policy tab and press Audit privacy policy.

| Page | What it tests | Expected |
| --- | --- | --- |
| [test_privacy.html](http://127.0.0.1:8765/samples/test_privacy.html) | A short, ordinary policy | About 8 sections, most topics covered, Do Not Track not mentioned |
| [policy_full.html](http://127.0.0.1:8765/samples/pages/policy_full.html) | A policy that covers all ten categories | About 11 sections, all ten topics covered, including Do Not Track |
| [policy_partial.html](http://127.0.0.1:8765/samples/pages/policy_partial.html) | A thin, vague notice missing most user protections | About 5 sections. First Party Collection/Use, Third Party Sharing/Collection and Other covered. User Access, Edit and Deletion, Data Retention, Data Security, Policy Change, Do Not Track and International and Specific Audiences not mentioned. User Choice/Control is borderline |
| [policy_div_layout.html](http://127.0.0.1:8765/samples/pages/policy_div_layout.html) | The policy_full text built only from div tags, for the fallback reader | The same topics as policy_full.html, about 12 sections |

Running the dark pattern scan on the policy pages is also worth doing: nothing should be outlined.

### Other checks

| Check | Page | How | Expected |
| --- | --- | --- | --- |
| Not a policy page | test_shop.html | Privacy policy tab, Audit privacy policy | "This page does not look like a privacy policy" and the page's Privacy Policy link |
| Offline and Retry | any test page | Stop the API and open the popup, then start the API and press Retry | Offline badge and "API unreachable", then Connected again |
| Saved results | test_shop.html | Scan, close the popup, open it again | The same results are still shown |
| Jump to item | shop_urgency_scarcity.html | Scan, then click an item in the list | The page scrolls to that text and it flashes |
| Clear highlights | shop_urgency_scarcity.html | After a scan, press Clear highlights | All red outlines disappear |
| Protected page | about:addons or chrome://extensions | Scan this page | A message that the page cannot be read |
| Settings | any page | Gear button, then Test connection | "Connected" |
| Dark mode | any page | Switch the system to dark mode | The popup and Settings page use dark colours |

### Automatic evaluation

The same pages can be scored without a browser or screenshots:

    python -m auditor.evaluate

It reads every page listed in `samples/pages/expected.json` the same way the extension does, runs the
models, compares the output with the ground truth and prints a report. The report is also saved as
`results/evaluation_<date>.md` and `results/evaluation_<date>.json`. It does not need the API or the page
server, and takes a few seconds once the models are loaded.

What it measures:

| Part | Scores |
| --- | --- |
| Dark pattern pages | texts flagged, flagged and correct, flagged but not a dark pattern, precision, ground-truth dark patterns found (all, and those with a rule cue), found only under Needs review, missed, wrong type, pages with a false alarm |
| Comparison | every dark pattern score twice: with the rules (what the extension shows) and with the model alone, so the effect of the rules is measured on each run |
| Policy pages | sections read against the expected number, topics found, and how many of the expected covered and not-covered topics agree. Topics marked unclear in the ground truth are not scored |

To add a test page, put it in `samples/pages/` and add an entry to `expected.json` with its dark
patterns (text, type, whether a rule cue exists) or, for a policy, the topics covered and not covered.
Run the evaluation before and after any change to the rules or the model and compare the two reports.

The extension checks under Other checks are about the popup itself and still have to be done by hand.

### Latest results

The manual run of 22 Dec 2026 is recorded in [results/test_run_2026-12-22.md](results/test_run_2026-12-22.md).
In short: 16 texts outlined across the six dark pattern pages, all 16 correct, with no false alarm on
any page. Every dark pattern that has a rule cue was found with the right type. The three checkout items
without a cue appeared under Needs review, and the three cookie banner tricks were missed. All four
policy audits matched the ground truth, and all the other checks passed.

## Automated tests

    python -m pytest -q

| File | Covers |
| --- | --- |
| tests/test_splitter.py | splitting policies into sections |
| tests/test_evidence.py | the evidence sentence check |
| tests/test_web.py | reading policy text, interface texts and privacy links from HTML |
| tests/test_rules.py | dark pattern cues, skipped texts and the four statuses |
| tests/test_config.py | settings defaults, environment overrides and the data files |
| tests/test_analysis.py | the policy audit and dark pattern check with the models |
| tests/test_api.py | every API endpoint, bad requests and the CORS rule |
| tests/test_evaluate.py | the evaluation script's matching and scoring, checked against the manual run of 22 Dec 2026 |
| tests/test_models.py | settings.json checks, clear errors for broken or missing models, the optional baseline, model names, and the API starting without models |
| tests/test_hub.py | downloading and loading the models from Hugging Face |

Tests that need the models are skipped unless a local copy is in `models/`.

The same tests run on GitHub Actions on every push and pull request (`.github/workflows/tests.yml`),
with CPU-only PyTorch and without the models. The workflow also checks the extension scripts for syntax
errors and that every JSON file parses. The badge at the top of this README shows the latest result. The Hugging Face test
downloads about 1 GB and runs only when asked for:

    AUDITOR_TEST_HUB=1 python -m pytest tests/test_hub.py -q

## Settings

Every setting lives in `auditor/config.py`, which the app, the API, the extension and the tests all
read. Nothing has to be edited in the code: each setting has a default and can be changed with an
environment variable.

| Variable | Default | What it does |
| --- | --- | --- |
| AUDITOR_DEVICE | picked automatically | cpu, mps or cuda. cpu reproduces the evaluation numbers exactly |
| AUDITOR_MODELS_DIR | models/ | Folder with a local copy of the models, used instead of downloading |
| AUDITOR_PRACTICE_REPO | potukuchidurgesh/privacy-policy-auditor-practice | Other Hugging Face repository for the practice model |
| AUDITOR_DARK_REPO | potukuchidurgesh/privacy-policy-auditor-dark-patterns | Other Hugging Face repository for the dark pattern model |
| AUDITOR_BASELINE_FILE | baseline_opp115.joblib | File name of the TF-IDF baseline |
| AUDITOR_TRANSFORMER_LABEL | Transformer model | Name shown for the practice model when its settings.json has no "name" |
| AUDITOR_BASELINE_LABEL | Baseline model | Name shown for the baseline when the baseline file has no "name" |
| AUDITOR_HOST | 127.0.0.1 | Address the API listens on. Keep 127.0.0.1 so only your machine can reach it |
| AUDITOR_PORT | 8000 | Port of the API. Set the same address in the extension's Settings |
| AUDITOR_PRACTICE_THRESHOLD | 0.5 | Cut-off for the policy categories when tuned thresholds are off |
| AUDITOR_DARK_THRESHOLD | 0.5 | Default dark pattern cut-off for the API, the app slider and the extension |
| AUDITOR_BATCH_SIZE | 16 | Texts sent to the model at once. Lower it if memory runs out |
| AUDITOR_MAX_CHARS | 400000 | Longest policy text the API accepts |
| AUDITOR_MAX_STRINGS | 1000 | Most texts one /dark-patterns request may contain |
| AUDITOR_MAX_PAGE_STRINGS | 500 | Most texts read from one page |
| AUDITOR_MIN_POLICY_CHARS | 300 | Shortest page text the extension will audit |
| AUDITOR_MAX_SEGMENT_CHARS | 1200 | Longer policy sections are cut at sentence ends |
| AUDITOR_MAX_LINKS | 5 | Most privacy links offered on a page that is not a policy |
| AUDITOR_PREVIEW_CHARS | 5000 | Characters of a fetched page shown in the app |
| AUDITOR_FUZZY_THRESHOLD | 0.85 | How closely an evidence sentence must match its section |
| AUDITOR_FETCH_TIMEOUT | 20 | Seconds to wait for a web page |
| AUDITOR_USER_AGENT | a desktop Chrome string | Browser name sent when fetching a page |
| AUDITOR_POLICY_KEYWORDS | privacy,data protection,personal data | Words that mark a page or link as a privacy policy |
| AUDITOR_RULES_FILE | auditor/data/rules.json | Dark pattern cue patterns and skip rules |
| AUDITOR_SAMPLES_DIR | samples/ | Folder with the sample policies and test pages |
| AUDITOR_RESULTS_DIR | results/ | Where the evaluation reports are saved |
| HF_HOME | set by Hugging Face | Where the Hugging Face cache is kept |
| HF_HUB_OFFLINE | not set | Set to 1 to use only the cache and never connect |

Example on macOS or Linux:

    AUDITOR_PORT=9000 AUDITOR_DARK_THRESHOLD=0.7 python -m api

On Windows PowerShell, set a variable first with `$env:AUDITOR_PORT = "9000"`, then run the command.

Text that is data rather than code is kept in files:

| File | Holds |
| --- | --- |
| auditor/data/rules.json | the dark pattern cue patterns and the skip rules |
| auditor/data/categories.json | the plain-language description of each category shown in the extension |
| samples/dark_pattern_examples.txt | the example strings in the app's Dark pattern check tab |
| app/about.md | the About tab |

## Using your own models

The app is not tied to these two models. Any model in the same format can be used instead, for example
one fine-tuned from another base model, on another dataset or for another language.

From Hugging Face:

    export AUDITOR_PRACTICE_REPO="your-username/your-practice-model"
    export AUDITOR_DARK_REPO="your-username/your-dark-pattern-model"
    streamlit run app/streamlit_app.py

From a local folder:

    export AUDITOR_MODELS_DIR="/path/to/your/models"
    streamlit run app/streamlit_app.py

A local folder needs this layout (see models/README.md):

    models/
        practice_model/          Hugging Face model folder with settings.json
        dark_pattern_model/      Hugging Face model folder with settings.json
        baseline_opp115.joblib

What each model has to provide:

| Model | Format | settings.json |
| --- | --- | --- |
| Practice model | Hugging Face text-classification model with one output per category, read with a sigmoid (multi-label). Any number of categories works | Required: `categories` (category names in output order) and `max_len` (maximum tokens). Optional: `thresholds` (one cut-off per category, for the tuned-threshold option), `name` (the name shown in the app) and `baseline_name` (the name shown for the baseline) |
| Dark pattern model | Hugging Face text-classification model with two outputs, read with a softmax | Required: `classes` (class names in output order, where `"1"` means dark pattern) and `max_len` (maximum tokens). Optional: `name` |
| Baseline (optional) | `baseline_opp115.joblib`: a dictionary with `model` (a scikit-learn model with `predict_proba`), `categories` and optionally `name` | none |

Example settings.json for a practice model:

    {
      "name": "PrivBERT",
      "baseline_name": "TF-IDF + Logistic Regression",
      "categories": ["First Party Collection/Use", "Third Party Sharing/Collection", "Data Retention"],
      "max_len": 512,
      "thresholds": [0.5, 0.5, 0.5]
    }

When the models come from Hugging Face, settings.json must sit in the root of each model repository,
and the baseline file in the root of the practice model repository. If you use other categories, add
their descriptions to auditor/data/categories.json so the extension can show them.

Each settings.json is checked when the models load. A missing or invalid file, a missing key or a
wrong type stops loading with a plain message ("Could not load the models." in the app, "Models not
loaded." from the API and the extension), and the exact reason is printed in the terminal. The baseline is
optional: without it the app and the API work normally and only the Compare models tab is turned off.
The test suite expects the ten OPP-115 categories, so some tests may fail with other categories even
when the app works.

## How the policy audit works

    policy text or web page
        -> splitter: rebuild paragraphs, join headings to their text, cut long sections at sentence ends
        -> PrivBERT (multi-label): ten practice categories per section
        -> sentence scoring: best supporting sentence per label, checked against the section
        -> report: counts per category, categories not found, evidence

When the text comes from a web page, the reader keeps headings, paragraphs, list items and table cells.
Pages built only from div tags have few of those, so the reader then takes every line of the page
instead.

## How dark pattern detection works

The dark pattern model reaches about 97% accuracy on the EC benchmark, but on real pages it also gives
very high scores to ordinary text it has not seen before. On the test shop page it flagged 9 texts at
99%, and only 4 of them were real dark patterns. The others were a price, two product details, a "Yes,
sign me up" button and a discount offer. A higher cut-off does not help when the model is confidently
wrong, so the app combines it with rules (auditor/rules.py, with the patterns in auditor/data/rules.json):

    page texts
        -> skip prices, "label: value" product details and single words
        -> PrivBERT (binary): probability of a dark pattern
        -> model confident and a known cue found   -> dark pattern, with its type
           model confident, no cue                 -> needs review
           model not confident                     -> not shown

The cues are short phrase patterns for four types: Urgency ("ends in", countdown times, "limited
time"), Scarcity ("only 3 left", "selling fast"), Social proof ("people are viewing", "just purchased")
and Confirmshaming ("No thanks, I..."). They are regular expressions in `auditor/data/rules.json`, so
they can be changed or extended without editing the code.

The evaluation results below are for the model alone. The rules only change how the app uses it.

## Results

Practice classification was evaluated with 5 policy-grouped folds and 3 seeds. The dark pattern figure
is the mean over four different train/test split protocols. The released models were then retrained on
the full data with the selected settings.

| Task | Data | Model | Score |
| --- | --- | --- | --- |
| Practice classification | OPP-115, 3,729 sections | TF-IDF + Logistic Regression | micro F1 0.775 |
| Practice classification | OPP-115 | RoBERTa-base | micro F1 0.831 |
| Practice classification | OPP-115 | PrivBERT | micro F1 0.847 |
| Dark pattern detection | EC dark-pattern set, 2,356 strings | PrivBERT | accuracy 0.971 |

These are benchmark results. On real pages the dark pattern model alone is less reliable than the
benchmark suggests, which is why the app adds the cue rules. The results on the test pages are under
[Test pages](#latest-results).

## Project layout

    auditor/            core package
        config.py       every setting, with its default
        splitter.py     splits a policy into sections
        evidence.py     checks that an evidence sentence appears in its section
        models.py       loads the models from models/ or Hugging Face and runs them
        analysis.py     the policy audit and the dark pattern check
        rules.py        dark pattern cues and skip rules
        web.py          fetches pages and reads their text and links, the same way as the extension
        evaluate.py     scores the models on the test pages (python -m auditor.evaluate)
        data/           rules.json and categories.json
    app/                Streamlit app and its About text
    api/                FastAPI server; python -m api starts it
    extension/          browser extension for Chrome and Firefox (see its README)
    models/             optional local copy of the models, not stored in Git
    samples/            sample policies, test_shop.html, test_privacy.html and the example strings
        pages/          test pages with their ground truth (index.html, expected.json)
    results/            recorded test runs and evaluation reports
    Dockerfile          the API as a container image
    compose.yaml        starts and stops that container (docker compose up -d)
    tests/              automated tests
    .github/workflows/  the GitHub Actions test workflow

## Troubleshooting

| Problem | Fix |
| --- | --- |
| pip cannot install numpy or torch | Check that `python --version` inside the environment says 3.12 |
| The download fails or is very slow | Start again. Finished files are kept and the download continues |
| "Could not load the models" without internet | The models must be downloaded once before offline use works |
| 401 or "Repository not found" while downloading | The name in AUDITOR_PRACTICE_REPO or AUDITOR_DARK_REPO is wrong, or the repository is private |
| PowerShell refuses to run the activate script | Run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once, then activate again |
| A web address does not load in the app | Some sites block automated requests. Paste the policy text instead |
| The app says "Could not load the models." or the extension says "Models not loaded" | The terminal running the app or the API shows the reason, for example a missing key in settings.json |
| The Compare models tab says "Baseline model not available." | The baseline file is missing from models/ and from the Hugging Face repository. Everything else still works |
| A docker command says "failed to connect to the docker API" | The Docker engine is not running. Open Docker Desktop or OrbStack and try again |
| A docker command says "no such service: #" | A `#` comment was pasted with the command. Run the command without the comment |
| `docker compose logs` shows "401" or "Repository Not Found" | The model repositories are private. Make them public on Hugging Face, or add `HF_TOKEN` to `.env` (see Run the API with Docker), then `docker compose restart` |
| The extension says API unreachable | Start the API, then press Retry. If it runs on another port, set that address in the extension's Settings |
| The extension cannot read a page | Browser pages, settings and add-on stores are protected. Local files must be served over http as shown under Test pages |
| A test page does not open | The page server is not running, or it was started from another folder. Start it from the repository root |

## Limits

- English only and text only, so dark patterns shown as images, colours or layout are not detected.
- The dark pattern rules cover four types. Sneaking, pre-ticked boxes and consent-banner tricks have no
  fixed wording and are not reported, although the first two often appear under Needs review.
- The dark pattern model was trained on shopping-site text and is overconfident on text unlike its
  training data.
- Data Retention is the weakest policy category (F1 0.63).
- The output is a model prediction for a person to review, not legal advice.

## Licence

The code is under the MIT licence. The models are under CC BY-NC-SA 4.0 (non-commercial), following
their base model mukund/privbert and the OPP-115 corpus; see their model cards on Hugging Face.

## Roadmap

Planned work, roughly in order:

1. Learning from user feedback. Buttons in the extension to mark a result as "dark pattern" or "not a
   dark pattern", saved in a local database. Corrections apply straight away to the same and very
   similar texts (compared by their PrivBERT embeddings), and the collected labels become new training
   data.
2. Retraining with real-page data. Fine-tune the dark pattern model again with the feedback and other
   ordinary page texts (prices, product details, buttons) as extra negative examples, predict the
   pattern type directly, and calibrate the scores so that a 99% really means 99%. A new model replaces
   the current one only if it scores at least as well on the EC benchmark.
3. Wider coverage. Sneaking, pre-ticked options, obstruction and consent-banner dark patterns.
4. Docker for the Streamlit app too. The API already runs in Docker (see Run the API with Docker).
5. Regulation checks. Map the audit results to the duties of India's Digital Personal Data Protection
   Act 2023, such as notice, consent, retention and grievance redressal.
