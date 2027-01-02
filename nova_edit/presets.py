"""Nova Edit Kit — CapCut-style presets built on FFmpeg.

Transitions: every FFmpeg xfade type, named the way editors call them.
Effects: filter-chain builders. Grades: one-line colour looks.
"""
from __future__ import annotations

# name -> ffmpeg xfade transition
TRANSITIONS = {
    "crossfade": "fade", "fade_black": "fadeblack", "fade_white": "fadewhite",
    "wipe_left": "wipeleft", "wipe_right": "wiperight", "wipe_up": "wipeup",
    "wipe_down": "wipedown", "slide_left": "slideleft", "slide_right": "slideright",
    "slide_up": "slideup", "slide_down": "slidedown", "circle_open": "circleopen",
    "circle_close": "circleclose", "circle_crop": "circlecrop", "radial": "radial",
    "smooth_left": "smoothleft", "smooth_right": "smoothright",
    "smooth_up": "smoothup", "smooth_down": "smoothdown", "dissolve": "dissolve",
    "pixelize": "pixelize", "diag_tl": "diagtl", "diag_tr": "diagtr",
    "diag_bl": "diagbl", "diag_br": "diagbr", "slice_hl": "hlslice",
    "slice_hr": "hrslice", "slice_vu": "vuslice", "slice_vd": "vdslice",
    "blur_wipe": "hblur", "squeeze_h": "squeezeh", "squeeze_v": "squeezev",
    "zoom_in": "zoomin", "wind_hl": "hlwind", "wind_hr": "hrwind",
    "vert_open": "vertopen", "vert_close": "vertclose",
    "horz_open": "horzopen", "horz_close": "horzclose", "rect_crop": "rectcrop",
}

# Transitions rendered frame by frame in Python, not FFmpeg xfade types.
# paper_tear: jagged torn-paper edge revealing the next scene, with
# fibrous edge + shadow (nova_edit/paper_tear.py, paper_tear_composite).
CUSTOM_TRANSITIONS = ["paper_tear"]

GRADES = {
    "none": "null",
    "warm_golden": "eq=saturation=1.15:contrast=1.05:brightness=0.02,colorbalance=rs=0.08:bs=-0.06",
    "clean_bright": "eq=saturation=1.08:contrast=1.03:brightness=0.03",
    "moody": "eq=saturation=0.85:contrast=1.12:brightness=-0.03",
    "vintage": "curves=all='0/0.08 0.5/0.52 1/0.92',eq=saturation=0.8",
    "bw": "hue=s=0,eq=contrast=1.1",
    "vivid": "eq=saturation=1.35:contrast=1.08",
    "soft_glow": "eq=saturation=1.05:brightness=0.04:contrast=0.97",
    "teal_orange": "colorbalance=rs=0.10:gs=-0.02:bs=-0.12:rh=0.06:bh=-0.10,eq=saturation=1.12:contrast=1.06",
    "pastel_dream": "eq=saturation=0.82:brightness=0.05:contrast=0.94,colorbalance=rs=0.05:bs=0.04",
    "film_cinematic": "curves=all='0/0.04 0.25/0.22 0.75/0.78 1/0.96',eq=saturation=0.92:contrast=1.08",
    # New Year night look (fireworks/fire-transition reels, Dec 2026):
    # deep blue shadows, warm gold highlights. Intensity slider applies
    # via grade_with_intensity like every grade.
    "midnight_gold": "colorbalance=rs=-0.06:bs=0.14:rh=0.12:gh=0.04:bh=-0.14,eq=saturation=1.18:contrast=1.10:brightness=-0.02",
}


def effect_chain(name: str, duration: float = 2.0) -> str:
    """Return an FFmpeg video filter chain for a named effect."""
    d = duration
    chains = {
        "white_flash": "fade=t=in:st=0:d=0.35:color=white",
        "black_fade_in": "fade=t=in:st=0:d=0.4:color=black",
        "zoom_punch": (f"scale=w='720*(1+0.28*t/{d})':h='1280*(1+0.28*t/{d})':eval=frame,"
                       "crop=720:1280"),
        "zoom_out": (f"scale=w='720*(1.28-0.28*t/{d})':h='1280*(1.28-0.28*t/{d})':eval=frame,"
                     "crop=720:1280"),
        "slow_motion": "setpts=2*PTS,fps=30",
        "fast_motion": "setpts=0.5*PTS,fps=30",
        "glitch": "rgbashift=rh=7:bh=-7",
        "shake": "crop=700:1244:x='10+8*sin(t*40)':y='18+8*cos(t*35)',scale=720:1280",
        "glitch_shake": ("crop=700:1244:x='10+8*sin(t*40)':y='18+8*cos(t*35)',"
                         "scale=720:1280,rgbashift=rh=7:bh=-7"),
        "reverse": "reverse",
        "mirror": "hflip",
        "vignette": "vignette=PI/4.5",
        "sharpen": "unsharp=5:5:1.0:5:5:0.0",
        "film_grain": "noise=alls=12:allf=t",
        "blur_bg": "boxblur=lr=8",
        "speed_ramp": "setpts='PTS*(1.6-1.2*min(t/2,1))',fps=30",
        "freeze_end": "tpad=stop_mode=clone:stop_duration=1",
        "retro_vhs": "rgbashift=rh=4:bh=-4,noise=alls=18:allf=t,eq=saturation=0.85:contrast=1.05",
        "chroma_green": "chromakey=0x00FF00:0.10:0.05",
        # trending fast-edit look: neighbouring frames blended into a
        # smooth motion trail (velocity/beat edits, Dec 2026)
        "motion_blur": "tmix=frames=5:weights='1 2 3 2 1'",
        # B&W-to-colour reveal: saturation ramps 0 -> full over the
        # first 60% of the clip (New Year transition reels, Dec 2026)
        "bw_to_color": f"eq=saturation='min(t/{d*0.6:.2f}\\,1)':eval=frame",
        # glowing light trails: bright areas linger and streak behind
        # movement (fireworks / light-painting New Year reels, Dec 2026)
        "light_trails": "lagfun=decay=0.92,eq=saturation=1.25:contrast=1.05",
        # "2027 I Am Ready" New Year transition: the clip opens dull
        # and muted (the old year) and blooms bright and vivid on the
        # beat (the new year). Saturation, brightness and contrast all
        # ramp over the first 60% of the clip (Jan 2027 trend).
        "muted_to_bright": (
            f"eq=saturation='0.45+0.85*min(t/{d*0.6:.2f}\\,1)'"
            f":brightness='-0.06+0.10*min(t/{d*0.6:.2f}\\,1)'"
            f":contrast='0.90+0.18*min(t/{d*0.6:.2f}\\,1)':eval=frame"),
        # dreamy halo-blur intro reveal: soft-focus glow with lifted
        # brightness and gentle saturation, the dreamy opening look
        # trending on intro/reveal reels (Jan 2027). Own chain: light
        # gaussian softening plus a bright, airy grade.
        "dreamy_halo": ("gblur=sigma=2.2,eq=brightness=0.05:contrast=0.94"
                        ":saturation=1.12"),
        # "photo inside a photo" infinite-zoom loop (top Reels trend,
        # 1 Jan 2027): steady exponential zoom into the centre spot
        # where the next photo sits, so the fall inward never speeds
        # up or slows down and the loop seam stays invisible. Unlike
        # zoom_punch (linear, beat hit), the zoom rate is constant.
        "infinite_zoom": (
            f"scale=w='trunc(360*pow(1.6\\,min(t/{d}\\,1)))*2'"
            f":h='trunc(640*pow(1.6\\,min(t/{d}\\,1)))*2':eval=frame,"
            "crop=720:1280"),
        # diagonal light-mask sweep (viral transition tutorials,
        # Dec 2026): a soft feathered band of light travels from the
        # top-left corner to the bottom-right over the clip, the
        # reveal/glow pass editors lay over outfit-change cuts.
        # Frame-rendered per pixel (geq), so it renders slower than
        # plain chains; assumes 30 fps input (templates set fps=30).
        "light_sweep": (
            f"geq=lum='min(255\\,lum(X,Y)+55*max(0\\,"
            f"1-abs(X+Y-2000*N/({d}*30))/200))'"
            ":cb='cb(X,Y)':cr='cr(X,Y)',eq=saturation=1.08"),
    }
    if name == "blur_to_sharp":
        # needs filter_complex, not a plain chain; handled in templates.apply
        raise ValueError("blur_to_sharp is a filter_complex effect; see templates.py")
    if name not in chains:
        raise ValueError(f"unknown effect {name!r}; have {sorted(chains)}")
    return chains[name]


EFFECTS = ["white_flash", "black_fade_in", "zoom_punch", "zoom_out", "slow_motion",
           "fast_motion", "glitch", "shake", "glitch_shake", "reverse", "mirror",
           "vignette", "sharpen", "film_grain", "blur_bg", "blur_to_sharp",
           "speed_ramp", "freeze_end", "retro_vhs", "chroma_green",
           "motion_blur", "bw_to_color", "light_trails",
           "muted_to_bright", "dreamy_halo", "infinite_zoom",
           "light_sweep"]


def adjust_chain(brightness=0, contrast=0, saturation=0, temperature=0,
                 sharpness=0, vignette=0, fade=0) -> str:
    """CapCut/Premiere-style adjustment sliders, each -100..100.

    brightness/contrast/saturation/temperature/sharpness/vignette/fade.
    0 = no change. Returns an FFmpeg filter chain ('null' if all zero).
    """
    parts = []
    if brightness or contrast or saturation:
        parts.append(
            f"eq=brightness={brightness/250:.3f}"
            f":contrast={1 + contrast/200:.3f}"
            f":saturation={max(0.0, 1 + saturation/100):.3f}")
    if temperature:
        warm = temperature / 100
        parts.append(f"colorbalance=rs={0.12*warm:.3f}:bs={-0.12*warm:.3f}"
                     f":rh={0.08*warm:.3f}:bh={-0.08*warm:.3f}")
    if sharpness:
        amt = sharpness / 50
        parts.append(f"unsharp=5:5:{amt:.2f}:5:5:0.0" if amt > 0
                     else f"gblur=sigma={-amt*2:.2f}")
    if vignette:
        parts.append(f"vignette=angle={3.14159/2 * (1 - vignette/160):.3f}")
    if fade:
        lift = fade / 400
        parts.append(f"curves=all='0/{lift:.3f} 0.5/0.5 1/{1-lift:.3f}'")
    return ",".join(parts) if parts else "null"


def grade_with_intensity(name: str, intensity: float = 100) -> str:
    """Filter-complex snippet applying a grade at 0..100 intensity.

    0 = original, 100 = full filter, 50 = half strength (CapCut slider).
    Use as:  [in] + grade_with_intensity('warm_golden', 60) + [out]
    The snippet expects labels to be added by the caller via .format:
    it contains {src} and {dst} placeholders.
    """
    if name not in GRADES:
        raise ValueError(f"unknown grade {name!r}; have {sorted(GRADES)}")
    alpha = max(0.0, min(100.0, intensity)) / 100
    if alpha == 0 or name == "none":
        return "[{src}]null[{dst}]"
    if alpha == 1:
        return "[{src}]" + GRADES[name] + "[{dst}]"
    return ("[{src}]split[{src}a][{src}b];"
            "[{src}b]" + GRADES[name] + "[{src}g];"
            "[{src}a][{src}g]blend=all_expr="
            f"'A*{1-alpha:.3f}+B*{alpha:.3f}'" + "[{dst}]")
