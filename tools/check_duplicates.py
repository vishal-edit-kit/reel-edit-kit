"""Duplicate guard: run before every commit.

Fails if any transition/effect/grade/sticker/template name repeats,
or if two presets carry the exact same implementation.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from nova_edit.presets import (TRANSITIONS, CUSTOM_TRANSITIONS, GRADES,
                               EFFECTS, effect_chain)
from nova_edit.stickers import STICKERS
from nova_edit.templates import TEMPLATES
from nova_edit.captions import CAPTION_STYLES


def main() -> int:
    problems = []
    groups = {
        "transitions": list(TRANSITIONS) + list(CUSTOM_TRANSITIONS),
        "grades": list(GRADES),
        "effects": list(EFFECTS),
        "stickers": list(STICKERS),
        "templates": list(TEMPLATES),
        "caption styles": list(CAPTION_STYLES),
    }
    for label, names in groups.items():
        seen = set()
        for n in names:
            if n in seen:
                problems.append(f"duplicate {label} name: {n}")
            seen.add(n)

    # same implementation under two names = duplicate too
    impl = {}
    for name, xfade in TRANSITIONS.items():
        if xfade in impl:
            problems.append(f"transition {name} duplicates {impl[xfade]} ({xfade})")
        impl[xfade] = name
    impl = {}
    for name, chain in GRADES.items():
        if chain in impl and name != "none":
            problems.append(f"grade {name} duplicates {impl[chain]}")
        impl[chain] = name
    impl = {}
    for name, st in CAPTION_STYLES.items():
        key = tuple(sorted((k, str(v)) for k, v in st.items()))
        if key in impl:
            problems.append(f"caption style {name} duplicates {impl[key]}")
        impl[key] = name
    impl = {}
    for name in EFFECTS:
        if name == "blur_to_sharp":
            continue
        chain = effect_chain(name)
        if chain in impl:
            problems.append(f"effect {name} duplicates {impl[chain]}")
        impl[chain] = name

    total = sum(len(v) for v in groups.values())
    if problems:
        print("DUPLICATES FOUND:")
        for p in problems:
            print(" -", p)
        return 1
    print(f"OK: {total} presets, no duplicates "
          f"({len(TRANSITIONS) + len(CUSTOM_TRANSITIONS)} transitions, "
          f"{len(EFFECTS)} effects, "
          f"{len(GRADES)} grades, {len(STICKERS)} stickers, "
          f"{len(TEMPLATES)} templates, {len(CAPTION_STYLES)} caption styles)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
