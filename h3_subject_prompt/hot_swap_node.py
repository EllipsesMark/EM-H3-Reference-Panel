"""EM H3 Reference Panel — Ref Images, RefMods, Mix, and I2V in one node.

Reuses the pack's existing writers and HTTP routes. Active tab only runs on queue.
"""

from __future__ import annotations

import json
import math

from .duration import actual_seconds, frames_from_seconds
from .resolution import ASPECT_RATIOS, DEFAULT_ASPECT, DEFAULT_MEGAPIXELS, select_resolution

MODES = ("stills", "refmods", "mix", "i2v")
_DEFAULT_MODE = "mix"

_EMPTY_STILLS = {
    "task": "reference generation",
    "subjects": [],
    "summary": "",
    "opening": "",
    "detailed": "",
    "soundscape": "",
    "music": "",
    "idea": "",
    "pass": "develop",
    "auto_draft": False,
    "subject_reinforced": True,
}
_EMPTY_REFMODS = {
    "task": "reference generation",
    "mods": [],
    "summary": "",
    "opening": "",
    "detailed": "",
    "soundscape": "",
    "music": "",
    "idea": "",
    "pass": "develop",
    "auto_draft": False,
    "style_mode": "amateur",
    "shot_size": "medium close-up",
    "motion": {"weight": False, "contact": False, "follow": False, "settle": False},
    "subject_reinforced": True,
}
_EMPTY_MIX = {
    "task": "reference generation",
    "mods": [],
    "summary": "",
    "opening": "",
    "detailed": "",
    "soundscape": "",
    "music": "",
    "idea": "",
    "pass": "develop",
    "auto_draft": False,
    "style_mode": "amateur",
    "shot_size": "medium close-up",
    "motion": {"weight": False, "contact": False, "follow": False, "settle": False},
    "subject_reinforced": True,
}

_EMPTY_I2V = {
    "idea": "",
    "prompt": "",
    "style_mode": "cinematic",
    "shot_size": "medium shot",
    "subject": "subject",
    "pass": "stay",
    "first_file": "",
    "last_file": "",
    "motion": {"weight": False, "contact": False, "follow": False, "settle": False},
}


def default_envelope():
    return {
        "mode": _DEFAULT_MODE,
        "stills": dict(_EMPTY_STILLS),
        "refmods": dict(_EMPTY_REFMODS),
        "mix": dict(_EMPTY_MIX),
        "i2v": dict(_EMPTY_I2V),
    }


def scene_idea(mode_state, ext_idea=None):
    return ext_idea if ext_idea is not None else mode_state.get("idea", "")


def _signature_text(value, default=""):
    return str(value or default).strip()


def _signature_number(value):
    try:
        number = float(value or 0)
    except (TypeError, ValueError):
        return 0
    return number if math.isfinite(number) else 0


def draft_subject_signature(mode, data):
    """Identity-affecting card inputs used to decide whether an accepted draft is stale."""
    data = data if isinstance(data, dict) else {}
    reinforced = data.get("subject_reinforced")
    if reinforced is None:
        reinforced = True
    rows = []

    if mode == "stills":
        source_rows = data.get("subjects") or []
        for raw in source_rows:
            row = raw if isinstance(raw, dict) else {}
            role = str(row.get("role") or "person").strip().lower()
            rows.append({
                "enabled": row.get("enabled") is not False,
                "kind": _signature_text(row.get("kind"), "picture").lower(),
                "role": role if role in ("place", "set") else "person",
                "name": _signature_text(row.get("name")),
                "who": _signature_text(row.get("who")),
                "keep": _signature_text(row.get("keep")),
                "wardrobe": _signature_text(row.get("wardrobe")),
                "wears": _signature_text(row.get("wears")),
                "setId": _signature_text(row.get("setId")),
                "marker": _signature_text(row.get("marker"), "fully_preserved"),
                "shots": _signature_text(row.get("shots"), "1"),
                "image": _signature_text(row.get("image")),
                "audio": bool(row.get("audio")),
                "audio_marker": _signature_text(row.get("audio_marker"), "reference"),
                "audio_keep": _signature_text(row.get("audio_keep")),
                "audio_file": _signature_text(row.get("audio_file")),
                "video_file": _signature_text(row.get("video_file")),
                "audio_start": _signature_number(row.get("audio_start")),
                "audio_end": _signature_number(row.get("audio_end")),
            })
    elif mode == "refmods":
        from .assemble import _concept, _strength
        for raw in data.get("mods") or []:
            row = raw if isinstance(raw, dict) else {}
            rows.append({
                "enabled": row.get("enabled") is not False,
                "refmod": _signature_text(row.get("refmod")),
                "voice_refmod": _signature_text(row.get("voice_refmod")),
                "concept": _concept(row),
                "strength": _strength(row),
                "who": _signature_text(row.get("who")),
                "keep": _signature_text(row.get("keep")),
                "marker": _signature_text(row.get("marker"), "fully_preserved"),
                "shots": _signature_text(row.get("shots"), "1"),
                "stack": _signature_text(row.get("stack")),
                "format": _signature_text(row.get("format")),
                "description": _signature_text(row.get("description")),
                "name": _signature_text(row.get("name")),
                "has_looks": bool(row.get("has_looks") or row.get("hasLooks")),
                "has_preview": bool(row.get("has_preview")),
            })
    elif mode == "mix":
        from .hybrid_assemble import _concept, _source, _strength
        for raw in data.get("mods") or []:
            row = raw if isinstance(raw, dict) else {}
            voice_mode = _signature_text(row.get("voice_mode")).lower()
            voice_refmod = _signature_text(row.get("voice_refmod"))
            voice_audio_file = _signature_text(row.get("voice_audio_file"))
            if voice_mode not in ("none", "refmod", "audio"):
                voice_mode = "audio" if voice_audio_file and not voice_refmod else "refmod" if voice_refmod else "none"
            rows.append({
                "enabled": row.get("enabled") is not False,
                "source": _source(row),
                "refmod": _signature_text(row.get("refmod")),
                "voice_refmod": voice_refmod,
                "voice_mode": voice_mode,
                "voice_audio_file": voice_audio_file,
                "voice_audio_start": _signature_number(row.get("voice_audio_start")),
                "voice_audio_end": _signature_number(row.get("voice_audio_end")),
                "image": _signature_text(row.get("image")),
                "concept": _concept(row),
                "strength": _strength(row),
                "who": _signature_text(row.get("who")),
                "keep": _signature_text(row.get("keep")),
                "marker": _signature_text(row.get("marker"), "fully_preserved"),
                "shots": _signature_text(row.get("shots"), "1"),
                "stack": _signature_text(row.get("stack")),
                "format": _signature_text(row.get("format")),
                "description": _signature_text(row.get("description")),
                "desc": _signature_text(row.get("desc")),
                "name": _signature_text(row.get("name")),
                "wears": _signature_text(row.get("wears")),
                "setId": _signature_text(row.get("setId")),
                "has_looks": bool(row.get("has_looks")),
                "has_preview": bool(row.get("has_preview")),
            })
    else:
        raise ValueError(f"Unsupported subject-signature mode: {mode}")

    return {
        "version": 1,
        "mode": mode,
        "subject_reinforced": bool(reinforced),
        "rows": rows,
    }


def draft_subject_signature_matches(mode, data):
    """Return whether an accepted draft's signature matches the current cards."""
    data = data if isinstance(data, dict) else {}
    saved = data.get("draft_subject_signature")
    if saved in (None, ""):
        return True
    if isinstance(saved, str):
        try:
            saved = json.loads(saved)
        except (json.JSONDecodeError, TypeError):
            return False
    if not isinstance(saved, dict):
        return False
    return saved == draft_subject_signature(mode, data)


def apply_external_text(mode_state, mode, ext_summary=None, ext_detailed_description=None):
    if mode != "i2v":
        if ext_summary is not None:
            mode_state["summary"] = str(ext_summary)
        if ext_detailed_description is not None:
            mode_state["detailed"] = str(ext_detailed_description)
    return mode_state


def parse_envelope(raw):
    try:
        data = json.loads(raw or "{}")
        if not isinstance(data, dict):
            data = {}
    except (json.JSONDecodeError, TypeError):
        data = {}

    if "mode" not in data and ("mods" in data or "subjects" in data or "prompt" in data):
        env = default_envelope()
        if "subjects" in data:
            env["mode"] = "stills"
            env["stills"] = data
        elif "prompt" in data and "mods" not in data and "subjects" not in data:
            env["mode"] = "i2v"
            env["i2v"] = data
        else:
            env["mode"] = "mix"
            env["mix"] = data
        return env

    env = default_envelope()
    raw_mode = str(data.get("mode") or _DEFAULT_MODE).strip().lower()
    legacy_lab = raw_mode == "lab"
    mode = "mix" if legacy_lab else raw_mode
    if mode not in MODES:
        mode = _DEFAULT_MODE
    env["mode"] = mode
    for key, blank in (
        ("stills", _EMPTY_STILLS),
        ("refmods", _EMPTY_REFMODS),
        ("mix", _EMPTY_MIX),
        ("i2v", _EMPTY_I2V),
    ):
        blob = data.get(key)
        if isinstance(blob, dict):
            merged = dict(blank)
            merged.update(blob)
            env[key] = merged
    if legacy_lab and isinstance(data.get("lab"), dict):
        env["mix"].update(data["lab"])
        env["mix"]["auto_draft"] = False
        if not str(env["mix"].get("detailed") or "").strip():
            env["mix"]["detailed"] = str(env["mix"].get("lab_prompt") or "")
        env["mix"].pop("lab_prompt", None)
    return env


class H3SubjectHotSwap:
    """Tabbed reference panel: Ref Images, RefMods, Mix, or I2V."""

    CATEGORY = "EM H3 Reference Panel"
    FUNCTION = "build"
    RETURN_TYPES = ("CONDITIONING", "LATENT", "STRING", "STRING")
    RETURN_NAMES = ("positive", "latent", "prompt", "report")
    DESCRIPTION = (
        "EM H3 Reference Panel — Ref Images / RefMods / Mix / I2V in one node. "
        "Pictures, videos, audio, and I2V frames are picked inside the panel. "
        "Only the active tab runs. ext_idea supplies Auto-draft, ext_summary and "
        "ext_detailed_description replace their matching fields in reference modes."
    )

    @classmethod
    def INPUT_TYPES(cls):
        ratios = list(ASPECT_RATIOS)
        return {
            "required": {
                "clip": ("CLIP",),
                "aspect_ratio": (ratios, {
                    "default": DEFAULT_ASPECT,
                    "tooltip": "Aspect ratio for width × height.",
                }),
                "megapixels": ("FLOAT", {
                    "default": DEFAULT_MEGAPIXELS, "min": 0.1, "max": 16.0, "step": 0.01, "round": 0.01,
                    "tooltip": "Target total megapixels. 1.0 MP is about 1024×1024 for a square.",
                }),
                "seconds": ("FLOAT", {
                    "default": 5.0, "min": 0.2, "max": 149.5, "step": 0.1, "round": 0.01,
                    "tooltip": "Clip length in seconds. Snapped up to H3's 17n+5 frame grid at 24 fps "
                    "(Duration Pixaroma recipe): 5.0 s is 124 frames, 5.17 s played.",
                }),
                "ref_image_size": (["match", "max"], {"default": "match"}),
                "state": ("STRING", {
                    "multiline": False,
                    "default": json.dumps(default_envelope(), separators=(",", ":")),
                    "tooltip": "Reference Panel state: mode + stills/refmods/mix/i2v blobs.",
                }),
            },
            "optional": {
                "vae": ("VAE", {"tooltip": "H3 video VAE (Mix pictures, RefMod previews, I2V, video refs)."}),
                "audio_vae": ("VAE", {"tooltip": "H3 audio VAE for audio refs and video soundtracks."}),
                "llm": ("H3_LLM", {"tooltip": "LLM (GGUF) - Loader for Describe / Draft; supports GGUF or HTTP."}),
                "instructions": ("H3_DRAFT_INSTRUCTIONS", {"tooltip": "Optional per-model Draft Instructions."}),
                # Keep this legacy socket name so existing workflows retain their wire;
                # the frontend displays it as ext_detailed_description.
                "external_prompt_overwrite": ("STRING", {
                    "forceInput": True,
                    "tooltip": "Displayed as ext_detailed_description. Replaces that field in Ref Images, RefMods, and Mix.",
                }),
                "ext_idea": ("STRING", {
                    "forceInput": True,
                    "tooltip": "Scene idea for Auto-draft on queue in Ref Images, RefMods, and Mix. Has no effect when Auto-draft is off or in I2V.",
                }),
                "ext_summary": ("STRING", {
                    "forceInput": True,
                    "tooltip": "Replaces summary in Ref Images, RefMods, and Mix for this queue run. Not used in I2V.",
                }),
            },
        }

    @classmethod
    def IS_CHANGED(cls, clip=None, aspect_ratio=None, megapixels=None, seconds=None,
                   ref_image_size=None, state=None, **kwargs):
        del clip, aspect_ratio, megapixels, seconds, ref_image_size, kwargs
        env = parse_envelope(state)
        mode = env["mode"]
        if mode != "i2v" and bool((env.get(mode) or {}).get("auto_draft")):
            # Auto-draft is intentionally uncached so each queued run can vary.
            return float("nan")
        return False

    def build(
        self,
        clip,
        aspect_ratio,
        megapixels,
        seconds,
        ref_image_size,
        state,
        vae=None,
        audio_vae=None,
        llm=None,
        instructions=None,
        external_prompt_overwrite=None,
        ext_idea=None,
        ext_summary=None,
    ):
        # Pictures, videos, audio, and I2V frames are all picked inside the
        # panel and loaded from the input folder by the writers. No media wires.
        from ..h3_i2v.node import H3ImageToVideo
        from ..h3_ref2va.ref_node import H3SubjectPromptRef
        from .hybrid_node import H3SubjectPromptHybrid
        from .ref_node import H3SubjectPromptRefMod

        width, height = select_resolution(aspect_ratio, megapixels)
        length = frames_from_seconds(seconds)
        env = parse_envelope(state)
        mode = env["mode"]
        mode_state = dict(env.get(mode) or {})
        auto_draft = mode != "i2v" and bool(mode_state.get("auto_draft"))
        if auto_draft:
            if not isinstance(llm, dict):
                raise ValueError("Auto-draft on queue needs LLM (GGUF) - Loader connected to llm.")
            idea = scene_idea(mode_state, ext_idea)
            if not str(idea or "").strip():
                raise ValueError("Auto-draft on queue needs a connected text input or a scene idea.")
            draft_state = dict(mode_state)
            draft_state["idea"] = str(idea)
            draft_request = {
                "job": "draft",
                "state": draft_state,
                "length": length,
                "loader": llm,
                "instructions": instructions,
            }
            if mode == "stills":
                from ..h3_ref2va.vision import answer as run_draft
            else:
                from .vision import answer as run_draft
            drafted = run_draft(draft_request)
            for key in ("summary", "opening", "detailed", "soundscape"):
                mode_state[key] = drafted.get(key, mode_state.get(key, ""))

        apply_external_text(
            mode_state, mode,
            ext_summary=ext_summary,
            ext_detailed_description=external_prompt_overwrite,
        )
        env[mode] = mode_state
        blob = json.dumps(mode_state)

        if mode == "stills":
            out = H3SubjectPromptRef().build(
                clip, width, height, length, ref_image_size, blob,
                vae=vae, audio_vae=audio_vae, llm=llm, instructions=instructions,
            )
        elif mode == "refmods":
            out = H3SubjectPromptRefMod().build(
                clip, width, height, length, blob, vae=vae, llm=llm, instructions=instructions,
            )
        elif mode == "mix":
            out = H3SubjectPromptHybrid().build(
                clip, width, height, length, ref_image_size, blob,
                vae=vae, audio_vae=audio_vae, llm=llm, instructions=instructions,
            )
        else:
            if vae is None:
                raise ValueError("I2V tab needs the MiniMax H3 video VAE on vae.")
            out = H3ImageToVideo().build(
                clip, vae, width, height, length, blob, llm=llm, instructions=instructions,
            )

        positive, latent, prompt, report = out
        head = f"Reference Panel: {mode} · {width}×{height} · {length} frames ({actual_seconds(length):.2f} s)"
        notes = []
        if auto_draft:
            notes.append("Auto-draft generated and accepted for this queue run.")
            if ext_idea is not None:
                notes.append("ext_idea supplied the scene idea for this draft.")
        elif ext_idea is not None and mode in ("stills", "refmods", "mix"):
            notes.append("ext_idea is connected but unused; enable Auto-draft on queue to use it.")
        if mode in ("stills", "refmods", "mix") and ext_summary is not None:
            notes.append("ext_summary replaced summary for this queue run.")
        if mode in ("stills", "refmods", "mix") and external_prompt_overwrite is not None:
            notes.append("ext_detailed_description replaced the editor text for this queue run.")

        if mode == "i2v":
            if external_prompt_overwrite is not None:
                notes.append("ext_detailed_description is not used in I2V mode.")
            if ext_idea is not None:
                notes.append("ext_idea is not used in I2V mode.")
            if ext_summary is not None:
                notes.append("ext_summary is not used in I2V mode.")
        if notes:
            report = report + "\n" + "\n".join(notes)
        return (positive, latent, prompt, f"{head}\n{report}")
