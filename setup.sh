#!/usr/bin/env bash
set -e
sudo apt-get update
sudo apt-get install -y ffmpeg fonts-noto-core fonts-noto-extra
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
echo "Setup complete. Run: python app.py"
