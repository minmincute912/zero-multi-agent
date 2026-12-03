# TikTok video links

Short links (`https://vt.tiktok.com/<code>/`, `/t/<code>`) redirect to the canonical URL. Fetch with a mobile UA so TikTok serves the SSR page containing the rehydration JSON:

```bash
curl -sL -A "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1" \
  --max-time 40 -o tt.html -w "FINAL:%{url_effective}\nHTTP:%{http_code}\n" "<url>"
```

Extract the JSON block:

```python
import re, json
h = open('tt.html', encoding='utf-8', errors='replace').read()
m = re.search(r'id="__UNIVERSAL_DATA_FOR_REHYDRATION__"[^>]*>', h)
start = m.end(); end = h.find('</script>', start)
data = json.loads(h[start:end])
it = data['__DEFAULT_SCOPE__']['webapp.reflow.video.detail']['itemInfo']['itemStruct']
```

Fields:

- `it['desc']` — caption; often the only text available. It may open with an auto line, then `Caption:` with the real summary.
- `it['author']` — `uniqueId`, `nickname`, `followerCount`.
- `it['video']['duration']` — seconds.
- `it['video']['subtitleInfos']` — an empty list means no transcript.
- `it['statsV2']` — `playCount`, `diggCount`, `commentCount`, `shareCount`, `collectCount`.
- `it['createTime']` — unix seconds.

Rules:

- No transcript (`subtitleInfos` empty): summarize from `desc` only and state in the note that it is caption-based. Never invent spoken content.
- `webapp.reflow.video.detail.statusCode` must be 0; otherwise the video is unavailable or region-locked — report that.
- A plain `<meta og:...>` scan is unreliable on TikTok; the rehydration JSON is the source of truth.
