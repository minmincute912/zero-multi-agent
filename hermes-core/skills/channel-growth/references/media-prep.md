# Turning her raw clips and photos into post-ready assets — reference

Depth for "edit this so it fits TikTok", "make this viral", "shoot/repost this", or any request that ends in a file she will upload. Output goes to `/srv/hermes/workspace/tiktok/exports/` (outside the vault) and is delivered as MEDIA paths.

## 1. Inspect before editing: orientation decides everything

```bash
ffprobe -v error -show_entries format=duration,size:stream=codec_type,codec_name,width,height,r_frame_rate -of default=noprint_wrappers=1 in.mp4
python3 -c "from PIL import Image; im=Image.open('in.jpg'); print(im.size, im.mode)"
```

Phones hand over landscape 848×560 or 3:4 stills as often as 9:16. Say the aspect out loud in the reply — the owner does not see it — and never hand back a landscape file for a vertical post.

## 2. 9:16 reframe, two recipes

Blur-pad (default: keeps the whole frame, no upscale blur on the subject):

```bash
ffmpeg -y -i in.mp4 -filter_complex "[0:v]scale=1080:-2,split[a][b];\
[a]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,gblur=sigma=28,eq=brightness=-0.06[bg];\
[b]scale=1080:-2[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2,format=yuv420p[v]" \
-map "[v]" -map 0:a -c:v libx264 -crf 20 -preset medium -c:a aac -b:a 192k -movflags +faststart out_blur.mp4
```

Centre crop (only when the subject sits centre and the source is wide enough that upscaling stays acceptable): `crop=315:560:(iw-315)/2:0,scale=1080:1920:flags=lanczos` for a 848×560 source — 315 px of source across 1080 is soft, so offer it as the alternative, not the default. For a 3:4 still (960×1280) the 9:16 crop is 720×1280, e.g. `crop=720:1280:134:0`; pick the left offset from where the face and the subject actually sit, not from the geometric centre.

## 3. Film grade with ffmpeg filters (no imaging libraries needed)

numpy is not in the `execute_code` sandbox and the only Python with PIL is the shell's venv, so grade with ffmpeg filter chains in `terminal()` — one dependency, reproducible, works on video too.

```bash
ffmpeg -y -v error -i in.jpg -filter_complex "\
[0:v]crop=720:1280:134:0,scale=1080:1920:flags=lanczos,\
eq=contrast=1.02:brightness=0.025:saturation=1.1,\
curves=all='0/0.055 0.35/0.36 0.72/0.775 1/0.945',\
colorbalance=rs=0.03:bs=-0.03:rh=0.055:bh=-0.04,split[a][b];\
[b]gblur=sigma=26[bl];[a][bl]blend=all_mode=screen:all_opacity=0.11,\
unsharp=5:5:0.7:5:5:0.0,noise=alls=16:allf=t+u,vignette=PI/4.8,format=yuvj420p[v]" \
-map "[v]" -frames:v 1 -q:v 2 out.jpg
```

What each part is for: `curves` lifts the black point (faded film), `colorbalance` warms highlights and cools shadows (split tone), the split + `gblur` + screen `blend` is halation, `noise` is grain, `vignette` closes the corners.

**Keep the bloom at or below ~0.12 opacity and put `unsharp` after the blend.** A connoisseur-looking screen blend at 0.20 turns food into plastic: broth loses gloss, noodles lose their strands, skin loses texture. Grain at `alls=16` reads as film; `alls=24` reads as noise and starts eating detail in the background.

## 4. Text overlay

DejaVu Sans (`/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf`) renders Vietnamese diacritics correctly through `drawtext` — no extra font install. Verify once per new phrase rather than trusting it blind (a missing glyph shows as a box).

```bash
ffmpeg -y -v error -i out.jpg -vf "drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf:\
text='Ăn gì ở Hà Nội?':fontsize=78:fontcolor=white:borderw=3:bordercolor=black@0.5:x=(w-text_w)/2:y=168" out_hook.jpg
```

Rules for the words:
- Use the search phrase, not a slogan: "Ăn gì ở Hà Nội?" works because it is what people type; six words, legible at thumbnail size.
- Never invent facts to make a hook punchier — no price, dish name or branch that the owner has not confirmed.
- Deliver two files: one clean, one with the hook burned in. Native in-app text is better for OCR (see `tiktok-search-and-ads.md`), burned text is what she can post straight from the camera roll.
- A film date stamp (`26 12 08`, orange, `DejaVuSansMono-Bold`, bottom right) sells the film look; keep it plausible and small.

## 5. Still → motion

An 8-second slow zoom is often enough to post a photo as video:

```bash
ffmpeg -y -v error -loop 1 -i out_hook.jpg -vf "scale=1300:-1,zoompan=z='min(zoom+0.0006,1.10)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=240:s=1080x1920:fps=30,format=yuv420p" -t 8 -r 30 -c:v libx264 -crf 20 -preset medium -pix_fmt yuv420p -movflags +faststart out.mp4
```

Leave it silent: the sound is chosen in-app (a silent file plus the official sound avoids a double audio track).

## 6. Verify with vision before delivering

Call `vision_analyze` on the exported file and ask three narrow questions: does the Vietnamese text render with full diacritics and no boxes; is anything cut (head, hands, the food); is the grade balanced (grain visible, food still sharp). Two to three passes is normal — the first grade is usually too subtle, the second too heavy.

Pitfall: a vision model asked to "check this photo" may volunteer that the owner's real photo is AI-generated, and describe impossible chopsticks and melted hands that are not there. Do not repeat that to the owner and do not let it send you back to re-edit. Use vision for crop, glyph coverage and grade balance only.

## 7. Choosing the sound

The in-app trending list cannot be read from this host, so never claim to know what is trending today. Instead:

- Pick by job: reach via the sound page (a Vietnamese track currently exploding), or mood (a seasonal/Christmas bed under warm food).
- Confirm in-app before posting: open the sound, check the trending indicator, and check that recent videos using it are from the last week.
- Use the official sound page, never "original sound", so the video lands in the sound's feed. Library music is fine for organic; an ad needs the Commercial Music Library.
- Avoid sounds with a loud vocal or voiceover intro under a still image — it competes with the picture in the first two seconds.
- Useful sources for Vietnamese trends: mainstream Vietnamese entertainment press (a track going #1 nationally gets covered with usage numbers) and Tokchart for worldwide (its per-country charts are paid).
- Do not reuse the same sound on two consecutive posts; the sound page dedupes and the second post reads as a rerun.

## 8. Reality check to include in the reply

An edit cannot make a post viral. Say so plainly, then give the honest range from her comparable posts (pull the nearest-topic posts and the channel median from the deduped history) and the metric that decides whether the format is worth repeating — share rate against the niche benchmark, not view count. "Make it viral" is a request for a format that removes friction: vertical, legible hook, one clear subject, a sound that carries it.
