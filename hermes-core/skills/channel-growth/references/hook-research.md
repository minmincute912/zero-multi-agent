# Hook research: food review and lifestyle short-form

Evidence base for answering "what hook works", "what should she film", "how do we play the algorithm". Use it together with the offline digest: external benchmarks never override her own medians, they explain them.

## 1. What the feed actually pays for

TikTok's own documentation names three signal families (user interactions, video information, device/account settings). Independent 2026 breakdowns put the order like this:

| Signal | Weight | What it means for the edit |
|---|---|---|
| Completion of a longer video | very high | keep the verdict or payoff for the last 5 s |
| Rewatches / loops | very high | end on the first frame or an open question |
| Shares | high, rising | every script needs a named "send this to" audience |
| Comments / replies | high | one answerable line in the last caption |
| Likes / saves | medium | do not optimise for these |
| Captions, sounds, hashtags | medium | topic classification only — decides the test pool |
| Fast skips, "not interested" | high, suppressive | the hook is the defence against this |
| Follower count | not a factor | a first post can out-reach a 100K account |

Platform benchmarks the same sources report: engagement rate by views ~3.85% and falling, views per post down ~23% year on year, posting frequency up ~40%, follower growth down ~33%. Flat views year on year count as a win.

## 2. Measured hook effects by format

Every row is a retrospective on videos that already went viral — a prior, not odds for a new video. Keep the sample size in the sentence when quoting one.

- **Food reviews, 4,763 videos:** relatable scenario hook 32.1% breakout rate (best type); product-reveal first frame 32.7%; presentation "on camera, not talking" 34.3%; median breakout length 84 s against a 60 s typical review.
- **Restaurant reviews, 1,900+ viral reels, 1,700+ creators:** bold claim 23%, curiosity gap 22%, callout 20% of reels — and no type travelled much further than another (middle reel of each 8–13× followers). Hook length 5–8 words reached 13× followers, the best band; the median hook is 11 words. 75% carry the hook as on-screen text. Most frequent first words: "this", "I", "POV", "if", "I'm".
- **Street food, 900+ viral reels:** curiosity gaps are the most common (18%) but travel least (12×); relatable 7% of reels but 32×; POV 3% but 38×; negative 65× on only 14 reels, so a hint only. 55% text on screen, text-only travelled furthest, median 10 words. 24% had no hook line at all and their middle reel reached 75× — vendor counter audio did the work.
- **Day in the life, 2,100+ reels:** relatable 23%, curiosity gap 12%, POV 10%; relatable 14×, POV 15×; 81% text on screen; "day" is the most common first word.
- **Morning routine, 800+ reels:** relatable 21% against curiosity gap 7%; 45% have no hook at all; 87% text on screen; median 8 words.

## 3. Hook type by account size (decision table)

How far the middle reel of each type travelled, in multiples of the creator's followers. Read the band the account is in, not the top row.

| Hook type | 1K–10K | 10K–50K | 50K–100K |
|---|---|---|---|
| Relatable | 62.3× | 19.7× | 11.8× |
| POV | 61.1× | 19.4× | 11.9× |
| No hook line | 51.0× | 17.8× | 11.7× |
| Opens a question | 40.4× | 13.7× | 9.3× |
| Numbered list | 35.9× | 11.5× | 7.0× |
| Direct question | 35.2× | 12.0× | 8.5× |
| Bold claim | 35.1× | 11.8× | 8.0× |

Consequence at any size: raw and relatable beats crafted and clever. Lists and bold claims are the weakest openers in every band.

## 4. Her baseline levers — snapshot, re-run the digest

`GROWTH_OFFLINE=1 python3 ~/.hermes/scripts/growth_weekly.py`. Medians shift every week; the shape of the levers is what to carry between sessions.

- Positive: seasonal/occasion mention ~1.26×; morning 05–11h ~1.22×; 56–75 s length ~1.19×; 4+ hashtags ~1.07×; hot sweets/chestnut-season food ~1.57× on a thin sample.
- Negative: 0–3 hashtags ~0.51×; evening 18–23h ~0.60×; vlog/weather/misc ~0.42×; tea/coffee/drinks ~0.75×.
- Niche separator: the fastest videos in the benchmark carried ~1.1% share rate against ~0.4% for the rest. Sharing, not likes.
- Instagram Reels run at ~20% of the TikTok views of the same video; food venues and photo spots over-index there.
- One viral post can hold two thirds of all views. Decide on medians, never on that single post.

## 5. Eight hook engines

On-screen text 5–8 words; first frame is the dish or the place, never a logo or a talking head.

1. **Relatable scenario** (best measured type): "Trưa Hà Nội, hết ca, chỉ muốn một bát nóng."
2. **POV** (travels furthest at her size): "POV: 12 độ, bạn đứng trước quán chè sắn nóng."
3. **Curiosity gap with a stake**: "Quán này bán hết trước 9h sáng, đây là lý do."
4. **Callout to a named audience**: "HSSV Đống Đa note ngay quán này."
5. **Bold claim with a number**: "40k cho bát bún đầy này ở Hà Nội."
6. **Seasonal / weather**: "Món chỉ ngon khi trời dưới 15 độ."
7. **Negative or warning** (high variance, about 1 in 8 posts): "Đừng gọi món này nếu bạn không thích ngọt."
8. **No hook line, counter audio**: open on the vendor's voice and the pan; text lands at 2 s.

## 6. What follows for building the channel

1. Two pillars, not four. Follow the topics the digest marks positive; the weak topics are named in section 4.
2. Series over singles: a named recurring series with a fixed opening structure and a fixed 4–6 hashtag set gives the classifier a stable topic and gives viewers a reason to return.
3. Design for the share first. Each script answers "who do I send this to" — a friend, a group chat, someone visiting Hanoi.
4. Engineer completion inside the winning length band: a micro-payoff every 8–10 s (price, queue time, first-bite reaction, worth-it verdict), verdict in the last 5 s, ending that loops back to the first frame.
5. Shoot raw-ish. "On camera, not talking" and vendor audio outperform scripted delivery; text carries the hook.
6. Test one variable per week on 2–3 posts, compare medians, log to the history file.

## 7. Sources

- Virlo, food review video study (Nov 2026) — https://virlo.ai/tiktok-ideas/food/reviews
- Aubrium, restaurant review reel hooks (1,900+ reels) — https://aubrium.com/blog/best-hooks-for-restaurant-review-reels
- Aubrium, street food hooks (31 Oct 2026) — https://aubrium.com/blog/best-hooks-for-street-food-reels
- Aubrium, the 3-second rule and account-size table — https://aubrium.com/blog/what-is-the-3-second-rule-on-instagram
- Aubrium, day-in-the-life and morning-routine hook studies (Oct 2026) — https://aubrium.com/blog/best-hooks-for-day-in-the-life-reels
- Webtonic, TikTok algorithm signals and 2026 benchmarks, citing TikTok Newsroom, Sprout Social, Buffer, Socialinsider — https://www.webtonic.io/blog/tiktok-algorithm

Refresh these before quoting them in a brief older than a quarter: the vendors re-run the studies and the numbers move.
