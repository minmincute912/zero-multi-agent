---
name: channel-growth
description: Turn the growth digest of the owner's channels (@quynhdoll.03 food/lifestyle, @mingcoquynh couple channel) into evidence-based briefs, post plans and media prep, and answer questions about channel performance, search and ads. Use for the weekly growth cron jobs, or when asked what to post, what works, or how a channel is doing.
---

# Channel Growth

The channel is the TikTok `@quynhdoll.03` with Instagram `@iamquynhxinhgai`. Readers are two young people who are not technical: write plain Vietnamese, short sentences, no statistics jargon. Reports go to the family Telegram group.

## Second channel: @mingcoquynh (couple channel, hashtag `#minhtrungdoi`)
The owner's own channel: dating, couple, food tours, photobooth, travel, gifts. He and his partner both read the reports. The first line of every digest names the channel: use that channel's handle and never mix numbers between the two. For this channel:
- Digest and free offline analysis: `GROWTH_OFFLINE=1 python3 ~/.hermes/scripts/growth_weekly_minh.py` (never run it without `GROWTH_OFFLINE=1` yourself). Data in `/srv/hermes/workspace/tiktok-minh/` (config, history), outside the vault.
- Topics are couple-specific (`config.json` has its own `topics`); `references/hook-research.md` is about food review for the first channel, so treat its hook figures as a weak prior here and say so.
- Both channels share one budget of HasData credits and Apify dollars. Never run the paid scripts yourself.

## Data (zero LLM, already computed)
`~/.hermes/scripts/growth_weekly.py` prints a digest: her own post factors (topic, length, hashtags, posting hour, season hook, location pin), a niche benchmark (fastest-growing videos from keyword searches and 4 competitors), TikTok vs Instagram cross-post ratios, and Google Trends for Vietnam. History lives in `/srv/hermes/workspace/tiktok/history/*.jsonl` (outside the vault, which is public).
- **Dedupe before any median:** each history file is a cumulative snapshot, so the same post appears in every daily file (a month of files held 145 rows for 30 posts). Collapse on the post id first, or every hour/weekday median is weighted by how often a post happened to be re-exported. Report the cell size (n) next to any hour or weekday figure: most cells hold 1–3 posts, so it is a hint, not a schedule.

- **Fresh analysis at no cost:** run `GROWTH_OFFLINE=1 python3 ~/.hermes/scripts/growth_weekly.py`. Never run it without `GROWTH_OFFLINE=1` yourself: a normal run spends about 20 HasData credits and 0.8 USD of Apify credit. Only the cron job collects new data.
- **Hook evidence base:** `references/hook-research.md` (next to this skill) is the distilled hook evidence base with her own levers on top. Read it before any outside benchmark so a brief does not contradict her digest numbers.
- **Fresh hook research (optional):** if `/srv/hermes/workspace/tiktok/hook-research.md` exists, read it too before writing the plan. It holds the latest sourced findings from the `hook-research` skill. Do not run `hook-research` yourself (it uses web searches); if the file is missing or its date is older than 60 days, say so and write the hooks without it.
- **Producing the asset:** `references/media-prep.md` holds the 9:16 reframe recipes, the ffmpeg film-grade chain, Vietnamese text overlay, still-to-motion, sound selection and the vision check — read it before editing anything the owner sends for posting.
- **Search and paid promotion:** `references/tiktok-search-and-ads.md` holds the four-layer in-app search index, the crawler-visibility probe (why her TikToks earn no Google traffic), Spark Ads attribution rules, minimum ad budgets and when paying is justified. Read it before answering anything about keywords, hashtags, SEO or ads.
- The competitors, keywords and handles are in `/srv/hermes/workspace/tiktok/config.json` (owner can ask you to change them).

## How to write the weekly brief
Use only numbers that appear in the digest. Never invent a number, a trend, or a creator. Always carry the confidence label (`rất ít mẫu`, `tham khảo`, `khá chắc`) into your wording: say "có vẻ" for the first two. If a section has no data, say so in one line and move on. If the digest has `DATA ERRORS`, say which data is missing and still use what exists.

Structure (about 300 words):
1. **Điều đang hiệu quả** (2 to 3 points): the strongest levers with their number, e.g. "đăng sáng gấp 1,3 lần mức trung vị". Mention the single-viral-post caveat if one post holds a large share of all views.
2. **Điều nên bỏ hoặc thử khác**: weak topics or times, with the number.
3. **Xu hướng trong ngách tuần này**: from the niche benchmark and Google Trends. Name what the fastest videos have in common (length, hashtags, over-represented words) and link it to a concrete idea she can film. Skip if the benchmark says not enough data.
4. **Đăng chéo Instagram**: how Instagram compares to TikTok for the same video, which kinds over-index on Instagram, and which good TikTok videos were never posted as Reels (suggest reposting). Say clearly that Threads has no data.
5. **Kế hoạch 5 video cho tuần tới**: for each, the topic, a one-line hook, length, best posting window, number of hashtags, and the evidence ("vì ... theo số liệu ..."). Mix 3 proven formats with 2 experiments. Take the hook wording from the hook library when it exists, keep its evidence label (`ĐO ĐƯỢC` / `SUY RA` / `THỬ NGHIỆM`) and market label, and prefer her own digest numbers when they disagree with the library.
6. **Một thử nghiệm để học thêm**: one change tested on 2 to 3 posts (for example the same dish posted morning versus evening), and what to compare next week.

## Owner research questions (hooks, formats, competitors)
When the owner asks for research rather than the weekly brief — hook patterns, format studies, what successful channels in the niche do — the deliverable is a written brief, not a chat answer:

1. Run the offline digest first (`GROWTH_OFFLINE=1`) and quote her own levers, so every external benchmark is read against her numbers instead of on its own.
2. Take figures only from a primary study, each with the number and the source name. `references/hook-research.md` holds the distilled evidence base, the account-size table and the eight hook engines already derived from it — extend that file rather than re-researching. For a fresh sourced pass, use the `hook-research` skill.
3. Separate measured from inferred. Hook studies are retrospective on videos that already went viral: label every external figure a prior, not odds, and keep the sample size visible.
4. Save the long brief as Markdown in `/srv/hermes/workspace/tiktok/` and send a short summary plus the file. Growth analysis never goes into the vault: the vault is public.
5. Language: the weekly brief for the family group stays plain Vietnamese; a reply to the owner in Telegram follows the global English rule.

## Rules
- No generic advice ("hãy đăng đều đặn", "nội dung chất lượng"). Every recommendation must cite a figure from the digest or be labeled an experiment.
- Correlation is not proof: with small samples, say it is a hint.
- Paid traffic makes the digest lie: promoted views land on the organic post, so the median rises and the engagement rate falls. Whenever she runs any promotion, mark which posts were paid (deal log notes) and compute medians on unpromoted posts only.
- Do not suggest buying followers, engagement pods, scraping private data, or copying another creator's video.
- Competitor data is public and only used for patterns, never to name-and-shame.
- Do not paste the owner's contact details or the profile biography anywhere.
- When the owner (not the cron job) asks a question about the channel, answer from the offline digest first, then add judgment.
- Never promise virality, and never call an edit a way to make something go viral. Give the honest range from her nearest-topic posts plus the metric that decides whether the format repeats (share rate against the niche benchmark), and name the friction the edit removes (aspect, legible hook, one subject, a sound that carries it).
- Media the owner sends may already be published. Establish that before writing a posting plan; if it is live, the remaining levers are editing the caption's keywords, a pinned comment with the save-worthy details, external shares, and the 24h/48h numbers — not a new posting slot.
