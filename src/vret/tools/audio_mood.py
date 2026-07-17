"""Audio mood + music analysis.

Primary: librosa (if available) — tempo, RMS energy, spectral centroid.
Fallback: ffmpeg astats via subprocess — extracts loudness/RMS/silence.

Termux note: librosa can be flaky on ARM; if unavailable, ffmpeg fallback
still gives useful energy / silence / peak stats.
"""
import json
import subprocess
from pathlib import Path

try:
    import librosa
    import numpy as np
    LIBROSA_OK = True
except ImportError:
    LIBROSA_OK = False


def _mood_label(tempo, energy_norm, silence_ratio):
    if silence_ratio > 0.6:
        return "sparse_ambient"
    if tempo is None:
        tempo = 100
    if tempo < 70:
        base = "slow"
    elif tempo < 110:
        base = "moderate"
    elif tempo < 140:
        base = "upbeat"
    else:
        base = "fast_energetic"
    if energy_norm > 0.7:
        return f"{base}_intense"
    if energy_norm < 0.25:
        return f"{base}_soft"
    return base


def _ffmpeg_fallback(audio_path, logger):
    """Use ffmpeg to extract basic loudness stats."""
    try:
        cmd = [
            "ffmpeg", "-i", str(audio_path),
            "-af", "astats=metadata=1:reset=1,ametadata=print:file=-",
            "-f", "null", "-",
        ]
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
        text = r.stderr + "\n" + r.stdout
        # crude: find Overall RMS level
        rms_line = [ln for ln in text.splitlines() if "RMS level dB" in ln]
        peak_line = [ln for ln in text.splitlines() if "Peak level dB" in ln]
        rms = rms_line[-1].split(":")[-1].strip() if rms_line else None
        peak = peak_line[-1].split(":")[-1].strip() if peak_line else None
        return {"ffmpeg_rms_db": rms, "ffmpeg_peak_db": peak}
    except Exception as e:
        logger.warning(f"ffmpeg audio fallback failed: {e}")
        return {}


def run(video_path, cfg, out_dir, out_path, logger):
    logger.info("=== Stage: audio_mood ===")
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    audio_wav = out_dir / "audio.wav"

    # Extract audio (mono, 22.05kHz)
    sr = cfg["audio"]["sample_rate"]
    try:
        r = subprocess.run(
            ["ffmpeg", "-y", "-i", str(video_path),
             "-vn", "-acodec", "pcm_s16le",
             "-ar", str(sr), "-ac", "1",
             str(audio_wav)],
            capture_output=True, text=True, timeout=300,
        )
        if r.returncode != 0:
            logger.warning(f"audio extract failed: {r.stderr[-300:]}")
    except Exception as e:
        logger.error(f"audio extract error: {e}")
        return {"error": str(e)}

    result = {"audio_file": str(audio_wav)}

    if LIBROSA_OK and audio_wav.exists():
        try:
            y, sr_l = librosa.load(str(audio_wav), sr=sr, mono=True)
            duration = float(librosa.get_duration(y=y, sr=sr_l))
            tempo, beats = librosa.beat.beat_track(y=y, sr=sr_l)
            rms = librosa.feature.rms(y=y)[0]
            centroid = librosa.feature.spectral_centroid(y=y, sr=sr_l)[0]

            energy_mean = float(np.mean(rms))
            energy_max = float(np.max(rms))
            energy_norm = energy_mean / (energy_max + 1e-9)

            # Silence detection (rms below threshold)
            silence_mask = rms < (energy_max * 0.05)
            silence_ratio = float(silence_mask.sum()) / max(len(rms), 1)

            mood = _mood_label(float(tempo), energy_norm, silence_ratio)

            result.update({
                "backend": "librosa",
                "duration_sec": round(duration, 2),
                "tempo_bpm": round(float(tempo), 1),
                "beat_count": int(len(beats)),
                "energy_mean": round(energy_mean, 5),
                "energy_max": round(energy_max, 5),
                "energy_normalized": round(energy_norm, 3),
                "spectral_centroid_hz": round(float(np.mean(centroid)), 1),
                "silence_ratio": round(silence_ratio, 3),
                "mood_label": mood,
                "descriptor": (
                    f"~{int(tempo)} BPM, {mood} mood, "
                    f"{'brightly voiced' if float(np.mean(centroid)) > 2500 else 'warm/low'} tonal center"
                ),
            })
            logger.info(f"audio_mood: {result['tempo_bpm']} BPM, mood={mood}")
        except Exception as e:
            logger.warning(f"librosa analysis failed: {e} — falling back to ffmpeg")
            result["backend"] = "ffmpeg_fallback"
            result.update(_ffmpeg_fallback(audio_wav, logger))
    else:
        result["backend"] = "ffmpeg_fallback"
        result["note"] = "librosa not installed (or audio extract failed)"
        if audio_wav.exists():
            result.update(_ffmpeg_fallback(audio_wav, logger))

    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    Path(out_path).write_text(json.dumps(result, indent=2))
    return result
