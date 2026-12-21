import os
import pytest

# downloads from Hugging Face, so it only runs when asked:  AUDITOR_TEST_HUB=1 python -m pytest tests/test_hub.py
pytestmark = pytest.mark.skipif(os.environ.get("AUDITOR_TEST_HUB") != "1", reason="set AUDITOR_TEST_HUB=1 to run")


def test_models_load_from_hub(tmp_path, monkeypatch):
    from auditor import config, models
    monkeypatch.setattr(models, "PRACTICE_DIR", tmp_path / "none1")
    monkeypatch.setattr(models, "DARK_DIR", tmp_path / "none2")
    monkeypatch.setattr(models, "BASELINE_PATH", tmp_path / "none3.joblib")
    models._cache.clear()
    assert len(models.get_categories()) == 10
    assert len(models.get_categories("baseline")) == 10
    p = models.dark_probs(["Hurry! Only 2 left in stock"])[0]
    assert p > 0.5
    models._cache.clear()
