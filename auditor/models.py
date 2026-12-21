import os
import json
import joblib
import torch
from transformers import AutoTokenizer, AutoModelForSequenceClassification
from auditor.config import PRACTICE_DIR, DARK_DIR, BASELINE_PATH, pick_device

BATCH = 16

_cache = {}


def load_transformer(folder):
    key = str(folder)
    if key not in _cache:
        with open(os.path.join(folder, "settings.json"), encoding="utf-8") as f:
            settings = json.load(f)
        device = pick_device()
        tokenizer = AutoTokenizer.from_pretrained(folder)
        model = AutoModelForSequenceClassification.from_pretrained(folder).to(device)
        model.eval()
        _cache[key] = {"tokenizer": tokenizer, "model": model, "settings": settings, "device": device}
    return _cache[key]


def load_practice_model():
    return load_transformer(PRACTICE_DIR)


def load_dark_model():
    return load_transformer(DARK_DIR)


def load_baseline():
    if "baseline" not in _cache:
        _cache["baseline"] = joblib.load(BASELINE_PATH)
    return _cache["baseline"]


def load_all():
    load_practice_model()
    load_dark_model()
    load_baseline()


def run_transformer(m, texts, multi_label):
    out = []
    max_len = m["settings"]["max_len"]
    for i in range(0, len(texts), BATCH):
        enc = m["tokenizer"](texts[i:i + BATCH], truncation=True, max_length=max_len,
                             padding=True, return_tensors="pt").to(m["device"])
        with torch.no_grad():
            logits = m["model"](**enc).logits.float().cpu()
        if multi_label:
            out.extend(torch.sigmoid(logits).tolist())
        else:
            out.extend(torch.softmax(logits, dim=1).tolist())
    return out


def practice_probs(texts, model_name="privbert"):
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


def get_categories(model_name="privbert"):
    if model_name == "baseline":
        return load_baseline()["categories"]
    return load_practice_model()["settings"]["categories"]


def get_thresholds(model_name="privbert", tuned=False):
    if model_name == "privbert" and tuned:
        return load_practice_model()["settings"]["thresholds"]
    return [0.5] * len(get_categories(model_name))
