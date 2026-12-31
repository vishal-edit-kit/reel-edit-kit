"""Paper-tear transition — rendered frame by frame (not an FFmpeg xfade).

The outgoing scene is a sheet of paper lying over the incoming scene.
A jagged tear line sweeps down the frame: the new scene is revealed
from the top, the old sheet remains below the tear. Along the tear you
get the things that sell it — a fibrous off-white torn edge, a soft
shadow along the rip, and a slight curl shade on the paper just below
the edge.

Use it wherever you composite frames yourself (Pillow/numpy pipelines,
story/drawing videos):

    from nova_edit import paper_tear_composite
    frame = paper_tear_composite(old_frame, new_frame, progress,
                                 seed=scene_index)
    # progress 0.0 = old scene fully covering, 1.0 = new scene revealed

Frames are uint8 numpy arrays, HxWx3 RGB. Same seed = same tear shape
every frame, so the edge travels instead of flickering.
"""
from __future__ import annotations

import numpy as np

PAPER = np.array([247.0, 241.0, 228.0])  # warm torn-paper fibre colour


def _smooth(values: np.ndarray, sigma: float) -> np.ndarray:
    """Gaussian-smooth a 1-D array (edge-padded)."""
    radius = max(1, int(sigma * 3))
    x = np.arange(-radius, radius + 1)
    kernel = np.exp(-(x ** 2) / (2 * sigma ** 2))
    kernel /= kernel.sum()
    padded = np.pad(values, radius, mode="edge")
    return np.convolve(padded, kernel, mode="valid")


def _edge_profile(width: int, seed: int):
    """Per-column tear shape: boundary offset, edge width, fibre length."""
    rng = np.random.default_rng(seed * 7919 + 13)

    # broad wander of the tear line + fine jitter
    walk = np.cumsum(rng.normal(0.0, 1.0, width))
    walk -= np.linspace(walk[0], walk[-1], width)
    wander = _smooth(walk, 9.0)
    wander *= 15.0 / (np.abs(wander).max() + 1e-9)
    jitter = _smooth(rng.normal(0.0, 1.0, width), 1.2) * 2.2
    offset = wander + jitter

    # triangular notches — the little bites a real tear takes
    for _ in range(max(6, width // 70)):
        centre = rng.integers(0, width)
        half = rng.integers(4, 16)
        depth = rng.uniform(6.0, 20.0) * rng.choice([-1.0, 1.0])
        lo, hi = max(0, centre - half), min(width, centre + half)
        tri = 1.0 - np.abs(np.arange(lo, hi) - centre) / half
        offset[lo:hi] += depth * tri

    # torn-edge strip width and stray fibres, varying along the tear
    edge_width = 5.0 + 3.5 * np.abs(_smooth(rng.normal(0.0, 1.0, width), 5.0))
    fibres = np.clip(_smooth(rng.normal(0.0, 1.0, width), 0.8), 0, None) * 4.0
    # per-column fibre brightness so the edge looks fibrous, not painted
    fibre_shade = 0.90 + 0.10 * _smooth(rng.normal(0.0, 1.0, width), 0.7)
    return offset, edge_width, fibres, fibre_shade


def paper_tear_composite(top: np.ndarray, bottom: np.ndarray,
                         progress: float, seed: int = 0,
                         tilt: float | None = None) -> np.ndarray:
    """Composite `top` tearing away over `bottom` at `progress` 0..1.

    tilt: slope of the tear line (rise over run). Defaults to a slight
    diagonal that alternates direction with the seed, so consecutive
    tears do not all run the same way.
    """
    if top.shape != bottom.shape or top.ndim != 3 or top.shape[2] != 3:
        raise ValueError("top and bottom must both be HxWx3 arrays")
    height, width = top.shape[:2]
    p = min(1.0, max(0.0, progress))
    if p <= 0.0:
        return top.copy()
    if p >= 1.0:
        return bottom.copy()
    if tilt is None:
        tilt = 0.055 if seed % 2 == 0 else -0.055

    offset, edge_width, fibres, fibre_shade = _edge_profile(width, seed)
    eased = p * p * (3.0 - 2.0 * p)  # tear starts/ends gentle, fast middle
    sweep = -70.0 + eased * (height + 140.0)
    boundary = sweep + tilt * (np.arange(width) - width / 2.0) + offset

    rows = np.arange(height, dtype=np.float32)[:, None]
    # >0: revealed side (above the tear), <0: old sheet still covering
    dist = boundary[None, :].astype(np.float32) - rows

    top_f = top.astype(np.float32)
    bottom_f = bottom.astype(np.float32)

    # shadow the lifting paper throws on the scene underneath
    shadow = 1.0 - 0.48 * np.exp(-np.maximum(dist, 0.0) / 15.0)
    bottom_f *= np.where(dist > 0, shadow, 1.0)[..., None]

    # curl shade on the paper just above the tear
    curl = 1.0 - 0.20 * np.exp(np.minimum(dist, 0.0) / 20.0)
    top_f *= np.where(dist < 0, curl, 1.0)[..., None]

    # fibrous torn edge: strip above the line plus stray fibres below it
    in_strip = dist >= -edge_width[None, :]
    paper = (PAPER * fibre_shade[None, :, None]).astype(np.float32)
    # blend the strip in gradually so it grows out of the artwork
    strip_mix = np.clip((dist + edge_width[None, :]) /
                        np.maximum(edge_width[None, :], 1.0), 0.0, 1.0)
    strip_mix = np.where(in_strip, 0.25 + 0.75 * strip_mix, 0.0)
    top_f = top_f * (1.0 - strip_mix[..., None]) + paper * strip_mix[..., None]

    # top layer alpha: 1 above the tear (1px anti-alias), fading fibres below
    alpha = np.clip(0.5 - dist, 0.0, 1.0)
    fibre_alpha = np.where(
        (dist > 0) & (dist < fibres[None, :]),
        0.55 * (1.0 - dist / np.maximum(fibres[None, :], 1.0)), 0.0)
    alpha = np.maximum(alpha, fibre_alpha)

    out = bottom_f * (1.0 - alpha[..., None]) + top_f * alpha[..., None]
    return np.clip(out, 0, 255).astype(np.uint8)
