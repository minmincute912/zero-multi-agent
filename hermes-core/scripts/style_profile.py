#!/usr/bin/env python3
"""Build the AUTO part of the owner's style profile (style.md) from stored captions and transcripts. No LLM, no API calls.

Writes <data dir>/style.md between AUTO markers; anything the owner or agent writes outside the markers is kept.
Run collect_transcripts.py first for the spoken part.
"""
import collections
import re
import statistics as st
import unicodedata
import growth_lib as g

A0, A1 = "<!-- AUTO:START -->", "<!-- AUTO:END -->"
PHRASES = ["tui", "cả nhà", "nè", "nhó", "nha", "nhé", "choa", "quá", "ơi", "mình", "tôi", "các bác", "mọi người", "bạn"]

posts = g.latest_items("tt_posts")
if not posts:
    raise SystemExit("no stored posts: run growth_weekly.py first")
by_id = {p["id"]: p for p in posts}
caps = [p["caption"] for p in posts]


def pct(n, total=len(caps)):
    return f"{100 * n // max(total, 1)}%"


STRETCH = re.compile(r"(\w)\1{2,}")


def has_word(w, text):
    return bool(re.search(r"(?<!\w)" + w + r"(?!\w)", text.lower()))


def words(s):
    return re.findall(r"\w+", s.lower())


lines = [f"## Caption voice ({len(caps)} captions)",
         f"- median caption length: {int(st.median(len(words(c)) for c in caps))} words (hashtags included)",
         f"- 📍 address in caption: {pct(sum('📍' in c for c in caps))}; own hashtag #{g.config()['tiktok'].replace('.', '')}: {pct(sum(g.config()['tiktok'].replace('.', '') in c.lower() for c in caps))}",
         f"- stretched letters (e.g. 'nhiềuuu', 'quó'): {pct(sum(bool(STRETCH.search(c)) for c in caps))}",
         "- words/phrases (share of captions containing each): " + ", ".join(f"{w} {pct(sum(has_word(w, c) for c in caps))}" for w in PHRASES)]
emo = collections.Counter(ch for c in caps for ch in c if unicodedata.category(ch) == "So" and ch != "📍")
lines.append("- emoji most used: " + " ".join(f"{e}{n}" for e, n in emo.most_common(8)))
top = sorted(posts, key=lambda p: p["plays"], reverse=True)[:5]
lines.append("- caption openings of her 5 most viewed videos (views | first words):")
lines += [f"  - {p['plays']} | {' '.join(p['caption'].split()[:12])}" for p in top]

tr_dir = g.DATA / "transcripts"
trs = []
for f in sorted(tr_dir.glob("*.txt")) if tr_dir.is_dir() else []:
    rows = f.read_text().splitlines()
    body = [re.sub(r"^\[\d+:\d+\] ", "", r) for r in rows[2:] if r.strip()]
    vid = rows[0].split("|")[0].strip("# ").strip()
    if body:
        trs.append((by_id.get(vid), body))
if trs:
    allw = [w for _, b in trs for w in words(" ".join(b))]
    tri = collections.Counter(zip(allw, allw[1:], allw[2:]))
    spoken = len(trs)
    lines += ["", f"## How she speaks ({spoken} transcripts, TikTok auto-captions, may contain errors)",
              f"- median spoken length: {int(st.median(len(words(' '.join(b))) for _, b in trs))} words per video",
              "- address words (share of videos): " + ", ".join(f"{w} {pct(sum(w in words(' '.join(b)) for _, b in trs), spoken)}" for w in ["mình", "tui", "tôi", "mọi", "các"]),
              "- most repeated 3-word phrases: " + "; ".join(" ".join(t) + f" ({n})" for t, n in tri.most_common(40) if len(set(t)) > 1)[:420]]
    best = sorted([t for t in trs if t[0]], key=lambda t: t[0]["plays"], reverse=True)[:5]
    lines.append("- first 2 spoken lines (the hook) and last 2 lines (the close) of her 5 most viewed videos:")
    for p, b in best:
        lines.append(f"  - {p['plays']} views | OPEN: {' / '.join(b[:2])} | CLOSE: {' / '.join(b[-2:])}")
else:
    lines += ["", "## How she speaks", "- no transcripts stored yet: run collect_transcripts.py"]

path = g.DATA / "style.md"
old = path.read_text() if path.is_file() else "# Style profile\n\n## Notes from her (hand-written, the script never touches this)\n- \n"
block = f"{A0}\n_auto-generated {g.TODAY}; do not edit between the markers_\n\n" + "\n".join(lines) + f"\n{A1}"
if A0 in old and A1 in old:
    new = old[:old.index(A0)] + block + old[old.index(A1) + len(A1):]
else:
    new = block + "\n\n" + old
g.DATA.mkdir(parents=True, exist_ok=True)
path.write_text(new)
print(f"style.md updated: {len(caps)} captions, {len(trs)} transcripts")
