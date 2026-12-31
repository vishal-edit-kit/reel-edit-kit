"""Caption system for reels — our own implementation.

What it does (the features creators ask for from caption tools):
- transcribe audio with word-level timestamps (faster-whisper, offline)
- Hindi speech as Devanagari, Hinglish (Roman) or English translation
- 56 ready caption styles in 7 categories (bold viral, karaoke, box,
  minimal, pop/bounce, gradient/neon, cinematic) — every style is a
  preset dict: font, size, colours, highlight, position, animation,
  stroke/shadow, words per line
- word-by-word highlight / pop / bounce / typewriter / underline /
  box / one-word-at-a-time animation, burned in with FFmpeg + libass
- Mix mode: cycle through a list of styles, one per caption line
- controls: size scale, line spacing, vertical position, colours,
  words per line — override any preset without editing it
- SRT and ASS export

Works at 720x1280 and 1080x1920 (sizes are relative to frame width).

    from nova_edit.captions import transcribe_audio, burn_captions
    words = transcribe_audio("reel.mp4", script="hinglish",
                             spelling_hints=["Pooja", "Rk Pooja"])
    burn_captions("reel.mp4", words, "hormozi_yellow", "out.mp4")
    burn_captions("reel.mp4", words, ["pop_yellow", "box_red"], "out.mp4")  # Mix
"""
from __future__ import annotations

import json
import subprocess
import tempfile
import wave
from pathlib import Path

# ---------------------------------------------------------------- styles
# Each style: category, font, size_pct (of frame width), color, highlight,
# outline (colour, width), shadow, uppercase, words_per_line, y_pct
# (vertical centre of the caption block, % of height), animation.
# Animations: karaoke (active word lights up), pop (active word scales
# in), bounce, typewriter (words build up), underline, box, one_word,
# gradient (per-word colour cycle), plain.
def _s(category, animation, color, highlight, *, font="Noto Sans",
       size=8.5, outline=("#000000", 6), shadow=2, upper=True, wpl=3,
       y=62, box=None, palette=None, italic=False, spacing=1.15):
    return {
        "category": category, "animation": animation, "font": font,
        "size_pct": size, "color": color, "highlight": highlight,
        "outline_color": outline[0], "outline_width": outline[1],
        "shadow": shadow, "uppercase": upper, "words_per_line": wpl,
        "y_pct": y, "box_color": box, "palette": palette,
        "italic": italic, "line_spacing": spacing,
    }


CAPTION_STYLES = {
    # --- bold viral (the Hormozi/MrBeast family) ---
    "hormozi_yellow": _s("bold_viral", "karaoke", "#FFFFFF", "#FFE600", size=9.5),
    "hormozi_green": _s("bold_viral", "karaoke", "#FFFFFF", "#00E676", size=9.5),
    "beast_green": _s("bold_viral", "pop", "#FFFFFF", "#00FF66",
                      size=10, outline=("#000000", 9), wpl=4),
    "beast_red": _s("bold_viral", "pop", "#FFFFFF", "#FF1744",
                    size=10, outline=("#000000", 9), wpl=4),
    "punch_word": _s("bold_viral", "one_word", "#FFFFFF", "#FFE600",
                     size=15, outline=("#000000", 10), wpl=1, y=50),
    "punch_red": _s("bold_viral", "one_word", "#FF1744", "#FFFFFF",
                    size=15, outline=("#000000", 10), wpl=1, y=50),
    "big_center": _s("bold_viral", "karaoke", "#FFFFFF", "#FF9100",
                     size=11, wpl=2, y=50),
    "yellow_on_black": _s("bold_viral", "karaoke", "#FFE600", "#FFFFFF",
                          size=9.5, outline=("#000000", 8)),
    "orange_fire": _s("bold_viral", "pop", "#FFFFFF", "#FF6D00", size=9.5),
    "pink_pop_bold": _s("bold_viral", "pop", "#FFFFFF", "#FF4081", size=9.5),
    # --- karaoke (line stays, highlight walks) ---
    "karaoke_cyan": _s("karaoke", "karaoke", "#FFFFFF", "#00D8FF",
                       upper=False, wpl=5, size=7.5),
    "karaoke_yellow_line": _s("karaoke", "karaoke", "#FFFFFF", "#FFD400",
                              upper=False, wpl=5, size=7.5),
    "karaoke_fill_green": _s("karaoke", "karaoke", "#B0BEC5", "#00E676",
                             upper=False, wpl=6, size=7),
    "lyrics_white": _s("karaoke", "karaoke", "#ECEFF1", "#FFFFFF",
                       upper=False, wpl=6, size=7, y=78,
                       outline=("#000000", 3), shadow=1),
    "lyrics_gold": _s("karaoke", "karaoke", "#FFF8E1", "#FFC400",
                      upper=False, wpl=6, size=7, y=78,
                      outline=("#3E2723", 3), shadow=1),
    "underline_sweep": _s("karaoke", "underline", "#FFFFFF", "#FFE600",
                          upper=False, wpl=5, size=7.5),
    "underline_pink": _s("karaoke", "underline", "#FFFFFF", "#FF4081",
                         upper=False, wpl=5, size=7.5),
    "typewriter_build": _s("karaoke", "typewriter", "#FFFFFF", "#FFE600",
                           upper=False, wpl=6, size=7.5, y=72),
    "typewriter_mono": _s("karaoke", "typewriter", "#CCFF90", "#FFFFFF",
                          font="DejaVu Sans Mono", upper=False, wpl=5,
                          size=7, y=72, outline=("#000000", 2)),
    "two_line_stack": _s("karaoke", "karaoke", "#FFFFFF", "#FF9100",
                         wpl=6, size=8, spacing=1.3),
    # --- box highlight ---
    "box_black": _s("box", "box", "#FFFFFF", "#FFE600", upper=False,
                    wpl=5, size=7.5, box="#000000", outline=("#000000", 10)),
    "box_red": _s("box", "box", "#FFFFFF", "#FFFFFF", wpl=3, size=9,
                  box="#D50000", outline=("#D50000", 10)),
    "box_yellow": _s("box", "box", "#000000", "#D50000", wpl=3, size=9,
                     box="#FFEA00", outline=("#FFEA00", 10)),
    "box_white": _s("box", "box", "#000000", "#D50000", upper=False,
                    wpl=5, size=7.5, box="#FFFFFF", outline=("#FFFFFF", 10)),
    "box_green": _s("box", "box", "#FFFFFF", "#FFFF00", wpl=3, size=9,
                    box="#00C853", outline=("#00C853", 10)),
    "box_blue": _s("box", "box", "#FFFFFF", "#FFEA00", upper=False,
                   wpl=5, size=7.5, box="#2962FF", outline=("#2962FF", 10)),
    "box_pink": _s("box", "box", "#FFFFFF", "#FFFFFF", wpl=3, size=9,
                   box="#F50057", outline=("#F50057", 10)),
    "box_purple": _s("box", "box", "#FFFFFF", "#69F0AE", upper=False,
                     wpl=5, size=7.5, box="#6200EA", outline=("#6200EA", 10)),
    # --- minimal / clean ---
    "minimal_lower": _s("minimal", "plain", "#FFFFFF", "#FFFFFF",
                        upper=False, wpl=7, size=6, y=84,
                        outline=("#000000", 2), shadow=1),
    "minimal_center": _s("minimal", "plain", "#FFFFFF", "#FFFFFF",
                         upper=False, wpl=5, size=6.5, y=62,
                         outline=("#000000", 2), shadow=1),
    "podcast_clean": _s("minimal", "karaoke", "#FFFFFF", "#FFD54F",
                        upper=False, wpl=6, size=6.5, y=76,
                        outline=("#000000", 3), shadow=1),
    "interview_soft": _s("minimal", "plain", "#F5F5F5", "#F5F5F5",
                         upper=False, wpl=7, size=6, y=82,
                         outline=("#212121", 2), shadow=1),
    "news_ticker": _s("minimal", "box", "#FFFFFF", "#FFEA00",
                      upper=False, wpl=8, size=5.5, y=90, box="#B71C1C",
                      outline=("#B71C1C", 8)),
    "subtitle_classic": _s("minimal", "plain", "#FFFFCC", "#FFFFCC",
                           upper=False, wpl=8, size=5.5, y=88,
                           outline=("#000000", 3), shadow=0),
    "small_caps_clean": _s("minimal", "karaoke", "#FFFFFF", "#80D8FF",
                           wpl=5, size=6.5, y=70, outline=("#000000", 3)),
    "serif_elegant": _s("minimal", "plain", "#FFFDE7", "#FFFDE7",
                        font="DejaVu Serif", upper=False, wpl=6, size=6.5,
                        y=80, outline=("#000000", 2), shadow=1, italic=True),
    # --- pop / bounce / playful ---
    "bounce_words": _s("pop_bounce", "bounce", "#FFFFFF", "#FFE600", size=9),
    "bounce_pink": _s("pop_bounce", "bounce", "#FFFFFF", "#FF80AB", size=9),
    "pop_yellow": _s("pop_bounce", "pop", "#FFFFFF", "#FFEA00", size=9),
    "pop_cyan": _s("pop_bounce", "pop", "#FFFFFF", "#18FFFF", size=9),
    "comic_bang": _s("pop_bounce", "pop", "#FFEA00", "#FF1744",
                     font="DejaVu Sans", size=10, outline=("#000000", 8),
                     wpl=3, italic=True),
    "sticker_white": _s("pop_bounce", "pop", "#000000", "#F50057",
                        size=9, outline=("#FFFFFF", 10), shadow=3),
    "shadow_pop": _s("pop_bounce", "pop", "#FFFFFF", "#FFE600",
                     size=9.5, outline=("#000000", 0), shadow=6),
    "emoji_star_pop": _s("pop_bounce", "pop", "#FFFFFF", "#FFD600",
                         size=9, wpl=3),
    # --- gradient / neon ---
    "gradient_sunset": _s("gradient_neon", "gradient", "#FFFFFF", "#FFFFFF",
                          size=9, palette=["#FF6D00", "#FF4081", "#7C4DFF"]),
    "gradient_ocean": _s("gradient_neon", "gradient", "#FFFFFF", "#FFFFFF",
                         size=9, palette=["#00B0FF", "#00E5FF", "#69F0AE"]),
    "gradient_candy": _s("gradient_neon", "gradient", "#FFFFFF", "#FFFFFF",
                         size=9, palette=["#FF80AB", "#EA80FC", "#8C9EFF"]),
    "neon_cyan": _s("gradient_neon", "karaoke", "#E0F7FA", "#FF00E5",
                    size=9, outline=("#006064", 4), shadow=4),
    "neon_green": _s("gradient_neon", "karaoke", "#E8F5E9", "#00FF41",
                     size=9, outline=("#1B5E20", 4), shadow=4),
    "neon_purple": _s("gradient_neon", "pop", "#F3E5F5", "#EA80FC",
                      size=9, outline=("#4A148C", 4), shadow=4),
    # --- cinematic / story ---
    "story_devanagari": _s("cinematic", "karaoke", "#FFFFFF", "#FFD54F",
                           font="Noto Sans Devanagari", upper=False,
                           wpl=5, size=8, y=80, outline=("#000000", 5)),
    "story_big": _s("cinematic", "plain", "#FFFFFF", "#FFFFFF",
                    font="Noto Sans Devanagari", upper=False, wpl=6,
                    size=9, y=82, outline=("#000000", 6)),
    "cinematic_serif": _s("cinematic", "plain", "#F5F0E1", "#F5F0E1",
                          font="DejaVu Serif", upper=False, wpl=7,
                          size=6, y=86, outline=("#000000", 2), shadow=1),
    "gold_title": _s("cinematic", "karaoke", "#FFE082", "#FFFFFF",
                     font="DejaVu Serif", wpl=4, size=8.5, y=58,
                     outline=("#4E342E", 4), shadow=2),
    "vintage_cream": _s("cinematic", "plain", "#FFF3E0", "#FFF3E0",
                        font="DejaVu Serif", upper=False, wpl=6, size=7,
                        y=82, outline=("#5D4037", 3), shadow=1, italic=True),
    "midnight_gold_cap": _s("cinematic", "karaoke", "#FFFFFF", "#FFC400",
                            upper=False, wpl=5, size=7.5, y=74,
                            outline=("#0D1B3E", 5), shadow=2),
}

CAPTION_CATEGORIES = sorted({s["category"] for s in CAPTION_STYLES.values()})


# ------------------------------------------------- Devanagari -> Hinglish
_CONS = {
    "क": "k", "ख": "kh", "ग": "g", "घ": "gh", "ङ": "ng", "च": "ch",
    "छ": "chh", "ज": "j", "झ": "jh", "ञ": "ny", "ट": "t", "ठ": "th",
    "ड": "d", "ढ": "dh", "ण": "n", "त": "t", "थ": "th", "द": "d",
    "ध": "dh", "न": "n", "प": "p", "फ": "ph", "ब": "b", "भ": "bh",
    "म": "m", "य": "y", "र": "r", "ल": "l", "व": "v", "श": "sh",
    "ष": "sh", "स": "s", "ह": "h", "क़": "q", "ख़": "kh", "ग़": "g",
    "ज़": "z", "ड़": "d", "ढ़": "dh", "फ़": "f",
}
_VOWEL = {"अ": "a", "आ": "a", "इ": "i", "ई": "i", "उ": "u", "ऊ": "u",
          "ऋ": "ri", "ए": "e", "ऐ": "ai", "ओ": "o", "औ": "au"}
_MATRA = {"ा": "a", "ि": "i", "ी": "i", "ु": "u", "ू": "u", "ृ": "ri",
          "े": "e", "ै": "ai", "ो": "o", "ौ": "au", "ॅ": "e", "ॉ": "o"}
_NUKTA = {"क": "क़", "ख": "ख़", "ग": "ग़", "ज": "ज़", "ड": "ड़",
          "ढ": "ढ़", "फ": "फ़"}


def devanagari_to_hinglish(text: str) -> str:
    """Roman (Hinglish) spelling of Devanagari text, chat-style.

    किशन -> kishan, रोशनी -> roshni, किताबें -> kitaabein.
    Non-Devanagari characters pass through unchanged.
    """
    out_words = []
    for word in text.split(" "):
        out, i, n = [], 0, len(word)
        while i < n:
            ch = word[i]
            if ch in _CONS:
                base = ch
                if i + 1 < n and word[i + 1] == "़" and ch in _NUKTA:
                    base = _NUKTA[ch]
                    i += 1
                roman = _CONS[base]
                nxt = word[i + 1] if i + 1 < n else ""
                if nxt == "्":            # halant: no vowel
                    out.append(roman)
                    i += 2
                elif nxt in _MATRA:
                    out.append(roman + _MATRA[nxt])
                    i += 2
                else:                     # inherent 'a'
                    out.append(roman + "a")
                    i += 1
            elif ch in _VOWEL:
                out.append(_VOWEL[ch])
                i += 1
            elif ch in ("ं", "ँ"):
                out.append("n")
                i += 1
            elif ch == "ः":
                out.append("h")
                i += 1
            elif ch in _MATRA or ch in ("्", "़"):
                i += 1
            else:
                out.append(ch)
                i += 1
        w = "".join(out)
        # medial schwa deletion: roshani -> roshni, apaki -> apki
        import re as _re
        w = _re.sub(r"(?<=[aeiou])([bcdfghjklmnpqrstvwxyz]*)a"
                    r"(?=[bcdfghjklmnpqrstvwxz]+[iu])", r"\1", w)
        # word-final inherent 'a' is not spoken (but दुआ -> dua keeps it)
        if (len(w) > 2 and w.endswith("a") and not w.endswith("aa")
                and word[-1] not in _VOWEL and word[-1] not in _MATRA):
            w = w[:-1]
        out_words.append(w)
    return " ".join(out_words)


# ------------------------------------------------------------ transcription
def transcribe_audio(source, *, language="hi", script="hinglish",
                     model="small", spelling_hints=None):
    """Word-timestamped transcription of an audio/video file.

    script: "native" (Devanagari for Hindi), "hinglish" (Roman), or
    "english" (Whisper translation). spelling_hints: names/words the
    model should spell right (passed as the initial prompt).
    Returns [{"word", "start", "end"}, ...]. Needs faster-whisper in
    the running Python (offline, no credits, no upload).
    """
    try:
        import numpy as np
        from faster_whisper import WhisperModel
    except ImportError as e:
        raise RuntimeError(
            "faster-whisper is not in this Python. Run with the whisper "
            "venv (~/workspace/.venv-whisper/bin/python).") from e
    with tempfile.TemporaryDirectory() as td:
        wav = str(Path(td) / "audio.wav")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(source),
                        "-vn", "-ar", "16000", "-ac", "1",
                        "-c:a", "pcm_s16le", wav], check=True)
        with wave.open(wav) as wf:
            frames = wf.readframes(wf.getnframes())
        audio = np.frombuffer(frames, dtype=np.int16).astype(np.float32) / 32768.0
    prompt = None
    if spelling_hints:
        prompt = " ".join(spelling_hints)
    wm = WhisperModel(model, device="cpu", compute_type="int8")
    segments, _info = wm.transcribe(
        audio, language=None if language == "auto" else language,
        task="translate" if script == "english" else "transcribe",
        word_timestamps=True, initial_prompt=prompt, vad_filter=True)
    words = []
    for seg in segments:
        for w in (seg.words or []):
            text = w.word.strip()
            if not text:
                continue
            if script == "hinglish":
                text = devanagari_to_hinglish(text)
            words.append({"word": text, "start": round(w.start, 3),
                          "end": round(w.end, 3)})
    return words


def words_from_text(text, start=0.0, seconds_per_word=0.45):
    """Evenly timed words from plain text (demo/testing, no audio)."""
    return [{"word": w, "start": round(start + i * seconds_per_word, 3),
             "end": round(start + (i + 1) * seconds_per_word, 3)}
            for i, w in enumerate(text.split())]


# ------------------------------------------------------------------ export
def group_lines(words, words_per_line=3, max_gap=0.9):
    """Group timed words into caption lines."""
    lines, cur = [], []
    for w in words:
        if cur and (len(cur) >= words_per_line
                    or w["start"] - cur[-1]["end"] > max_gap):
            lines.append(cur)
            cur = []
        cur.append(w)
    if cur:
        lines.append(cur)
    return lines


def _srt_time(t):
    ms = int(round(t * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def export_srt(words, path, words_per_line=5):
    """Write an SRT file from timed words. Returns the path."""
    blocks = []
    for i, line in enumerate(group_lines(words, words_per_line), 1):
        blocks.append(f"{i}\n{_srt_time(line[0]['start'])} --> "
                      f"{_srt_time(line[-1]['end'])}\n"
                      + " ".join(w["word"] for w in line) + "\n")
    Path(path).write_text("\n".join(blocks), encoding="utf-8")
    return str(path)


# --------------------------------------------------------------------- ASS
def _ass_color(hex_color, alpha=0):
    h = hex_color.lstrip("#")
    r, g, b = h[0:2], h[2:4], h[4:6]
    return f"&H{alpha:02X}{b}{g}{r}".upper()


def _ass_time(t):
    cs = int(round(t * 100))
    h, cs = divmod(cs, 360000)
    m, cs = divmod(cs, 6000)
    s, cs = divmod(cs, 100)
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def _esc(text):
    return text.replace("\\", "").replace("{", "(").replace("}", ")")


def _resolve_style(style, overrides):
    if isinstance(style, str):
        if style not in CAPTION_STYLES:
            raise KeyError(f"unknown caption style {style!r}; "
                           f"see CAPTION_STYLES ({len(CAPTION_STYLES)} styles)")
        st = dict(CAPTION_STYLES[style])
        st["name"] = style
    else:
        st = dict(style)
        st.setdefault("name", "custom")
    if overrides:
        st.update(overrides)
    return st


def build_ass(words, style, width=720, height=1280, *, mix=None,
              label=None, **overrides):
    """ASS subtitle text for timed words in one style (or Mix cycle).

    style: a CAPTION_STYLES name. mix: list of style names cycled per
    line. Overrides: size_pct, line_spacing, y_pct, color, highlight,
    words_per_line, font... label: small style-name tag at the top
    (demo sheets), drawn as its own events.
    """
    styles = mix if mix else [style]
    resolved = [_resolve_style(s, overrides) for s in styles]
    # one ASS style per distinct preset used
    header = ["[Script Info]", "ScriptType: v4.00+",
              f"PlayResX: {width}", f"PlayResY: {height}",
              "WrapStyle: 2", "", "[V4+ Styles]",
              "Format: Name, Fontname, Fontsize, PrimaryColour, "
              "SecondaryColour, OutlineColour, BackColour, Bold, Italic, "
              "Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, "
              "BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, "
              "MarginV, Encoding"]
    for idx, st in enumerate(resolved):
        size = max(10, round(width * st["size_pct"] / 100))
        border_style = 3 if st["animation"] == "box" else 1
        back = _ass_color(st["box_color"] or "#000000",
                          alpha=0x20 if st["animation"] == "box" else 0x80)
        header.append(
            f"Style: Cap{idx},{st['font']},{size},"
            f"{_ass_color(st['color'])},{_ass_color(st['highlight'])},"
            f"{_ass_color(st['outline_color'])},{back},"
            f"-1,{-1 if st['italic'] else 0},0,0,100,100,0,0,"
            f"{border_style},{st['outline_width']},{st['shadow']},"
            f"5,20,20,20,1")
    if label:
        header.append(
            f"Style: Label,Noto Sans,{max(14, round(width * 0.032))},"
            f"{_ass_color('#FFFFFF')},{_ass_color('#FFFFFF')},"
            f"{_ass_color('#000000')},{_ass_color('#000000', 0x60)},"
            f"-1,0,0,0,100,100,0,0,3,6,0,8,20,20,30,1")
    header += ["", "[Events]",
               "Format: Layer, Start, End, Style, Name, MarginL, MarginR, "
               "MarginV, Effect, Text"]
    events = []

    def add(start, end, style_idx, text, y_pct, spacing_rows=0):
        y = round(height * y_pct / 100) + spacing_rows
        events.append(f"Dialogue: 0,{_ass_time(start)},{_ass_time(end)},"
                      f"Cap{style_idx},,0,0,0,,"
                      f"{{\\an5\\pos({width // 2},{y})}}{text}")

    # lines are grouped per style so Mix can vary words-per-line
    base_wpl = resolved[0]["words_per_line"]
    lines = group_lines(words, base_wpl)
    for li, line in enumerate(lines):
        idx = li % len(resolved)
        st = resolved[idx]
        if st["words_per_line"] != base_wpl:
            line = line[:st["words_per_line"]] if len(line) > st["words_per_line"] else line
        texts = [(_esc(w["word"].upper() if st["uppercase"] else w["word"]))
                 for w in line]
        anim = st["animation"]
        size = max(10, round(width * st["size_pct"] / 100))
        row_h = round(size * st["line_spacing"])
        # split long lines into two visual rows
        rows = [list(range(len(line)))]
        if len(line) > 4 and sum(len(t) for t in texts) > 26:
            half = (len(line) + 1) // 2
            rows = [list(range(half)), list(range(half, len(line)))]
        row_of = {wi: r for r, row in enumerate(rows) for wi in row}
        y_off = {r: round((r - (len(rows) - 1) / 2) * row_h)
                 for r in range(len(rows))}

        def render(active, upto=None):
            parts = []
            for r, row in enumerate(rows):
                cells = []
                for wi in row:
                    if upto is not None and wi > upto:
                        continue
                    t = texts[wi]
                    if anim == "gradient" and st["palette"]:
                        col = st["palette"][wi % len(st["palette"])]
                        tag = f"\\c{_ass_color(col)}"
                        if wi == active:
                            tag += "\\fscx118\\fscy118"
                        cells.append("{" + tag + "}" + t +
                                     "{\\fscx100\\fscy100}")
                    elif wi == active:
                        tag = f"\\c{_ass_color(st['highlight'])}"
                        if anim == "pop":
                            tag += ("\\fscx135\\fscy135"
                                    "\\t(0,130,\\fscx100\\fscy100)")
                        elif anim == "bounce":
                            tag += ("\\fscx120\\fscy80"
                                    "\\t(0,110,\\fscx95\\fscy125)"
                                    "\\t(110,220,\\fscx100\\fscy100)")
                        elif anim == "underline":
                            tag += "\\u1"
                        suffix = " ★" if st["name"] == "emoji_star_pop" else ""
                        cells.append("{" + tag + "}" + t + suffix +
                                     "{\\u0\\fscx100\\fscy100}")
                    else:
                        cells.append(t)
                if cells:
                    parts.append((r, " ".join(cells)))
            return parts

        line_start, line_end = line[0]["start"], line[-1]["end"]
        if anim == "plain":
            for r, txt in render(-1):
                add(line_start, line_end, idx, txt, st["y_pct"], y_off[r])
        elif anim == "one_word":
            for wi, w in enumerate(line):
                add(w["start"], w["end"], idx,
                    "{\\fscx140\\fscy140\\t(0,140,\\fscx100\\fscy100)}"
                    + texts[wi], st["y_pct"])
        elif anim == "typewriter":
            for wi, w in enumerate(line):
                end = line[wi + 1]["start"] if wi + 1 < len(line) else line_end
                for r, txt in render(wi, upto=wi):
                    add(w["start"], end, idx, txt, st["y_pct"], y_off[r])
        else:  # karaoke / pop / bounce / underline / box / gradient
            for wi, w in enumerate(line):
                end = line[wi + 1]["start"] if wi + 1 < len(line) else line_end
                for r, txt in render(wi):
                    add(w["start"], end, idx, txt, st["y_pct"], y_off[r])
        if label:
            events.append(
                f"Dialogue: 1,{_ass_time(line_start)},{_ass_time(line_end)},"
                f"Label,,0,0,0,,{_esc(st['name'])}")
    return "\n".join(header + events) + "\n"


def export_ass(words, style, path, width=720, height=1280, **kw):
    Path(path).write_text(build_ass(words, style, width, height, **kw),
                          encoding="utf-8")
    return str(path)


def burn_captions(video, words, style, output, *, mix=None, label=None,
                  **overrides):
    """Burn styled captions into a video. style: name, or pass
    mix=[names...] to cycle styles per line (Mix mode). Overrides:
    size_pct, line_spacing, y_pct, color, highlight, words_per_line.
    Output keeps the input size; use 720x1280 or 1080x1920 input.
    """
    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0",
         "-show_entries", "stream=width,height", "-of", "csv=p=0", str(video)],
        capture_output=True, text=True, check=True)
    width, height = (int(x) for x in probe.stdout.strip().split(","))
    ass = build_ass(words, style, width, height, mix=mix, label=label,
                    **overrides)
    with tempfile.TemporaryDirectory() as td:
        ass_path = Path(td) / "captions.ass"
        ass_path.write_text(ass, encoding="utf-8")
        subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-i", str(video),
             "-vf", f"ass={ass_path}",
             "-c:v", "libx264", "-profile:v", "main", "-pix_fmt", "yuv420p",
             "-c:a", "aac", "-movflags", "+faststart", str(output)],
            check=True)
    return str(output)


def save_caption_templates_json(path=None):
    """Write templates/caption_templates.json next to the kit."""
    if path is None:
        path = (Path(__file__).resolve().parent.parent
                / "templates" / "caption_templates.json")
    data = {name: st for name, st in sorted(CAPTION_STYLES.items())}
    Path(path).write_text(json.dumps(data, indent=2, ensure_ascii=False)
                          + "\n", encoding="utf-8")
    return str(path)
