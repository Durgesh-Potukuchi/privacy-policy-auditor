import json
import time
from datetime import datetime
from auditor import config
from auditor.web import html_to_interface_strings, html_to_policy_text
from auditor.analysis import analyse_policy, check_dark_patterns

# Runs the models on every test page in samples/pages/expected.json, compares the output with the
# ground truth and writes the scores to results/. Start it with: python -m auditor.evaluate


def norm(text):
    text = text.replace("\u2019", "'").replace("\u2018", "'").lower()
    return " ".join(text.split())


def same_text(a, b):
    # one text contains the other and is not much shorter, so "Rs 499" does not match a longer sentence
    a, b = norm(a), norm(b)
    short, long = sorted([a, b], key=len)
    return short in long and len(short) >= 0.5 * len(long)


def load_expected():
    pages = config.load_json(config.EXPECTED_PATH)
    for name, page in pages.items():
        page["path"] = config.SAMPLES_DIR / page["file"] if "file" in page else config.PAGES_DIR / name
        if isinstance(page.get("covered"), str):
            # "same as policy_full.html"
            other = page["covered"].replace("same as", "").strip()
            page["covered"] = pages[other]["covered"]
            page["not_covered"] = pages[other]["not_covered"]
    return pages


def score_dark_page(page, use_rules):
    html = page["path"].read_text(encoding="utf-8")
    results = check_dark_patterns(html_to_interface_strings(html), use_rules=use_rules)
    flagged = [r for r in results if r["status"] == "dark"]
    review = [r for r in results if r["status"] == "review"]

    correct, wrong, wrong_type = [], [], []
    for r in flagged:
        match = [g for g in page["dark_patterns"] if same_text(r["text"], g["text"])]
        if not match:
            wrong.append(r["text"])
            continue
        correct.append(r["text"])
        if use_rules and r["type"] != match[0]["type"]:
            wrong_type.append(r["text"])

    found, in_review, missed = [], [], []
    for g in page["dark_patterns"]:
        if any(same_text(r["text"], g["text"]) for r in flagged):
            found.append(g)
        elif any(same_text(r["text"], g["text"]) for r in review):
            in_review.append(g)
        else:
            missed.append(g)

    return {
        "texts": len(results),
        "flagged": len(flagged),
        "correct": correct,
        "wrong": wrong,
        "wrong_type": wrong_type,
        "review": [r["text"] for r in review],
        "skipped": sum(1 for r in results if r["status"] == "skipped"),
        "truth": len(page["dark_patterns"]),
        "truth_with_cue": sum(1 for g in page["dark_patterns"] if g["rule_cue"]),
        "found": [g["text"] for g in found],
        "found_with_cue": sum(1 for g in found if g["rule_cue"]),
        "in_review": [g["text"] for g in in_review],
        "missed": [g["text"] for g in missed],
    }


def score_policy_page(page):
    html = page["path"].read_text(encoding="utf-8")
    _, text = html_to_policy_text(html)
    r = analyse_policy(text)
    found = [c for c, n in r["category_counts"].items() if n > 0]
    wrong_found = [c for c in page["not_covered"] if c in found]
    wrong_missing = [c for c in page["covered"] if c not in found]
    checked = len(page["covered"]) + len(page["not_covered"])
    return {
        "sections": r["n_segments"],
        "expected_sections": page["segments"],
        "found": found,
        "not_found": r["categories_missing"],
        "checked": checked,
        "agree": checked - len(wrong_found) - len(wrong_missing),
        "found_but_not_covered": wrong_found,
        "covered_but_not_found": wrong_missing,
        "unclear": page.get("unclear", []),
        "seconds": r["seconds"],
    }


def ratio(a, b):
    return round(a / b, 3) if b else None


def totals(dark):
    t = {k: sum(len(p[k]) if isinstance(p[k], list) else p[k] for p in dark.values())
         for k in ["flagged", "correct", "wrong", "wrong_type", "truth", "truth_with_cue", "found",
                   "found_with_cue", "in_review", "missed"]}
    t["precision"] = ratio(t["correct"], t["correct"] + t["wrong"])
    t["recall"] = ratio(t["found"], t["truth"])
    t["recall_with_cue"] = ratio(t["found_with_cue"], t["truth_with_cue"])
    t["false_alarm_pages"] = [n for n, p in dark.items() if p["wrong"]]
    return t


def run():
    start = time.time()
    pages = load_expected()
    report = {
        "date": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "device": config.pick_device(),
        "models_from": config.model_source(),
        "dark_threshold": config.DARK_THRESHOLD,
        "practice_threshold": config.PRACTICE_THRESHOLD,
        "rules_and_model": {},
        "model_only": {},
        "policy": {},
    }
    for name, page in pages.items():
        print("checking", name)
        if page["kind"] == "policy":
            report["policy"][name] = score_policy_page(page)
        else:
            report["rules_and_model"][name] = score_dark_page(page, True)
            report["model_only"][name] = score_dark_page(page, False)
    report["totals"] = {"rules_and_model": totals(report["rules_and_model"]),
                        "model_only": totals(report["model_only"])}
    pol = report["policy"].values()
    report["totals"]["policy"] = {
        "pages": len(report["policy"]),
        "pages_matching": sum(1 for p in pol if p["agree"] == p["checked"]),
        "categories_checked": sum(p["checked"] for p in pol),
        "categories_agree": sum(p["agree"] for p in pol),
    }
    report["seconds"] = round(time.time() - start, 1)
    return report


def pct(x):
    return "n/a" if x is None else "%.0f%%" % (100 * x)


def short_list(items):
    return "; ".join(items) if items else "none"


def to_markdown(r):
    lines = ["# Evaluation on the test pages", "",
             "Run %s on %s, models from %s. Dark pattern cut-off %s, policy cut-off %s. Took %s s."
             % (r["date"], r["device"], r["models_from"], r["dark_threshold"], r["practice_threshold"],
                r["seconds"]), "",
             "Written by `python -m auditor.evaluate` from samples/pages/expected.json.", "",
             "## Summary", "",
             "| | Rules + model (what the extension shows) | Model only |",
             "| --- | --- | --- |"]
    a, b = r["totals"]["rules_and_model"], r["totals"]["model_only"]
    rows = [
        ("Texts flagged", a["flagged"], b["flagged"]),
        ("Flagged and correct", a["correct"], b["correct"]),
        ("Flagged but not a dark pattern", a["wrong"], b["wrong"]),
        ("Precision", pct(a["precision"]), pct(b["precision"])),
        ("Dark patterns found, all (%d)" % a["truth"], "%d (%s)" % (a["found"], pct(a["recall"])),
         "%d (%s)" % (b["found"], pct(b["recall"]))),
        ("Dark patterns found, with a rule cue (%d)" % a["truth_with_cue"],
         "%d (%s)" % (a["found_with_cue"], pct(a["recall_with_cue"])),
         "%d (%s)" % (b["found_with_cue"], pct(b["recall_with_cue"]))),
        ("Not flagged but under Needs review", a["in_review"], "n/a"),
        ("Missed", a["missed"], b["missed"]),
        ("Wrong type", a["wrong_type"], "n/a"),
        ("Pages with a false alarm", short_list(a["false_alarm_pages"]), short_list(b["false_alarm_pages"])),
    ]
    for row in rows:
        lines.append("| %s | %s | %s |" % row)
    p = r["totals"]["policy"]
    lines += ["", "Policy audit: %d of %d pages match the ground truth fully; %d of %d category decisions agree."
              % (p["pages_matching"], p["pages"], p["categories_agree"], p["categories_checked"]), ""]

    for mode, title in [("rules_and_model", "Dark pattern pages, rules + model"), ("model_only", "Dark pattern pages, model only")]:
        lines += ["## " + title, "",
                  "| Page | Texts | Flagged | Correct | Not a dark pattern | Found | Needs review | Missed |",
                  "| --- | --- | --- | --- | --- | --- | --- | --- |"]
        for name, d in r[mode].items():
            lines.append("| %s | %d | %d | %d | %s | %d of %d | %s | %s |" % (
                name, d["texts"], d["flagged"], len(d["correct"]), short_list(d["wrong"]),
                len(d["found"]), d["truth"], short_list(d["in_review"]) if mode == "rules_and_model" else "n/a",
                short_list(d["missed"])))
        lines.append("")

    lines += ["## Privacy policy pages", "",
              "| Page | Sections (expected) | Topics found | Agree | Found but expected missing | Expected but not found | Unclear, not scored |",
              "| --- | --- | --- | --- | --- | --- | --- |"]
    for name, d in r["policy"].items():
        lines.append("| %s | %d (%d) | %d of 10 | %d of %d | %s | %s | %s |" % (
            name, d["sections"], d["expected_sections"], len(d["found"]), d["agree"], d["checked"],
            short_list(d["found_but_not_covered"]), short_list(d["covered_but_not_found"]), short_list(d["unclear"])))

    lines += ["", "Needs review lists (rules + model):", ""]
    for name, d in r["rules_and_model"].items():
        lines.append("- %s: %s" % (name, short_list(d["review"])))
    return "\n".join(lines) + "\n"


def save(report):
    config.RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    stem = "evaluation_" + report["date"][:10]
    md = config.RESULTS_DIR / (stem + ".md")
    js = config.RESULTS_DIR / (stem + ".json")
    md.write_text(to_markdown(report), encoding="utf-8")
    js.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    return md, js


if __name__ == "__main__":
    report = run()
    md, js = save(report)
    print()
    print(to_markdown(report))
    print("Saved", md, "and", js)
