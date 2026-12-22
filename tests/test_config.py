import importlib
from auditor import config, analysis


def test_defaults_can_be_changed(monkeypatch):
    before = config.API_PORT
    monkeypatch.setenv("AUDITOR_PORT", "9123")
    monkeypatch.setenv("AUDITOR_DARK_THRESHOLD", "0.7")
    monkeypatch.setenv("AUDITOR_POLICY_KEYWORDS", "privacy, cookies")
    importlib.reload(config)
    try:
        assert config.API_PORT == 9123
        assert config.DARK_THRESHOLD == 0.7
        assert config.POLICY_KEYWORDS == ["privacy", "cookies"]
    finally:
        monkeypatch.undo()
        importlib.reload(config)
    assert config.API_PORT == before


def test_empty_value_keeps_default(monkeypatch):
    monkeypatch.setenv("AUDITOR_BATCH_SIZE", "")
    importlib.reload(config)
    try:
        assert config.BATCH_SIZE == config.setting("NOT_SET", 16, int)
    finally:
        monkeypatch.undo()
        importlib.reload(config)


def test_data_files_load():
    rules = config.load_json(config.RULES_PATH)
    assert set(rules["cues"]) == {"Urgency", "Scarcity", "Social proof", "Confirmshaming"}
    assert len(config.category_info()) == 10


def test_dark_check_uses_configured_cut_off(monkeypatch):
    monkeypatch.setattr(analysis, "dark_probs", lambda ts: [0.6 for t in ts])
    monkeypatch.setattr(config, "DARK_THRESHOLD", 0.7)
    assert analysis.check_dark_patterns(["Only 2 left in stock!"])[0]["status"] == "ok"
    monkeypatch.setattr(config, "DARK_THRESHOLD", 0.5)
    assert analysis.check_dark_patterns(["Only 2 left in stock!"])[0]["status"] == "dark"
