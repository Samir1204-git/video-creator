# Changelog

## v0.5.0 — Gemini Vision Edition (current)

### Added
- `src/vret/ai/gemini_client.py` — Gemini 2.0 Flash Vision + text client (requests-only, no SDK)
- `src/vret/ai/cache.py` — SHA256 image+prompt keyed JSON cache
- `src/vret/ai/budget.py` — Rate-limit + daily cap + optional USD budget tracker
- `src/vret/ai/retry.py` — Exponential backoff on 429/5xx errors
- `src/vret/ai/prompt_library.py` — System prompts (face / character / environment / master)
- `src/vret/tools/face_analysis.py` — per-scene face count + expression + gaze
- `src/vret/tools/character_analysis.py` — per-scene wardrobe + accessories + role
- `src/vret/tools/environment_analysis.py` — per-scene setting + mood + lighting
- `src/vret/tools/color_grading.py` — local K-means palette + inferred grading style
- `src/vret/tools/audio_mood.py` — librosa (or ffmpeg fallback) tempo/energy/mood
- `src/vret/tools/master_prompt.py` — Gemini merge → single cinematic prompt
- `scripts/bootstrap_termux.sh` — Termux Android 15 setup
- `scripts/bootstrap_ubuntu.sh` — Ubuntu setup
- `requirements-termux.txt` — Termux-friendly minimal deps
- Command-line flags: `--fresh` (default), `--no-fresh`, `--skip-ai`, `--skip-audio`

### Changed
- `pipeline.py` now sequences 13 stages (was 8)
- `report.py` extended to include semantic + audio + master prompt sections
- `config/defaults.json` extended with `gemini`, `analysis`, `audio`, `color_grading` sections

### Notes
- Everything degrades gracefully if `~/.vret/gemini.key` is missing (AI stages skipped, local stages still run)
- SHA256 cache means repeat runs on same frames cost zero API calls
- v0.4.0 structural modules (motion, shot_type, camera_motion, claude_brief) are NOT included in v0.5.0 pipeline — they will be re-merged in v0.6.0 alongside per-shot prompt generation

## v0.4.0
- Shot type classifier (Canny + saliency)
- Camera motion (Farneback + RANSAC homography)
- Prompt engine (5 model templates)
- Claude structured brief

## v0.3.0
- Lighting, composition, timeline, storyboard, prompt files

## v0.2.0
- Scene detection, motion analysis, timeline JSON

## v0.1.0
- Metadata, frame extraction, keyframe extraction, report scaffold
