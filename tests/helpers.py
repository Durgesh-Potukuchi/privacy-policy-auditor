import os
import pytest
from auditor import config

have_models = config.models_available() and config.BASELINE_PATH.exists()
real_models = have_models and os.path.getsize(config.PRACTICE_DIR / "model.safetensors") > 100_000_000

needs_models = pytest.mark.skipif(not have_models, reason="trained models not in models/")
needs_real_models = pytest.mark.skipif(not real_models, reason="trained models not in models/")


def sample_policy():
    return (config.SAMPLES_DIR / "sample_policy.txt").read_text(encoding="utf-8")
