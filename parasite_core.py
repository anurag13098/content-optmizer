"""
Parasite SEO Repurposer — core logic.
Pure Python, no external APIs, no paid keys, no LLM calls.
Everything here is deterministic: same input -> same output,
so it always works in a live demo.

Idea in one line:
  A new website takes months to rank on Google.
  A post on Medium / LinkedIn / Reddit / Quora can rank in days,
  because Google already trusts those domains (Parasite SEO).
  This tool turns ONE article into platform-ready posts for those
  domains, and tells you where to publish first.
"""

import re
import math
from collections import Counter

# ---------------------------------------------------------------- stopwords
STOPWORDS = set("""
a an the and or but if then else for of to in on at by with from as is are was were
be been being have has had do does did will would shall should can could may might
must i you he she it we they this that these those there here what when where who
whom which why how all any both each few more most other some such no nor not only
own same so than too very just also into over under again further once about after
before between through during against within without per via upon your our their his
her its my me him us them get got make made take find use used using one two first
new best top get check out also can will just really very much many more
""".split())

# ---------------------------------------------------------------- platforms
# DA values are *indicative, widely-quoted* domain-authority estimates,
# not live measurements. They are used only to rank platforms, never
# presented as a live DA lookup.
PLATFORMS = [
    {
        "name": "Reddit", "key": "reddit", "da": 91, "ranking_power": 10,
        "indexing": "Very fast — hours to 1 day",
        "link": "Mixed — mostly nofollow, some dofollow in posts",
        "best_for": ["coupon", "review", "howto", "general"],
        "difficulty": "Medium — strict subreddit rules, no spammy tone",
        "why": "Google often shows Reddit threads in top results for "
               "'best / working / review' queries. Best for honest, "
               "value-first posts.",
        "tip": "Post in the right subreddit, lead with value, "
               "put the link only at the end.",
    },
    {
        "name": "Medium", "key": "medium", "da": 94, "ranking_power": 9,
        "indexing": "Fast — 1 day",
        "link": "Nofollow links, but strong ranking power",
        "best_for": ["review", "howto", "general", "coupon"],
        "difficulty": "Low — clean editor, SEO-friendly URLs",
        "why": "Medium articles rank for long-tail keywords quickly "
               "and look professional on a resume / portfolio.",
        "tip": "Use the keyword in the title and first 100 words.",
    },
    {
        "name": "Quora", "key": "quora", "da": 92, "ranking_power": 8,
        "indexing": "Fast — 1 day",
        "link": "Nofollow, but high click-through for questions",
        "best_for": ["howto", "review", "coupon", "general"],
        "difficulty": "Low — answer a real question, don't sell",
        "why": "Quora answers rank for question keywords "
               "('Is there a working...?', 'How to...?').",
        "tip": "Answer the question first, mention the offer last.",
    },
    {
        "name": "LinkedIn", "key": "linkedin", "da": 98, "ranking_power": 5,
        "indexing": "Medium — 1-3 days, strong for B2B / professional topics",
        "link": "Nofollow, but huge reach in-feed",
        "best_for": ["review", "howto", "general"],
        "difficulty": "Low — best for professional / explainer angle",
        "why": "Best reach for professional audiences and for showing "
               "your own expertise, not just for Google ranking.",
        "tip": "Hook in the first 2 lines — LinkedIn cuts off the rest.",
    },
    {
        "name": "Facebook", "key": "facebook", "da": 96, "ranking_power": 2,
        "indexing": "Slow for Google, fast for in-app discovery",
        "link": "Nofollow",
        "best_for": ["coupon", "general", "review"],
        "difficulty": "Low — best for groups / deals communities",
        "why": "Weak for Google ranking, strong for deal / coupon "
               "groups where people actually click and buy.",
        "tip": "Ask a question at the end to get comments.",
    },
    {
        "name": "Instagram", "key": "instagram", "da": 93, "ranking_power": 2,
        "indexing": "Slow for Google, strong for discovery / reels",
        "link": "No clickable link in caption — 'link in bio'",
        "best_for": ["coupon", "review", "general"],
        "difficulty": "Low — visual-first, caption is secondary",
        "why": "Does not rank on Google like the others, but drives "
               "clicks from hashtags / Explore for deals and products.",
        "tip": "Keep the caption skimmable, hashtags at the end.",
    },
    {
        "name": "X (Twitter)", "key": "x", "da": 94, "ranking_power": 6,
        "indexing": "Very fast — minutes to hours",
        "link": "Nofollow",
        "best_for": ["coupon", "general", "howto"],
        "difficulty": "Low — thread format forces clarity",
        "why": "Fastest indexing of all, and X posts now appear in "
               "Google results for trending / deal keywords.",
        "tip": "One idea per tweet, hook in tweet 1.",
    },
]

INTENT_LABELS = {
    "coupon": "Coupon / Deal",
    "review": "Review / Comparison",
    "howto": "How-to / Guide",
    "general": "General Article",
}

SUBREDDIT_BY_INTENT = {
    "coupon": "r/coupons, r/deals, r/frugalmalefashion (only if relevant)",
    "review": "r/reviews, or the product's own subreddit",
    "howto": "the topic's main subreddit, e.g. r/learnprogramming",
    "general": "the topic's main subreddit",
}

# ---------------------------------------------------------------- text utils

def split_sentences(text):
    text = re.sub(r"\s+", " ", text or "").strip()
    if not text:
        return []
    parts = re.split(r"(?<=[.!?])\s+", text)
    return [p.strip() for p in parts if p.strip()]


def words(text):
    return re.findall(r"[a-zA-Z][a-zA-Z\-']*", (text or "").lower())


def count_syllables(word):
    word = word.lower().strip()
    if not word:
        return 0
    vowels = "aeiouy"
    count = 0
    prev_vowel = False
    for ch in word:
        is_vowel = ch in vowels
        if is_vowel and not prev_vowel:
            count += 1
        prev_vowel = is_vowel
    if word.endswith("e"):
        count -= 1
    return max(1, count)


def flesch_reading_ease(text):
    sents = split_sentences(text)
    w = words(text)
    if not sents or not w:
        return 0.0
    syllables = sum(count_syllables(x) for x in w)
    return round(206.835 - 1.015 * (len(w) / len(sents))
                 - 84.6 * (syllables / len(w)), 1)


def extract_codes(text):
    """Codes / percentages actually present in the article. Never invent."""
    codes = sorted(set(re.findall(r"\b[A-Z0-9]{4,20}\b", text or "")))
    # drop common shouting words that are not codes
    codes = [c for c in codes if c not in
             {"FREE", "SALE", "CODE", "OFFER", "DEAL", "CLICK", "LIMITED"}]
    percents = sorted(set(re.findall(r"\b\d{1,3}\s?%", text or "")))
    return codes[:5], percents[:5]


def extract_keywords(text, keyword, top_n=8):
    """Most frequent meaningful words + bigrams, excluding the target."""
    w = [x for x in words(text) if x not in STOPWORDS and len(x) > 2]
    target_words = set(words(keyword))
    unigrams = Counter(x for x in w if x not in target_words)
    # bigrams, e.g. 'discount code', 'coupon offers'
    bigrams = Counter()
    for a, b in zip(w, w[1:]):
        if a not in target_words and b not in target_words:
            bigrams[f"{a} {b}"] += 1
    # prefer bigrams that repeat, then top unigrams
    out = []
    for phrase, _ in bigrams.most_common(10):
        if _ >= 2 and phrase not in out:
            out.append(phrase)
    for word_, _ in unigrams.most_common(12):
        if word_ not in out:
            out.append(word_)
    return out[:top_n]


def key_sentences(text, keyword, supporting, n=3):
    """Sentences that contain the most supporting keywords — the meat."""
    sents = split_sentences(text)
    if not sents:
        return []
    scored = []
    for s in sents:
        low = s.lower()
        score = sum(1 for k in supporting if k in low)
        score += 2 if keyword.lower() in low else 0
        scored.append((score, len(s), s))
    scored.sort(key=lambda x: (-x[0], x[1]))
    # keep order of appearance for readability
    chosen = [s for _, _, s in scored[:n]]
    order = {s: i for i, s in enumerate(sents)}
    return sorted(chosen, key=lambda s: order.get(s, 0))


def hashtags(keyword, supporting, n=6):
    tags = []
    base = re.sub(r"[^a-zA-Z0-9 ]", "", keyword or "").strip()
    if base:
        tags.append("#" + base.title().replace(" ", ""))
        for w in base.split():
            if len(w) > 2:
                tags.append("#" + w.capitalize())
    for k in supporting[:6]:
        tag = "#" + k.title().replace(" ", "")
        if tag not in tags and len(tag) <= 20:
            tags.append(tag)
    return tags[:n]


# ---------------------------------------------------------------- SEO score

def seo_score(article, keyword):
    w = words(article)
    word_count = len(w)
    kw = (keyword or "").lower().strip()
    kw_count = article.lower().count(kw) if kw else 0
    density = round(100 * kw_count / max(1, word_count), 2) if word_count else 0
    ease = flesch_reading_ease(article)
    sents = split_sentences(article)

    checks = []
    score = 0

    # word count — 300+ is a real article, under 100 is thin
    if word_count >= 500:
        score += 25; checks.append(("Word count", f"{word_count} words — good length", "good"))
    elif word_count >= 300:
        score += 20; checks.append(("Word count", f"{word_count} words — okay, aim for 500+", "ok"))
    elif word_count >= 100:
        score += 10; checks.append(("Word count", f"{word_count} words — thin, add detail", "warn"))
    else:
        checks.append(("Word count", f"{word_count} words — too short to rank", "warn"))

    # keyword density — 1-2% is the healthy range
    if 0.5 <= density <= 2.5:
        score += 25; checks.append(("Keyword density", f"{density}% for '{keyword}' — healthy (aim 1-2%)", "good"))
    elif density > 2.5:
        score += 10; checks.append(("Keyword density", f"{density}% — too high, looks like stuffing", "warn"))
    elif density > 0:
        score += 15; checks.append(("Keyword density", f"{density}% — low, use the keyword a few more times naturally", "ok"))
    else:
        checks.append(("Keyword density", "Keyword not found in the article", "warn"))

    # readability
    if ease >= 60:
        score += 25; checks.append(("Readability", f"Flesch {ease} — easy to read", "good"))
    elif ease >= 30:
        score += 18; checks.append(("Readability", f"Flesch {ease} — fairly difficult, shorten sentences", "ok"))
    else:
        score += 8; checks.append(("Readability", f"Flesch {ease} — hard to read, shorten sentences", "warn"))

    # structure — headings / lists in the pasted text are a proxy
    has_list = bool(re.search(r"(^|\n)\s*[-•*]\s|\n\d+\.\s", article))
    if len(sents) >= 8:
        score += 15; checks.append(("Structure", f"{len(sents)} sentences — enough to split into sections", "good"))
    elif has_list:
        score += 15; checks.append(("Structure", "Has a list — good for skimming", "good"))
    else:
        score += 5; checks.append(("Structure", f"Only {len(sents)} sentences — add subheadings / a list", "warn"))

    # title length — the keyword itself as a working title
    title_len = len(keyword or "")
    if 30 <= title_len <= 60:
        score += 10; checks.append(("Title / keyword length", f"{title_len} chars — good title length", "good"))
    else:
        score += 5; checks.append(("Title / keyword length", f"{title_len} chars — aim for 30-60 chars for a title", "ok"))

    return {
        "score": min(100, score),
        "word_count": word_count,
        "keyword_count": kw_count,
        "density": density,
        "readability": ease,
        "sentence_count": len(sents),
        "checks": checks,
    }


# ---------------------------------------------------------------- parasite rank

def parasite_ranking(intent):
    ranked = []
    for p in PLATFORMS:
        score = 50
        score += 25 if intent in p["best_for"] else 0
        score += p.get("ranking_power", 5)  # Google-ranking power, not just DA
        if "Very fast" in p["indexing"]:
            score += 8
        elif "Fast" in p["indexing"]:
            score += 5
        if p["difficulty"].startswith("Low"):
            score += 5
        elif p["difficulty"].startswith("Medium"):
            score += 2
        ranked.append({**p, "parasite_score": min(100, score)})
    ranked.sort(key=lambda x: -x["parasite_score"])
    return ranked


import html as _html
import json as _json
import urllib.parse as _urlparse
import urllib.request as _urlreq

PARASITE_DOMAINS = ("medium.com", "reddit.com", "quora.com",
                    "linkedin.com", "facebook.com", "instagram.com",
                    "x.com", "twitter.com", "substack.com", "tumblr.com")


def _clean_html(text):
    text = re.sub(r"<[^>]+>", " ", text or "")
    return re.sub(r"\s+", " ", _html.unescape(text)).strip()


def _unwrap_ddg_link(href):
    """DuckDuckGo wraps real URLs as /l/?uddg=<encoded url>."""
    href = (href or "").strip()
    if "uddg=" in href:
        try:
            q = _urlparse.parse_qs(_urlparse.urlparse(href).query)
            if q.get("uddg"):
                return _urlparse.unquote(q["uddg"][0])
        except Exception:
            pass
    if href.startswith("//"):
        return "https:" + href
    return href


def _parse_ddg_lite(page):
    results = []
    # Anchor order varies: href may come before class, so find every
    # <a ...>...</a> and keep only the ones with class='result-link'.
    anchors = re.findall(r"<a\b([^>]*)>(.*?)</a>", page, re.S)
    snippets = re.findall(
        r"class=['\"]result-snippet['\"]>(.*?)</td>", page, re.S)
    kept = []
    for attrs, title in anchors:
        if "result-link" not in attrs:
            continue
        m = re.search(r"href=['\"]([^'\"]+)['\"]", attrs)
        if not m:
            continue
        kept.append((m.group(1), title))
    for i, (href, title) in enumerate(kept):
        url = _unwrap_ddg_link(href)
        if not url.startswith("http"):
            continue
        snippet = _clean_html(snippets[i]) if i < len(snippets) else ""
        results.append({"title": _clean_html(title),
                        "url": url, "snippet": snippet})
    return results


def _parse_ddg_html(page):
    results = []
    anchors = re.findall(r"<a\b([^>]*)>(.*?)</a>", page, re.S)
    snippets = re.findall(
        r'class="result__snippet"[^>]*>(.*?)</a>', page, re.S)
    kept = []
    for attrs, title in anchors:
        if "result__a" not in attrs:
            continue
        m = re.search(r'href="([^"]+)"', attrs)
        if not m:
            continue
        kept.append((m.group(1), title))
    for i, (href, title) in enumerate(kept):
        url = _unwrap_ddg_link(href)
        if not url.startswith("http"):
            continue
        snippet = _clean_html(snippets[i]) if i < len(snippets) else ""
        results.append({"title": _clean_html(title),
                        "url": url, "snippet": snippet})
    return results


def _fetch_url(url, timeout=8):
    req = _urlreq.Request(url, headers={
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                      "AppleWebKit/537.36 (KHTML, like Gecko) "
                      "Chrome/120.0 Safari/537.36"})
    with _urlreq.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "ignore")


def fetch_live_serp(keyword, max_results=8, timeout=8, serpapi_key=None):
    """
    Optional live SERP check. Never raises — on any failure it returns
    source='offline' with an error message, and the caller must fall back
    to the offline repurposer (which still works fully).

    Order: SerpAPI (only if a key is supplied) -> DuckDuckGo Lite
    -> DuckDuckGo HTML. No key is required for the DuckDuckGo path.
    Returns: {source, results, parasite_count, error}
    """
    keyword = (keyword or "").strip()
    if not keyword:
        return {"source": "offline", "results": [],
                "parasite_count": 0, "error": "No keyword given."}

    # 1) SerpAPI, only if the user actually has a key
    if serpapi_key:
        try:
            url = ("https://serpapi.com/search.json?q="
                   + _urlparse.quote_plus(keyword)
                   + "&num=" + str(max_results)
                   + "&api_key=" + _urlparse.quote_plus(serpapi_key))
            data = _json.loads(_fetch_url(url, timeout=timeout))
            organic = data.get("organic_results") or []
            results = [{"title": o.get("title", ""),
                        "url": o.get("link", ""),
                        "snippet": o.get("snippet", "")}
                       for o in organic[:max_results]
                       if o.get("link")]
            if results:
                return _serp_result("serpapi", results)
        except Exception as e:  # fall through to DuckDuckGo
            last_error = f"SerpAPI failed ({type(e).__name__}), tried DuckDuckGo."
        else:
            last_error = "SerpAPI returned no results, tried DuckDuckGo."
    else:
        last_error = ""

    # 2) DuckDuckGo Lite (most reliable, no key)
    # DuckDuckGo sometimes returns an empty page on the first hit
    # (throttling / A-B variant), so retry once before giving up.
    for base, parser in [
            ("https://lite.duckduckgo.com/lite/?q=", _parse_ddg_lite),
            ("https://html.duckduckgo.com/html/?q=", _parse_ddg_html)]:
        for attempt in range(2):
            try:
                page = _fetch_url(base + _urlparse.quote_plus(keyword),
                                  timeout=timeout)
                results = parser(page)[:max_results]
                if results:
                    return _serp_result("duckduckgo", results)
            except Exception as e:
                last_error = f"Live search unavailable ({type(e).__name__})."
            import time as _time
            _time.sleep(1)

    return {"source": "offline", "results": [], "parasite_count": 0,
            "error": (last_error or
                      "Live search returned no results — using offline mode.")}


def _serp_result(source, results):
    parasite = sum(1 for r in results
                   if any(d in (r.get("url") or "").lower()
                          for d in PARASITE_DOMAINS))
    return {"source": source, "results": results,
            "parasite_count": parasite, "error": None}


def live_gap_keywords(article, keyword, live_results, top_n=10):
    """
    Words / phrases that appear in live result titles + snippets
    but NOT in the user's article. These are the content gaps —
    without fetching (and paying for) full competitor pages.
    Titles/snippets only, so this is a hint, not a full-page analysis.
    """
    if not live_results:
        return []
    text = " ".join((r.get("title", "") + " " + r.get("snippet", ""))
                    for r in live_results)
    article_low = (article or "").lower()
    target = set(words(keyword))
    # Generic words that appear in almost every coupon title — not gaps.
    generic = {"order", "right", "now", "try", "get", "use", "save",
               "free", "shipping", "off", "discount", "coupon", "codes",
               "working", "best", "top", "new", "today", "check",
               "checkout", "site", "official", "website", "apply",
               "enter", "field", "eligible", "active", "available",
               "huge", "savings", "december", "dec", "january", "2026",
               "2025", "one", "per", "enjoy", "treat", "yourself"}
    freq = Counter(w for w in words(text)
                   if w not in STOPWORDS and w not in generic
                   and len(w) > 2
                   and w not in target and w not in article_low)
    # Only words that repeat across live results — a one-off is noise.
    return [w for w, c in freq.most_common(top_n) if c >= 2]


# ---------------------------------------------------------------- generators

def _clean(text):
    return re.sub(r"\s+", " ", text or "").strip()


def _truncate(text, limit):
    text = _clean(text)
    if len(text) <= limit:
        return text
    return text[: limit - 3].rsplit(" ", 1)[0] + "..."


def generate_all(article, keyword, intent, link=""):
    """Return dict: platform key -> {title, body, char_count, limit}."""
    keyword = (keyword or "").strip()
    article = (article or "").strip()
    link = (link or "").strip()
    supporting = extract_keywords(article, keyword)
    points = key_sentences(article, keyword, supporting, n=3)
    tags = hashtags(keyword, supporting)
    tag_str = " ".join(tags)
    codes, percents = extract_codes(article)

    # The honest offer line — only what the article actually says.
    if codes:
        offer_line = f"Code mentioned in the article: {', '.join(codes)}."
    elif percents:
        offer_line = f"Discount mentioned in the article: {', '.join(percents)} off."
    else:
        offer_line = ("No specific code or discount is claimed here — "
                      "check the official site for the current offer.")

    hook = points[0] if points else f"Here's what you need to know about {keyword}."
    bullets = "\n".join(f"• {p}" for p in points) if points else f"• {hook}"
    cta = f"Full details: {link}" if link else "Full details in the article linked in the comments."
    intent_label = INTENT_LABELS.get(intent, "General Article")

    out = {}

    # LinkedIn
    body = (
        f"{hook}\n\n"
        f"Most articles on {keyword} miss the point. Here's the short version:\n\n"
        f"{bullets}\n\n"
        f"{offer_line}\n\n"
        f"I wrote this up because I kept seeing the same questions about {keyword} — "
        f"what works, what doesn't, and where to check first.\n\n"
        f"{cta}\n\n{tag_str}"
    )
    out["linkedin"] = {"title": "LinkedIn Post", "body": body, "limit": 3000}

    # Instagram
    body = (
        f"{hook}\n\n"
        f"{bullets}\n\n"
        f"✨ {offer_line}\n"
        f"🔗 {cta}\n\n"
        f"{tag_str}"
    )
    out["instagram"] = {"title": "Instagram Caption", "body": _truncate(body, 2200), "limit": 2200}

    # Facebook
    body = (
        f"{hook}\n\n"
        f"{bullets}\n\n"
        f"{offer_line}\n\n"
        f"{cta}\n\n"
        f"Has anyone here tried {keyword} recently? What worked for you?"
    )
    out["facebook"] = {"title": "Facebook Post", "body": body, "limit": 5000}

    # Reddit — value first, no sales tone
    sub = SUBREDDIT_BY_INTENT.get(intent, "the topic's main subreddit")
    body = (
        f"Title: {keyword} — what actually works (from checking the details)\n\n"
        f"{hook}\n\n"
        f"{bullets}\n\n"
        f"{offer_line}\n\n"
        f"Posting this because I kept seeing the same question. "
        f"Suggested community: {sub}. Read the subreddit rules before posting, "
        f"and put the link at the end, not in the title.\n\n"
        f"{cta}"
    )
    out["reddit"] = {"title": "Reddit Post", "body": body, "limit": 40000}

    # Medium
    body = (
        f"# {keyword}: What You Should Know Before You Use It\n\n"
        f"*{intent_label} — a short, practical guide.*\n\n"
        f"## The short version\n\n{hook}\n\n"
        f"## Key points\n\n{bullets}\n\n"
        f"## The offer\n\n{offer_line}\n\n"
        f"## Bottom line\n\n"
        f"If you're looking into {keyword}, check the official source first, "
        f"compare it with what others are saying, and don't trust a code "
        f"you haven't verified.\n\n{cta}"
    )
    out["medium"] = {"title": "Medium Article", "body": body, "limit": 100000}

    # Quora
    q = (f"Is there a working {keyword}?" if intent == "coupon"
         else f"What should I know about {keyword}?")
    body = (
        f"Question: {q}\n\n"
        f"Answer:\n\n{hook}\n\n{bullets}\n\n{offer_line}\n\n"
        f"So: don't rely on a random code from a comments section. "
        f"Check the official site, and use the points above as a checklist.\n\n{cta}"
    )
    out["quora"] = {"title": "Quora Answer", "body": body, "limit": 100000}

    # X — thread, 280 chars per tweet
    tweets = []
    tweets.append(f"{hook}")
    for p in points:
        tweets.append(p)
    tweets.append(f"{offer_line} {cta}")
    # enforce 280 chars per tweet
    fixed = []
    for t in tweets:
        t = _clean(t)
        if len(t) <= 280:
            fixed.append(t)
        else:
            # split long sentence at word boundary
            while len(t) > 280:
                cut = t[:277].rsplit(" ", 1)[0]
                fixed.append(cut)
                t = t[len(cut):].strip()
            if t:
                fixed.append(t)
    numbered = "\n\n".join(f"{i+1}/{len(fixed)} {t}" for i, t in enumerate(fixed))
    out["x"] = {"title": "X (Twitter) Thread", "body": numbered, "limit": 280}

    for k, v in out.items():
        v["char_count"] = len(v["body"])
        v["platform"] = next(p["name"] for p in PLATFORMS if p["key"] == k)
    return out


def generate_optimized_article(article, keyword, intent, link="",
                               gap_words=None):
    """
    Full-length optimized article, no API / no LLM.

    The old platform outputs were short by design — 3 key sentences
    turned into a post. This is different: it keeps (almost) every
    sentence from the input, reorders them into themed sections,
    and adds a title, intro, takeaways, FAQ and conclusion around
    them. So a 1000-word input gives a ~1000-word output, not a
    100-word summary.

    Nothing is invented: every body sentence comes from the input.
    Only the headings, takeaway labels and FAQ questions are new,
    and they are built from the keyword / supporting keywords.
    """
    keyword = (keyword or "").strip()
    article = (article or "").strip()
    link = (link or "").strip()
    sents = split_sentences(article)
    if not sents:
        return {"title": keyword, "body": "", "word_count": 0,
                "input_word_count": 0, "sections": 0}
    supporting = extract_keywords(article, keyword, top_n=8)
    points = key_sentences(article, keyword, supporting, n=3)
    codes, percents = extract_codes(article)
    intent_label = INTENT_LABELS.get(intent, "General Article")

    # Group every sentence under the first supporting keyword it
    # mentions, so no sentence is dropped and each section has a theme.
    # Sentences matching nothing go under "More details".
    groups = {}   # keyword -> [sentences]
    order = []
    for s in sents:
        low = s.lower()
        found = None
        for k in supporting:
            if k in low:
                found = k
                break
        if found is None:
            found = "__more__"
        if found not in groups:
            groups[found] = []
            order.append(found)
        groups[found].append(s)

    # Title: keyword first (good for SEO), under 60 chars if possible.
    title = keyword
    if len(title) < 60:
        suffix = {"coupon": " — What Works and Where to Check",
                  "review": " — An Honest Practical Review",
                  "howto": " — A Practical Step-by-Step Guide",
                  "general": " — What You Should Know"}.get(intent, "")
        if len(title + suffix) <= 65:
            title = title + suffix

    lines = [f"# {title}", "",
             f"*{intent_label} — optimized version of your original article.*",
             ""]

    # Intro: first sentence + what the article covers.
    lines += ["## Introduction", "",
              sents[0],
              "",
              f"This guide covers {keyword}: what it is, what to check "
              f"before you use it, and the points most people miss. "
              f"It is based on the original article below, reorganized "
              f"so the important points are easy to find.",
              ""]

    # Key takeaways (short — these repeat key sentences on purpose,
    # as a summary, the full text follows in the sections).
    if points:
        lines += ["## Key takeaways", ""]
        for p in points:
            lines.append(f"- {p}")
        lines.append("")

    # Themed sections, in the order the themes first appear.
    for key in order:
        heading = ("More details" if key == "__more__"
                   else key.title())
        # Make the heading carry the keyword once, in the first section.
        if key == order[0] and keyword.lower() not in heading.lower():
            heading = f"{keyword}: {heading}"
        lines += [f"## {heading}", ""]
        for s in groups[key]:
            lines.append(s)
            lines.append("")
        # If a live gap word belongs to this theme, flag it as a
        # point to cover — never invent the answer, just name the gap.
        if gap_words:
            missing = [g for g in gap_words if g in key]
            if missing:
                lines.append(f"> Note: readers also search for "
                             f"'{', '.join(missing)}' — check the official "
                             f"source for the current details before adding "
                             f"a claim about it.")
                lines.append("")

    # Offer / codes — only what the article actually said.
    lines += ["## The offer", ""]
    if codes:
        lines.append(f"Code mentioned in the original article: "
                     f"{', '.join(codes)}.")
    elif percents:
        lines.append(f"Discount mentioned in the original article: "
                     f"{', '.join(percents)} off.")
    else:
        lines.append("No specific code or discount is claimed in the "
                     "original article — check the official site for the "
                     "current offer, and do not trust a code you have "
                     "not verified.")
    lines.append("")

    # FAQ — questions built from the keyword/intent, answers are
    # the key sentences, not invented facts.
    lines += ["## Frequently asked questions", ""]
    if intent == "coupon":
        faqs = [(f"Is there a working {keyword}?",
                 points[0] if points else sents[0]),
                (f"Where should I check {keyword} first?",
                 "Check the official site first, then compare it with "
                 "what coupon sites claim."),
                (f"Why do some {keyword} codes not work?",
                 points[1] if len(points) > 1 else sents[-1])]
    elif intent == "howto":
        faqs = [(f"How do I start with {keyword}?",
                 points[0] if points else sents[0]),
                (f"What should I check before I use {keyword}?",
                 points[1] if len(points) > 1 else sents[-1]),
                (f"What do most people get wrong about {keyword}?",
                 "Skipping the terms and the official source — "
                 "that is where most mistakes come from.")]
    else:
        faqs = [(f"What should I know about {keyword}?",
                 points[0] if points else sents[0]),
                (f"Is {keyword} worth it?",
                 points[1] if len(points) > 1 else sents[-1]),
                (f"Where can I verify the details?",
                 "On the official site, and by comparing it with "
                 "independent sources.")]
    for q, a in faqs:
        lines.append(f"### {q}")
        lines.append("")
        lines.append(a)
        lines.append("")

    lines += ["## Bottom line", "",
              f"If you are looking into {keyword}, use the sections "
              f"above as a checklist: check the official source, "
              f"compare it with what others say, and do not trust a "
              f"claim you have not verified.",
              ""]
    if link:
        lines.append(f"Source link: {link}")
        lines.append("")

    body = "\n".join(lines)
    return {"title": title, "body": body,
            "word_count": len(words(body)),
            "input_word_count": len(words(article)),
            "sections": len(order)}


def combined_markdown(article, keyword, intent, link, seo, ranking, outputs,
                      live=None, gap_words=None, optimized=None):
    lines = [f"# Content Optimizer — Parasite SEO Repurposer",
             f"",
             f"**Target keyword:** {keyword}",
             f"**Intent:** {INTENT_LABELS.get(intent, intent)}",
             f"**SEO score:** {seo['score']}/100  |  "
             f"Words: {seo['word_count']}  |  "
             f"Keyword density: {seo['density']}%  |  "
             f"Readability (Flesch): {seo['readability']}",
             f""]
    if live:
        lines.append("## Live search check")
        lines.append("")
        if live.get("error"):
            lines.append(f"Live check unavailable: {live['error']} "
                         "— offline mode was used.")
        else:
            lines.append(f"Source: {live['source']} — "
                         f"{len(live['results'])} results, "
                         f"{live.get('parasite_count', 0)} already on "
                         "parasite platforms.")
            for r in live["results"]:
                lines.append(f"- [{r['title']}]({r['url']})")
            if gap_words:
                lines.append("")
                lines.append("Gap words in live titles not in your article: "
                             + ", ".join(gap_words))
        lines.append("")
    if optimized:
        lines += ["## Optimized article (full length, no API)",
                  "",
                  f"Input: {optimized['input_word_count']} words → "
                  f"Output: {optimized['word_count']} words, "
                  f"{optimized['sections']} sections.",
                  "",
                  optimized["body"],
                  ""]
    lines += ["## Where to publish first",
             f""]
    for i, p in enumerate(ranking[:3], 1):
        lines.append(f"{i}. **{p['name']}** — Parasite Score {p['parasite_score']}/100. {p['why']}")
    lines.append("")
    for key in ["reddit", "medium", "quora", "linkedin", "facebook", "instagram", "x"]:
        o = outputs[key]
        lines += [f"## {o['platform']} — {o['title']}", "", o["body"], ""]
    if link:
        lines += [f"Source link: {link}", ""]
    return "\n".join(lines)
