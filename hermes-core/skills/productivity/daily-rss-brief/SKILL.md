---
name: daily-rss-brief
description: "Daily RSS brief: 5 items, Vietnamese title, summary, link."
version: 0.1.0
author: Hermes Agent
license: MIT
platforms: [linux]
metadata:
  hermes:
    tags: [RSS, Morning Brief, Productivity]
    related_skills: []
---

## When to Use
- Use when a daily morning brief from an RSS feed is needed at a scheduled time (user’s preferred time: 07:00 Asia/Ho_Chi_Minh).
- Deliver output to the originating chat (`origin`).

# Daily RSS Brief

**Trigger**
- Use when a daily morning brief from an RSS feed is needed at a scheduled time (user’s preferred time: 07:00 Asia/Ho_Chi_Minh).
- Deliver output to the originating chat (`origin`).

**Always‑on rules (in SKILL.md itself)**
1. **Source** – Always fetch the RSS URL provided by the user; do not substitute or infer a different feed.
2. **Limit** – Select at most 5 items from the feed.
3. **Language** – Output summaries in Vietnamese.
4. **Format** – Each item: title (own line), one‑sentence summary (or description fragment if no summary), link. Separate items with `---`.
5. **No article access** – Read only the RSS XML; never open or scrape the linked article URLs.
6. **Tool budget** – Prefer direct RSS parsing (`xml.etree.ElementTree`) or `web_extract`; do not call the browser for RSS feeds.
7. **Cron schedule** – Use cron‑style `0 7 * * *` for daily 07:00 Vietnam time, or the equivalent natural‑language schedule supported by `cronjob_manage`.
8. **Script location** – Store the Python script at `~/.hermes/scripts/<name>.py` and reference it from the cron job.

**Pitfalls & fixes**
- **Verify it is XML before parsing**: A URL named `/feed` can answer `text/html` (SPA or JS-rendered site) and `ET.fromstring` then fails with `ParseError: syntax error: line 1, column 0`. Check the response `Content-Type`; only parse `application/xml`, `application/rss+xml` or `text/xml`. For an HTML feed page, report that the source has no RSS and use `web_extract` or another feed.
- **Platform metadata in description**: Hacker News-style feeds put `Article URL:`, `Comments URL:`, `Points:`, `# Comments:` plus HTML tags inside `<description>`. Strip tags with `re.sub(r'<[^>]+>', '', s)`, drop those lines, then fall back to the first 30 characters of the title + `...` if nothing remains.
- **Format blocks, not lines**: Build one string per item (`f'{title}\n{summary}\n{link}'`) and join with `'\n\n---\n\n'`. Appending each field as its own list entry and joining with `'---'` puts a separator between every line.
- **hnrss drops connections intermittently**: `hnrss.org/frontpage` sometimes aborts with "Remote end closed connection without response" while the next attempt succeeds. Wrap `fetch_feed` in a 3-4 attempt retry with a short sleep before giving up, otherwise the whole HN half of the brief silently disappears.
- **Take a few per feed**: With several feeds, take up to 3 items from each and then cap the combined list at 5, so the first feed does not fill every slot. Prefix each title with its source: `[Hacker News] Title`. Note: a plain `all_items[:5]` after a per-feed loop does NOT do this — it just returns the first feed's items; apply the per-source cap before the 5-item cap.
- **Script must exist before the cron job**: `cronjob_manage` resolves `script` under `~/.hermes/scripts/`; passing inline code fails with "Script file not found ... Create it in /home/hermes/.hermes/scripts/ first." Write the file first, then create the job.
- **User-Agent**: Send `Mozilla/5.0`; some endpoints block default `urllib` agents.
- **Timezone**: Confirm the job's `timezone` is `Asia/Ho_Chi_Minh`; a missing or wrong zone fires at the wrong local hour.

**References** (topical depth — load only when needed)
- `references/rss-format.md` – Brief guide to common RSS tag names and their meanings.
- `references/feeds.md` – Verified feed URLs (Hacker News, Ars Technica), Content-Type checks, and sources that need auth.
- `references/vietnamese-summary.txt` – Heuristics for writing one‑sentence Vietnamese summaries from tech headlines.
- `templates/morning_brief.py` – Starter script template (identical to the one stored in the skill’s `scripts/` directory).

**Script skeleton** (kept in `scripts/morning_brief.py`):
```python
import urllib.request, xml.etree.ElementTree as ET

URL = 'USER_RSS_FEED_URL'
req = urllib.request.Request(URL, headers={'User-Agent': 'Mozilla/5.0'})
resp = urllib.request.urlopen(req)
content = resp.read().decode('utf-8')
root = ET.fromstring(content)
items = root.findall('.//item')[:5]
lines = []
for it in items:
    t = it.find('title').text if it.find('title') is not None else ''
    l = it.find('link').text if it.find('link') is not None else ''
    d = it.find('description')
    s = d.text if d is not None else ''
    if not s:
        s = t[:30] + '...' if len(t) > 30 else t
    lines.append(f'{t}\n{s}\n{l}')
msg = '\n\n---\n\n'.join(lines)
print(msg)
```

**How to create the cron job** (one‑time, after the skill is in place):
1. `write_file` the script to `~/.hermes/scripts/morning_brief.py`.
2. `cronjob_manage` create with:
   - `name: morning-brief`
   - `schedule: 0 7 * * *` (or `every day at 7am` in Vietnam timezone)
   - `script: morning_brief.py`
   - `deliver: origin`
   - `timezone: Asia/Ho_Chi_Minh`

**When NOT to run**
- If the RSS feed is down or returns HTTP 5xx, the script will raise an exception and the job will log the error — no brief is sent that day.
- If the user explicitly asks to skip a day, pause the cron job (`cronjob_manage pause job_id=<id>`).
