"""
Downloads the Vosk English model used by auto_WiW.

Two options:
  vosk-model-en-us-0.22        ~1.8 GB  — best accuracy (default)
  vosk-model-small-en-us-0.15  ~40 MB   — fast, lower accuracy

Usage:
    python setup_model.py           # downloads the full model
    python setup_model.py --small   # downloads the small model
"""

import os
import sys
import urllib.request
import zipfile

MODELS_DIR = "models"

FULL_MODEL = {
    "name": "vosk-model-en-us-0.22",
    "url": "https://alphacephei.com/vosk/models/vosk-model-en-us-0.22.zip",
    "size": "1.8 GB",
}

SMALL_MODEL = {
    "name": "vosk-model-small-en-us-0.15",
    "url": "https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip",
    "size": "~40 MB",
}


def _progress(count, block_size, total_size):
    if total_size <= 0:
        print(f"\r  Downloaded {count * block_size // (1024*1024)} MB...", end="", flush=True)
        return
    pct = min(int(count * block_size * 100 / total_size), 100)
    downloaded_mb = min(count * block_size, total_size) // (1024 * 1024)
    total_mb = total_size // (1024 * 1024)
    bar = "#" * (pct // 5) + "-" * (20 - pct // 5)
    print(f"\r  [{bar}] {pct:3d}%  {downloaded_mb}/{total_mb} MB", end="", flush=True)


def download_model(model: dict):
    os.makedirs(MODELS_DIR, exist_ok=True)
    dest_dir = os.path.join(MODELS_DIR, model["name"])

    if os.path.exists(dest_dir):
        print(f"Model already present at {dest_dir} — nothing to do.")
        return

    zip_path = os.path.join(MODELS_DIR, model["name"] + ".zip")
    print(f"Downloading {model['name']} ({model['size']})...")

    try:
        urllib.request.urlretrieve(model["url"], zip_path, _progress)
    except Exception as e:
        print(f"\nDownload failed: {e}")
        if os.path.exists(zip_path):
            os.remove(zip_path)
        sys.exit(1)

    print(f"\nExtracting to {MODELS_DIR}/...")
    with zipfile.ZipFile(zip_path, "r") as zf:
        zf.extractall(MODELS_DIR)

    os.remove(zip_path)
    print(f"Done. Model ready at: {dest_dir}")
    print(f"\nSet VOSK_MODEL_PATH={dest_dir} in .env if you used --small.")


if __name__ == "__main__":
    use_small = "--small" in sys.argv
    download_model(SMALL_MODEL if use_small else FULL_MODEL)
