#!/usr/bin/env python3
"""Collect TikTok data for one channel via HasData and print a compact text digest. Zero LLM calls.

Used as the pre-script of a Hermes cron job: the digest is handed to the agent, which writes the report.
Schedule per run: posts every day, profile every 3rd day, keyword search on Mondays.
Credits: every successful HasData call costs 10. A monthly cap (TIKTOK_MONTHLY_CREDIT_CAP, default 900 of the
1000 free) stops further calls; failed calls are not billed. Data lives outside the Obsidian vault on purpose
(the vault backup repo is public). Set TIKTOK_FORCE_ALL=1 to run every call once, for testing.
"""
import datetime as dt
import json
import os
import statistics
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from zoneinfo import ZoneInfo

HANDLE = os.environ.get("TIKTOK_HANDLE", "quynhdoll.03")
DATA = Path(os.environ.get("TIKTOK_DATA_DIR", "/srv/hermes/workspace/tiktok"))
CAP = int(os.environ.get("TIKTOK_MONTHLY_CREDIT_CAP", "900"))
API = "https://api.hasdata.com"
COST = 10
TZ = ZoneInfo("Asia/Ho_Chi_Minh")
DEFAULT_KEYWORDS = ["review quán ăn Hà Nội", "ăn gì ở Hà Nội", "review làm đẹp", "địa điểm chụp ảnh Hà Nội"]

now = dt.datetime.now(TZ)
today = now.date()
errors = []


def api_key():
    key = os.environ.get("HASDATA_API_KEY")
    if key:
        return key
    env = Path.home() / ".hermes" / ".env"
    if env.is_file():
        for line in env.read_text().splitlines():
            if line.startswith("HASDATA_API_KEY="):
                return line.split("=", 1)[1].strip().strip("\"'")
    return None


KEY = api_key()
DATA.mkdir(parents=True, exist_ok=True)
(DATA / "history").mkdir(exist_ok=True)
LEDGER = DATA / "ledger.json"


def ledger():
    try:
        return json.loads(LEDGER.read_text())
    except (OSError, ValueError):
        return {}


def used_this_month():
    return ledger().get(today.strftime("%Y-%m"), 0)


def call(path, **params):
    """GET a HasData endpoint. Returns parsed JSON or None (and records the reason in `errors`)."""
    if not KEY:
        errors.append("HASDATA_API_KEY missing")
        return None
    if used_this_month() + COST > CAP:
        errors.append(f"monthly credit cap {CAP} reached, call to {path} skipped")
        return None
    url = f"{API}{path}?{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(url, headers={"x-api-key": KEY})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            body = json.load(r)
    except urllib.error.HTTPError as e:
        errors.append(f"{path} HTTP {e.code}")
        return None
    except Exception as e:  # network, JSON
        errors.append(f"{path} {type(e).__name__}: {e}")
        return None
    led = ledger()
    month = today.strftime("%Y-%m")
    led[month] = led.get(month, 0) + COST
    LEDGER.write_text(json.dumps(led))
    return body


def slim(p):
    return {
        "id": p.get("id"),
        "createTime": p.get("createTime"),
        "duration": p.get("duration"),
        "plays": p.get("plays") or 0,
        "likes": p.get("likes") or 0,
        "comments": p.get("comments") or 0,
        "shares": p.get("shares") or 0,
        "collects": p.get("collects") or 0,
        "hashtags": [h if isinstance(h, str) else h.get("name", "") for h in (p.get("hashtags") or [])],
        "description": (p.get("description") or "")[:160].replace("\n", " "),
        "author": (p.get("author") or {}).get("username") if isinstance(p.get("author"), dict) else p.get("author"),
    }


def day(p):
    try:
        return dt.datetime.fromisoformat(str(p["createTime"]).replace("Z", "+00:00")).astimezone(TZ).date()
    except (ValueError, KeyError):
        return None


def load_jsonl(path):
    if not path.is_file():
        return []
    return [json.loads(x) for x in path.read_text().splitlines() if x.strip()]


def append_snapshot(name, payload):
    path = DATA / "history" / f"{name}.jsonl"
    rows = [r for r in load_jsonl(path) if r.get("date") != str(today)]
    rows.append({"date": str(today), **payload})
    path.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows[-120:]) + "\n")
    return rows


force = os.environ.get("TIKTOK_FORCE_ALL") == "1"
out = [f"TIKTOK DIGEST for @{HANDLE} on {today} ({today.strftime('%A')})"]

# ---- posts (daily) ----
posts, prev_posts = [], {}
res = call("/scrape/tiktok/posts", handle=HANDLE)
if res and res.get("posts"):
    posts = [slim(p) for p in res["posts"]]
    rows = append_snapshot("posts", {"posts": posts})
    if len(rows) > 1:
        prev_posts = {p["id"]: p for p in rows[-2]["posts"]}
else:
    errors.append("no posts data today")

# ---- profile (every 3rd day) ----
profile_rows = load_jsonl(DATA / "history" / "profile.jsonl")
if force or not profile_rows or today.toordinal() % 3 == 0:
    res = call("/scrape/tiktok/profile", handle=HANDLE)
    if res and res.get("profile"):
        pr = res["profile"]
        # Biography is deliberately not stored: it can hold contact details.
        profile_rows = append_snapshot("profile", {k: pr.get(k) for k in ("followers", "follows", "likes")})
if profile_rows:
    last = profile_rows[-1]
    line = f"PROFILE ({last['date']}): followers={last['followers']}, total_likes={last['likes']}"
    if len(profile_rows) > 1:
        old = profile_rows[-2]
        line += f" | change since {old['date']}: followers {last['followers'] - old['followers']:+d}, likes {last['likes'] - old['likes']:+d}"
    out.append(line)

# ---- post analysis ----
if posts:
    posts.sort(key=lambda p: p["createTime"] or "", reverse=True)
    recent = posts[:20]
    plays = [p["plays"] for p in recent]
    dates = [d for d in (day(p) for p in recent) if d]
    gaps = [(dates[i] - dates[i + 1]).days for i in range(min(len(dates) - 1, 9))]
    out.append(
        f"POSTING: last post {(today - dates[0]).days} days ago; average gap over last {len(gaps)} gaps = "
        f"{statistics.mean(gaps):.1f} days" if gaps else "POSTING: not enough data"
    )
    out.append(f"VIEWS of last {len(recent)} posts: median={int(statistics.median(plays))}, max={max(plays)}, min={min(plays)}")
    cutoff = today - dt.timedelta(days=90)
    best = sorted((p for p in posts if (day(p) or today) >= cutoff), key=lambda p: p["plays"], reverse=True)[:3]
    out.append("TOP 3 IN LAST 90 DAYS (by views):")
    for p in best:
        out.append(f"  {day(p)} views={p['plays']} likes={p['likes']} shares={p['shares']} saves={p['collects']} dur={p['duration']}s | {p['description'][:90]}")
    out.append("LAST 10 POSTS (date | views | likes | comments | shares | saves | duration | #tags | caption):")
    for p in posts[:10]:
        grew = ""
        old = prev_posts.get(p["id"])
        if old:
            grew = f" (views {p['plays'] - old['plays']:+d} since last run)"
        out.append(f"  {day(p)} | {p['plays']} | {p['likes']} | {p['comments']} | {p['shares']} | {p['collects']} | {p['duration']}s | {len(p['hashtags'])} | {p['description'][:80]}{grew}")

# ---- niche search (Mondays) ----
if force or today.weekday() == 0:
    kw_file = DATA / "keywords.txt"
    keywords = [k.strip() for k in kw_file.read_text().splitlines() if k.strip()] if kw_file.is_file() else DEFAULT_KEYWORDS
    start = (today.toordinal() // 7) % len(keywords)
    picked = [keywords[(start + i) % len(keywords)] for i in range(min(3, len(keywords)))]
    cutoff = today - dt.timedelta(days=60)
    for kw in picked:
        res = call("/scrape/tiktok/search", keyword=kw)
        vids = [slim(v) for v in (res or {}).get("videos", [])]
        vids = [v for v in vids if (day(v) or today) >= cutoff and v["author"] != HANDLE]
        vids.sort(key=lambda v: v["plays"], reverse=True)
        append_snapshot("search-" + kw.replace(" ", "_"), {"videos": vids[:10]})
        out.append(f"TRENDING SEARCH '{kw}' (videos from last 60 days, top by views):")
        for v in vids[:6]:
            out.append(f"  {day(v)} @{v['author']} views={v['plays']} likes={v['likes']} shares={v['shares']} dur={v['duration']}s tags={','.join(v['hashtags'][:4])} | {v['description'][:90]}")
        if not vids:
            out.append("  (no recent results)")

out.append(f"CREDITS used this month: {used_this_month()}/{CAP}")
if errors:
    out.append("DATA ERRORS: " + "; ".join(errors))
print("\n".join(out))
sys.exit(0)
