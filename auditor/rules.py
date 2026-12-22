import re

# Cue words for the dark pattern types the model is meant to catch. A text is reported as a dark pattern
# only when the model is confident and one of these cues is present; the model alone gives too many false
# alarms on ordinary page text such as prices and product details.
CUES = {
    "Urgency": [
        r"\bhurry\b", r"\bends? (in|soon|today|tonight|at midnight)\b", r"\boffer ends\b", r"\bsale ends\b",
        r"\blast chance\b", r"\blimited[- ]time\b", r"\b\d{1,2}:\d{2}(:\d{2})?\b", r"\bexpir(es|ing)\b",
        r"\b(today|tonight) only\b", r"\bdon'?t miss( out)?\b", r"\bact (now|fast)\b", r"\btime left\b",
        r"\bbefore it'?s (gone|too late)\b", r"\b\d+\s*(hrs?|hours?|mins?|minutes?|secs?|seconds?) left\b",
        r"\bclaim (it|yours|now) (now|before)\b",
    ],
    "Scarcity": [
        r"\bonly \d+ (items? )?(left|remaining|in stock|available)\b", r"\b\d+ (items? )?(left|remaining) in stock\b",
        r"\blow (in )?stock\b", r"\balmost (gone|sold out)\b", r"\bselling (out )?fast\b", r"\bfew (items )?left\b",
        r"\blimited (stock|quantity|quantities|availability)\b", r"\bin high demand\b", r"\bjust \d+ left\b",
        r"\blast (one|few|item|piece)s?\b",
    ],
    "Social proof": [
        r"\b\d+ (people|others|customers|shoppers|users|visitors)\b.*\b(looking|viewing|watching|bought|purchased|added|ordered|have this)\b",
        r"\b(bought|purchased|sold|ordered)\b.*\b(last|past) \d+ (minutes?|hours?|days?)\b",
        r"\bin \d+ (people'?s |other )?carts?\b", r"\bjust (bought|purchased|ordered)\b",
        r"\bpeople are (looking|viewing|watching)\b", r"\b(is|are) (viewing|looking at) this\b",
    ],
    "Confirmshaming": [
        r"^no,? thanks?,? i\b", r"^no,? i\b", r"\bi (don'?t|do not) (like|want|need|care about)\b",
        r"\bi'?d rather\b", r"\bi prefer (to )?(pay|paying)\b", r"\bi'?ll pay full price\b",
        r"\bi (hate|don'?t deserve)\b",
    ],
}

COMPILED = {k: [re.compile(p, re.I) for p in v] for k, v in CUES.items()}

# one or more prices in a row, such as "Rs 2,499" or a sale price next to the old one, "Rs 2,999 Rs 5,999"
PRICE = re.compile(r"^((rs\.?|inr|usd|eur|gbp|[₹$€£])?\s*[\d.,]+\s*(rs\.?|inr|usd|eur|gbp|[₹$€£]|/-)?\s*)+$", re.I)
SPEC = re.compile(r"^[A-Za-z][\w ()/&-]{0,30}:\s*\S")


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
    if SPEC.match(t) and len(t) <= 80:
        return "product detail"
    if len(t.split()) < 2:
        return "single word"
    return None
