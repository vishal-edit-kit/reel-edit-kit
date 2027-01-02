# Reel Edit Kit

A code-first video editing toolkit for short-form reels — ready transitions,
effects, colour grades, stickers and reel templates, built on FFmpeg.
Made for creators who want CapCut/Premiere-style editing with exact,
repeatable control: every cut, transition and filter is measured, not guessed.

Created and maintained by **Vishal**.

## Features

- **41 transitions** — crossfade, fade to black/white, wipe, slide, circle
  open/close, radial, dissolve, pixelize, slice, blur wipe, squeeze, zoom,
  wind, smooth moves, plus a frame-rendered **paper tear** (jagged torn
  edge with fibrous rim and shadow, for drawing/story videos)
- **27 effects** — white flash, zoom punch, zoom out, slow/fast motion,
  speed ramp, freeze frame, glitch, shake, reverse, mirror, vignette,
  sharpen, film grain, blur-to-sharp, retro VHS, green-screen chroma key,
  motion blur, B&W-to-colour reveal, glowing light trails,
  muted-to-bright reveal, dreamy halo glow, infinite zoom
  (photo-inside-a-photo loop), diagonal light sweep
- **12 colour grades** — warm golden, clean bright, moody, vintage, black &
  white, vivid, soft glow, teal & orange, pastel dream, film cinematic,
  midnight gold (New Year night look: blue shadows, gold highlights)
- **Filter intensity slider (0–100)** — apply any grade at half strength,
  quarter strength, or full, just like the slider in CapCut/Premiere
- **Adjustment sliders (−100 to 100)** — brightness, contrast, saturation,
  temperature, sharpness, vignette, fade
- **12 ready stickers** — transparent PNGs: heart, star, sparkle, arrow,
  follow/like/share buttons, NEW LOOK and TRENDING badges, music note, crown
- **13 reel templates** — smooth_mirror, beat_zoom, flash_cut, slide_show,
  glitch_beat, circle_reveal, slow_glam, vhs_retro, cinematic_walk,
  year_recap, ready_2027, photo_in_photo, follow_cta. Each template presets
  the transition, effects, grade and sticker timing
- **56 caption styles** — word-by-word karaoke highlight, Hormozi-style
  bold caps, box highlight, pop/bounce, typewriter, underline sweep,
  gradient/neon, minimal and cinematic/story looks in 7 categories.
  Audio is transcribed offline with word timestamps (faster-whisper);
  Hindi speech can be captioned in Devanagari, Hinglish (Roman) or
  English. Mix mode cycles styles per line; size, line spacing,
  position and colours are adjustable per render; SRT/ASS export
  included (`nova_edit/captions.py`, styles in
  `templates/caption_templates.json`)
- **Exact-duration output** — match a reference reel second-for-second,
  with its audio embedded
- **Duplicate guard** — a checker that fails if any preset name or
  implementation repeats, so the kit stays clean as it grows

New trending effects, filters and transitions from social media are added
regularly, each one tested on a demo clip before it lands. See
[CHANGELOG.md](CHANGELOG.md).

## Quick start

Requirements: Python 3.10+, FFmpeg, Pillow.

```python
from nova_edit import apply_template

apply_template(
    ["clip1.mp4", "clip2.mp4", "clip3.mp4", "clip4.mp4"],
    "beat_zoom",                  # template name
    "reel.mp4",
    audio_from="reference.mp4",   # embed the reference song
    target_duration=17.766667,    # exact duration, reference-copy style
    grade_intensity=60,           # filter slider: 0 = original, 100 = full
    adjustments={"brightness": 10, "saturation": 25,
                 "temperature": 30, "vignette": 40},
)
```

Input clips should be 720×1280. Output is always 720×1280, H.264 Main
profile + AAC, faststart MP4 — ready to post or share.

## Project structure

```
nova_edit/
  presets.py    transitions, effects, grades, sliders
  paper_tear.py paper-tear transition (frame-rendered, numpy)
  stickers.py   sticker generator (Pillow)
  templates.py  template recipes + apply_template()
stickers/       generated PNG stickers
templates/      templates.json (recipes)
tools/          check_duplicates.py — the duplicate guard
demo/           demo renders
```

## Growing the kit

- New transition: one line in `presets.TRANSITIONS` (frame-rendered ones
  like paper tear: own module + `presets.CUSTOM_TRANSITIONS` entry)
- New effect: one filter chain in `presets.effect_chain`
- New sticker: one draw function in `stickers.py` + one `STICKERS` entry
- New template: one recipe in `templates.TEMPLATES`

Run `python3 tools/check_duplicates.py` before committing. Every addition
is demo-tested and logged in the changelog.

## License

MIT — see [LICENSE](LICENSE).
