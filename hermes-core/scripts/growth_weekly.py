#!/usr/bin/env python3
"""Weekly channel-growth digest: collect data, run the analysis, print a compact text for the agent. Zero LLM calls.

Pre-script of the weekly Hermes cron job (the agent turns the digest into the brief, see the channel-growth skill).
Credits per full run (10 each): TikTok posts, TikTok profile, Instagram reels, one search per keyword (4),
one posts call per competitor (4) = 110. Set GROWTH_OFFLINE=1 to analyse stored data at zero credits.
"""
import growth_lib as g

cfg = g.config()
out = [f"GROWTH DIGEST {g.TODAY} for TikTok @{cfg['tiktok']} / Instagram @{cfg['instagram']}"]

# ---- collect ----
res = g.call("/scrape/tiktok/posts", handle=cfg["tiktok"])
if res and res.get("posts"):
    g.save_snapshot("tt_posts", {"posts": [g.norm_tiktok(p) for p in res["posts"]]})

res = g.call("/scrape/tiktok/profile", handle=cfg["tiktok"])
if res and res.get("profile"):
    pr = res["profile"]  # biography deliberately not stored
    g.save_snapshot("tt_profile", {k: pr.get(k) for k in ("followers", "follows", "likes")})

res = g.call("/scrape/instagram/reels", handle=cfg["instagram"])
if res and res.get("reels"):
    g.save_snapshot("ig_reels", {"posts": [g.norm_ig(r) for r in res["reels"]]})

for kw in cfg["keywords"]:
    n_err = len(g.errors)
    res = g.call("/scrape/tiktok/search", keyword=kw)
    if res and res.get("videos"):
        g.save_snapshot("search_" + kw.replace(" ", "_"), {"videos": [g.norm_tiktok(v) for v in res["videos"]]})
    elif not g.OFFLINE:
        g.errors[n_err:] = [f"search '{kw}': " + (g.errors[n_err] if len(g.errors) > n_err else "no videos returned")]

for handle in cfg["competitors"]:
    res = g.call("/scrape/tiktok/posts", handle=handle)
    if res and res.get("posts"):
        g.save_snapshot("comp_" + handle, {"posts": [g.norm_tiktok(p) for p in res["posts"]]})

# ---- analyse ----
prof = g.load_rows("tt_profile")
if prof:
    last = prof[-1]
    line = f"TIKTOK PROFILE ({last['date']}): followers={last['followers']}, total likes={last['likes']}"
    if len(prof) > 1:
        old = prof[0] if len(prof) < 5 else prof[-5]
        line += f" | change since {old['date']}: followers {last['followers'] - old['followers']:+d}"
    out.append(line)

tt = g.latest_items("tt_posts")
if len(tt) >= 8:
    lines, tt_sorted = g.own_report(tt)
    out += lines
else:
    out.append("OWN TIKTOK: not enough posts stored yet")

niche = []
for kw in cfg["keywords"]:
    niche += g.latest_items("search_" + kw.replace(" ", "_"), "videos")
for handle in cfg["competitors"]:
    niche += g.latest_items("comp_" + handle)
owner = cfg["tiktok"]
niche = [v for v in niche if v.get("author") != owner]
lines, _ = g.niche_report(niche)
out += lines

ig = g.latest_items("ig_reels")
if ig and tt:
    out += g.cross_platform(tt, ig)
else:
    out.append("CROSS-POST: no Instagram data stored yet")
out.append("THREADS: no data source (HasData has no Threads API; the official Threads API only reads an account you authorize). Analysis not available.")

out += g.google_trends_vn()
out.append(f"CREDITS used this month: {g.credits_used()}/{g.CAP}")
if g.errors:
    out.append("DATA ERRORS: " + "; ".join(g.errors))
print("\n".join(out))
