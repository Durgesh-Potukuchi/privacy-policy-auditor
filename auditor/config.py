from pathlib import Path
import os
import torch

ROOT = Path(__file__).resolve().parent.parent
MODELS_DIR = Path(os.environ.get("AUDITOR_MODELS_DIR", ROOT / "models"))
PRACTICE_DIR = MODELS_DIR / "practice_model"
DARK_DIR = MODELS_DIR / "dark_pattern_model"
BASELINE_PATH = MODELS_DIR / "baseline_opp115.joblib"
SAMPLES_DIR = ROOT / "samples"


def pick_device():
    # AUDITOR_DEVICE=cpu forces the CPU, which is slower but gives exactly the evaluation numbers
    wanted = os.environ.get("AUDITOR_DEVICE", "")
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


def list_samples():
    # policies in samples/private are kept out of Git
    out = {}
    for folder in [SAMPLES_DIR, SAMPLES_DIR / "private"]:
        for p in sorted(folder.glob("*.txt")):
            out[p.stem.replace("_", " ")] = p
    return out
