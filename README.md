# Privacy Policy Auditor

Reads a website's privacy policy and reports which data practices it covers and which it never
mentions, and checks shopping pages for manipulative interface text (dark patterns). Everything runs on
your own machine: a Streamlit web app, a local REST API and a browser extension for Chrome and Firefox.

I built it as the working software for my research on automated privacy policy audit and dark pattern
detection. The models were fine-tuned and evaluated by me and are hosted on Hugging Face.

## What it does

**Privacy policy audit**

- Splits a policy into sections and labels each one with the ten OPP-115 data-practice categories, such
  as data collection, third-party sharing, data retention and user choice
- Shows the sentence that best supports every label and checks that it really appears in the policy
- Lists the categories the policy never mentions, such as a missing retention period or no way to
  delete your data
- Runs a TF-IDF baseline next to the transformer on the same policy for comparison

**Dark pattern detection**

- Reads the short texts on a page (buttons, banners, timers, labels) and flags dark patterns with their
  type: Urgency, Scarcity, Social proof or Confirmshaming
- Combines the model with cue rules, so prices, product details and ordinary buttons are not reported
- Lists texts the model scores high without any known cue under "Needs review" instead of flagging them

**Three ways to use it**

- **Browser extension**: scan the page you are on, with dark patterns outlined in red, or audit a
  site's privacy policy from its own page
- **Streamlit app**: paste text, upload a file, enter a web address or pick a sample policy
- **REST API**: the same analysis for your own scripts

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
- A long policy of around 500 sections takes a few seconds on a GPU and up to a minute on a CPU.

## Streamlit app

    streamlit run app/streamlit_app.py

| Tab | What it does |
| --- | --- |
| Policy audit | Analyse a policy from pasted text, a .txt file, a web address or the sample list |
| Compare models | The TF-IDF baseline and PrivBERT side by side on the same policy |
| Dark pattern check | Check strings you type or the texts of a web page. "Use cue rules" in the sidebar switches between the rules + model result and the plain model output |
| About | The evaluation results |

## Browser extension

The extension in `extension/` works in Chrome, Edge, Brave and Firefox (Manifest V3). It uses the
local API, so start the API first and keep it running:

    source .venv/bin/activate
    uvicorn api.server:app --port 8000

**Install in Chrome, Edge or Brave**

1. Open `chrome://extensions` (Edge: `edge://extensions`, Brave: `brave://extensions`)
2. Turn on **Developer mode** (top right)
3. Click **Load unpacked** and choose the `extension` folder of this repository
4. Click the puzzle-piece icon in the toolbar and pin **Privacy Policy Auditor**

Chrome may show "Unrecognized manifest key 'browser_specific_settings'". That key is for Firefox and the
warning can be ignored.

**Install in Firefox**

1. Open `about:debugging#/runtime/this-firefox`
2. Click **Load Temporary Add-on**
3. Choose `extension/manifest.json`

Firefox removes temporary add-ons when it closes, so load it again after a restart. If Firefox asks for
permission to access the page, allow it.

After changing any extension file, reload it: the circular arrow on its card in `chrome://extensions`,
or **Reload** in Firefox's `about:debugging`.

**Using it**

Click the extension icon on any page. The badge at the top right shows **Connected** when the API is
running; if it shows **Offline**, the popup shows the command to start the API.

- **Dark patterns** tab: **Scan this page** outlines the dark patterns in red, each with its type and
  confidence. Click an item to jump to it on the page. Texts the model scores high without any known
  cue are listed under **Needs review** and are not outlined. **Clear highlights** removes the outlines.
- **Privacy policy** tab: on a privacy policy page, **Audit privacy policy** shows the topics covered,
  each with its supporting sentence, and the ones not mentioned. On any other page it lists the privacy
  links it found; open one and click Audit again.

Results stay in the popup for that tab until the browser closes.

**Quick check that it works**

From the repository root, serve the test pages in a second terminal:

    python -m http.server 8765 --bind 127.0.0.1

Open http://127.0.0.1:8765/samples/test_shop.html, click the extension icon and press **Scan this
page**. Four texts should be outlined in red: the "Hurry!" banner (Urgency), "Only 2 left in stock"
(Scarcity), "18 people are looking at this item" (Social proof) and the "No thanks" button
(Confirmshaming). The price and product details should not be. The full set of test pages and how to
verify each one is in [extension/README.md](extension/README.md).

It reads a page only when you click a button, talks only to the API on 127.0.0.1, and shows page text as
plain text so a page cannot inject anything into the popup.

## Run the API

    uvicorn api.server:app --port 8000

The API listens on 127.0.0.1 only, so nothing outside your machine can reach it. Interactive docs are
at http://127.0.0.1:8000/docs.

| Method | Path | Body | Returns |
| --- | --- | --- | --- |
| GET | /health | | status, device, category names |
| POST | /analyse | {"text": "...", "tuned": false} | sections, labels, evidence, counts, missing categories |
| POST | /dark-patterns | {"texts": ["..."], "threshold": 0.5, "use_rules": true} | per text: status, type, probability; counts of dark, review and skipped |

Each text from /dark-patterns gets one status: `dark` (model confident and a cue found), `review`
(model confident, no cue), `ok` (model not confident) or `skipped` (prices, product details and single
words, not sent to the model). With `"use_rules": false` the plain model output is returned.

Requests from web pages are refused. Only browser extensions may call the API from inside a browser.

## How dark pattern detection works

The dark pattern model reaches about 97% accuracy on the EC benchmark, but on real pages it also gives
very high scores to ordinary text it has not seen before. On the test shop page it flagged 9 texts at
99%, of which only 4 were real dark patterns; the others were a price, two product details, a "Yes,
sign me up" button and a discount offer. A higher cut-off does not help when the model is confidently
wrong, so the app combines it with rules (auditor/rules.py):

    page texts
        -> skip prices, "label: value" product details and single words
        -> PrivBERT (binary): probability of a dark pattern
        -> model confident and a known cue found   -> dark pattern, with its type
           model confident, no cue                 -> needs review
           model not confident                     -> not shown

The cues are short phrase patterns for four types: Urgency ("ends in", countdown times, "limited
time"), Scarcity ("only 3 left", "selling fast"), Social proof ("people are viewing", "just purchased")
and Confirmshaming ("No thanks, I..."). The model's evaluation results below are for the model alone;
the rules only change how the app uses it.

## Test pages

`samples/pages/` holds made-up pages for testing the extension, each with its ground truth in
`samples/pages/index.html` and `samples/pages/expected.json`. Serve them from the repository root:

    python -m http.server 8765 --bind 127.0.0.1

and open http://127.0.0.1:8765/samples/pages/.

| Page | Tests |
| --- | --- |
| shop_clean.html | An honest shop page: nothing should be flagged |
| shop_urgency_scarcity.html | Countdown timers, low stock and limited-time pressure |
| shop_social_proof.html | Activity messages such as "128 people are viewing this" |
| checkout_misdirection.html | Confirmshaming, items sneaked into the basket, pre-ticked add-ons |
| cookie_banner.html | A consent banner nudging towards "Accept all" |
| policy_full.html | A policy covering all ten categories |
| policy_partial.html | A thin notice missing most user protections |
| policy_div_layout.html | A policy built only from div tags, for the fallback reader |

Sneaking, pre-ticked boxes and consent banners have no fixed wording, so the current rules do not catch
them. Those pages show the limits of the tool on purpose.

## Run the tests

    python -m pytest -q

Tests that need the models are skipped unless a local copy is in models/. To check that the models
download and load from Hugging Face:

    AUDITOR_TEST_HUB=1 python -m pytest tests/test_hub.py -q

## Settings

All settings are optional environment variables.

| Variable | What it does |
| --- | --- |
| AUDITOR_DEVICE | cpu, mps or cuda. cpu reproduces the evaluation numbers exactly |
| AUDITOR_MODELS_DIR | Folder with a local copy of the models, used instead of downloading |
| AUDITOR_PRACTICE_REPO | Other Hugging Face repository for the practice model |
| AUDITOR_DARK_REPO | Other Hugging Face repository for the dark pattern model |
| HF_HOME | Where the Hugging Face cache is kept |
| HF_HUB_OFFLINE | Set to 1 to use only the cache and never connect |

A local copy needs this layout (see models/README.md):

    models/
        practice_model/          Hugging Face model folder with settings.json
        dark_pattern_model/      Hugging Face model folder with settings.json
        baseline_opp115.joblib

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

On Windows PowerShell, use `$env:AUDITOR_PRACTICE_REPO = "..."` instead of `export`.

What each model has to provide:

| Model | Format | settings.json |
| --- | --- | --- |
| Practice model | Hugging Face text-classification model with one output per category, read with a sigmoid (multi-label). Any number of categories works. | `categories`: category names in output order. `max_len`: maximum tokens. `thresholds` (optional): one cut-off per category, used by the tuned-threshold option. |
| Dark pattern model | Hugging Face text-classification model with two outputs, read with a softmax. | `classes`: class names in output order, where `"1"` means dark pattern. `max_len`: maximum tokens. |
| Baseline | `baseline_opp115.joblib`: a dictionary with `model` (a scikit-learn model with `predict_proba`) and `categories`. | none |

Example settings.json for a practice model:

    {
      "categories": ["First Party Collection/Use", "Third Party Sharing/Collection", "Data Retention"],
      "max_len": 512,
      "thresholds": [0.5, 0.5, 0.5]
    }

When the models come from Hugging Face, settings.json must sit in the root of each model repository,
and the baseline file in the root of the practice model repository. In a local folder, use the layout
shown under Settings.

The baseline is currently loaded at start-up, so it has to be present even if you only want the
transformer models. The test suite expects the ten OPP-115 categories, so tests may fail with other
categories even when the app works.

## Results

Practice classification was evaluated with 5 policy-grouped folds and 3 seeds. The dark pattern figure is
the mean over four different train/test split protocols. The released models were then retrained on the
full data with the selected settings.

| Task | Data | Model | Score |
| --- | --- | --- | --- |
| Practice classification | OPP-115, 3,729 sections | TF-IDF + Logistic Regression | micro F1 0.775 |
| Practice classification | OPP-115 | RoBERTa-base | micro F1 0.831 |
| Practice classification | OPP-115 | PrivBERT | micro F1 0.847 |
| Dark pattern detection | EC dark-pattern set, 2,356 strings | PrivBERT | accuracy 0.971 |

These are benchmark results for the models alone. On real pages the dark pattern model is less reliable
than the benchmark suggests, which is why the app adds the cue rules described above.

## How the policy audit works

    policy text or web page
        -> splitter: rebuild paragraphs, join headings, cut long sections at sentence ends
        -> PrivBERT (multi-label): ten practice categories per section
        -> sentence scoring: best supporting sentence per label, checked against the section
        -> report: counts, missing categories, evidence

## Project layout

    auditor/      core package: splitter, evidence check, model loading, analysis, dark pattern rules,
                  web page reading
    app/          Streamlit app
    api/          FastAPI server
    extension/    browser extension for Chrome and Firefox
    models/       optional local copy of the models (not stored in Git)
    samples/      sample policies, and test pages with ground truth in samples/pages/
    tests/        unit, rule, API, model and Hugging Face tests

## Troubleshooting

- **pip cannot install numpy or torch**: check that `python --version` inside the venv says 3.12.
- **Download fails or is very slow**: run the app again. Finished files are kept and the download
  continues from where it stopped.
- **"Could not load the models"** with no internet: the models must be downloaded once before offline
  use works.
- **401 or "Repository not found"** while downloading: the model repositories on Hugging Face are not
  public yet, or the name in AUDITOR_PRACTICE_REPO / AUDITOR_DARK_REPO is wrong.
- **PowerShell refuses to run the activate script**: run
  `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once, then activate again.
- **Web address does not load in the app**: some sites block automated requests. Copy the policy text
  and use Paste text instead.
- **The extension says Offline**: the API is not running, or is on a port other than 8000.
- **The extension cannot read a page**: browser pages, settings and add-on stores are protected, and
  file:// pages need to be served over http as shown under Test pages.

## Limits

- English only and text only, so dark patterns shown as images, colours or layout are not detected.
- The dark pattern rules cover four types. Sneaking, pre-ticked boxes and consent-banner tricks have no
  fixed wording and are not caught.
- The dark pattern model was trained on shopping-site text and is overconfident on text unlike its
  training data.
- Data Retention is the weakest policy category (F1 0.63).
- The output is a model prediction for a person to review, not legal advice.

## Licence

The code is under the MIT licence. The models are under CC BY-NC-SA 4.0 (non-commercial), following
their base model mukund/privbert and the OPP-115 corpus; see their model cards on Hugging Face.

## Roadmap

Planned work, roughly in order:

1. **Learning from user feedback.** Buttons in the extension to mark a result as "dark pattern" or
   "not a dark pattern", saved in a local database. Corrections apply straight away to the same and
   very similar texts (compared by their PrivBERT embeddings), and the collected labels become new
   training data.
2. **Retraining with real-page data.** Fine-tune the dark pattern model again with the feedback and
   other ordinary page texts (prices, product details, buttons) as extra negative examples, predict the
   pattern type directly, and calibrate the scores so that a 99% really means 99%. A new model replaces
   the current one only if it scores at least as well on the EC benchmark.
3. **Wider coverage.** Sneaking, pre-ticked options, obstruction and consent-banner dark patterns.
4. **Optional baseline.** Start without the TF-IDF baseline, with only the Compare models tab turned
   off, and clear errors for an incomplete settings.json.
5. **Continuous integration.** Run the tests on every push with GitHub Actions.
6. **Docker.** `docker compose up` to start the app and the API together.
7. **Regulation checks.** Map the audit results to the duties of India's Digital Personal Data
   Protection Act 2023, such as notice, consent, retention and grievance redressal.
8. **Screenshots and an architecture diagram** in this README.
