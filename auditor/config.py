from pathlib import Path
import os
import json
import torch

# Every setting has a default here and can be changed with an environment variable,
# for example AUDITOR_PORT=9000 or AUDITOR_DARK_THRESHOLD=0.7. The README lists them all.


def setting(name, default, cast=str):
    value = os.environ.get("AUDITOR_" + name)
    if value is None or value == "":
        return default
    return cast(value)


ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = Path(__file__).resolve().parent / "data"

# folders and files
MODELS_DIR = Path(setting("MODELS_DIR", ROOT / "models"))
PRACTICE_DIR = MODELS_DIR / "practice_model"
DARK_DIR = MODELS_DIR / "dark_pattern_model"
BASELINE_FILE = setting("BASELINE_FILE", "baseline_opp115.joblib")
BASELINE_PATH = MODELS_DIR / BASELINE_FILE
SAMPLES_DIR = Path(setting("SAMPLES_DIR", ROOT / "samples"))
PAGES_DIR = SAMPLES_DIR / "pages"
EXPECTED_PATH = PAGES_DIR / "expected.json"
RESULTS_DIR = Path(setting("RESULTS_DIR", ROOT / "results"))
DARK_EXAMPLES_PATH = SAMPLES_DIR / "dark_pattern_examples.txt"
RULES_PATH = Path(setting("RULES_FILE", DATA_DIR / "rules.json"))
CATEGORY_INFO_PATH = DATA_DIR / "categories.json"
ABOUT_PATH = ROOT / "app" / "about.md"

# when a model is not in models/, it is downloaded from these Hugging Face repositories and cached
PRACTICE_REPO = setting("PRACTICE_REPO", "potukuchidurgesh/privacy-policy-auditor-practice")
DARK_REPO = setting("DARK_REPO", "potukuchidurgesh/privacy-policy-auditor-dark-patterns")

# names shown in the app; a "name" key in a model's settings.json (or in the baseline file) wins
TRANSFORMER_LABEL = setting("TRANSFORMER_LABEL", "Transformer model")
BASELINE_LABEL = setting("BASELINE_LABEL", "Baseline model")

# local API
API_HOST = setting("HOST", "127.0.0.1")
API_PORT = setting("PORT", 8000, int)

# model settings
PRACTICE_THRESHOLD = setting("PRACTICE_THRESHOLD", 0.5, float)
DARK_THRESHOLD = setting("DARK_THRESHOLD", 0.5, float)
BATCH_SIZE = setting("BATCH_SIZE", 16, int)

# limits
MAX_CHARS = setting("MAX_CHARS", 400000, int)
MAX_STRINGS = setting("MAX_STRINGS", 1000, int)
MAX_PAGE_STRINGS = setting("MAX_PAGE_STRINGS", 500, int)
MIN_POLICY_CHARS = setting("MIN_POLICY_CHARS", 300, int)
MAX_SEGMENT_CHARS = setting("MAX_SEGMENT_CHARS", 1200, int)
MAX_LINKS = setting("MAX_LINKS", 5, int)
PREVIEW_CHARS = setting("PREVIEW_CHARS", 5000, int)
FUZZY_THRESHOLD = setting("FUZZY_THRESHOLD", 0.85, float)

# reading web pages
FETCH_TIMEOUT = setting("FETCH_TIMEOUT", 20, int)
USER_AGENT = setting("USER_AGENT", "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
                                   "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")
POLICY_KEYWORDS = [k.strip() for k in setting("POLICY_KEYWORDS", "privacy,data protection,personal data").split(",")
                   if k.strip()]


def load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def category_info():
    return load_json(CATEGORY_INFO_PATH)


def pick_device():
    # AUDITOR_DEVICE=cpu forces the CPU, which is slower but gives exactly the evaluation numbers
    wanted = setting("DEVICE", "")
    if wanted:
        return wanted
    if torch.backends.mps.is_available():
        return "mps"
    if torch.cuda.is_available():
        return "cuda"
    return "cpu"


def models_available():
    return (PRACTICE_DIR / "settings.json").exists() and (DARK_DIR / "settings.json").exists() \
        and BASELINE_PATH.exists()


def model_source():
    return "local folder" if models_available() else "Hugging Face"


def list_samples():
    # policies in samples/private are kept out of Git
    out = {}
    for folder in [SAMPLES_DIR, SAMPLES_DIR / "private"]:
        for p in sorted(folder.glob("*.txt")):
            if p == DARK_EXAMPLES_PATH:
                continue
            out[p.stem.replace("_", " ")] = p
    return out


def public_settings():
    # the settings the browser extension needs, sent by /health so they are not copied into the extension
    return {
        "dark_threshold": DARK_THRESHOLD,
        "max_page_strings": MAX_PAGE_STRINGS,
        "min_policy_chars": MIN_POLICY_CHARS,
        "max_links": MAX_LINKS,
        "policy_keywords": POLICY_KEYWORDS,
        "category_info": category_info(),
    }
