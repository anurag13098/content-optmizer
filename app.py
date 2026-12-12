"""
Content Optimizer — Parasite SEO Repurposer
Multi-page Streamlit app: Home / Sign In / Analyzer / Repurposer /
History / Parasite Center. All logic lives in parasite_core.py.

Run locally:  streamlit run app.py
Deploy:       push app.py + parasite_core.py + requirements.txt +
              sample_article.txt to GitHub, deploy on Streamlit Cloud.
              No secrets needed.
"""

import csv
import io
import os
from datetime import datetime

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

# ------------------------------------------------------------------ styling
# Restrained dark theme, cards and eyebrow labels — one colour system
# everywhere, so every page looks like part of the same product.
st.markdown(
    """
    <style>
    .stApp { background: #0a0a0a; color: #f5f5f5; }
    section[data-testid="stSidebar"] { background: #111111; }
    section[data-testid="stSidebar"] * { color: #f5f5f5 !important; }
    /* Sidebar nav buttons: dark background so white labels are visible
       (Streamlit's default button is white, which made them white-on-white). */
    section[data-testid="stSidebar"] button {
        background: #1f1f1f !important; color: #f5f5f5 !important;
        border: 1px solid #333333 !important; border-radius: 10px !important; }
    section[data-testid="stSidebar"] button:hover {
        background: #2a2a2a !important; border-color: #525252 !important; }
    .stButton button { border-radius: 10px !important; }
    /* Main-area secondary / download buttons: same dark style, so
       labels like "How it works" are not white-on-white. */
    .stButton button[kind="secondary"],
    .stDownloadButton button {
        background: #1f1f1f !important; color: #f5f5f5 !important;
        border: 1px solid #333333 !important; border-radius: 10px !important; }
    .stButton button[kind="secondary"]:hover,
    .stDownloadButton button:hover {
        background: #2a2a2a !important; border-color: #525252 !important; }
    .block-container { max-width: 1100px; padding-top: 2rem; }
    .eyebrow { letter-spacing: .18em; font-size: .75rem; font-weight: 700;
               text-transform: uppercase; color: #a3a3a3; }
    .hero { font-size: 3rem; font-weight: 800; line-height: 1.05;
            margin: .4rem 0 .8rem 0; }
    .sub { color: #a3a3a3; font-size: 1.05rem; line-height: 1.6; }
    .card { background: #141414; border: 1px solid #262626;
            border-radius: 14px; padding: 1.1rem 1.2rem; height: 100%; }
    .card h4 { margin: .3rem 0 .4rem 0; font-size: 1.05rem; }
    .card p { color: #a3a3a3; font-size: .92rem; line-height: 1.55;
              margin: 0; }
    .num { color: #737373; font-size: .8rem; font-weight: 700;
           letter-spacing: .12em; }
    .empty { border: 1px dashed #404040; border-radius: 14px;
             padding: 2.2rem 1.5rem; text-align: center; color: #a3a3a3; }
    .stTextInput input, .stTextArea textarea {
        background: #141414 !important; color: #f5f5f5 !important;
        border: 1px solid #333333 !important; border-radius: 10px !important; }
    div[data-testid="stMetric"] { background: #141414;
        border: 1px solid #262626; border-radius: 14px;
        padding: .8rem 1rem; }
    </style>
    """,
    unsafe_allow_html=True,
)

PAGES = ["Home", "Analyzer", "Repurposer", "History",
         "Parasite Center", "Sign In"]


def go(page):
    st.session_state["page"] = page
    st.rerun()


def card(number, title, text):
    st.markdown(
        f'<div class="card"><div class="num">{number}</div>'
        f"<h4>{title}</h4><p>{text}</p></div>",
        unsafe_allow_html=True,
    )


def eyebrow(text):
    st.markdown(f'<div class="eyebrow">{text}</div>', unsafe_allow_html=True)


# ------------------------------------------------------------------ state
for key, default in [
    ("page", "Home"),
    ("user", None),
    ("history", []),
    ("result", None),
    ("sample_keyword", ""),
    ("sample_article", ""),
]:
    if key not in st.session_state:
        st.session_state[key] = default

# ------------------------------------------------------------------ sidebar
with st.sidebar:
    st.markdown("### 🚀 Content Optimizer")
    st.caption("Parasite SEO Repurposer")
    if st.session_state["user"]:
        st.success(f"Signed in as {st.session_state['user']}")
    for page in PAGES:
        label = ("Sign Out" if page == "Sign In"
                 and st.session_state["user"] else page)
        if st.button(label, key=f"nav_{page}", use_container_width=True):
            if label == "Sign Out":
                st.session_state["user"] = None
                go("Home")
            else:
                go(page)
    st.divider()
    st.caption("One article → 7 platform-ready posts, ranked by where "
               "it will actually rank. No paid APIs.")

page = st.session_state["page"]

# ================================================================== HOME
if page == "Home":
    eyebrow("Parasite SEO Content Repurposer")
    st.markdown('<div class="hero">Rank where Google<br>already trusts.</div>',
                unsafe_allow_html=True)
    st.markdown(
        '<div class="sub">A new website takes months to rank. A post on '
        "Reddit, Medium or Quora can rank in days, because Google already "
        "trusts those domains. Paste one article and get 7 platform-ready "
        "posts, a full-length optimized article, and a ranked publishing "
        "plan.</div>", unsafe_allow_html=True)
    st.write("")
    c1, c2, c3 = st.columns([1, 1, 2])
    with c1:
        if st.button("Analyze my content →", type="primary",
                     use_container_width=True):
            go("Analyzer")
    with c2:
        if st.button("How it works", use_container_width=True):
            go("Parasite Center")

    st.write("")
    st.write("")
    eyebrow("From article to decision in seconds")
    cols = st.columns(5)
    steps = [
        ("01", "Paste", "Keyword + your original article."),
        ("02", "Score", "SEO scorecard: density, readability, structure."),
        ("03", "Check live", "Optional live search + gap words."),
        ("04", "Repurpose", "7 posts, each in that platform's format."),
        ("05", "Publish first", "Parasite Score tells you where to start."),
    ]
    for col, (num, title, text) in zip(cols, steps):
        with col:
            card(num, title, text)

    st.write("")
    cols = st.columns(3)
    features = [
        ("Analyze", "Keyword density, Flesch readability, supporting "
                    "keywords and a score out of 100 — calculated locally, "
                    "no API key."),
        ("Repurpose", "LinkedIn, Instagram, Facebook, Reddit, Medium, "
                      "Quora and an X thread, plus a full-length optimized "
                      "article that keeps every sentence you wrote."),
        ("Publish smarter", "Platforms ranked by intent match, ranking "
                            "power and indexing speed, with a tip for each "
                            "one."),
    ]
    for col, (title, text) in zip(cols, features):
        with col:
            card("FEATURE", title, text)

    st.write("")
    st.info("We never invent discount codes, prices or statistics. Only "
            "codes and discounts actually in your article are used.")

# ================================================================== SIGN IN
elif page == "Sign In":
    _, mid, _ = st.columns([1, 1.2, 1])
    with mid:
        eyebrow("Content Optimizer")
        st.markdown("## Welcome back")
        st.caption("Sign in to access your analysis history and reports. "
                   "Demo sign-in — no password is stored or sent anywhere.")
        email = st.text_input("Email Address",
                              placeholder="you@example.com")
        password = st.text_input("Password", type="password",
                                 placeholder="••••••••")
        c1, c2 = st.columns(2)
        with c1:
            st.checkbox("Remember me")
        with c2:
            st.caption("Forgot password?")
        if st.button("Sign In →", type="primary", use_container_width=True):
            if "@" in email and password:
                name = email.split("@")[0].replace(".", " ").title()
                st.session_state["user"] = name
                go("Home")
            else:
                st.error("Enter an email and a password to continue "
                         "(demo sign-in, any password works).")
        st.divider()
        st.caption("or continue with")
        c1, c2 = st.columns(2)
        with c1:
            if st.button("Google", use_container_width=True):
                st.session_state["user"] = "Anurag Mishra"
                go("Home")
        with c2:
            if st.button("GitHub", use_container_width=True):
                st.session_state["user"] = "Anurag Mishra"
                go("Home")
        st.caption("Don't have an account? Use the demo sign-in above — "
                   "it creates a local session only.")

# ================================================================== ANALYZER
elif page == "Analyzer":
    eyebrow("SEO Analysis")
    st.markdown("## Secure Analyzer")
    st.markdown('<div class="sub">Paste a keyword and your article. '
                "Get a scorecard, a live search check, and a ranked "
                "publishing plan.</div>", unsafe_allow_html=True)
    st.write("")

    col1, col2 = st.columns([2, 1])
    with col1:
        keyword = st.text_input(
            "Target keyword", value=st.session_state["sample_keyword"],
            placeholder="e.g. Amino Club Promo Code")
        article = st.text_area(
            "Paste your original article",
            value=st.session_state["sample_article"], height=220,
            placeholder="Paste the full article here — at least a few sentences…")
    with col2:
        intent = st.selectbox("What kind of content is this?",
                              options=list(INTENT_LABELS.keys()),
                              format_func=lambda k: INTENT_LABELS[k])
        link = st.text_input("Link to your article / offer (optional)",
                             placeholder="https://…")
        live_check = st.checkbox(
            "Check live search results (optional)", value=True,
            help="Tries a free DuckDuckGo search. If it fails, the app "
                 "uses offline mode — nothing breaks.")
        if st.button("Load Amino Club sample article",
                     use_container_width=True):
            with open("sample_article.txt", encoding="utf-8") as f:
                st.session_state["sample_article"] = f.read()
            st.session_state["sample_keyword"] = "Amino Club Promo Code"
            st.rerun()

    if st.button("🚀 Analyze and repurpose", type="primary"):
        if not keyword.strip() or len(article.strip()) < 100:
            st.error("Please enter a target keyword and an article of at "
                     "least 100 characters.")
            st.stop()

        seo = seo_score(article, keyword)
        ranking = parasite_ranking(intent)
        outputs = generate_all(article, keyword, intent, link=link)
        optimized = generate_optimized_article(article, keyword, intent,
                                               link=link)
        supporting = extract_keywords(article, keyword)
        codes, percents = extract_codes(article)

        live = {"source": "offline", "results": [], "parasite_count": 0,
                "error": "Live check was off."}
        gap_words = []
        if live_check:
            serpapi_key = os.environ.get("SERPAPI_KEY")
            try:
                serpapi_key = serpapi_key or st.secrets.get("SERPAPI_KEY")
            except Exception:
                pass
            with st.spinner("Checking live search results…"):
                live = fetch_live_serp(keyword, max_results=8,
                                       serpapi_key=serpapi_key)
            if not live["error"]:
                gap_words = live_gap_keywords(article, keyword,
                                              live["results"])
                optimized = generate_optimized_article(
                    article, keyword, intent, link=link,
                    gap_words=gap_words)

        result = {
            "keyword": keyword, "article": article, "intent": intent,
            "link": link, "seo": seo, "ranking": ranking,
            "outputs": outputs, "optimized": optimized,
            "supporting": supporting, "codes": codes,
            "percents": percents, "live": live, "gap_words": gap_words,
            "when": datetime.now().strftime("%d %b %Y, %I:%M %p"),
        }
        st.session_state["result"] = result
        st.session_state["history"].insert(0, {
            "when": result["when"], "keyword": keyword,
            "intent": INTENT_LABELS[intent], "seo_score": seo["score"],
            "words_in": optimized["input_word_count"],
            "words_out": optimized["word_count"],
        })
        st.rerun()

    # Results stay visible after the rerun, from session state.
    r = st.session_state["result"]
    if r:
        seo, ranking = r["seo"], r["ranking"]
        st.write("")
        eyebrow("1 · SEO Scorecard")
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("SEO score", f"{seo['score']}/100")
        c2.metric("Words", seo["word_count"])
        c3.metric("Keyword density", f"{seo['density']}%")
        c4.metric("Readability (Flesch)", seo["readability"])
        st.progress(seo["score"] / 100,
                    text=f"SEO score {seo['score']} out of 100")
        for label, msg, level in seo["checks"]:
            icon = {"good": "✅", "ok": "⚠️", "warn": "❌"}.get(level, "•")
            st.write(f"{icon} **{label}:** {msg}")
        st.write("**Supporting keywords:**",
                 ", ".join(r["supporting"]) if r["supporting"] else "—")
        if r["codes"]:
            st.write("**Codes found in your article:**", ", ".join(r["codes"]))
        if r["percents"]:
            st.write("**Discounts found:**", ", ".join(r["percents"]))

        st.write("")
        eyebrow("2 · Live Search Check")
        live = r["live"]
        if live["error"]:
            st.warning(f"Live check unavailable: {live['error']} "
                       "Offline mode — everything else still works.")
        else:
            st.write(f"Live results via **{live['source']}** — "
                     f"{len(live['results'])} results, "
                     f"**{live['parasite_count']}** already on parasite "
                     "platforms. A low number means a bigger opportunity.")
            for res in live["results"]:
                st.write(f"- [{res['title']}]({res['url']})")
            if r["gap_words"]:
                st.write("**Gap words in live titles:**",
                         ", ".join(r["gap_words"]))

        st.write("")
        eyebrow("3 · Where to Publish First")
        for i, p in enumerate(ranking, 1):
            st.progress(p["parasite_score"] / 100,
                        text=f"{i}. {p['name']} — "
                             f"{p['parasite_score']}/100 (DA ~{p['da']})")
            with st.expander(f"Why {p['name']}?"):
                st.write(f"**Why:** {p['why']}")
                st.write(f"**Indexing:** {p['indexing']} | "
                         f"**Links:** {p['link']}")
                st.write(f"**Difficulty:** {p['difficulty']}")
                st.write(f"**Tip:** {p['tip']}")

        st.write("")
        if st.button("View repurposed posts →", type="primary"):
            go("Repurposer")

# ================================================================== REPURPOSER
elif page == "Repurposer":
    eyebrow("Platform Posts")
    st.markdown("## Your 7 platform-ready posts")
    r = st.session_state["result"]
    if not r:
        st.markdown(
            '<div class="empty"><h4>No analysis yet</h4>'
            "<p>Analyze an article first, then your 7 platform posts "
            "and full optimized article will appear here.</p></div>",
            unsafe_allow_html=True)
        st.write("")
        if st.button("Go to Analyzer →", type="primary"):
            go("Analyzer")
    else:
        st.caption(f"Keyword: {r['keyword']} · {r['when']}")
        outputs = r["outputs"]
        keys_in_order = [p["key"] for p in PLATFORMS if p["key"] in outputs]
        tabs = st.tabs([outputs[k]["platform"] for k in keys_in_order])
        for tab, key in zip(tabs, keys_in_order):
            o = outputs[key]
            with tab:
                st.caption(f"{o['char_count']} characters "
                           f"(limit ~{o['limit']:,})")
                st.code(o["body"], language="markdown")
                st.download_button(
                    f"Download {o['platform']} version", data=o["body"],
                    file_name=f"{key}_{r['keyword'].lower().replace(' ', '_')}.md",
                    mime="text/markdown", key=f"dl_{key}")

        optimized = r["optimized"]
        st.write("")
        eyebrow("Optimized Article — Full Length, No API")
        st.write(f"Input **{optimized['input_word_count']} words** → "
                 f"optimized **{optimized['word_count']} words**, "
                 f"{optimized['sections']} sections. Every sentence you "
                 "wrote is kept, reorganized with a title, intro, "
                 "takeaways, FAQ and conclusion.")
        st.markdown(optimized["body"])
        st.download_button(
            "⬇️ Download optimized article (.md)", data=optimized["body"],
            file_name=f"optimized_{r['keyword'].lower().replace(' ', '_')}.md",
            mime="text/markdown", key="dl_optimized")

        st.write("")
        eyebrow("Download Everything")
        md = combined_markdown(
            r["article"], r["keyword"], r["intent"], r["link"], r["seo"],
            r["ranking"], outputs, live=r["live"],
            gap_words=r["gap_words"], optimized=optimized)
        st.download_button("⬇️ Download all posts + scorecard (.md)",
                           data=md, file_name="parasite_seo_repurposed.md",
                           mime="text/markdown")
        st.success("Publish in the ranked order, one platform per day, "
                   "and track which one brings clicks.")

# ================================================================== HISTORY
elif page == "History":
    eyebrow("Analysis History")
    st.markdown("## History")
    history = st.session_state["history"]
    search = st.text_input("Search history", placeholder="Search by keyword…")
    shown = [h for h in history
             if search.lower() in h["keyword"].lower()] if search else history

    c1, c2 = st.columns(2)
    with c1:
        if history:
            buf = io.StringIO()
            writer = csv.DictWriter(
                buf, fieldnames=["when", "keyword", "intent", "seo_score",
                                 "words_in", "words_out"])
            writer.writeheader()
            writer.writerows(history)
            st.download_button("Export CSV", data=buf.getvalue(),
                               file_name="content_optimizer_history.csv",
                               mime="text/csv", use_container_width=True)
    with c2:
        if history and st.button("Clear History", use_container_width=True):
            st.session_state["history"] = []
            st.rerun()

    st.write("")
    if not shown:
        st.markdown(
            '<div class="empty"><h4>No analyses yet</h4>'
            "<p>Your analyzed articles will appear here, with their SEO "
            "score and word counts.</p></div>", unsafe_allow_html=True)
        st.write("")
        if st.button("Analyze an article →", type="primary"):
            go("Analyzer")
    else:
        for h in shown:
            card(h["when"],
                 f"{h['keyword']} — SEO {h['seo_score']}/100",
                 f"{h['intent']} · {h['words_in']} words in → "
                 f"{h['words_out']} words optimized")
            st.write("")

# ================================================================== PARASITE CENTER
elif page == "Parasite Center":
    eyebrow("Parasite SEO Guide")
    st.markdown("## Parasite Center")
    st.markdown(
        '<div class="sub">Publishing on a high-authority domain so your '
        "content benefits from their trust with Google, instead of waiting "
        "months for a new site to earn it.</div>", unsafe_allow_html=True)
    st.write("")

    cols = st.columns(3)
    tiers = [
        ("🟢 Publish first", "Reddit, Medium, Quora — fast indexing and "
                             "strong Google ranking for question, review "
                             "and coupon searches."),
        ("🟡 Publish next", "X and LinkedIn — very fast reach, best for "
                            "professional and trending topics."),
        ("🔴 Reach, not ranking", "Facebook and Instagram — weak for "
                                  "Google ranking, strong for clicks from "
                                  "groups, hashtags and Explore."),
    ]
    for col, (title, text) in zip(cols, tiers):
        with col:
            card("PLATFORM TIER", title, text)

    st.write("")
    eyebrow("Every Platform, Ranked")
    cols = st.columns(3)
    for i, p in enumerate(PLATFORMS):
        with cols[i % 3]:
            card(f"DA ~{p['da']} · {p['indexing']}", p["name"],
                 f"{p['why']} Tip: {p['tip']}")
            st.write("")

    eyebrow("Frequently Asked Questions")
    faqs = [
        ("What is Parasite SEO, in one line?",
         "Ranking on a domain Google already trusts, instead of waiting "
         "months for your own new site to rank."),
        ("Why not just use an AI API to rewrite?",
         "Free APIs fail under load — that is what happened with the "
         "first version of this project. This version is deterministic: "
         "same input, same output, no key, so the demo cannot fail."),
        ("Does it invent codes or prices?",
         "No. Codes and discounts are only mentioned if they are "
         "actually in your article."),
        ("What are the limitations?",
         "DA values are widely-quoted estimates, not a live lookup. "
         "Live gap words come from titles and snippets only. The outputs "
         "are drafts — adjust the hook and follow each community's rules "
         "before posting."),
    ]
    for q, a in faqs:
        with st.expander(q):
            st.write(a)

st.divider()
st.caption("Content Optimizer — Parasite SEO Repurposer · "
           "One article, seven platforms, ranked by where it will rank.")
