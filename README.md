# Privacy Policy Auditor

Reads a website's privacy policy and reports which data practices it covers, and checks shopping pages
for manipulative interface text (dark patterns). Everything runs on your own machine: a Streamlit app,
a local REST API and a browser extension for Chrome and Firefox.

I built it as the working software for my research on automated privacy policy audit and dark pattern
detection. The models were fine-tuned and evaluated by me.

## What it does

- Splits a policy into segments and labels each one with the ten OPP-115 practice categories, such as
  data collection, third-party sharing, data retention and user choice
- For every label, shows the sentence that best supports it and checks that the sentence really appears
  in the policy
- Lists the practice categories the policy never mentions
- Flags dark patterns such as false scarcity, countdown urgency and confirmshaming in short page text
- Runs a TF-IDF baseline next to the transformer on the same policy for comparison

## Results

Practice classification was evaluated with 5 policy-grouped folds and 3 seeds. The dark-pattern figure is
the mean over four different train/test split protocols.

| Task | Data | Model | Score |
| --- | --- | --- | --- |
| Practice classification | OPP-115, 3,729 segments | TF-IDF + Logistic Regression | micro F1 0.775 |
| Practice classification | OPP-115 | RoBERTa-base | micro F1 0.831 |
| Practice classification | OPP-115 | PrivBERT | micro F1 0.847 |
| Dark pattern detection | EC dark-pattern set, 2,356 strings | PrivBERT | accuracy 0.971 |

## How it works

    policy text or web page
        -> splitter: rebuild paragraphs, join headings, cut long sections at sentence ends
        -> PrivBERT (multi-label): ten practice categories per segment
        -> sentence scoring: best supporting sentence per label, checked against the segment
        -> report: counts, missing categories, evidence

    short page strings (buttons, banners, timers)
        -> PrivBERT (binary): dark pattern or not

## Project layout

    auditor/      core package: splitter, evidence check, model loading, analysis, web page reading
    app/          Streamlit app
    api/          FastAPI server, listens on 127.0.0.1 only
    models/       trained models, not stored in Git (see models/README.md)
    samples/      sample policy written for testing
    tests/        unit, API and model tests

## Setup

Python 3.12 is required.

    python3.12 -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt

## Models

The two fine-tuned models are hosted on Hugging Face:

- potukuchidurgesh/privacy-policy-auditor-practice (also holds the TF-IDF baseline)
- potukuchidurgesh/privacy-policy-auditor-dark-patterns

On the first run they are downloaded automatically (about 1 GB) and cached, so later runs work
offline. If models/ holds a local copy, that copy is used instead and nothing is downloaded.
See models/README.md for the local layout.

## Run

    python -m pytest -q                       # tests that need local models are skipped if they are missing
    AUDITOR_TEST_HUB=1 python -m pytest tests/test_hub.py   # checks loading from Hugging Face
    streamlit run app/streamlit_app.py        # web app on localhost:8501
    uvicorn api.server:app --port 8000        # API on 127.0.0.1:8000, docs at /docs

On Apple silicon the models run on the GPU (MPS). Set AUDITOR_DEVICE=cpu to reproduce the evaluation
numbers exactly. Set AUDITOR_MODELS_DIR to load the models from another folder, or
AUDITOR_PRACTICE_REPO and AUDITOR_DARK_REPO to use other Hugging Face repositories.

## API

| Method | Path | Body | Returns |
| --- | --- | --- | --- |
| GET | /health | | status, device, category names |
| POST | /analyse | {"text": "...", "tuned": false} | segments, labels, evidence, counts |
| POST | /dark-patterns | {"texts": ["..."], "threshold": 0.5} | probability and flag per string |

Requests from web pages are refused. Only the browser extension may call the API from a browser.

## Limits

English only and text only, so dark patterns shown as images are not detected. Data Retention is the
weakest category (F1 0.63). The output is a model prediction, not legal advice.

## Licence

MIT
