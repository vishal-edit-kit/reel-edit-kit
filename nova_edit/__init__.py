"""Nova Edit Kit — our own CapCut-style editing repo.

    from nova_edit import apply_template, build_stickers, TEMPLATES
    apply_template(["clip1.mp4", "clip2.mp4"], "beat_zoom", "reel.mp4",
                   audio_from="reference.mp4", target_duration=17.766667)
"""
from .presets import (TRANSITIONS, CUSTOM_TRANSITIONS, GRADES, EFFECTS,
                      effect_chain, adjust_chain, grade_with_intensity)
from .paper_tear import paper_tear_composite
from .stickers import STICKERS, build_all as build_stickers
from .templates import (TEMPLATES, apply_template, save_templates_json,
                        assemble_reference_copy)
from .captions import (CAPTION_STYLES, transcribe_audio, burn_captions,
                       export_srt, export_ass, devanagari_to_hinglish)

__all__ = ["TRANSITIONS", "CUSTOM_TRANSITIONS", "paper_tear_composite",
           "GRADES", "EFFECTS", "effect_chain",
           "adjust_chain", "grade_with_intensity", "STICKERS",
           "build_stickers", "TEMPLATES", "apply_template", "save_templates_json",
           "assemble_reference_copy", "CAPTION_STYLES",
           "transcribe_audio", "burn_captions", "export_srt", "export_ass",
           "devanagari_to_hinglish"]
