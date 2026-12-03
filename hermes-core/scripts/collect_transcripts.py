#!/usr/bin/env python3
"""Save the Vietnamese auto-captions (TikTok ASR) of the owner's videos as transcripts. One Apify call (~0.10 USD), no LLM.

Run on demand (new videos only get written). Output: <data dir>/transcripts/<video id>.txt, OUTSIDE the vault.
Subtitle links are signed and short-lived, so they are fetched in the same run.
"""
import re
import urllib.request
import growth_lib as g

cfg = g.config()
out = g.DATA / "transcripts"
out.mkdir(parents=True, exist_ok=True)
items = g._apify({"profiles": [cfg["tiktok"]], "profileScrapeSections": ["videos"], "shouldDownloadSubtitles": True})
if not items:
    raise SystemExit("no data: " + "; ".join(g.errors or ["offline or empty"]))


def vtt_lines(text):
    """WEBVTT -> ['[0:03] line', ...]"""
    res, ts = [], None
    for ln in text.splitlines():
        m = re.match(r"(\d+):(\d+):(\d+)\.\d+ -->", ln)
        if m:
            ts = int(m[1]) * 3600 + int(m[2]) * 60 + int(m[3])
        elif ln.strip() and ts is not None and not ln.startswith("WEBVTT"):
            res.append(f"[{ts // 60}:{ts % 60:02d}] {ln.strip()}")
    return res


new = missing = 0
for it in items:
    path = out / f"{it['id']}.txt"
    if path.exists():
        continue
    links = [s for s in (it.get("videoMeta") or {}).get("subtitleLinks") or [] if s.get("language") == "vie-VN"]
    if not links:
        missing += 1
        continue
    try:
        req = urllib.request.Request(links[0]["downloadLink"], headers={"User-Agent": "Mozilla/5.0"})
        lines = vtt_lines(urllib.request.urlopen(req, timeout=30).read().decode())
    except Exception as e:
        g.errors.append(f"subtitle {it['id']}: {type(e).__name__}")
        continue
    head = f"# {it['id']} | {(it.get('createTimeISO') or '')[:10]} | plays {it.get('playCount')} | {(it.get('videoMeta') or {}).get('duration')}s\n"
    path.write_text(head + "caption: " + (it.get("text") or "").replace("\n", " ") + "\n" + "\n".join(lines) + "\n")
    new += 1
print(f"transcripts: {new} new, {missing} without Vietnamese captions, {len(list(out.glob('*.txt')))} stored" + (f"; errors: {g.errors}" if g.errors else ""))
