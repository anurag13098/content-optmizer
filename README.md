# Content Optimizer — Parasite SEO Repurposer

**One article → 7 platform-ready posts, ranked by where it will actually rank.**

## The problem it solves

A new website takes months to rank on Google. A post on Reddit, Medium or
Quora can rank in days, because Google already trusts those domains.
That is **Parasite SEO**.

But writing the same article 7 different ways — LinkedIn, Instagram,
Facebook, Reddit, Medium, Quora, X — takes hours, and each platform has
different rules: length, tone, hashtags, where the link goes, what counts
as spam.

This tool does that work in seconds, with **no API keys and no paid
services**, so it cannot fail in a demo because SerpAPI or Gemini is down.

## What it does

The app is multi-page, like a real product — **Home** (hero, step and
feature cards), **Sign In** (demo sign-in card, no password stored),
**Analyzer**, **Repurposer**, **History** (search, Export CSV, clear),
and **Parasite Center** (platform cards, guide and FAQ).

1. **Paste** a target keyword + your original article, pick the intent
   (Coupon / Deal, Review, How-to, General).
2. **Live search check (optional, with offline fallback)** — tries a free
   DuckDuckGo search for your keyword (no key needed; SerpAPI is used
   only if you supply a `SERPAPI_KEY`). It shows the top 8 live results,
   how many are already parasite pages, and gap words in live titles
   that your article doesn't mention. **If live search fails, is
   blocked, or returns nothing, the app warns once and continues in
   offline mode — the repurposer, scorecard and ranking still work
   fully.** That is the deliberate fix for the old app, which died
   when its API died.
3. **SEO scorecard** — word count, keyword density (healthy: 1–2%),
   Flesch readability, structure, title length. Score out of 100, with
   what to fix.
4. **Parasite Score ranking** — for your intent, it ranks all 7 platforms
   by intent match + Google-ranking power + indexing speed, with *why*
   and a posting tip for each.
4. **7 platform-ready posts**, each following that platform's format:
   - **LinkedIn** — professional hook, takeaways, hashtags
   - **Instagram** — short caption, hashtags at the end, "link in bio"
   - **Facebook** — conversational post, question to drive comments
   - **Reddit** — value-first, no sales tone, suggested subreddit
   - **Medium** — SEO title, headings, full article format
   - **Quora** — question + answer format
   - **X (Twitter)** — thread, one idea per tweet, max 280 chars each
5. **Optimized article (full length, no API)** — a rewritten version
   of your *whole* article, not a summary. It keeps (almost) every
   sentence you pasted, reorganized into themed sections with a
   keyword-first title, intro, key takeaways, FAQ and conclusion.
   A 1000-word input gives a ~1300-word output (tested). Nothing
   new is invented — only headings and questions are added.
6. **Download** any single version, the optimized article, or all
   7 posts + scorecard + optimized article as one `.md` file.

It **never invents** discount codes, prices or statistics. Only codes /
discounts actually present in your article are mentioned.

## How it works

```
article + keyword
  → split into sentences, count words / syllables
  → keyword density, Flesch Reading Ease
  → supporting keywords by word / bigram frequency (stopwords removed)
  → key sentences = sentences with the most supporting keywords
  → platform rules engine: each platform has a template + limits
  → Parasite Score = intent match + ranking power + indexing speed
  → 7 outputs + ranked publishing order
  → optimized article: every sentence grouped under its theme,
    with title / intro / takeaways / FAQ / conclusion added
    (no LLM, no API — tested: 1019 words in → 1317 words out,
    0 sentences dropped)
```

- `parasite_core.py` — all logic, pure Python, no external calls.
  Easy to test, easy to explain. `fetch_live_serp()` is the only
  function that touches the internet, and it never raises — it
  returns `source='offline'` on failure.
- `app.py` — Streamlit UI only. It calls the core functions and displays
  the results. No business logic in the UI.
- `sample_article.txt` — the "Amino Club Promo Code" example, so a teacher
  can test it in one click.

## Run it

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Deploy it (Streamlit Cloud, free)

1. Create / reuse the GitHub repo `Content-optimizer`.
2. Replace `app.py` with this one, add `parasite_core.py`,
   `sample_article.txt`, and this `requirements.txt`.
3. Commit. Streamlit Cloud redeploys automatically.
4. **No secrets needed.** Delete the old `SERPAPI_KEY` / `GEMINI_API_KEY`
   from Streamlit Secrets — this version does not use them.

## Quick demo (60 seconds)

1. Click **"Load Amino Club sample article"**.
2. Click **"Repurpose my content"**.
3. Show the SEO scorecard — keyword density and readability.
4. Show the Parasite ranking — Reddit / Medium first for a coupon keyword,
   LinkedIn last, and why.
5. Open the Reddit tab and the X tab — same article, completely different
   format, both under their limits.
6. Download all 7 as `.md`.

## Honest limitations

- Live search uses DuckDuckGo's free HTML/Lite pages, which sometimes
  return an empty page or throttle repeated requests — that is exactly
  why the app retries once and then falls back to offline mode instead
  of erroring. Gap words come from live *titles + snippets only*, not
  full competitor pages.
- DA values are indicative, widely-quoted estimates, not a live DA lookup.
- Keyword extraction is frequency-based, not a live SERP / competitor
  analysis — that is the trade-off for working with no API and never
  failing in a demo.
- The tool writes *drafts*. A human should adjust the hook in their own
  words before posting, and follow each subreddit / community's rules.
