# RSS Format Reference

Common RSS tag names and their typical contents:

- `<title>` – The article headline (required).
- `<link>` – URL to the full article (required).
- `<description>` – Short summary or excerpt of the article (optional).
- `<author>` – Author name or email (optional).
- `<pubDate>` – Publication date in RFC 822 format (optional).
- `<category>` – Topic category or tags (optional, may repeat).
- `<guid>` – Unique identifier for the item (optional).
- `<enclosure>` – Media attachment (audio/video), usually with `url`, `length`, and `type` attributes.

**Vietnamese note**: `<description>` may contain HTML entities; strip or decode them when extracting plain‑text summaries.
