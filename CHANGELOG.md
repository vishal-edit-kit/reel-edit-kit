# Changelog

Har upgrade yahan date ke saath likha jayega, taaki repo ka badhna dikhe.

## 2027-01-02 — v2.0
- 2 naye effects: infinite_zoom ("photo inside a photo" loop wala
  steady exponential zoom — camera centre spot me girta rehta hai,
  speed constant, loop seam nahi dikhta; 1 Jan 2027 ka top Reels
  trend), light_sweep (diagonal feathered light-mask band jo
  top-left se bottom-right travel karti hai — outfit-change reveal
  tutorials wala look, frame-by-frame geq render).
- 1 naya template: photo_in_photo (infinite_zoom + soft crossfade,
  clean bright grade; pehli photo aakhir me phir rakho to seamless
  loop).
- Demo: demo/demo-photo-in-photo.mp4 aur demo/demo-light-sweep.mp4,
  frame check pass (light band early top-left, mid centre, late
  bottom-right; zoom me centre frame bada hota gaya). Demo media
  public repo me nahi.
- Kul 161 presets, duplicate guard pass.

## 2027-01-01 — v1.9
- 2 naye effects: muted_to_bright ("2027 I Am Ready" New Year
  transition — clip halka/muted khulta hai, phir beat par bright aur
  vivid ho jata hai; saturation, brightness, contrast teeno ramp),
  dreamy_halo (soft-focus glow wala dreamy intro/reveal look).
- 1 naya template: ready_2027 (muted_to_bright + white-flash beat
  cuts, clean bright grade, sparkle aur trending badge).
- Demo: demo/demo-ready-2027.mp4 aur demo/demo-dreamy-halo.mp4,
  frame check pass (saturation 0.47 se 0.77, brightness 0.66 se
  0.85). Demo media public repo me nahi.
- Kul 158 presets, duplicate guard pass.

## 2026-12-31 — v1.8
- Naya captions system (`nova_edit/captions.py`): audio se word-level
  timestamps ke saath offline transcription (faster-whisper), Hindi
  boli Devanagari / Hinglish (Roman) / English teeno me, spelling
  hints ke saath.
- 56 caption styles, 7 categories me — bold viral (Hormozi/Beast
  style), karaoke, box, minimal, pop/bounce, gradient/neon,
  cinematic/story. Word-by-word highlight, pop, bounce, typewriter,
  underline, box, one-word aur gradient animation; Mix mode (har line
  par style cycle); size/line-spacing/position/colour controls;
  SRT aur ASS export. Styles `templates/caption_templates.json` me.
- Demo: demo/demo-captions.mp4 (8 styles, Hindi line par) aur
  demo/caption-styles-sheet.jpg (sab 56 styles ek saath), frame
  check pass. Demo media public repo me nahi.
- Kul 155 presets, duplicate guard pass (caption styles bhi ginne
  lage hain).

## 2026-12-31 — v1.6
- 1 naya transition: paper_tear (drawing/story videos wala kagaz-phatna
  effect — jagged torn edge, fibrous safed kinara, shadow aur curl shade;
  frame-by-frame numpy render, `nova_edit/paper_tear.py`).
- Pehla istemal: Roshni story sample v2 (wipe transition ki jagah).
- 1 naya effect: light_trails (chamakti roshni ki lakeer peeche reh jaati
  hai — fireworks/light-painting New Year reels wala look).
- 1 naya grade: midnight_gold (gehre neele shadows, sunehre highlights —
  New Year night grade, intensity slider ke saath).
- Dono demo clip par test hue (demo/demo-light-trails.mp4), frame check pass.
- Kul 99 presets, duplicate guard pass.

## 2026-12-30 — v1.5
- 2 naye effects: motion_blur (velocity/beat edits wala smooth motion
  trail), bw_to_color (clip B&W se shuru hokar rang me khulta hai —
  New Year transition style).
- 1 naya template: year_recap (year-recap/photo-dump reels — har clip
  B&W se colour, zoom-in cuts, warm grade, sparkle + trending badge).
- Teeno demo clip par test pass, frame check ke saath.
- Kul 96 presets, duplicate guard pass.

## 2026-12-29 — v1.4
- `assemble_reference_copy()` joda: 5-second generated clips ko reference
  reel jaisi editing me jodna — per-clip trim/slow, har jod par alag
  transition (chhota crossfade/blur), grade intensity, fade-in, reference
  audio aur exact duration. Cuts movement ke beech chhupane ke liye.
- Pehla istemal: 29 Dec ki evening + night Pooja reels (ZSky clips).

## 2026-12-29 — v1.3
- 3 naye colour grades: teal_orange, pastel_dream, film_cinematic.
- 4 naye effects: speed_ramp, freeze_end, retro_vhs, chroma_green.
- 2 naye templates: vhs_retro, cinematic_walk (demo test pass).
- Repo GitHub par live: github.com/vishal-edit-kit/reel-edit-kit.
- Kul 93 presets, duplicate guard pass.

## 2026-12-29 — v1.2
- Filter intensity slider (0-100) aur adjustment sliders jode.
- Repo editing-only rakha gaya.

## 2026-12-29 — v1.1
- ZSky video generation joda (`nova_edit/generate.py`): text-to-video,
  image animate, status check, end-card cutter.
- `make_reel()` pipeline: generation + editing dono ek saath; user chahe
  to sirf generation ya sirf editing bhi use kar sakta hai.

## 2026-12-29 — v1.0
- Pehla version: 39 transitions, 16 effects, 8 colour grades,
  12 stickers, 8 reel templates.
- `apply_template()` — clips + template naam = finished 720x1280 reel,
  reference audio aur exact duration support ke saath.
- Duplicate guard (`tools/check_duplicates.py`) — har commit se pehle chalega.
