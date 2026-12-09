#!/usr/bin/env python3
"""Daily growth alert, no LLM. Prints a Vietnamese message ONLY when something notable happened, else nothing (silent).

Runs daily, alternating provider by day parity (even: HasData 10 credits, odd: Apify ~$0.10; each falls back to the other; reserve=True keeps the weekly job's budget untouched): looks at the channel's TikTok posts and reports
(a) a new post and how it is tracking against her median, (b) a post that is clearly taking off.
Used with `hermes cron create ... --no-agent --script growth_alert.py`.
"""
import growth_lib as g


def vn(n):
    return f"{int(n):,}".replace(",", ".")


def dec(x):
    """Vietnamese decimal comma, one digit, no trailing ',0' (2.0 -> '2', 3.3 -> '3,3')."""
    return f"{x:.1f}".replace(".", ",").removesuffix(",0")


cfg = g.config()
before = {p["id"]: p for p in g.latest_items("tt_posts")}
res = g.tt_posts(cfg["tiktok"], prefer="apify" if g.TODAY.toordinal() % 2 else "hasdata", reserve=True)
if not res:
    raise SystemExit(0)
g.save_snapshot("tt_posts", {"posts": [g.norm_tiktok(p) for p in res["posts"]]})
posts = g.latest_items("tt_posts")
base = g.med([p["plays"] for p in posts[:20]]) or 1
msgs = []
for p in sorted(posts, key=lambda p: p["dt"], reverse=True):
    age_h = (g.NOW - p["dt"]).total_seconds() / 3600
    if age_h > 96:
        break
    is_new = p["id"] not in before
    ratio = p["plays"] / base
    title = ((p["caption"][:50] + "…") if len(p["caption"]) > 50 else p["caption"]) or "(không có chú thích)"
    if ratio >= 1.5 and age_h >= 12:
        msgs.append(f"Video \"{title}\" đang chạy tốt: {vn(p['plays'])} lượt xem sau {dec(age_h / 24)} ngày, gấp {dec(ratio)} lần mức trung vị ({vn(base)}). " + ("Nên đăng chéo sang Instagram Reels ngay và trả lời bình luận." if cfg["instagram"] else "Nên trả lời bình luận và làm thêm video cùng chủ đề."))
    elif is_new:
        msgs.append(f"Có video mới \"{title}\": {vn(p['plays'])} lượt xem sau {age_h:.0f} giờ (mức trung vị của kênh là {vn(base)}). Theo dõi thêm 1 đến 2 ngày.")
    elif ratio < 0.4 and age_h >= 48 and p["duration"]:  # photo posts (no duration) are not comparable
        msgs.append(f"Video \"{title}\" chạy chậm: {vn(p['plays'])} lượt xem sau {dec(age_h / 24)} ngày, chỉ bằng {dec(ratio)} lần mức trung vị. Ghi lại chủ đề này để thử khác đi.")
if msgs:
    print(f"Cập nhật kênh TikTok @{cfg['tiktok']}\n\n" + "\n\n".join(msgs))
