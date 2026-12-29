# Changelog

Har upgrade yahan date ke saath likha jayega, taaki repo ka badhna dikhe.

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
