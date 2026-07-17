#!/data/data/com.termux/files/usr/bin/bash
# VRET v0.5.0 — Termux bootstrap on Android 15
# Runs inside Termux (native or proot-distro Ubuntu)

set -e

echo "=========================================="
echo "  VRET v0.5.0 — Termux Bootstrap"
echo "=========================================="

echo "[1/5] pkg update"
pkg update -y

echo "[2/5] Installing system packages: python, ffmpeg, git, clang, pkg-config"
pkg install -y python ffmpeg git clang pkg-config libjpeg-turbo libpng

echo "[3/5] Upgrading pip"
python3 -m pip install --upgrade pip

echo "[4/5] Installing minimal Python deps"
python3 -m pip install -r requirements-termux.txt

echo "[5/5] Trying optional deps (safe to fail on Termux)"
python3 -m pip install scikit-learn || echo "  scikit-learn skipped (fallback to cv2.kmeans)"
python3 -m pip install librosa || echo "  librosa skipped (fallback to ffmpeg astats)"

echo ""
echo "=========================================="
echo "  Setup done. Next:"
echo "  1) Put your Gemini key at ~/.vret/gemini.key"
echo "     mkdir -p ~/.vret && nano ~/.vret/gemini.key"
echo "  2) Run:  python3 run.py /path/to/source.mp4"
echo "=========================================="
