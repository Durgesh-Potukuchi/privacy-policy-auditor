from auditor.analysis import analyse_policy, check_dark_patterns
from auditor.models import get_categories
from auditor import config
from tests.helpers import needs_models, needs_real_models, sample_policy


@needs_models
def test_result_structure():
    r = analyse_policy(sample_policy())
    assert r["n_segments"] == len(r["segments"]) == 8
    assert set(r["category_counts"]) == set(get_categories())
    for s in r["segments"]:
        for l in s["labels"]:
            assert 0 <= l["probability"] <= 1
            assert l["evidence"] in s["text"]
            assert l["evidence_check"] == "exact"


@needs_models
def test_empty_text():
    r = analyse_policy("   ")
    assert r["n_segments"] == 0 and r["no_category_share"] == 0.0


@needs_models
def test_baseline_uses_the_same_segments():
    assert analyse_policy(sample_policy(), "baseline")["n_segments"] == 8


@needs_models
def test_dark_pattern_output():
    res = check_dark_patterns(["Only 2 left in stock!", "", "Add to cart"])
    assert len(res) == 2
    for r in res:
        assert r["status"] in ("dark", "review", "ok", "skipped")
        assert r["flagged"] == (r["status"] == "dark")


@needs_real_models
def test_sample_policy_categories():
    found = {c for c, n in analyse_policy(sample_policy())["category_counts"].items() if n > 0}
    for c in ["First Party Collection/Use", "Third Party Sharing/Collection", "User Choice/Control",
              "Data Retention", "Data Security", "Policy Change"]:
        assert c in found
    assert "Do Not Track" not in found


@needs_real_models
def test_dark_pattern_ranking():
    res = check_dark_patterns(["Hurry! Only 2 left in stock", "Cotton shirt, machine washable"])
    assert res[0]["probability"] > res[1]["probability"] and res[0]["flagged"]
    assert res[0]["type"] in ("Urgency", "Scarcity")


@needs_real_models
def test_x_policy_segment_count():
    p = config.SAMPLES_DIR / "private" / "x.txt"
    if p.exists():
        assert analyse_policy(p.read_text(encoding="utf-8"))["n_segments"] == 110
