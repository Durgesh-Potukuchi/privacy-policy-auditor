import json
import pytest
from fastapi.testclient import TestClient
from auditor import models, config

GOOD_PRACTICE = {"categories": ["A", "B"], "max_len": 512, "thresholds": [0.5, 0.5]}
GOOD_DARK = {"classes": ["0", "1"], "max_len": 256}


def test_good_settings_pass():
    assert models.check_settings(GOOD_PRACTICE, "practice") is None
    assert models.check_settings(GOOD_DARK, "dark") is None


def test_bad_settings_are_reported():
    assert "categories" in models.check_settings({"max_len": 512}, "practice")
    assert "max_len" in models.check_settings({"categories": ["A"], "max_len": "512"}, "practice")
    assert "empty" in models.check_settings({"categories": [], "max_len": 512}, "practice")
    assert "lengths" in models.check_settings({"categories": ["A"], "max_len": 512, "thresholds": [0.5, 0.5]}, "practice")
    assert "class" in models.check_settings({"classes": ["0", "2"], "max_len": 256}, "dark")
    assert "object" in models.check_settings(["A"], "practice")


def test_broken_json_gives_model_error(tmp_path, monkeypatch):
    monkeypatch.setattr(models, "_cache", {})
    (tmp_path / "settings.json").write_text("{ not json", encoding="utf-8")
    with pytest.raises(models.ModelError, match="not valid JSON"):
        models.load_transformer(tmp_path, "nobody/nothing", "practice")


def test_incomplete_settings_give_model_error(tmp_path, monkeypatch):
    monkeypatch.setattr(models, "_cache", {})
    (tmp_path / "settings.json").write_text(json.dumps({"max_len": 256}), encoding="utf-8")
    with pytest.raises(models.ModelError, match="classes"):
        models.load_transformer(tmp_path, "nobody/nothing", "dark")


def test_missing_baseline_is_optional(tmp_path, monkeypatch):
    def no_download(*args, **kwargs):
        raise OSError("offline")
    monkeypatch.setattr(models, "_cache", {})
    monkeypatch.setattr(models, "BASELINE_PATH", tmp_path / "missing.joblib")
    monkeypatch.setattr(models, "hf_hub_download", no_download)
    assert models.baseline_available() is False


def test_names_come_from_the_settings(monkeypatch):
    monkeypatch.setattr(models, "load_practice_model", lambda: {"settings": {"name": "PrivBERT", "baseline_name": "TF-IDF"}})
    monkeypatch.setattr(models, "load_baseline", lambda: {})
    assert models.get_label("transformer") == "PrivBERT"
    assert models.get_label("baseline") == "TF-IDF"
    monkeypatch.setattr(models, "load_practice_model", lambda: {"settings": {}})
    assert models.get_label("transformer") == config.TRANSFORMER_LABEL
    assert models.get_label("baseline") == config.BASELINE_LABEL


def test_api_starts_without_models(monkeypatch):
    def fail():
        raise models.ModelError("practice model: settings.json has no 'categories'")
    monkeypatch.setattr(models, "load_practice_model", fail)
    from api.server import app
    with TestClient(app) as c:
        r = c.get("/health")
        assert r.status_code == 503 and r.json()["detail"] == "Models not loaded."
        assert c.post("/analyse", json={"text": "x"}).status_code == 503
        assert c.post("/dark-patterns", json={"texts": ["x"]}).status_code == 503
