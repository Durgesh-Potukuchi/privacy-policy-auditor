import re
from auditor import config

# Cue words for the dark pattern types the model is meant to catch. A text is reported as a dark pattern
# only when the model is confident and one of these cues is present; the model alone gives too many false
# alarms on ordinary page text such as prices and product details. The patterns are in auditor/data/rules.json.
RULES = config.load_json(config.RULES_PATH)
CUES = RULES["cues"]
SKIP = RULES["skip"]

COMPILED = {k: [re.compile(p, re.I) for p in v] for k, v in CUES.items()}
PRICE = re.compile(SKIP["price"], re.I)
DETAIL = re.compile(SKIP["product_detail"], re.I)


def cue_type(text):
    for name, patterns in COMPILED.items():
        if any(p.search(text) for p in patterns):
            return name
    return None


def skip_reason(text):
    # texts that cannot be a dark pattern on their own, so they are not sent to the model
    t = text.strip()
    if cue_type(t):
        return None
    if not re.search(r"[A-Za-z]", t) or PRICE.match(t):
        return "price or number"
    if DETAIL.match(t) and len(t) <= SKIP["product_detail_max_chars"]:
        return "product detail"
    if len(t.split()) < SKIP["min_words"]:
        return "single word"
    return None
