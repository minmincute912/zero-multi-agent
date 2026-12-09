# Analysing how a video was made

Use when the owner asks how a video was produced ("how are videos like this built with AI?", "is this AI-made?") rather than what it says. Do not answer from the title or caption alone — download it and look at frames.

## 1. Get the file

```bash
uvx yt-dlp --no-warnings --no-playlist -f "bv*+ba/b" -o "vid.%(ext)s" -- "<url>"
```

Works for YouTube and TikTok. Do not pin `-f mp4`: YouTube answers `Requested format is not available` for it, while `bv*+ba/b` selects whatever the extractor actually offers. For TikTok, `video.playAddr` and `video.cover` in the page JSON are a fallback when yt-dlp is blocked (see `tiktok.md`).

## 2. Sample frames instead of watching

Nine stills classify a short video, and one contact sheet costs a single vision call:

```bash
for t in 1 12 24 36 48 60 72 84 91; do
  ffmpeg -loglevel error -ss $t -i vid.mp4 -frames:v 1 -vf scale=360:-1 "f_$t.png" -y
done
ffmpeg -loglevel error -i vid.mp4 -vf "fps=1/11,scale=300:-1,tile=3x3" -frames:v 1 contact.png -y
```

Scale timestamps to the real length: for a long video use `fps=1/<duration/9>` (an 18-minute clip → `fps=1/140`, about nine stills) rather than the fixed short-video list, and `select='not(mod(n,<frame>))'` if `fps` misbehaves.

Downscale the contact sheet before sending it to vision: a full-size 3x3 PNG runs several hundred KB and can time out. Re-encode to a JPEG around 900 px wide (≈100 KB) and send that:

```bash
ffmpeg -loglevel error -i contact.png -vf scale=900:-1 -q:v 6 contact.jpg -y
```

Then one `vision_analyze` on the JPEG asking for: talking head vs screen recording vs slides/motion graphics, the on-screen typography, which logos and UIs appear, whether any frame looks like a rendered image, and what each frame's text says. Re-read one or two full-resolution frames only if small text matters.

Do not send 15+ separate images; one contact sheet plus one or two frames is enough and keeps the turn cheap.

## 3. Classify from the frames

- **Legible UI, code, tables, product logos in the frames** → the visuals were captured, not generated: screen recording, screenshots, or an HTML/CSS mockup recorded at the target aspect ratio. Image and video models garble text and logos, so a video like this is assembled, not generated.
- **Photographic, text-free frames** → can plausibly be generative b-roll.
- **Burned-in subtitles that track the narration** → captions were derived from the voiceover (word timestamps), and the VO length set the scene timings.
- **No faces at all, one card per sentence** → slide/motion-graphics format; scene count ≈ number of sentences, scene length ≈ duration / scenes.

## 4. Report the pipeline, not just the look

Give the anatomy (aspect ratio, duration, scene count, seconds per scene), the concrete visual vocabulary you saw, then the reproducible stack in build order: LLM script (hook + one sentence per beat, each beat naming its visual) → TTS or recorded VO first, because its length sets the timings → captures of the real tool/logos → Whisper word-level captions → templated assembly (Remotion or a saved editor template) → QA (frame check for text overflow, loudness around -14 LUFS, 9:16 safe zones).

## Rules

- A `vision_analyze` request that times out is usually payload size, not a bad image: re-encode smaller (900 px JPEG) and retry once before giving up.
- Never describe what the video *says* without a transcript; frames only support claims about how it looks.
- Never decide from pixels whether the voice is human or TTS — say that a listening check or an audio model is needed.
- Never call a real product screenshot "AI-generated". The distinction (captured vs generated) is the answer the owner usually wants.
- If a frame shows an AI-image artifact (mangled text, extra fingers, impossible geometry), name the specific artifact instead of asserting a vendor.
