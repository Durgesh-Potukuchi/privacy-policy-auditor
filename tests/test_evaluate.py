from auditor import analysis, evaluate
from tests.helpers import needs_models

# texts the real model scored at 99% in the run of 22 Dec 2026 (flagged or under Needs review)
HIGH = ["Hurry! Winter sale ends in 09:59 minutes", "Only 2 left in stock - order soon!",
        "18 people are looking at this item right now", "No thanks, I don't like saving money",
        "Yes, sign me up", "Get 10% off your first order when you join our newsletter.",
        "Steel Electric Kettle, 1.7 litre", "In stock. Usually ships within two working days.",
        "4.2 out of 5 from 312 reviews.", "Not now",
        "No, I don't want to protect my order", "No thanks, I prefer paying full price",
        "Gift wrapping (Rs 49) has been added to your order",
        "Screen protection plan (Rs 299) added for your safety",
        "Yes, add 1 year accidental damage cover for Rs 199",
        "Get 15% off your next order when you join GadgetBay Plus.", "Yes, protect my order"]


def fake_probs(texts):
    out = []
    for t in texts:
        cue = analysis.cue_type(t) is not None
        out.append(0.99 if t in HIGH or cue else 0.02)
    return out


def test_same_text():
    assert evaluate.same_text("Selling fast!", "Selling fast! Order now")
    assert not evaluate.same_text("Rs 499", "Yes, add 1 year accidental damage cover for Rs 199")


def test_scores_match_the_manual_run(monkeypatch):
    monkeypatch.setattr(analysis, "dark_probs", fake_probs)
    pages = {n: p for n, p in evaluate.load_expected().items() if p["kind"] != "policy"}
    dark = {n: evaluate.score_dark_page(p, True) for n, p in pages.items()}
    t = evaluate.totals(dark)
    assert t["truth"] == 22 and t["truth_with_cue"] == 16
    assert t["correct"] == 16 and t["wrong"] == 0 and t["wrong_type"] == 0
    assert t["found_with_cue"] == 16 and t["in_review"] == 3 and t["missed"] == 3
    assert dark["shop_clean.html"]["flagged"] == 0 and len(dark["shop_clean.html"]["review"]) == 4

    only = evaluate.totals({n: evaluate.score_dark_page(p, False) for n, p in pages.items()})
    assert only["wrong"] > 0 and only["found"] == 19


@needs_models
def test_markdown_has_every_page(monkeypatch):
    monkeypatch.setattr(analysis, "dark_probs", fake_probs)
    md = evaluate.to_markdown(evaluate.run())
    for name in evaluate.load_expected():
        assert name in md
