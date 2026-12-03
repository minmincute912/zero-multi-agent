# Verified feeds and format checks

Check `Content-Type` before parsing. Only hand these to `ET.fromstring`: `application/xml`, `application/rss+xml`, `text/xml`. A `/feed` path that answers `text/html` is an SPA page, not RSS — parsing it raises `ParseError: syntax error: line 1, column 0`.

## Verified working

| Source | URL | Content-Type | Notes |
|---|---|---|---|
| Hacker News | https://hnrss.org/frontpage | application/xml | HN-style descriptions carry `Article URL:` / `Comments URL:` / `Points:` metadata — strip it. |
| Hacker News official | https://news.ycombinator.com/rss | application/xml | Alternative to hnrss.org. |
| Ars Technica | https://feeds.arstechnica.com/arstechnica/index | application/rss+xml | ~20 items with real summaries. Section feeds: `/arstechnica/technology-lab`, `/arstechnica/gadgets`, `/arstechnica/features`, `/arstechnica/science`; AI: https://arstechnica.com/ai/feed/ |

## Requires auth / not usable as a public feed

- **daily.dev**: no public RSS. `https://rss-app.daily.dev/` is a sign-in app that issues a private feed after OAuth; it cannot be fetched without the owner's account. Skip it or ask the owner for their private feed URL.
- **JS-rendered sites**: if `/feed`, `/rss`, `/atom` and `/index.xml` all return `text/html`, there is no RSS. Report that, then use `web_extract` or pick another source — do not feed the HTML to the XML parser.
