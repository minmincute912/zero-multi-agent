# YouTube transcripts

Try in this order and stop at the first success.

## 1. Bundled script

```bash
bash /opt/hermes-platform/hermes-core/skills/capture-link/yt-transcript.sh "<url>"
```

It prints TITLE, CHANNEL, DURATION and the transcript (capped at 40 KB).

## 2. If it fails with HTTP 429 or a format error

`HTTP Error 429: Too Many Requests`, `Requested format is not available`, or `The page needs to be reloaded` from `yt-dlp` mean YouTube is throttling the caption endpoint or rejecting the player client. They do NOT mean the video has no captions. Do not loop over `--extractor-args youtube:player_client=...` — every client hits the same timedtext endpoint.

Use `youtube-transcript-api`, which calls the inner transcript endpoint instead. `uv` installs it on the fly, so there is nothing to set up beforehand:

```bash
cd "$BH_AGENT_WORKSPACE" && uv run --quiet --with youtube-transcript-api python - <<'PY'
from youtube_transcript_api import YouTubeTranscriptApi

api = YouTubeTranscriptApi()
t = api.fetch("<VIDEO_ID>", languages=["en", "en-orig"])
txt = " ".join(s.text for s in t.snippets)
open("transcript.txt", "w", encoding="utf-8").write(txt)
print("OK chars:", len(txt))
print(txt[:300])
PY
```

- `<VIDEO_ID>` is the `v=` query parameter.
- Prefer this over downloading audio and transcribing: it is seconds instead of minutes, and costs no model tokens.
- Only if this also raises `NoTranscriptFound` do you tell the owner there are no English captions.

## 3. Metadata when the script gave nothing

Cheap and unthrottled: `curl -s "https://www.youtube.com/oembed?url=<url>&format=json"` returns title and author. `uvx yt-dlp -J` returns everything including `automatic_captions` URLs, but those URLs are the rate-limited timedtext ones — read the metadata, do not fetch them.

## Pitfalls

- Auto-captions are ASR output: personal names, product names and numbers are frequently wrong. Take the title and channel from oEmbed/the page, and do not put a garbled proper noun in the note frontmatter.
- A 15-20 minute talk is roughly 15K characters. Read all of it before summarizing; pass only the summary into later context, never the raw transcript.
- The transcript file is one long line; `read_file` truncates it. Print it in slices from Python when reading a long one.
- Speaker says one thing, slide/title says another (e.g. the talk title names a different person than the speaker introduces). Record the title as published and the speaker as heard, rather than silently reconciling them.
