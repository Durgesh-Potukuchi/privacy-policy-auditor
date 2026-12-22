import os
import json
import joblib
import torch
from huggingface_hub import hf_hub_download
from transformers import AutoTokenizer, AutoModelForSequenceClassification
from auditor import config
from auditor.config import PRACTICE_DIR, DARK_DIR, BASELINE_PATH, PRACTICE_REPO, DARK_REPO, BASELINE_FILE, pick_device

_cache = {}

# keys each settings.json must have, and their type
REQUIRED = {
    "practice": {"categories": list, "max_len": int},
    "dark": {"classes": list, "max_len": int},
}


class ModelError(Exception):
    pass


def check_settings(settings, kind):
    # returns the first problem found in a settings.json, or None
    if not isinstance(settings, dict):
        return "settings.json is not a JSON object"
    for key, kind_type in REQUIRED[kind].items():
        if key not in settings:
            return "settings.json has no '%s'" % key
        if not isinstance(settings[key], kind_type):
            return "'%s' in settings.json has the wrong type" % key
    if kind == "practice" and not settings["categories"]:
        return "'categories' in settings.json is empty"
    if kind == "practice" and "thresholds" in settings and len(settings["thresholds"]) != len(settings["categories"]):
        return "'thresholds' and 'categories' in settings.json have different lengths"
    if kind == "dark" and "1" not in settings["classes"]:
        return "'classes' in settings.json has no class \"1\""
    return None


def read_settings(folder, repo):
    # a local copy is used when there is one, otherwise the model comes from Hugging Face
    if os.path.exists(os.path.join(folder, "settings.json")):
        return str(folder), os.path.join(folder, "settings.json")
    try:
        return repo, hf_hub_download(repo, "settings.json")
    except Exception as e:
        raise ModelError("settings.json not found locally or in %s (%s)" % (repo, e))


def load_transformer(folder, repo, kind):
    key = str(folder)
    if key not in _cache:
        source, settings_path = read_settings(folder, repo)
        try:
            with open(settings_path, encoding="utf-8") as f:
                settings = json.load(f)
        except ValueError as e:
            raise ModelError("settings.json of the %s model is not valid JSON (%s)" % (kind, e))
        problem = check_settings(settings, kind)
        if problem:
            raise ModelError("%s model: %s" % (kind, problem))
        try:
            device = pick_device()
            tokenizer = AutoTokenizer.from_pretrained(source)
            model = AutoModelForSequenceClassification.from_pretrained(source).to(device)
        except Exception as e:
            raise ModelError("could not load the %s model from %s (%s)" % (kind, source, e))
        model.eval()
        _cache[key] = {"tokenizer": tokenizer, "model": model, "settings": settings, "device": device}
    return _cache[key]


def load_practice_model():
    return load_transformer(PRACTICE_DIR, PRACTICE_REPO, "practice")


def load_dark_model():
    return load_transformer(DARK_DIR, DARK_REPO, "dark")


def load_baseline():
    if "baseline" not in _cache:
        try:
            path = BASELINE_PATH if BASELINE_PATH.exists() else hf_hub_download(PRACTICE_REPO, BASELINE_FILE)
            baseline = joblib.load(path)
        except Exception as e:
            raise ModelError("could not load the baseline (%s)" % e)
        if not isinstance(baseline, dict) or "model" not in baseline or "categories" not in baseline:
            raise ModelError("the baseline file must hold a dictionary with 'model' and 'categories'")
        _cache["baseline"] = baseline
    return _cache["baseline"]


def baseline_available():
    # the baseline is optional: only the model comparison needs it
    try:
        load_baseline()
        return True
    except ModelError as e:
        print("Baseline not available:", e)
        return False


def load_all():
    # the two transformer models are required; returns whether the baseline could be loaded too
    load_practice_model()
    load_dark_model()
    return baseline_available()


def run_transformer(m, texts, multi_label):
    out = []
    max_len = m["settings"]["max_len"]
    for i in range(0, len(texts), config.BATCH_SIZE):
        enc = m["tokenizer"](texts[i:i + config.BATCH_SIZE], truncation=True, max_length=max_len,
                             padding=True, return_tensors="pt").to(m["device"])
        with torch.no_grad():
            logits = m["model"](**enc).logits.float().cpu()
        if multi_label:
            out.extend(torch.sigmoid(logits).tolist())
        else:
            out.extend(torch.softmax(logits, dim=1).tolist())
    return out


def practice_probs(texts, model_name="transformer"):
    if not texts:
        return []
    if model_name == "baseline":
        return load_baseline()["model"].predict_proba(texts).tolist()
    return run_transformer(load_practice_model(), texts, True)


def dark_probs(texts):
    if not texts:
        return []
    m = load_dark_model()
    dark_col = m["settings"]["classes"].index("1")
    return [p[dark_col] for p in run_transformer(m, texts, False)]


def get_categories(model_name="transformer"):
    if model_name == "baseline":
        return load_baseline()["categories"]
    return load_practice_model()["settings"]["categories"]


def get_label(model_name="transformer"):
    if model_name == "baseline":
        # the baseline is stored in the practice model's repository, so its name can sit in that settings.json
        practice = load_practice_model()["settings"]
        return load_baseline().get("name") or practice.get("baseline_name") or config.BASELINE_LABEL
    return load_practice_model()["settings"].get("name", config.TRANSFORMER_LABEL)


def get_thresholds(model_name="transformer", tuned=False):
    if model_name == "transformer" and tuned:
        return load_practice_model()["settings"]["thresholds"]
    return [config.PRACTICE_THRESHOLD] * len(get_categories(model_name))
