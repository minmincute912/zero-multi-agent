#!/usr/bin/env bash
# Print title, channel and plain-text English transcript of a YouTube video.
# Exit 2 when the video has no English subtitles. Output is capped to keep token cost bounded.
set -euo pipefail

url=${1:?usage: yt-transcript.sh <youtube-url>}
case $url in
  https://www.youtube.com/*|https://youtube.com/*|https://m.youtube.com/*|https://youtu.be/*) ;;
  *) echo "not a youtube url" >&2; exit 1 ;;
esac

dir=$(mktemp -d)
trap 'rm -rf "$dir"' EXIT

meta=$(uvx yt-dlp --skip-download --no-simulate --no-playlist --no-warnings \
  --write-subs --write-auto-subs --sub-langs "en,en-orig" --sub-format vtt \
  --print "TITLE: %(title)s" --print "CHANNEL: %(channel)s" --print "DURATION: %(duration_string)s" \
  -o "$dir/v" -- "$url")
printf '%s\n' "$meta"

vtt=$(find "$dir" -name '*.vtt' | head -n 1)
if [ -z "$vtt" ]; then
  echo "NO_SUBTITLES" >&2
  exit 2
fi

echo "--- TRANSCRIPT ---"
# Drop the header, cue timings and inline tags, then collapse the repeated lines auto-captions produce.
grep -vE '^(WEBVTT|Kind:|Language:|NOTE)|-->|^[[:space:]]*$' "$vtt" \
  | sed -E 's/<[^>]+>//g' \
  | awk '$0 != prev {print; prev = $0}' \
  | head -c 40000
