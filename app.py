"""
Content Optimizer — Parasite SEO Repurposer
Streamlit app. No API keys. No SerpAPI. No Gemini.
All logic lives in parasite_core.py (pure Python).

Run locally:  streamlit run app.py
Deploy:       push app.py + parasite_core.py + requirements.txt to GitHub,
              deploy on Streamlit Cloud. No secrets needed.
"""

import os

import streamlit as st

from parasite_core import (
    PLATFORMS,
    INTENT_LABELS,
    seo_score,
    parasite_ranking,
    generate_all,
    generate_optimized_article,
    extract_keywords,
    extract_codes,
    fetch_live_serp,
    live_gap_keywords,
    combined_markdown,
)

st.set_page_config(page_title="Content Optimizer — Parasite SEO Repurposer",
                   page_icon="🚀", layout="wide")

st.title("🚀 Content Optimizer — Parasite SEO Repurposer")
st.write(
    "A new website takes months to rank on Google. A post on Reddit, Medium "
    "or Quora can rank in days, because Google already trusts those domains. "
    "Paste **one article**, get **7 platform-ready posts**, and see "
    "**where to publish first**."
)
st.caption("No API keys. No paid services. Everything is calculated locally, "
           "so this demo cannot fail because an API is down.")

# ------------------------------------------------------------------ sidebar
with st.sidebar:
    st.header("How it works")
    st.write("1. Paste your article + target keyword\n"
             "2. We extract keywords, key sentences and your SEO score\n"
             "3. We repurpose it for 7 platforms, with each platform's rules\n"
             "4. We rank the platforms by Parasite Score for your intent")
    st.header("What is Parasite SEO?")
    st.write(
        "Publishing on a high-authority domain (Medium, Reddit, Quora, "
        "LinkedIn…) so your content benefits from *their* trust with Google, "
        "instead of waiting for your own new site to earn it."
    )
    st.info("We never invent discount codes, prices or statistics. "
            "Only codes / discounts actually in your article are used.")

# ------------------------------------------------------------------ inputs
# Sample values survive a rerun via session_state — a plain local
# assignment would be lost when Streamlit reruns the script.
if "sample_keyword" not in st.session_state:
    st.session_state["sample_keyword"] = ""
if "sample_article" not in st.session_state:
    st.session_state["sample_article"] = ""

col1, col2 = st.columns([2, 1])
with col1:
    keyword = st.text_input("Target keyword",
                            value=st.session_state["sample_keyword"],
                            placeholder="e.g. Amino Club Promo Code")
    article = st.text_area("Paste your original article",
                           value=st.session_state["sample_article"],
                           height=220,
                           placeholder="Paste the full article here — at least a few sentences…")
with col2:
    intent = st.selectbox("What kind of content is this?",
                          options=list(INTENT_LABELS.keys()),
                          format_func=lambda k: INTENT_LABELS[k])
    link = st.text_input("Link to your article / offer (optional)",
                         placeholder="https://…")
    live_check = st.checkbox("Check live search results (optional)",
                             value=True,
                             help="Tries a free DuckDuckGo search for your "
                                  "keyword. If it fails or is blocked, the "
                                  "app just uses offline mode — nothing breaks.")
    use_sample = st.button("Load Amino Club sample article")

if use_sample:
    with open("sample_article.txt", encoding="utf-8") as f:
        st.session_state["sample_article"] = f.read()
    st.session_state["sample_keyword"] = "Amino Club Promo Code"
    st.rerun()

if st.button("🚀 Repurpose my content", type="primary"):
    if not keyword.strip() or len(article.strip()) < 100:
        st.error("Please enter a target keyword and an article of at least "
                 "100 characters — a few sentences is enough.")
        st.stop()

    seo = seo_score(article, keyword)
    ranking = parasite_ranking(intent)
    outputs = generate_all(article, keyword, intent, link=link)
    optimized = generate_optimized_article(article, keyword, intent,
                                           link=link)
    supporting = extract_keywords(article, keyword)
    codes, percents = extract_codes(article)

    # ---------------------------------------------------------- SEO score
    st.header("1 · SEO scorecard")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("SEO score", f"{seo['score']}/100")
    c2.metric("Words", seo["word_count"])
    c3.metric("Keyword density", f"{seo['density']}%")
    c4.metric("Readability (Flesch)", seo["readability"])
    for label, msg, level in seo["checks"]:
        icon = {"good": "✅", "ok": "⚠️", "warn": "❌"}.get(level, "•")
        st.write(f"{icon} **{label}:** {msg}")
    st.write("**Supporting keywords found in your article:**",
             ", ".join(supporting) if supporting else "—")
    if codes:
        st.write("**Codes found in your article:**", ", ".join(codes))
    if percents:
        st.write("**Discounts found in your article:**", ", ".join(percents))

    # -------------------------------------------------- live SERP (optional)
    # This NEVER blocks the rest: on any failure we warn and continue
    # with the offline repurposer, which is the core of the app.
    live = {"source": "offline", "results": [], "parasite_count": 0,
            "error": "Live check was off."}
    gap_words = []
    if live_check:
        st.header("2 · Live search check (optional)")
        serpapi_key = os.environ.get("SERPAPI_KEY")
        try:
            serpapi_key = serpapi_key or st.secrets.get("SERPAPI_KEY")
        except Exception:
            pass  # no secrets file — fine, DuckDuckGo needs no key
        with st.spinner("Checking live search results…"):
            live = fetch_live_serp(keyword, max_results=8,
                                   serpapi_key=serpapi_key)
        if live["error"]:
            st.warning(f"⚠️ Live check unavailable: {live['error']} "
                       "Continuing in offline mode — everything below "
                       "still works.")
        else:
            st.write(f"✅ Live results via **{live['source']}** — "
                     f"{len(live['results'])} results. "
                     f"**{live['parasite_count']}** of them are already on "
                     "parasite platforms (Medium / Reddit / Quora…). "
                     "If that number is low, the keyword is *less* "
                     "parasite-dominated — a bigger opportunity for you.")
            for r in live["results"]:
                st.write(f"- [{r['title']}]({r['url']})")
            gap_words = live_gap_keywords(article, keyword, live["results"])
            if gap_words:
                st.write("**Words in live titles that your article "
                         "doesn't mention:**", ", ".join(gap_words),
                         "— consider covering these in your article.")
            else:
                st.write("No clear gap words in live titles — your article "
                         "already covers the main terms.")
            # Rebuild the full article with the live gaps flagged.
            optimized = generate_optimized_article(
                article, keyword, intent, link=link, gap_words=gap_words)

    # -------------------------------------------------- where to publish
    st.header("3 · Where to publish first — Parasite Score")
    st.write("Score = intent match + Google-ranking power + indexing speed. "
             "Publish in this order. Don't post the *identical* text everywhere "
             "on the same day — use the different versions below.")
    for i, p in enumerate(ranking, 1):
        with st.expander(f"{i}. {p['name']} — {p['parasite_score']}/100 "
                         f"(DA ~{p['da']})"):
            st.write(f"**Why:** {p['why']}")
            st.write(f"**Indexing:** {p['indexing']}  |  "
                     f"**Links:** {p['link']}")
            st.write(f"**Difficulty:** {p['difficulty']}")
            st.write(f"**Tip:** {p['tip']}")

    # ---------------------------------------------------------- outputs
    st.header("4 · Your 7 platform-ready posts")
    st.write("Each version follows that platform's format, length and tone. "
             "Copy, paste, and adjust the hook in your own words before posting.")
    tabs = st.tabs([p["name"] for p in PLATFORMS
                    if p["key"] in outputs])
    # tabs are in PLATFORMS order; map them back to outputs by key
    keys_in_order = [p["key"] for p in PLATFORMS if p["key"] in outputs]
    for tab, key in zip(tabs, keys_in_order):
        o = outputs[key]
        with tab:
            st.caption(f"{o['char_count']} characters "
                       f"(limit ~{o['limit']:,})")
            st.code(o["body"], language="markdown")
            st.download_button(f"Download {o['platform']} version",
                               data=o["body"],
                               file_name=f"{key}_{keyword.lower().replace(' ', '_')}.md",
                               mime="text/markdown",
                               key=f"dl_{key}")

    # ------------------------------------------- optimized full article
    st.header("5 · Optimized article — full length, no API")
    st.write(f"Your input was **{optimized['input_word_count']} words** "
             f"in {optimized['sections']} themes. The optimized version "
             f"is **{optimized['word_count']} words** — it keeps (almost) "
             "every sentence from your article, reorganized into sections "
             "with a title, intro, takeaways, FAQ and conclusion. "
             "Nothing new is invented; only headings and questions are added.")
    st.markdown(optimized["body"])
    st.download_button("⬇️ Download optimized article (.md)",
                       data=optimized["body"],
                       file_name=f"optimized_{keyword.lower().replace(' ', '_')}.md",
                       mime="text/markdown",
                       key="dl_optimized")

    # ---------------------------------------------------------- download all
    st.header("6 · Download everything")
    md = combined_markdown(article, keyword, intent, link, seo, ranking,
                           outputs, live=live, gap_words=gap_words,
                           optimized=optimized)
    st.download_button("⬇️ Download all 7 posts + scorecard (.md)",
                       data=md,
                       file_name="parasite_seo_repurposed.md",
                       mime="text/markdown")
    st.success("Done. Publish in the order above, one platform per day, "
               "and track which one brings clicks — that is your next experiment.")
