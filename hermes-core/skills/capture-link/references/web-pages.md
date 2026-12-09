# Article and web page capture

A page extractor can return a partial body on long or client-rendered articles: it may stop mid-sentence, or drop non-standard blocks (callouts, tip boxes, "ways to build" panels) while keeping the prose around them. Always read the end of what you got before summarizing — a confident summary of the first two thirds is worse than a short honest one.

## 1. Fetch the raw HTML when the extract is partial

Use a desktop User-Agent; mobile UAs often get a cut-down page.

```bash
cd "$BH_AGENT_WORKSPACE" && curl -sL --max-time 40 \
  -A "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Safari/537.36" \
  -o page.html -w "HTTP:%{http_code} SIZE:%{size_download}\n" "<url>"
```

A size in the hundreds of KB with dozens of occurrences of a distinctive word means the body is server-rendered and worth parsing rather than flagging as a JS-only page.

## 2. Extract with trafilatura (no install step)

```bash
cd "$BH_AGENT_WORKSPACE" && uv run --quiet --with trafilatura python - <<'PY'
import trafilatura
h = open('page.html', encoding='utf-8', errors='replace').read()
t = trafilatura.extract(h, include_comments=False, include_tables=True, favor_recall=True) or ''
open('page.txt', 'w', encoding='utf-8').write(t)
print("chars:", len(t))
print(t[:600])
PY
```

`favor_recall=True` keeps more surrounding text. Then check the tail of `page.txt`: the last heading should be the article's real last section (acknowledgements, conclusion, references). If a section the article itself promised is missing, trafilatura dropped a custom block — see step 3.

## 3. Rescue a dropped section from the HTML

Find a distinctive sentence from the missing block (not a generic heading, which occurs in navigation and related-article lists too), then strip tags from a window around it:

```python
import re, html as H
h = open('page.html', encoding='utf-8', errors='replace').read()
i = h.find('<distinctive phrase from the missing section>')
region = h[i-2500:i+22000]
cut = region.find('</section>')
if cut > 0:
    region = region[:cut]
txt = re.sub(r'<(script|style)[^>]*>.*?</\1>', '', region, flags=re.S)
txt = H.unescape(re.sub(r'<[^>]+>', '\n', txt))
print('\n'.join(l.strip() for l in txt.split('\n') if l.strip())[:6000])
```

`</section>` bounds the window so the output does not run into the related-articles carousel. Cut scope to what you need and do not paste the raw HTML into context.

## 4. Store a clean source URL

- Drop tracking parameters (`fbclid`, `gclid`, `utm_*`, `_r`, `_t`) from the `source:` line; keep the canonical URL.
- A localized path (`/fr/`, `/vi/`, `/de/`) can serve the article in English while the URL says otherwise. Follow the page's own canonical/alternate link and store that when it is obvious; otherwise keep the URL you actually fetched.
- Titles and bylines come from the page, not from the URL slug. Slug the filename from the title.

## Pitfalls

- The extracted text is often one long line: `read_file` truncates it. Print slices from Python instead of assuming the read was complete.
- Do not pipe a 500 KB HTML file through a regex that scans the whole document with `re.S` and alternation — it can hang. Search for a literal phrase with `str.find` and slice.
- Meta-tag scans (`og:description`) are marketing copy, not the article; never summarize from them.
- If the page is a docs site with tabs or accordions, the collapsed panels are usually in the HTML but absent from the rendered text — search the raw HTML for a phrase you know belongs there before concluding it is missing.
