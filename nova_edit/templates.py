"""Reel templates: a recipe of transitions + effects + grade + stickers.
Apply one to a list of clips and get a finished 720x1280 reel.

Templates are our own recipes in the style of trending reel edits;
nothing is copied from CapCut's template library.
"""
from __future__ import annotations
import json
import subprocess
from pathlib import Path

from .presets import TRANSITIONS, GRADES, effect_chain, adjust_chain, grade_with_intensity

TEMPLATES = {
    "smooth_mirror": {
        "about": "Continuous mirror-selfie feel. Soft crossfades, warm grade.",
        "transition": "crossfade", "transition_duration": 0.5,
        "effects": [], "grade": "warm_golden", "stickers": [],
    },
    "beat_zoom": {
        "about": "Zoom-in transition on every cut, vivid grade, sparkle sticker.",
        "transition": "zoom_in", "transition_duration": 0.35,
        "effects": ["zoom_punch"], "grade": "vivid",
        "stickers": [{"name": "sparkle", "x": 520, "y": 90, "scale": 150,
                      "from": 0.0, "to": 3.0}],
    },
    "flash_cut": {
        "about": "White-flash cuts, clean bright grade. Outfit-change reels.",
        "transition": "fade_white", "transition_duration": 0.3,
        "effects": [], "grade": "clean_bright",
        "stickers": [{"name": "new_look_badge", "x": 140, "y": 980, "scale": 440,
                      "from": 0.0, "to": 2.5}],
    },
    "slide_show": {
        "about": "Slide transitions, soft glow. Photo-set style reels.",
        "transition": "slide_left", "transition_duration": 0.45,
        "effects": [], "grade": "soft_glow", "stickers": [],
    },
    "glitch_beat": {
        "about": "Pixelize transitions with a glitch hit. Dance/beat reels.",
        "transition": "pixelize", "transition_duration": 0.3,
        "effects": ["glitch"], "grade": "vivid", "stickers": [],
    },
    "circle_reveal": {
        "about": "Circle-open reveal between looks, warm grade, heart sticker.",
        "transition": "circle_open", "transition_duration": 0.5,
        "effects": [], "grade": "warm_golden",
        "stickers": [{"name": "heart", "x": 540, "y": 1020, "scale": 140,
                      "from": 0.0, "to": 4.0}],
    },
    "slow_glam": {
        "about": "Slow crossfades, moody grade, vignette. Saree/glam walks.",
        "transition": "crossfade", "transition_duration": 0.7,
        "effects": ["vignette"], "grade": "moody", "stickers": [],
    },
    "vhs_retro": {
        "about": "Retro VHS look, pixelize cuts. Nostalgia/trending retro reels.",
        "transition": "pixelize", "transition_duration": 0.3,
        "effects": ["retro_vhs"], "grade": "pastel_dream", "stickers": [],
    },
    "cinematic_walk": {
        "about": "Film grade, slow crossfades, vignette. Cinematic walk reels.",
        "transition": "crossfade", "transition_duration": 0.6,
        "effects": ["vignette"], "grade": "film_cinematic", "stickers": [],
    },
    "year_recap": {
        "about": "Year-recap / New Year transition reel: each clip starts "
                 "B&W and blooms into colour, zoom-in cuts, warm grade, "
                 "sparkle + trending badge. Photo-dump / recap style.",
        "transition": "zoom_in", "transition_duration": 0.4,
        "effects": ["bw_to_color"], "grade": "warm_golden",
        "stickers": [{"name": "sparkle", "x": 540, "y": 90, "scale": 150,
                      "from": 0.0, "to": 3.0},
                     {"name": "trending_badge", "x": 140, "y": 980,
                      "scale": 440, "from": -3.0, "to": 0.0}],
    },
    "ready_2027": {
        "about": "\"2027 I Am Ready\" New Year transition: each clip "
                 "opens dull and muted, then blooms bright and vivid "
                 "on a quick white-flash beat cut, clean bright grade, "
                 "sparkle at the start, trending badge at the end.",
        "transition": "fade_white", "transition_duration": 0.25,
        "effects": ["muted_to_bright"], "grade": "clean_bright",
        "stickers": [{"name": "sparkle", "x": 540, "y": 90, "scale": 150,
                      "from": 0.0, "to": 3.0},
                     {"name": "trending_badge", "x": 140, "y": 980,
                      "scale": 440, "from": -3.0, "to": 0.0}],
    },
    "photo_in_photo": {
        "about": "\"Photo inside a photo\" infinite-zoom loop (top "
                 "Reels trend, Jan 2027): each photo zooms steadily "
                 "into its centre spot where the next photo sits, "
                 "soft crossfade into it, clean bright grade. Put "
                 "the first photo last again for a seamless loop.",
        "transition": "crossfade", "transition_duration": 0.5,
        "effects": ["infinite_zoom"], "grade": "clean_bright",
        "stickers": [],
    },
    "follow_cta": {
        "about": "Smooth cuts with follow button + arrow at the end.",
        "transition": "smooth_left", "transition_duration": 0.4,
        "effects": [], "grade": "clean_bright",
        "stickers": [{"name": "follow_button", "x": 150, "y": 1050, "scale": 420,
                      "from": -3.0, "to": 0.0}],  # negative = from end
    },
}

ROOT = Path(__file__).resolve().parent.parent


def _probe_duration(path: str) -> float:
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "csv=p=0", path], text=True)
    return float(out.strip())


def apply_template(clips: list[str], template: str, output: str,
                   audio_from: str | None = None,
                   target_duration: float | None = None,
                   grade_intensity: float = 100,
                   adjustments: dict | None = None) -> str:
    """Stitch clips with the template's transition/effects/grade/stickers.

    Clips must already be 720x1280. If target_duration is given the result
    is trimmed to exactly that length (reference-copy rule).
    grade_intensity is the CapCut-style filter slider, 0..100.
    adjustments takes slider values -100..100: brightness, contrast,
    saturation, temperature, sharpness, vignette, fade.
    """
    t = TEMPLATES[template]
    td = t["transition_duration"]
    durations = [_probe_duration(c) for c in clips]
    total = sum(durations) - td * (len(clips) - 1)

    inputs: list[str] = []
    for c in clips:
        inputs += ["-i", c]
    sticker_files = []
    for s in t["stickers"]:
        p = ROOT / "stickers" / f"{s['name']}.png"
        sticker_files.append((s, str(p)))
        inputs += ["-i", str(p)]
    audio_idx = None
    if audio_from:
        audio_idx = len(clips) + len(sticker_files)
        inputs += ["-i", audio_from]

    fc = []
    # per-clip: fps + effects + grade
    for i, dur in enumerate(durations):
        chain = ["fps=30", "format=yuv420p"]
        for e in t["effects"]:
            chain.append(effect_chain(e, dur))
        fc.append(f"[{i}:v]{','.join(chain)}[c{i}]")
        fc.append(grade_with_intensity(t["grade"], grade_intensity)
                  .format(src=f"c{i}", dst=f"g{i}"))
        fc.append(f"[g{i}]{adjust_chain(**(adjustments or {}))}[v{i}]")
    # xfade chain
    cur, offset = "v0", durations[0] - td
    for i in range(1, len(clips)):
        fc.append(f"[{cur}][v{i}]xfade=transition={TRANSITIONS[t['transition']]}"
                  f":duration={td}:offset={offset:.3f}[x{i}]")
        cur = f"x{i}"
        offset += durations[i] - td
    # stickers
    for j, (s, _) in enumerate(sticker_files):
        idx = len(clips) + j
        start = total + s["from"] if s["from"] < 0 else s["from"]
        end = total + s["to"] if s["to"] <= 0 else s["to"]
        fc.append(f"[{idx}:v]scale={s['scale']}:-1[st{j}]")
        fc.append(f"[{cur}][st{j}]overlay=x={s['x']}:y={s['y']}"
                  f":enable='between(t,{start:.2f},{end:.2f})'[o{j}]")
        cur = f"o{j}"

    cmd = ["ffmpeg", "-y", "-v", "error", *inputs,
           "-filter_complex", ";".join(fc), "-map", f"[{cur}]"]
    if audio_idx is not None:
        cmd += ["-map", f"{audio_idx}:a", "-c:a", "aac", "-b:a", "160k"]
    else:
        cmd = ["ffmpeg", "-y", "-v", "error", *inputs,
               "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",
               "-filter_complex", ";".join(fc), "-map", f"[{cur}]",
               "-map", f"{len(clips) + len(sticker_files)}:a",
               "-c:a", "aac", "-shortest"]
    if target_duration:
        cmd += ["-t", str(target_duration)]
    cmd += ["-r", "30", "-c:v", "libx264", "-profile:v", "main",
            "-pix_fmt", "yuv420p", "-crf", "19", "-preset", "medium",
            "-movflags", "+faststart", output]
    subprocess.run(cmd, check=True)
    return output


def save_templates_json() -> Path:
    p = ROOT / "templates" / "templates.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(TEMPLATES, indent=2))
    return p


def assemble_reference_copy(segments: list[dict], joins: list[dict],
                            output: str, audio_from: str,
                            target_duration: float,
                            grade: str = "warm_golden",
                            grade_intensity: float = 40,
                            fade_in: float = 0.0) -> str:
    """Assemble generated clips into an exact reference-copy reel.

    Built for 5-second generated clips whose joins must stay invisible:
    each segment is trimmed (and optionally slowed a touch) so its end
    pose flows into the next clip's start pose, and joins are short
    crossfades placed mid-movement, exactly where the reference cuts.

    segments: [{"file": path, "start": s, "end": s, "slow": factor}]
        slow > 1 stretches the segment (1.1 = 10% slower); default 1.
    joins: [{"transition": name, "duration": s}] — one per gap between
        segments; transition names come from presets.TRANSITIONS.
        The join starts where the previous segment's visible span ends,
        so segment lengths must include the overlap:
        visible_total = sum(segment lengths) - sum(join durations).
    audio_from: reference video whose audio is embedded full length.
    target_duration: exact output duration in seconds.
    fade_in: seconds of fade-from-black at the very start (0 = none).
    Output is always 720x1280 H.264 Main yuv420p + AAC, faststart.
    """
    if len(joins) != len(segments) - 1:
        raise ValueError("need exactly one join per gap between segments")
    lengths = []
    for s in segments:
        lengths.append((s["end"] - s["start"]) * s.get("slow", 1.0))
    total = sum(lengths) - sum(j["duration"] for j in joins)
    if abs(total - target_duration) > 0.05:
        raise ValueError(
            f"segments give {total:.3f}s, target is {target_duration}s; "
            "adjust trims/slow so lengths minus joins hit the target")

    inputs: list[str] = []
    for s in segments:
        inputs += ["-i", s["file"]]
    audio_idx = len(segments)
    inputs += ["-i", audio_from]

    fc = []
    for i, s in enumerate(segments):
        slow = s.get("slow", 1.0)
        chain = [f"trim=start={s['start']}:end={s['end']}",
                 "setpts=PTS-STARTPTS"]
        if slow != 1.0:
            chain.append(f"setpts={slow:.4f}*PTS")
        chain += ["fps=30", "format=yuv420p"]
        fc.append(f"[{i}:v]{','.join(chain)}[c{i}]")
        fc.append(grade_with_intensity(grade, grade_intensity)
                  .format(src=f"c{i}", dst=f"v{i}"))
    cur, offset = "v0", lengths[0] - joins[0]["duration"]
    for i in range(1, len(segments)):
        j = joins[i - 1]
        fc.append(f"[{cur}][v{i}]xfade=transition={TRANSITIONS[j['transition']]}"
                  f":duration={j['duration']}:offset={offset:.3f}[x{i}]")
        cur = f"x{i}"
        if i < len(joins):
            offset += lengths[i] - joins[i]["duration"]
    if fade_in:
        fc.append(f"[{cur}]fade=t=in:st=0:d={fade_in}:color=black[vout]")
        cur = "vout"

    cmd = ["ffmpeg", "-y", "-v", "error", *inputs,
           "-filter_complex", ";".join(fc),
           "-map", f"[{cur}]", "-map", f"{audio_idx}:a",
           "-c:a", "aac", "-b:a", "160k",
           "-t", f"{target_duration:.3f}",
           "-r", "30", "-c:v", "libx264", "-profile:v", "main",
           "-pix_fmt", "yuv420p", "-crf", "19", "-preset", "medium",
           "-movflags", "+faststart", output]
    subprocess.run(cmd, check=True)
    return output
