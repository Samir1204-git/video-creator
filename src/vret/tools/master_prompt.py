"""Master prompt generator — merges all analyses via Gemini text call."""
import json
from pathlib import Path

from ..ai.gemini_client import GeminiClient
from ..ai.prompt_library import MASTER_PROMPT_MERGE


def _compact(d, max_len=4000):
    s = json.dumps(d, ensure_ascii=False)
    return s if len(s) < max_len else s[:max_len] + "...<truncated>"


def run(analyses, cfg, out_dir, logger, client=None):
    logger.info("=== Stage: master_prompt (Gemini text) ===")
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    if client is None:
        try:
            client = GeminiClient(cfg, logger=logger)
        except FileNotFoundError as e:
            logger.error(f"gemini key missing: {e}")
            # Deterministic fallback
            fallback = _local_fallback(analyses)
            (out_dir / "master_prompt.json").write_text(
                json.dumps(fallback, indent=2, ensure_ascii=False)
            )
            (out_dir / "master_prompt.md").write_text(_render_md(fallback))
            return fallback

    # Build compact merge payload
    payload = {
        "faces": _compact(analyses.get("faces", {}).get("summary", {})),
        "characters": _compact(analyses.get("characters", {}).get("summary", {})),
        "environment": _compact(analyses.get("environment", {}).get("summary", {})),
        "color_grading": _compact(analyses.get("color_grading", {})),
        "audio_mood": _compact(analyses.get("audio_mood", {})),
        "scene_count": analyses.get("scenes", {}).get("scene_count", 0),
    }
    prompt_text = MASTER_PROMPT_MERGE + "\n\nINPUT ANALYSES:\n" + json.dumps(payload, indent=2)

    try:
        res = client.generate_text(prompt_text, prompt_id="master_v1")
        parsed = res.get("parsed", {})
        if not isinstance(parsed, dict) or "master_prompt" not in parsed:
            logger.warning("master prompt: invalid JSON returned, using fallback")
            parsed = _local_fallback(analyses)
    except Exception as e:
        logger.error(f"master_prompt API failed: {e} — using local fallback")
        parsed = _local_fallback(analyses)

    (out_dir / "master_prompt.json").write_text(
        json.dumps(parsed, indent=2, ensure_ascii=False)
    )
    (out_dir / "master_prompt.md").write_text(_render_md(parsed))
    logger.info(f"master_prompt: generated ({len(parsed.get('master_prompt', ''))} chars)")
    return parsed


def _local_fallback(analyses):
    env = analyses.get("environment", {}).get("summary", {}) or {}
    grading = analyses.get("color_grading", {}) or {}
    audio = analyses.get("audio_mood", {}) or {}
    chars = analyses.get("characters", {}).get("summary", {}) or {}
    faces = analyses.get("faces", {}).get("summary", {}) or {}

    parts = []
    parts.append(f"A {env.get('dominant_location', 'cinematic')} scene")
    if env.get("dominant_mood"):
        parts.append(f"with a {env['dominant_mood']} mood")
    if grading.get("inferred_grading_style"):
        parts.append(f"graded in {grading['inferred_grading_style'].replace('_', ' ')} palette")
    if grading.get("dominant_names"):
        parts.append(f"dominant colors: {', '.join(grading['dominant_names'][:3])}")
    if faces.get("total_face_detections"):
        parts.append(f"featuring ~{chars.get('avg_characters_per_scene', 1)} characters per scene")
    if audio.get("mood_label"):
        parts.append(f"paced with a {audio['mood_label']} audio track")
        if audio.get("tempo_bpm"):
            parts.append(f"({audio['tempo_bpm']} BPM)")
    parts.append(
        "cinematic composition, natural motion, shallow depth of field where appropriate, "
        "consistent lighting across cuts, film-grade color reproduction"
    )
    master = ", ".join(parts) + "."
    return {
        "global_intent": (
            f"Recreate a {env.get('dominant_mood', 'coherent')}-toned video with "
            f"{env.get('dominant_location', 'varied')} locations and "
            f"{grading.get('inferred_grading_style', 'natural')} color grading."
        ),
        "master_prompt": master,
        "negative_prompt": "distorted faces, inconsistent wardrobe, oversharpened edges, "
                           "flickering exposure, jarring cuts, low-res artifacts",
        "recommended_model": "veo3" if faces.get("total_face_detections", 0) > 3 else "kling",
        "reasoning": (
            "Veo 3 recommended for scenes with multiple characters and face continuity; "
            "Kling for stylized single-subject shots. Fallback prompt built locally "
            "because Gemini merge call was unavailable."
        ),
        "_fallback": True,
    }


def _render_md(p):
    lines = [
        "# Master Cinematic Prompt",
        "",
        "## Global Intent",
        p.get("global_intent", ""),
        "",
        "## Master Prompt",
        "",
        "```",
        p.get("master_prompt", ""),
        "```",
        "",
        "## Negative Prompt",
        "",
        "```",
        p.get("negative_prompt", ""),
        "```",
        "",
        f"**Recommended Model:** `{p.get('recommended_model', 'veo3')}`",
        "",
        "**Reasoning:** " + p.get("reasoning", ""),
    ]
    if p.get("_fallback"):
        lines += ["", "> ⚠️ Generated via local fallback (Gemini merge call unavailable)."]
    return "\n".join(lines)
