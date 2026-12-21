import re
import time
from auditor.splitter import split_policy, clean_page_text
from auditor.evidence import check_quote
from auditor.models import practice_probs, dark_probs, get_categories, get_thresholds

MODEL_NAMES = {"privbert": "PrivBERT", "baseline": "TF-IDF + Logistic Regression"}


def split_sentences(segment):
    return [s for s in re.split(r"(?<=[.!?])\s+", segment) if s.strip()]


def analyse_policy(text, model_name="privbert", tuned=False):
    start = time.time()
    categories = get_categories(model_name)
    thresholds = get_thresholds(model_name, tuned)
    segments = split_policy(clean_page_text(text)) if text.strip() else []
    probs = practice_probs(segments, model_name)

    # the sentences of every segment that got a category are scored in one batch
    rows = []
    sent_owner = []
    all_sentences = []
    for i, seg in enumerate(segments):
        hits = [j for j in range(len(categories)) if probs[i][j] >= thresholds[j]]
        rows.append({"index": i + 1, "text": seg, "hits": hits, "probs": probs[i], "sentences": []})
        if hits:
            sentences = split_sentences(seg)
            if len(sentences) > 1:
                rows[-1]["sentences"] = sentences
                for s in sentences:
                    sent_owner.append(i)
                    all_sentences.append(s)
    sent_probs = practice_probs(all_sentences, model_name)

    by_segment = {}
    for k, owner in enumerate(sent_owner):
        by_segment.setdefault(owner, []).append(sent_probs[k])

    results = []
    found = {c: 0 for c in categories}
    for i, row in enumerate(rows):
        labels = []
        for j in row["hits"]:
            found[categories[j]] += 1
            if row["sentences"]:
                scores = [p[j] for p in by_segment[i]]
                best = max(range(len(scores)), key=lambda k: scores[k])
                evidence = row["sentences"][best]
            else:
                evidence = row["text"]
            status, _ = check_quote(row["text"], evidence)
            labels.append({"category": categories[j], "probability": round(row["probs"][j], 4),
                           "evidence": evidence, "evidence_check": status})
        labels.sort(key=lambda x: -x["probability"])
        closest = max(range(len(categories)), key=lambda k: row["probs"][k])
        results.append({"index": row["index"], "text": row["text"], "labels": labels,
                        "closest": categories[closest], "closest_probability": round(row["probs"][closest], 4)})

    no_category = sum(1 for r in results if not r["labels"])
    return {
        "model": MODEL_NAMES[model_name],
        "thresholds": "tuned per category" if (tuned and model_name == "privbert") else "0.5",
        "n_segments": len(results),
        "no_category": no_category,
        "no_category_share": round(no_category / len(results), 4) if results else 0.0,
        "category_counts": found,
        "categories_missing": [c for c in categories if found[c] == 0],
        "segments": results,
        "seconds": round(time.time() - start, 2),
    }


def check_dark_patterns(texts, threshold=0.5):
    texts = [t.strip() for t in texts if t.strip()]
    probs = dark_probs(texts)
    return [{"text": t, "probability": round(p, 4), "flagged": p >= threshold} for t, p in zip(texts, probs)]
