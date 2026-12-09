"""Shared data access and analysis for the channel-growth jobs. Zero LLM calls.

Data comes from HasData (https://docs.hasdata.com). Every successful call costs 10 credits; a monthly cap
(GROWTH_MONTHLY_CREDIT_CAP, default 900 of the 1000 free) stops further calls. Failed calls are not billed.
Everything is stored OUTSIDE the Obsidian vault (the vault backup repo is public). The biography field of
profiles is never stored: it can hold contact details. GROWTH_OFFLINE=1 skips every API call and analyses
the stored snapshots only (used for testing at zero credits).
"""
import collections
import datetime as dt
import difflib
import functools
import json
import os
import re
import statistics as st
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path
from zoneinfo import ZoneInfo

TZ = ZoneInfo("Asia/Ho_Chi_Minh")
DATA = Path(os.environ.get("GROWTH_DATA_DIR", "/srv/hermes/workspace/tiktok"))
API = "https://api.hasdata.com"
COST = 10
CAP = int(os.environ.get("GROWTH_MONTHLY_CREDIT_CAP", "900"))
OFFLINE = os.environ.get("GROWTH_OFFLINE") == "1"
# Channels share ONE credit ledger and ONE provider budget: every channel's jobs point GROWTH_LEDGER at the same file.
LEDGER = Path(os.environ.get("GROWTH_LEDGER", DATA / "ledger.json"))
CHANNELS = int(os.environ.get("GROWTH_CHANNELS", "2"))  # channels whose weekly job must stay funded (quynhdoll + mingcoquynh)
NOW = dt.datetime.now(TZ)
TODAY = NOW.date()

DEFAULT_CONFIG = {
    "tiktok": "quynhdoll.03",
    "instagram": "iamquynhxinhgai",
    # Creators found in niche searches (Hanoi food). Edit config.json in the data dir to change them.
    "competitors": ["eatwhning", "mohanoi000", "trahanh2000", "ohanoi.vn"],
    "keywords": ["review quán ăn Hà Nội", "ăn gì ở Hà Nội", "địa điểm chụp ảnh Hà Nội", "review làm đẹp Hà Nội"],
}

# Ordered: the first matching topic wins. Word-boundary regexes (so "mi" does not match "mình").
TOPICS = [
    ("chè/bánh ngọt nóng", ["chè", "bánh trôi", "bánh đúc", "bánh rán", "sữa chua", "kem"]),
    ("trà/cà phê/đồ uống", ["trà", "cafe", "cà phê", "matcha", "nước"]),
    ("làm đẹp", ["mi", "salon", "nail", "làm đẹp", "makeup", "skincare", "tóc", "spa"]),
    ("địa điểm/chụp ảnh/vui chơi", ["chụp", "check in", "checkin", "địa điểm", "khu vui chơi", "photobooth", "tttm", "ngắm", "toạ độ", "hẹn hò", "date"]),
    ("món ăn/quán cụ thể", ["ăn", "nướng", "mì", "cơm", "gà", "lẩu", "phở", "bún", "bánh", "miến", "xôi", "bò", "hải sản", "quán", "nhà hàng", "foodtour"]),
]
SEASON_RE = re.compile(r"lạnh|đông|mùa|giáng sinh|noel|tuyết|tết|trung thu|nắng nóng|hè\b", re.I)
URGENCY_RE = re.compile(r"giới hạn|chỉ có|dùng thử|ngày cuối|khuyến mãi|sale|mới mở|ra mắt|mới\b|limited", re.I)
STOP = set("""và của là có cho các này nè nha nhé thì mà ở tại với một những để được đi không cả nhà tui mình ơi
quá lắm rất cũng như khi nào đã sẽ đang cùng từ ra vào lên về nhưng nên vì nếu thế vậy gì ai đây đó kia
the and for you this that with from are your hà nội hanoi quynhdoll03""".split())

errors = []


# ---------------- config, ledger, API ----------------
def config():
    cfg = dict(DEFAULT_CONFIG)
    try:
        cfg.update(json.loads((DATA / "config.json").read_text()))
    except (OSError, ValueError):
        pass
    return cfg


def _api_key():
    key = os.environ.get("HASDATA_API_KEY")
    if key:
        return key
    env = Path.home() / ".hermes" / ".env"
    if env.is_file():
        for line in env.read_text().splitlines():
            if line.startswith("HASDATA_API_KEY="):
                return line.split("=", 1)[1].strip().strip("\"'")
    return None


def _ledger():
    try:
        return json.loads(LEDGER.read_text())
    except (OSError, ValueError):
        return {}


def credits_used():
    return _ledger().get(TODAY.strftime("%Y-%m"), 0)


APIFY_CAP_USD = float(os.environ.get("GROWTH_APIFY_CAP_USD", "4.5"))  # of the $5 free monthly credit
APIFY_EST = 0.10  # USD per call, measured 2026-12-03 (unverified long-term); Apify's meter lags, so we also keep a local estimate
WEEKLY_HASDATA, WEEKLY_APIFY = 20, 8 * APIFY_EST  # what one weekly run spends per provider


def weekly_reserve(per_run):
    """Budget the weekly job still needs this month (Sundays after today), so daily alerts never starve it."""
    last = (TODAY.replace(day=28) + dt.timedelta(days=4)).replace(day=1) - dt.timedelta(days=1)
    n = sum(1 for d in range(TODAY.day + 1, last.day + 1) if TODAY.replace(day=d).weekday() == 6)
    return n * per_run * CHANNELS


def _apify_used(hdr):
    with urllib.request.urlopen(urllib.request.Request("https://api.apify.com/v2/users/me/limits", headers=hdr), timeout=30) as r:
        meter = json.load(r)["data"]["current"]["monthlyUsageUsd"]
    return max(_ledger().get("apify-" + TODAY.strftime("%Y-%m"), 0), meter)
APIFY_ACTOR = "clockworks~tiktok-scraper"


def _env_key(name):
    if os.environ.get(name):
        return os.environ[name]
    env = Path.home() / ".hermes" / ".env"
    if env.is_file():
        for line in env.read_text().splitlines():
            if line.startswith(name + "="):
                return line.split("=", 1)[1].strip().strip("\"'")
    return None


def _apify(payload, reserve=False, actor=APIFY_ACTOR):
    """Run an Apify actor synchronously; returns its raw dataset items or None. Budget = Apify's own usage meter."""
    if OFFLINE:
        return None
    tok = _env_key("APIFY_TOKEN")
    if not tok:
        return None
    hdr = {"Authorization": f"Bearer {tok}", "Content-Type": "application/json"}
    try:
        limit = APIFY_CAP_USD - (weekly_reserve(WEEKLY_APIFY) if reserve else 0)
        if _apify_used(hdr) + APIFY_EST > limit:
            errors.append(f"apify budget reached ({limit:.2f} USD)")
            return None
        body = {"resultsPerPage": 30, "shouldDownloadVideos": False, "shouldDownloadCovers": False, "shouldDownloadSubtitles": False, **payload}
        req = urllib.request.Request(f"https://api.apify.com/v2/acts/{actor}/run-sync-get-dataset-items?timeout=150",
                                     data=json.dumps(body).encode(), headers=hdr, method="POST")
        with urllib.request.urlopen(req, timeout=170) as r:
            items = json.load(r)
    except Exception as e:
        errors.append(f"apify {type(e).__name__}: {e}")
        return None
    led, key = _ledger(), "apify-" + TODAY.strftime("%Y-%m")
    led[key] = round(led.get(key, 0) + APIFY_EST, 2)
    DATA.mkdir(parents=True, exist_ok=True)
    LEDGER.write_text(json.dumps(led))
    return [i for i in items if isinstance(i, dict) and i.get("id")]


def _tt_from_apify(items):
    """Apify TikTok items -> HasData-shaped raw dicts (what norm_tiktok expects)."""
    return [{
        "id": i.get("id"), "createTime": i.get("createTimeISO"), "plays": i.get("playCount"), "likes": i.get("diggCount"),
        "comments": i.get("commentCount"), "shares": i.get("shareCount"), "collects": i.get("collectCount"),
        "duration": (i.get("videoMeta") or {}).get("duration"), "hashtags": [h.get("name", "") for h in (i.get("hashtags") or [])],
        "description": i.get("text"), "author": (i.get("authorMeta") or {}).get("name"),
    } for i in items]


def tt_posts(handle, prefer="apify", reserve=False):
    """TikTok posts of a handle as {"posts": [...]}. `prefer` picks the provider tried first; the other is the fallback."""
    for src in (["apify", "hasdata"] if prefer == "apify" else ["hasdata", "apify"]):
        res = _apify({"profiles": [handle], "profileScrapeSections": ["videos"]}, reserve) if src == "apify" else call("/scrape/tiktok/posts", reserve=reserve, handle=handle)
        items = _tt_from_apify(res) if src == "apify" and res else (None if src == "apify" else (res or {}).get("posts"))
        if items:
            return {"posts": items}
    return None


def tt_search(keyword, prefer="apify", reserve=False):
    """TikTok search results as {"videos": [...]}, same provider order logic as tt_posts."""
    for src in (["apify", "hasdata"] if prefer == "apify" else ["hasdata", "apify"]):
        res = _apify({"searchQueries": [keyword], "searchSection": "/video"}, reserve) if src == "apify" else call("/scrape/tiktok/search", reserve=reserve, keyword=keyword)
        items = _tt_from_apify(res) if src == "apify" and res else (None if src == "apify" else (res or {}).get("videos"))
        if items:
            return {"videos": items}
    return None


def ig_reels(handle, prefer="apify", reserve=False):
    """Instagram reels as {"reels": [...]} in HasData shape (what norm_ig expects)."""
    for src in (["apify", "hasdata"] if prefer == "apify" else ["hasdata", "apify"]):
        if src == "apify":
            res = _apify({"username": [handle], "resultsLimit": 30}, reserve, actor="apify~instagram-reel-scraper")
            items = [{"id": r.get("id"), "timestamp": r.get("timestamp"), "playsCount": r.get("videoPlayCount"),
                      "commentsCount": r.get("commentsCount"), "caption": r.get("caption"),
                      "hashtags": r.get("hashtags")} for r in res or []]
        else:
            items = (call("/scrape/instagram/reels", reserve=reserve, handle=handle) or {}).get("reels")
        if items:
            return {"reels": items}
    return None


def call(path, reserve=False, **params):
    """GET a HasData endpoint. Returns parsed JSON or None (reason appended to `errors`)."""
    if OFFLINE:
        return None
    key = _api_key()
    if not key:
        errors.append("HASDATA_API_KEY missing")
        return None
    limit = CAP - (weekly_reserve(WEEKLY_HASDATA) if reserve else 0)
    if credits_used() + COST > limit:
        errors.append(f"credit cap {limit} reached, skipped {path}")
        return None
    req = urllib.request.Request(f"{API}{path}?{urllib.parse.urlencode(params)}", headers={"x-api-key": key})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            body = json.load(r)
    except urllib.error.HTTPError as e:
        errors.append(f"{path} HTTP {e.code}")
        return None
    except Exception as e:
        errors.append(f"{path} {type(e).__name__}: {e}")
        return None
    led = _ledger()
    month = TODAY.strftime("%Y-%m")
    led[month] = led.get(month, 0) + COST
    DATA.mkdir(parents=True, exist_ok=True)
    LEDGER.write_text(json.dumps(led))
    return body


# ---------------- storage ----------------
def _hist(name):
    return DATA / "history" / f"{name}.jsonl"


def load_rows(name):
    p = _hist(name)
    if not p.is_file():
        return []
    return [json.loads(x) for x in p.read_text().splitlines() if x.strip()]


def save_snapshot(name, payload):
    (DATA / "history").mkdir(parents=True, exist_ok=True)
    rows = [r for r in load_rows(name) if r.get("date") != str(TODAY)]
    rows.append({"date": str(TODAY), **payload})
    _hist(name).write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows[-60:]) + "\n")
    return rows


def parse_time(s):
    try:
        return dt.datetime.fromisoformat(str(s).replace("Z", "+00:00")).astimezone(TZ)
    except ValueError:
        return None


def norm_tiktok(p):
    t = parse_time(p.get("createTime"))
    return {
        "id": str(p.get("id")), "t": t.isoformat() if t else None, "plays": p.get("plays") or 0,
        "likes": p.get("likes") or 0, "comments": p.get("comments") or 0, "shares": p.get("shares") or 0,
        "saves": p.get("collects") or 0, "duration": p.get("duration") or 0,
        "hashtags": [h if isinstance(h, str) else (h or {}).get("name", "") for h in (p.get("hashtags") or [])],
        "caption": (p.get("description") or "").replace("\n", " ")[:220],
        "author": (p.get("author") or {}).get("username") if isinstance(p.get("author"), dict) else p.get("author"),
    }


def norm_ig(r):
    t = parse_time(r.get("timestamp"))
    return {
        "id": str(r.get("id")), "t": t.isoformat() if t else None, "plays": r.get("playsCount") or 0,
        "comments": r.get("commentsCount") or 0,  # likesCount is NOT stored: the scraper returns a constant 3
        "caption": (r.get("caption") or "").replace("\n", " ")[:220],
        "hashtags": [h if isinstance(h, str) else (h or {}).get("name", "") for h in (r.get("hashtags") or [])],
    }


def latest_items(name, key="posts"):
    rows = load_rows(name)
    items = rows[-1].get(key, []) if rows else []
    for it in items:
        it["dt"] = parse_time(it["t"]) if it.get("t") else None
    return [i for i in items if i["dt"]]


# ---------------- features ----------------
@functools.lru_cache(maxsize=1)
def _topic_defs():
    """config.json may carry its own "topics": [[name, [words...]], ...] (a couple/lifestyle channel is not a food channel)."""
    return config().get("topics") or TOPICS


def topic_of(p):
    cap = p["caption"].lower()
    for name, words in _topic_defs():
        if any(re.search(rf"(?<!\w){re.escape(w)}(?!\w)", cap) for w in words):
            return name
    return "khác (vlog/thời tiết/chung chung)"


def _bucket_dur(p):
    d = p["duration"]
    return None if not d else ("<=55s" if d <= 55 else "56-75s" if d <= 75 else ">75s")


def _bucket_hour(p):
    h = p["dt"].hour
    return "sáng 5-11h" if 5 <= h < 12 else "chiều 12-17h" if h < 18 and h >= 12 else "tối 18-23h" if h >= 18 else "khuya 0-4h"


FACTORS = {
    "chủ đề": topic_of,
    "độ dài video": _bucket_dur,
    "số hashtag": lambda p: "4+ hashtag" if len(p["hashtags"]) >= 4 else "0-3 hashtag",
    "giờ đăng": _bucket_hour,
    "ngày đăng": lambda p: "thứ 2-5" if p["dt"].weekday() < 4 else "thứ 6-CN",
    "bám mùa/dịp": lambda p: "có nhắc mùa/dịp" if SEASON_RE.search(p["caption"]) else "không",
    "có địa chỉ 📍": lambda p: "có 📍" if "📍" in p["caption"] else "không",
    "tạo gấp gáp/mới": lambda p: "có (giới hạn/mới/dùng thử)" if URGENCY_RE.search(p["caption"]) else "không",
}


def med(xs):
    return st.median(xs) if xs else 0


def conf(n):
    return "rất ít mẫu" if n < 4 else "tham khảo" if n < 8 else "khá chắc"


# ---------------- analysis ----------------
def factor_table(posts):
    base = med([p["plays"] for p in posts]) or 1
    rows = []
    for fname, fn in FACTORS.items():
        groups = collections.defaultdict(list)
        for p in posts:
            k = fn(p)
            if k:
                groups[k].append(p)
        for level, items in groups.items():
            plays = [i["plays"] for i in items]
            rows.append({
                "factor": fname, "level": level, "n": len(items), "median": int(med(plays)), "lift": med(plays) / base,
                "share_pct": 100 * med([i["shares"] / max(i["plays"], 1) for i in items]),
                "save_pct": 100 * med([i["saves"] / max(i["plays"], 1) for i in items]), "conf": conf(len(items)),
            })
    return base, rows


def own_report(posts):
    out = []
    posts = sorted(posts, key=lambda p: p["dt"], reverse=True)
    base, rows = factor_table(posts)
    total = sum(p["plays"] for p in posts) or 1
    top = max(posts, key=lambda p: p["plays"])
    out.append(f"OWN TIKTOK ({len(posts)} posts): median views={int(base)}, best={top['plays']} ({100 * top['plays'] / total:.0f}% of all views come from one post on {top['dt'].date()}), worst={min(p['plays'] for p in posts)}")
    recent, prior = posts[:5], posts[5:15]
    if len(recent) >= 3 and len(prior) >= 3:
        r, q = med([p["plays"] for p in recent]), med([p["plays"] for p in prior])
        out.append(f"MOMENTUM: median views of last 5 posts={int(r)} vs previous 10={int(q)} ({r / q:.2f}x)")
    gaps = [(posts[i]["dt"] - posts[i + 1]["dt"]).days for i in range(min(len(posts) - 1, 10))]
    if gaps:
        out.append(f"CADENCE: last post {(TODAY - posts[0]['dt'].date()).days} days ago, median gap {med(gaps):.0f} days, longest recent gap {max(gaps)} days")
    out.append("LEVERS (factor | level | n | median views | lift vs overall median | share% | save% | confidence). Only levels with n>=3 shown, strongest effects first:")
    shown = [r for r in rows if r["n"] >= 3]
    shown.sort(key=lambda r: abs(r["lift"] - 1), reverse=True)
    for r in shown[:16]:
        out.append(f"  {r['factor']} | {r['level']} | n={r['n']} | {r['median']} | {r['lift']:.2f}x | {r['share_pct']:.1f}% | {r['save_pct']:.1f}% | {r['conf']}")
    # recipe: best level per factor among n>=4
    recipe = []
    for fname in FACTORS:
        cands = [r for r in rows if r["factor"] == fname and r["n"] >= 4]
        if len(cands) >= 2:
            best = max(cands, key=lambda r: r["lift"])
            if best["lift"] >= 1.15:
                recipe.append(f"{fname}={best['level']} ({best['lift']:.2f}x, n={best['n']}, {best['conf']})")
    out.append("RECIPE (best level per factor, n>=4): " + ("; ".join(recipe) if recipe else "no factor has a clear winner yet"))
    weak = [r for r in rows if r["factor"] == "chủ đề" and r["n"] >= 3 and r["lift"] <= 0.75]
    if weak:
        out.append("WEAK TOPICS: " + "; ".join(f"{r['level']} ({r['lift']:.2f}x, n={r['n']})" for r in weak))
    return out, posts


def velocity(v, days=21):
    age = max((TODAY - v["dt"].date()).days, 1)
    return v["plays"] / age if age <= days else None


def tokens(caption):
    return [w for w in re.findall(r"[\w]+", caption.lower()) if len(w) > 2 and w not in STOP and not w.isdigit()]


def niche_report(videos):
    """videos: list of normalized TikTok videos from searches/competitors (all authors except the owner)."""
    out = []
    seen, uniq = set(), []
    for v in videos:
        if v["id"] not in seen and v.get("dt"):
            seen.add(v["id"])
            uniq.append(v)
    scored = [(velocity(v), v) for v in uniq]
    scored = [(s, v) for s, v in scored if s is not None]
    if len(scored) < 8:
        return ["NICHE: not enough recent videos to benchmark"], []
    scored.sort(key=lambda x: x[0], reverse=True)
    top = [v for _, v in scored[: max(5, len(scored) // 4)]]
    rest = [v for _, v in scored[len(top):]]
    out.append(f"NICHE BENCHMARK: {len(scored)} niche videos from the last 21 days; 'velocity' = views per day since posting. Top quarter shown.")
    out.append("FASTEST-GROWING VIDEOS (velocity views/day | views | age days | creator | duration | #tags | caption):")
    for s, v in scored[:8]:
        out.append(f"  {int(s)} | {v['plays']} | {(TODAY - v['dt'].date()).days} | @{v['author']} | {v['duration']}s | {len(v['hashtags'])} | {v['caption'][:90]}")
    out.append(f"WHAT FAST VIDEOS HAVE IN COMMON: median duration {int(med([v['duration'] for v in top]))}s (rest {int(med([v['duration'] for v in rest]))}s), median hashtags {med([len(v['hashtags']) for v in top]):.0f} (rest {med([len(v['hashtags']) for v in rest]):.0f}), share rate {100 * med([v['shares'] / max(v['plays'], 1) for v in top]):.1f}% (rest {100 * med([v['shares'] / max(v['plays'], 1) for v in rest]):.1f}%)")
    ctop, crest = collections.Counter(), collections.Counter()
    for v in top:
        ctop.update(set(tokens(v["caption"])))
    for v in rest:
        crest.update(set(tokens(v["caption"])))
    hot = sorted(((w, c) for w, c in ctop.items() if c >= 2), key=lambda x: x[1] / (crest[x[0]] / max(len(rest), 1) * len(top) + 1), reverse=True)[:12]
    if hot:
        out.append("OVER-REPRESENTED WORDS IN FAST VIDEOS (word:count in top): " + ", ".join(f"{w}:{c}" for w, c in hot))
    tags = collections.Counter(h.lower() for v in top for h in v["hashtags"] if h)
    if tags:
        out.append("COMMON HASHTAGS IN FAST VIDEOS: " + ", ".join(f"#{h}({c})" for h, c in tags.most_common(8)))
    return out, top


def cross_platform(tt, ig):
    out = []
    pairs, used = [], set()
    for r in sorted(ig, key=lambda r: r["dt"]):
        best = None
        for t in tt:
            if t["id"] in used:
                continue
            dd = abs((t["dt"] - r["dt"]).total_seconds()) / 86400
            if dd > 2:
                continue
            sim = difflib.SequenceMatcher(None, t["caption"][:50].lower(), r["caption"][:50].lower()).ratio() if r["caption"] else 0
            score = dd - 2 * sim
            if best is None or score < best[0]:
                best = (score, t)
        if best:
            used.add(best[1]["id"])
            pairs.append((best[1], r))
    if not pairs:
        return ["CROSS-POST: no matching TikTok/Instagram pairs found"]
    ratios = [r["plays"] / max(t["plays"], 1) for t, r in pairs]
    out.append(f"CROSS-POST TIKTOK vs INSTAGRAM REELS ({len(pairs)} matched pairs by date/caption): Instagram views are a median {100 * med(ratios):.0f}% of the TikTok views of the same video (instagram likes unavailable, scraper returns a constant)")
    out.append("PAIRS (date | topic | TikTok views | Instagram views | IG as % of TikTok):")
    for (t, r), x in sorted(zip(pairs, ratios), key=lambda z: z[0][0]["dt"], reverse=True)[:10]:
        out.append(f"  {t['dt'].date()} | {topic_of(t)} | {t['plays']} | {r['plays']} | {100 * x:.0f}%")
    over = [(t, x) for (t, r), x in zip(pairs, ratios) if x >= med(ratios) * 1.4]
    if over:
        out.append("OVER-INDEX ON INSTAGRAM (IG share clearly above her median): " + "; ".join(f"{topic_of(t)} {t['dt'].date()} ({100 * x:.0f}%)" for t, x in over))
    cutoff = TODAY - dt.timedelta(days=60)
    missing = [t for t in tt if t["id"] not in used and t["dt"].date() >= cutoff and t["plays"] >= med([p["plays"] for p in tt])]
    if missing:
        out.append("GOOD TIKTOK VIDEOS (last 60 days, above her median) NOT FOUND ON INSTAGRAM REELS: " + "; ".join(f"{t['dt'].date()} {t['plays']} views '{t['caption'][:40]}'" for t in missing[:5]))
    return out


def google_trends_vn():
    """Free: Google Trends daily trending searches for Vietnam, filtered to words relevant to the niche."""
    if OFFLINE:
        return []
    niche = re.compile(r"ăn|quán|món|lạnh|đông|tết|noel|giáng sinh|cafe|trà|chè|phở|bún|bánh|lẩu|nướng|làm đẹp|mỹ phẩm|skincare|du lịch|check in|thời tiết|rét|nồm|ngày", re.I)
    try:
        req = urllib.request.Request("https://trends.google.com/trending/rss?geo=VN", headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=20) as r:
            root = ET.fromstring(r.read())
    except Exception as e:
        errors.append(f"google trends: {type(e).__name__}")
        return []
    ns = {"ht": "https://trends.google.com/trending/rss"}
    hits = []
    for item in root.iter("item"):
        title = item.findtext("title") or ""
        if niche.search(title):
            hits.append(f"{title} ({item.findtext('ht:approx_traffic', namespaces=ns) or '?'})")
    return ["GOOGLE TRENDS VN (today, niche-related searches only): " + ("; ".join(hits[:8]) if hits else "none related to food/beauty/lifestyle today")]
