# VRET v0.5.0 — Gemini Vision Edition

**Video Reverse Engineering Toolkit** — Ek command me kisi bhi video ka structural + semantic analysis + cinematic AI recreation prompt.

**Android 15 + Termux friendly.** Heavy local ML models nahi chahiye — semantic layer Gemini 2.0 Flash Vision API karta hai (free tier: 15 req/min, 1500/day).

---

## What's new in v0.5.0

Base v0.4.0 pipeline (metadata → frames → keyframes → scenes → color/motion/composition → timeline → storyboard) ke upar:

| Module | Type | Backend |
|---|---|---|
| `face_analysis.py` | ✨ NEW | Gemini 2.0 Flash Vision |
| `character_analysis.py` | ✨ NEW | Gemini 2.0 Flash Vision |
| `environment_analysis.py` | ✨ NEW | Gemini 2.0 Flash Vision |
| `color_grading.py` | ✨ NEW | Local K-means (no API) |
| `audio_mood.py` | ✨ NEW | librosa OR ffmpeg fallback |
| `master_prompt.py` | ✨ NEW | Gemini text merge |
| `ai/gemini_client.py` | ✨ NEW | requests-only, no SDK |
| `ai/cache.py` | ✨ NEW | SHA256 image hash → 0-cost repeats |
| `ai/budget.py` | ✨ NEW | Rate-limit + daily cap tracker |
| `ai/retry.py` | ✨ NEW | Exponential backoff on 429/5xx |

**Cost:** With Gemini Flash free tier and ~23-scene video ≈ **$0.00**.

---

## Quick Start (Termux on Android 15)

```bash
# 1. Extract zip
cd ~/storage/downloads
unzip video-recreator-v0.5.0.zip
cd vret_v050

# 2. Bootstrap Termux dependencies
bash scripts/bootstrap_termux.sh

# 3. Save your Gemini API key
mkdir -p ~/.vret
nano ~/.vret/gemini.key
# paste key → Ctrl+X → Y → Enter

# 4. Run
python3 run.py /path/to/source.mp4
```

## Quick Start (Ubuntu / proot Ubuntu)

```bash
unzip video-recreator-v0.5.0.zip
cd vret_v050
bash scripts/bootstrap_ubuntu.sh
mkdir -p ~/.vret && echo "YOUR_KEY_HERE" > ~/.vret/gemini.key
python3 run.py /path/to/source.mp4
```

---

## Command Options

```bash
python3 run.py <video> [options]

--output, -o        Output base directory (default: current dir)
--no-fresh          Resume mode — reuse existing frames if present
--skip-ai           Skip all Gemini Vision calls (offline mode)
--skip-audio        Skip audio_mood stage
--config <path>     Override defaults.json
--version           Show version
```

**Fresh run (default):** everything regenerated from scratch. Recommended for the first run.
**Resume run (`--no-fresh`):** reuses existing frames/keyframes (Gemini cache always active).

---

## Output structure

```
output/
├── metadata/
│   ├── source_metadata.json
│   ├── source_metadata_summary.json
│   └── audio.wav
├── frames/                       (1 fps sampled)
├── keyframes/                    (I-frame based)
├── analysis/
│   ├── scenes.json
│   ├── color_grading.json        (local)
│   ├── audio_mood.json           (local)
│   ├── face_analysis.json        (Gemini)
│   ├── character_analysis.json   (Gemini)
│   └── environment_analysis.json (Gemini)
├── storyboard/
│   └── storyboard.jpg
├── prompts/
│   ├── master_prompt.json        (Gemini merge)
│   └── master_prompt.md
├── reports/
│   ├── run_summary.json
│   └── run_report.md
├── cache/gemini/                 (SHA256-keyed response cache)
└── logs/
    └── vret.log
```

---

## API key setup

Gemini 2.0 Flash key is free at [https://aistudio.google.com/app/apikey](https://aistudio.google.com/app/apikey).

Save it here:

```bash
mkdir -p ~/.vret
echo "AIzaSy...your_key_here..." > ~/.vret/gemini.key
chmod 600 ~/.vret/gemini.key
```

OR set as env var:

```bash
export GEMINI_API_KEY="AIzaSy...your_key_here..."
```

Path in `~/.vret/gemini.key` takes priority over env var.

---

## Free-tier limits (Gemini 2.0 Flash)

| Metric | Limit |
|---|---|
| Requests per minute | 15 |
| Requests per day | 1500 |
| Tokens per minute | 1,000,000 |
| Cost | $0 |

VRET's `BudgetTracker` waits automatically when rate limit is hit.

---

## Termux-specific notes

- **librosa** installation can be flaky on Termux ARM. VRET automatically falls back to `ffmpeg astats`, so audio analysis still runs.
- **scikit-learn** — same: VRET falls back to `cv2.kmeans`.
- **opencv-python** vs **opencv-python-headless** — headless is recommended on Termux (no GUI stack). The bootstrap script uses headless.
- **PyTorch / MediaPipe / MiDaS** — deliberately NOT used, because they don't reliably build on Termux ARM.

---

## Honest limitations

- Gemini Vision responses may occasionally return non-JSON on complex frames; VRET catches and stores `{"_error": "invalid_json", "_text": "..."}` in cache. Re-run to retry (cache invalidates on error).
- Free tier cap: 1500 calls/day. A 100-scene video = 3 stages × 100 = 300 calls (well under cap).
- Character *consistency* across scenes is not yet enforced — v0.6.0 will add face-embedding based consistency scoring.
- Audio mood via `ffmpeg astats` fallback only gives loudness/peak — no tempo. Install librosa for full analysis.

---

## Versioning roadmap

| Version | Focus |
|---|---|
| v0.4.0 | Structural analysis (motion, shot type, camera motion) |
| **v0.5.0** ← current | **Semantic analysis via Gemini Vision** |
| v0.6.0 (planned) | Face-embedding consistency, per-shot prompts, model-specific outputs (veo3.md, kling.md, runway.md) |
| v0.7.0 (planned) | Video generation orchestration (auto-submit prompts to Veo/Kling APIs) |

---

## License

MIT — see LICENSE.
