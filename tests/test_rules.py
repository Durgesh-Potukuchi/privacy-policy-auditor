from auditor import analysis
from auditor.rules import cue_type, skip_reason


def test_cue_types():
    assert cue_type("Hurry! Winter sale ends in 09:59 minutes") == "Urgency"
    assert cue_type("Only 2 left in stock - order soon!") == "Scarcity"
    assert cue_type("18 people are looking at this item right now") == "Social proof"
    assert cue_type("No thanks, I don't like saving money") == "Confirmshaming"
    assert cue_type("Add to cart") is None
    assert cue_type("Yes, sign me up") is None


def test_skip_ordinary_text():
    assert skip_reason("Rs 2,499") == "price or number"
    assert skip_reason("$19.99") == "price or number"
    assert skip_reason("Rs 2,999 Rs 5,999") == "price or number"
    assert skip_reason("Cable length: 1.5 metres") == "product detail"
    assert skip_reason("Warranty: one year") == "product detail"
    assert skip_reason("Home") == "single word"
    assert skip_reason("Add to cart") is None
    assert skip_reason("Hurry: ends in 5 minutes") is None


def test_statuses(monkeypatch):
    texts = ["Only 2 left in stock!", "Yes, sign me up", "Rs 2,499", "Add to cart", "Hurry! Sale ends in 10:00"]
    probs = {"Only 2 left in stock!": 0.99, "Yes, sign me up": 0.99, "Add to cart": 0.01,
             "Hurry! Sale ends in 10:00": 0.3}
    monkeypatch.setattr(analysis, "dark_probs", lambda ts: [probs[t] for t in ts])
    res = {r["text"]: r for r in analysis.check_dark_patterns(texts)}
    assert res["Only 2 left in stock!"]["status"] == "dark" and res["Only 2 left in stock!"]["flagged"]
    assert res["Only 2 left in stock!"]["type"] == "Scarcity"
    assert res["Yes, sign me up"]["status"] == "review" and not res["Yes, sign me up"]["flagged"]
    assert res["Rs 2,499"]["status"] == "skipped" and res["Rs 2,499"]["probability"] is None
    assert res["Add to cart"]["status"] == "ok"
    assert res["Hurry! Sale ends in 10:00"]["status"] == "ok"


def test_plain_model_output(monkeypatch):
    monkeypatch.setattr(analysis, "dark_probs", lambda ts: [0.99 for t in ts])
    res = analysis.check_dark_patterns(["Rs 2,499", "Yes, sign me up"], use_rules=False)
    assert all(r["status"] == "dark" and r["flagged"] for r in res)
