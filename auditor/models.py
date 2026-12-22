import os
import json
import joblib
import torch
from huggingface_hub import hf_hub_download
from transformers import AutoTokenizer, AutoModelForSequenceClassification
from auditor import config
from auditor.config import PRACTICE_DIR, DARK_DIR, BASELINE_PATH, PRACTICE_REPO, DARK_REPO, BASELINE_FILE, pick_device

_cache = {}


def load_transformer(folder, repo):
    key = str(folder)
    if key not in _cache:
        # a local copy is used when there is one, otherwise the model comes from Hugging Face
        if os.path.exists(os.path.join(folder, "settings.json")):
            source = str(folder)
            settings_path = os.path.join(folder, "settings.json")
        else:
            source = repo
            settings_path = hf_hub_download(repo, "settings.json")
        with open(settings_path, encoding="utf-8") as f:
            settings = json.load(f)
        device = pick_device()
        tokenizer = AutoTokenizer.from_pretrained(source)
        model = AutoModelForSequenceClassification.from_pretrained(source).to(device)
        model.eval()
        _cache[key] = {"tokenizer": tokenizer, "model": model, "settings": settings, "device": device}
    return _cache[key]


def load_practice_model():
    return load_transformer(PRACTICE_DIR, PRACTICE_REPO)


def load_dark_model():
    return load_transformer(DARK_DIR, DARK_REPO)


def load_baseline():
    if "baseline" not in _cache:
        path = BASELINE_PATH if BASELINE_PATH.exists() else hf_hub_download(PRACTICE_REPO, BASELINE_FILE)
        _cache["baseline"] = joblib.load(path)
    return _cache["baseline"]


def load_all():
    load_practice_model()
    load_dark_model()
    load_baseline()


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
        return load_baseline().get("name", config.BASELINE_LABEL)
    return load_practice_model()["settings"].get("name", config.TRANSFORMER_LABEL)


def get_thresholds(model_name="transformer", tuned=False):
    if model_name == "transformer" and tuned:
        return load_practice_model()["settings"]["thresholds"]
    return [config.PRACTICE_THRESHOLD] * len(get_categories(model_name))
