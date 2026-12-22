import sys
import json
from pathlib import Path
import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from auditor import config, models, web
from auditor.analysis import analyse_policy, check_dark_patterns

st.set_page_config(page_title="Privacy Policy Auditor", layout="wide")


@st.cache_resource(show_spinner="Loading the PrivBERT models...")
def load_models():
    models.load_all()
    return config.pick_device()


@st.cache_data(show_spinner=False)
def cached_analysis(text, model_name, tuned):
    return analyse_policy(text, model_name, tuned)


@st.cache_data(show_spinner=False)
def cached_fetch(url):
    return web.fetch_html(url)


try:
    device = load_models()
except Exception as e:
    st.error("Could not load the models from the %s: %s" % (config.model_source(), e))
    st.caption("See the Models section of the README.")
    st.stop()

st.title("Privacy Policy Auditor")
st.caption("Privacy policy audit and dark pattern detection with fine-tuned PrivBERT models.")

with st.sidebar:
    st.header("Settings")
    tuned = st.checkbox("Use tuned per-category thresholds", value=False,
                        help="The paper reports the plain 0.5 cut-off. Tuned thresholds changed almost nothing.")
    dark_threshold = st.slider("Dark pattern cut-off", 0.05, 0.95, 0.5, 0.05)
    use_rules = st.checkbox("Use cue rules for dark patterns", value=True,
                            help="Flags a text only when the model is confident and it contains a known cue "
                                 "(urgency, scarcity, social proof, confirmshaming). Turn off to see the plain model output.")
    st.write("Running on:", device)
    st.write("Models from:", config.model_source())
    st.write("Practice model: PrivBERT, micro F1 0.847 on OPP-115")
    st.write("Dark pattern model: PrivBERT, accuracy 0.971 on the EC set")


def get_policy_text(key):
    source = st.radio("Policy source", ["Paste text", "Upload a .txt file", "Web address", "Sample policy"],
                      horizontal=True, key=key + "_source")
    text = ""
    name = ""
    if source == "Paste text":
        text = st.text_area("Policy text", height=250, key=key + "_paste")
        name = "pasted text"
    elif source == "Upload a .txt file":
        f = st.file_uploader("Policy file", type=["txt"], key=key + "_file")
        if f is not None:
            text = f.read().decode("utf-8", errors="replace")
            name = f.name
    elif source == "Web address":
        url = st.text_input("Address of the privacy policy page", key=key + "_url")
        if url:
            try:
                final_url, html = cached_fetch(url)
                title, text = web.html_to_policy_text(html)
                name = title or final_url
                links = web.find_privacy_links(html, final_url)
                if links and "privacy" not in final_url.lower():
                    st.info("This page links to a privacy policy. You may want to open one of these instead:")
                    for l in links[:5]:
                        st.code(l)
                with st.expander("Text read from the page (%d characters)" % len(text)):
                    st.text(text[:5000])
            except Exception as e:
                st.error("Could not read that page: %s" % e)
                st.caption("Some sites block automated requests. Copy the text and use Paste text instead.")
    else:
        samples = config.list_samples()
        if not samples:
            st.warning("No sample policies found in the samples folder.")
        else:
            name = st.selectbox("Sample policy", list(samples.keys()), key=key + "_demo")
            text = samples[name].read_text(encoding="utf-8")
    return name, text


def segments_table(result):
    rows = []
    for s in result["segments"]:
        if s["labels"]:
            for l in s["labels"]:
                rows.append({"segment": s["index"], "category": l["category"], "probability": l["probability"],
                             "evidence sentence": l["evidence"], "evidence check": l["evidence_check"]})
        else:
            rows.append({"segment": s["index"], "category": "(none)", "probability": s["closest_probability"],
                         "evidence sentence": "closest: " + s["closest"], "evidence check": ""})
    return pd.DataFrame(rows)


tab_audit, tab_compare, tab_dark, tab_about = st.tabs(["Policy audit", "Compare models", "Dark pattern check", "About"])

with tab_audit:
    name, text = get_policy_text("audit")
    if st.button("Analyse policy", type="primary", disabled=not text.strip()):
        with st.spinner("Splitting and labelling the policy..."):
            st.session_state["audit"] = (name, cached_analysis(text, "privbert", tuned))

    if "audit" in st.session_state:
        name, r = st.session_state["audit"]
        st.subheader("Results for " + name)
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Segments", r["n_segments"])
        c2.metric("Segments with no category", "%d (%.1f%%)" % (r["no_category"], 100 * r["no_category_share"]))
        c3.metric("Categories found", len(r["category_counts"]) - len(r["categories_missing"]))
        c4.metric("Time", "%.1f s" % r["seconds"])

        counts = pd.DataFrame({"segments": r["category_counts"]})
        st.bar_chart(counts, horizontal=True)

        if r["categories_missing"]:
            st.warning("Not found in this policy: " + ", ".join(r["categories_missing"]))
            st.caption("These are model predictions. A category that is not found may still be present.")

        cat_filter = st.multiselect("Show only these categories", list(r["category_counts"].keys()))
        for s in r["segments"]:
            cats = [l["category"] for l in s["labels"]]
            if cat_filter and not set(cat_filter) & set(cats):
                continue
            title = "Segment %d: %s" % (s["index"], ", ".join(cats) if cats else "no category")
            with st.expander(title):
                st.write(s["text"])
                for l in s["labels"]:
                    st.markdown("**%s** (%.2f)" % (l["category"], l["probability"]))
                    st.caption("Most likely sentence (%s): %s" % (l["evidence_check"], l["evidence"]))
                if not cats:
                    st.caption("Closest category: %s (%.2f)" % (s["closest"], s["closest_probability"]))

        table = segments_table(r)
        d1, d2 = st.columns(2)
        d1.download_button("Download results as CSV", table.to_csv(index=False), "privacy_audit.csv", "text/csv")
        d2.download_button("Download results as JSON", json.dumps(r, indent=2), "privacy_audit.json",
                           "application/json")

with tab_compare:
    st.write("Runs the TF-IDF baseline and PrivBERT on the same policy and puts the counts side by side.")
    name, text = get_policy_text("compare")
    if st.button("Compare", type="primary", disabled=not text.strip()):
        with st.spinner("Running both models..."):
            base = cached_analysis(text, "baseline", False)
            priv = cached_analysis(text, "privbert", tuned)
        st.session_state["compare"] = (name, base, priv)

    if "compare" in st.session_state:
        name, base, priv = st.session_state["compare"]
        st.subheader("Comparison for " + name)
        table = pd.DataFrame({"TF-IDF + LogReg": base["category_counts"], "PrivBERT": priv["category_counts"]})
        st.dataframe(table, width="stretch")
        st.bar_chart(table, horizontal=True, stack=False)
        summary = pd.DataFrame({
            "TF-IDF + LogReg": [str(base["n_segments"]), "%.1f%%" % (100 * base["no_category_share"]), str(base["seconds"])],
            "PrivBERT": [str(priv["n_segments"]), "%.1f%%" % (100 * priv["no_category_share"]), str(priv["seconds"])],
        }, index=["segments", "no category", "seconds"])
        st.dataframe(summary, width="stretch")

with tab_dark:
    st.write("Checks short interface text such as buttons, banners and timers. "
             "The model was trained on shopping-site strings, so it is meant for page copy, not policy paragraphs.")
    mode = st.radio("Input", ["Type strings, one per line", "Web address"], horizontal=True)
    strings = []
    if mode == "Type strings, one per line":
        raw = st.text_area("Strings", height=200,
                           value="Only 2 left in stock - order soon!\nHurry, sale ends in 09:59\n"
                                 "No thanks, I don't want to save money\nFree shipping on orders over Rs 499\n"
                                 "Add to cart")
        strings = raw.split("\n")
    else:
        url = st.text_input("Page address", key="dark_url")
        if url:
            try:
                final_url, html = cached_fetch(url)
                strings = web.html_to_interface_strings(html)
                st.caption("%d short strings read from the page" % len(strings))
            except Exception as e:
                st.error("Could not read that page: %s" % e)

    if st.button("Check for dark patterns", type="primary", disabled=not any(s.strip() for s in strings)):
        with st.spinner("Checking..."):
            res = check_dark_patterns(strings, dark_threshold, use_rules)
        df = pd.DataFrame(res)
        order = {"dark": 0, "review": 1, "ok": 2, "skipped": 3}
        df = df.assign(_o=df["status"].map(order)).sort_values(["_o", "probability"], ascending=[True, False]).drop(columns="_o")
        c1, c2, c3 = st.columns(3)
        c1.metric("Dark patterns", int((df["status"] == "dark").sum()))
        c2.metric("Needs review", int((df["status"] == "review").sum()))
        c3.metric("Texts checked", len(df))
        st.caption("dark: model confident and a known cue found. review: model confident but no cue, often ordinary "
                   "marketing text. skipped: prices, product details and single words, not sent to the model.")
        st.dataframe(df[["text", "status", "type", "probability", "reason"]], width="stretch", hide_index=True)
        st.download_button("Download as CSV", df.to_csv(index=False), "dark_pattern_check.csv", "text/csv")

with tab_about:
    st.markdown("""
The policy audit splits a policy into segments and labels each one with the ten OPP-115 practice categories,
using PrivBERT fine-tuned on all 3,729 labelled OPP-115 segments. For every label it shows the sentence the
model scores highest, and checks that this sentence really appears in the segment.

Results from the study (5 policy-grouped folds, 3 seeds):

| Model | Micro F1 | Macro F1 |
| --- | --- | --- |
| TF-IDF + Logistic Regression | 0.775 | 0.765 |
| TF-IDF + Linear SVM | 0.778 | 0.756 |
| RoBERTa-base | 0.831 | 0.806 |
| PrivBERT | 0.847 | 0.824 |

The dark pattern check uses PrivBERT fine-tuned on the EC dark-pattern set (2,356 shopping-site strings),
which reached about 0.97 accuracy under four different train/test split protocols.

Limits: English only, text only (no screenshots), and Data Retention is the weakest category (F1 0.63).
""")
