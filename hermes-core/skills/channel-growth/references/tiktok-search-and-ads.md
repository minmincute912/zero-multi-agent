# TikTok search and paid promotion — reference

Depth for questions about keywords, hashtags, SEO, crawler visibility and ads. Re-check numbers in the tools before quoting them; platform docs change.

## 1. In-app search index: four layers
TikTok reads four layers and ranks a video when they agree; when they contradict each other the video stalls.

- **Spoken** — auto-transcript. Say the keyword naturally in the first 2–3 seconds, repeat once or twice.
- **Visual** — on-screen text read by OCR. Show the keyword in the first 2–3 seconds, big and high contrast. Use TikTok's own in-app text tool: the claim that text pasted from CapCut/Canva is not OCR-read is vendor-sourced, so treat it as a precaution rather than a fact.
- **Metadata** — caption, hashtags, title. Caption is the title: keyword in the first 150 characters, only about 100 visible before "more", 4,000 characters allowed but shorter captions engage better. Hashtags: 3–5 relevant, mixed broad/niche/dish-specific, avoid `#fyp`/`#viral`; her own digest says 4+ hashtags beat 0–3 (1.07× vs 0.51×, n=16/13), so use 4–6.
- **Engagement from searchers** — completion, rewatch and especially **saves**. Deliver the payoff fast and give something worth saving (address, opening hours, price, what to order). Design for save/share first, likes second.

Vietnamese specifics: keywords are what people type in Vietnamese with a place name ("quán chè nóng Hà Nội", "ăn gì ở Đống Đa"), not slogan phrasing. Use the same phrase in speech, on-screen text and caption.

Naming: display name and bio are indexed — put the local keyword there ("ăn gì ở Hà Nội"), keep the handle as the brand, and do not rename often; a stable niche reads as authority.

## 2. Crawler visibility probe — why a TikTok video never earns Google traffic

TikTok's index lives inside the app; the web page is an app shell. Verify rather than assume, with this probe (3 user agents + robots):

```bash
U='https://www.tiktok.com/@<handle>/video/<id>'
curl -sL -A 'Mozilla/5.0 ... Chrome/124.0 Safari/537.36' "$U" | wc -c          # app shell
curl -sL -A 'Mozilla/5.0 (Windows NT 10.0) Chrome/124' "$U" | grep -o '<title>[^<]*</title>'
curl -sL -A 'facebookexternalhit/1.1' "$U" | grep -o '<meta[^>]*>' | head
curl -s  -A 'Googlebot/2.1' "$U" | head -c 200                                # spoofed bot
curl -s https://www.tiktok.com/robots.txt | head -40
```

What it shows (re-run to confirm): a browser agent gets a ~460 KB shell titled "TikTok - Make Your Day" with no `og:description` and no `VideoObject` JSON-LD; the social bot gets a ~5.6 KB share card reading "Watch the full video now! TikTok · <handle>" with no caption; a spoofed Googlebot is refused (TikTok checks IP); robots.txt blocks GPTBot, ClaudeBot, PerplexityBot, Google-Extended, CCBot and `meta-externalagent`, and disallows `/search?`.

Rules that follow:
- There is no SSR knob for TikTok. The equivalent of putting a keyword in the HTML is putting it in all four layers above.
- Never promise Google traffic from her TikToks; snippets are generic. If Google indexing matters, publish on a site she controls with `VideoObject` structured data, or on YouTube.
- Do not expect AI search engines to cite her TikToks while those bots are disallowed.

The probe generalises: same three agents against any platform answers "what does a crawler actually see", and it is faster and more honest than reading a blog about it.

## 3. Paid vs organic reach

- Organic recommendation (small test pool, signals decide expansion) and ad delivery (auction, targeting, CPM/CPA) are separate systems. There is no official statement, and no controlled study, that paid spend suppresses organic reach — say exactly that; do not invent a "shadowban for advertisers".
- What paid spend does do: it pollutes her measurement. Spark Ads attribute all views, comments, shares, likes and follows to the organic post, while Ads Manager reports only the paid part, so the public count mixes both and the same post shows different numbers in the two places.
- View definitions differ: an organic view is a play (replays and autoplay counts); an ad "video view" is ≥2 s, "6-second view" ≥6 s, "focused view" ≥6 s or an engagement.
- Minimums (confirm in Ads Manager): campaign >50 USD/day, ad group >20 USD/day; raise budget at most 40% per step during learning, 30% after, at least 2 days apart; Promote needs 18+ and 1,000 followers to boost a LIVE. Minimum spend is not enough spend to optimise.

### When paying is justified
- A dated event with a physical location: reach objective, geo-targeted, started 1–2 days before, judged on saves/shares not views.
- A post that already won organically (share rate above the niche benchmark, e.g. 1% vs 0.4%): Spark Ads on that post — engagement stays on the original.
- Product launch with a hard deadline; a brand-new account needing its first audience after 20–30 good videos; TikTok Shop sales (GMV Max, not Promote).

Never: to rescue a video the algorithm already rejected (weak creative simply delivers expensively), to hit a view KPI in a contract, or as a substitute for consistent posting.

### Measurement hygiene (always-on)
- Mark every promoted post (deal log notes or the history file) and compute medians on unpromoted posts only — otherwise the digest's lessons get answered wrongly.
- Do not accept a contract KPI on views. If a brand wants extra reach, that is the brand's paid budget, tied to usage rights and whitelisting in the brief.

## 4. Tools

| Tool | Cost | Use | Caveat |
|---|---|---|---|
| Creator Search Insights (in-app) | free | topics searched, 7-day volume, content-gap filter | "select regions" — confirm the account has it |
| Keyword Insights (Ads Manager) | free with an ad account | keyword ideas, competition | advertiser view only |
| Creative Center | free | top ads, trending hashtags/songs by country | ad data, not search demand |
| Kalodata | paid, VN data | TikTok Shop products, creators, selling keywords | only if she sells |
| TikTok search bar autocomplete | free | the real keyword list — type 5 queries, record the suggestions | cheapest, do it weekly |

No tool measures TikTok search volume like Google Keyword Planner; any third-party volume is an estimate. Say so instead of printing a precise-looking number.
