#!/usr/bin/env bash
# VRET v0.5.0 — Ubuntu / proot-distro Ubuntu bootstrap
set -e
echo "[1/3] apt install ffmpeg + python"
sudo apt update
sudo apt install -y ffmpeg python3 python3-pip python3-venv

echo "[2/3] pip install"
python3 -m pip install --upgrade pip
python3 -m pip install -r requirements.txt

echo "[3/3] Done. Put Gemini key at ~/.vret/gemini.key then run:"
echo "     python3 run.py /path/to/source.mp4"
