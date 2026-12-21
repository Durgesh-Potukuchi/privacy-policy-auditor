# Privacy Policy Auditor

Reads a website's privacy policy and reports which data practices it covers, and checks shopping pages
for manipulative interface text (dark patterns). It runs on your own machine as a Streamlit web app and
a local REST API, with a browser extension for Chrome and Firefox on the way.

I built it as the working software for my research on automated privacy policy audit and dark pattern
detection. The models were fine-tuned and evaluated by me and are hosted on Hugging Face.

## What it does

- Splits a policy into segments and labels each one with the ten OPP-115 practice categories, such as
  data collection, third-party sharing, data retention and user choice
- For every label, shows the sentence that best supports it and checks that the sentence really appears
  in the policy
- Lists the practice categories the policy never mentions
- Flags dark patterns such as false scarcity, countdown urgency and confirmshaming in short page text
- Runs a TF-IDF baseline next to the transformer on the same policy for comparison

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
- A long policy of around 500 segments takes a few seconds on a GPU and up to a minute on a CPU.

## Run the API

    uvicorn api.server:app --port 8000

The API listens on 127.0.0.1 only, so nothing outside your machine can reach it. Interactive docs are
at http://127.0.0.1:8000/docs.

| Method | Path | Body | Returns |
| --- | --- | --- | --- |
| GET | /health | | status, device, category names |
| POST | /analyse | {"text": "...", "tuned": false} | segments, labels, evidence, counts |
| POST | /dark-patterns | {"texts": ["..."], "threshold": 0.5} | probability and flag per string |

Requests from web pages are refused. Only browser extensions may call the API from inside a browser.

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
    api/          FastAPI server
    models/       optional local copy of the models (not stored in Git)
    samples/      sample policy written for testing
    tests/        unit, API, model and Hugging Face tests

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

## Limits

English only and text only, so dark patterns shown as images are not detected. Data Retention is the
weakest category (F1 0.63). The output is a model prediction, not legal advice.

## Licence

The code is under the MIT licence. The models are fine-tuned from mukund/privbert on the OPP-115 corpus
and the EC dark-pattern dataset; see their model cards on Hugging Face for details.
