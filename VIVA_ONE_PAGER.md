# Viva — Parasite SEO Repurposer (1 page, say it in your own words)

Project: **Content Optimizer — Parasite SEO Repurposer**. One article → 7 platform-ready posts, ranked by where it will actually rank. Optional live search check, with offline fallback. No paid keys.

## 30-second pitch (say this first)

> "A new website takes months to rank on Google, because Google does not trust it yet. But a post on Reddit, Medium or Quora can rank in days, because Google already trusts those domains. That is called Parasite SEO.
>
> My tool takes one article and a keyword, and turns it into 7 different posts — LinkedIn, Instagram, Facebook, Reddit, Medium, Quora and an X thread — each in that platform's own format. Then it ranks the platforms with a Parasite Score, so you know where to publish first. It also has an optional live search check, and if that fails it falls back to offline mode, so it can never fail in a demo because an API is down."

## How it works (if they ask "explain your code")

1. **Paste article + keyword + intent** (Coupon / Review / How-to / General) — `app.py` is only the Streamlit UI, all logic is in `parasite_core.py`.
2. **SEO scorecard** (`seo_score`, score out of 100): word count, keyword density — healthy is 1–2% — Flesch Reading Ease for readability, sentence count for structure, keyword length for title. Example: the Amino Club sample scores **70/100** (123 words, density 0.81%, Flesch 63.6).
2a. **Live search check, optional** (`fetch_live_serp`): tries a free DuckDuckGo search, no key needed — SerpAPI only if you supply a key. Shows the top 8 live results, how many are already parasite pages, and gap words in live titles that your article doesn't mention. It never raises: on any failure it returns `source='offline'` and the app warns once and continues with the offline repurposer.
3. **Keyword extraction** (`extract_keywords`): removes stopwords, counts the most frequent words and repeated two-word phrases (bigrams), ignoring the target keyword itself. **Key sentences** (`key_sentences`) are the sentences containing the most of those supporting keywords.
4. **Platform posts** (`generate_all`): one template per platform, with real rules — X is split into tweets of max 280 characters, Instagram is cut at 2,200 characters, Reddit is value-first with no sales tone, Quora is a question + answer.
5. **Parasite Score** (`parasite_ranking`): starts at 50, +25 if the platform fits the intent, + ranking power (Reddit 10, Medium 9, Quora 8, X 6, LinkedIn 5, Facebook/Instagram 2), +8 for very-fast indexing, +5 if difficulty is Low. For a coupon keyword: **Reddit 95, Medium 94, X 94, Quora 93, Facebook 82, Instagram 82, LinkedIn 60** — so Reddit/Medium/X first, LinkedIn last.
6. **It never invents anything**: codes and discounts are found with a pattern search (`extract_codes`) only in the article itself. If the article has no code, it says so instead of making one up.

## Likely viva questions

- **"Why not just use ChatGPT / Gemini?"** — "That was my first version. It failed in front of my teacher — Gemini gave a 503 error. This version is deterministic: same input, same output, no API, so it always works."
- **"What is Parasite SEO, in one line?"** — "Ranking on a domain Google already trusts, instead of waiting months for your own new site to rank."
- **"Why is LinkedIn last for a coupon?"** — "LinkedIn has the highest DA (98) but its ranking power for a coupon keyword is only 5 and it is not built for coupon searches. Reddit threads show up for 'best / working / review' searches, so it scores higher for this intent."
- **"Why is Reddit first?"** — "Intent match + ranking power 10 + very-fast indexing. But it only works if you follow the subreddit rules — that is why my Reddit output leads with value and puts the link at the end."
- **"What are the limitations?"** — "The DA values are widely-quoted estimates, not a live lookup. Keyword extraction is frequency-based, and live gap words come from titles and snippets only, not full competitor pages. DuckDuckGo sometimes returns an empty page or throttles repeated requests — that is why the app retries once and then falls back to offline mode instead of erroring. And the outputs are drafts; a human should adjust the hook and follow each community's rules before posting."
- **"What did you learn?"** — "That a demo-proof project beats a fancier one that depends on free APIs, and that the same content needs a different shape on every platform."

## 60-second demo

Load the Amino Club sample → Repurpose → show the 70/100 scorecard → show the ranking and explain why Reddit is first → open the Reddit tab and the X tab (same article, different format, every tweet under 280 chars) → Download all 7 as `.md`.

## Files

`app.py` (UI only) · `parasite_core.py` (all logic, no external calls) · `sample_article.txt` (Amino Club example) · `requirements.txt` (only `streamlit`) · `README.md` (full demo script).
