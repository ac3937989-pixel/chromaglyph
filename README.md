# chromaglyph

Turn local videos, GIFs, and web/Pinterest links into high-detail colored ASCII-art MP4 videos — with vertical Reels/Shorts modes, 1080p–4K presets, micro-glyph detail, and hardware-accelerated streaming encoding.

## Features

- **Local files & URLs**: Convert `.mp4`/`.gif` files or paste web/Pinterest video links (including Pinterest carousel pins via `yt-dlp` + fallback extractor).
- **Auto-named outputs**: Saves clips into `ASCII Clips/` using the original file name or fetched link title.
- **Vertical & Widescreen modes**:
  - `stack` — full picture on top + zoomed center view below (`9:16`)
  - `fit` — full picture centered on black bars
  - `blur` — full picture centered over a darkened blurred background
  - `crop` — 9:16 vertical crop with optional `--crop-x` offset
  - Widescreen (`16:9`) default when `--tall` is omitted
- **Resolution presets (`--quality`)**: `1080p`, `1440p`, `2160p` (4K).
- **Detail / pixel density presets (`--detail`)**:
  - `normal` (`8x14` cells)
  - `high` (`6x10` cells)
  - `ultra` (`4x7` cells)
  - `micro` (`3x5` cells, default — preserves fine details)
- **Fast streaming pipeline**: Pipes decoded frames directly between `ffmpeg` and Python (`numpy`/`Pillow`) without temporary PNG disk I/O, and auto-detects `h264_qsv` (Intel QuickSync) or `h264_mf` before falling back to `libx264`.

---

## Setup Guide

### 1. Get the Code

Using Git:
```bash
git clone https://github.com/ac3937989-pixel/chromaglyph.git
cd chromaglyph
```
*(Or click **Code → Download ZIP** on GitHub and extract the folder.)*

### 2. Install Python & Dependencies

Requires **Python 3.10+**.

- **Windows**: Download from [python.org](https://www.python.org/downloads/) and check **"Add python.exe to PATH"** during installation.
- **macOS**: `brew install python` (or install from python.org).
- **Linux (Ubuntu/Debian)**: `sudo apt update && sudo apt install -y python3 python3-pip`

Install the required Python packages inside the project folder:
```bash
pip install -r requirements.txt
```
*(Optional: create a virtual environment first with `python -m venv .venv` and activate it before running `pip install -r requirements.txt`.)*

### 3. Install `ffmpeg`

`ffmpeg` (and `ffprobe`) are required for decoding and encoding video.

- **Windows (easiest via winget)**:
  ```powershell
  winget install Gyan.FFmpeg
  ```
  Close and reopen your terminal afterward so `PATH` updates.  
  *(Alternative: download the `ffmpeg-*-essentials_build.zip` from [gyan.dev](https://www.gyan.dev/ffmpeg/builds/) and extract it into `C:\Users\<YourName>\ffmpeg\` — `ascii_video.py` checks there automatically even if it isn't on `PATH`.)*
- **macOS**:
  ```bash
  brew install ffmpeg
  ```
- **Linux (Ubuntu/Debian)**:
  ```bash
  sudo apt update && sudo apt install -y ffmpeg fonts-dejavu-core
  ```

Verify `ffmpeg` works:
```bash
ffmpeg -version
```

---

## Usage

### Interactive Menus

**Cross-platform Python menu** (recommended — includes Mode, Resolution, and Detail menus):
```bash
python run_menu.py
```

**Windows batch menu** (double-click `menu.bat` or run from terminal):
```bat
menu.bat
```

### Command Line

```bash
python ascii_video.py INPUT OUTPUT [--tall] [--tall-mode MODE] [--quality PRESET] [--detail PRESET] [--crop-x PIXELS] [--fps 30] [--font PATH]
```

Examples:
```bash
# Vertical Fit mode in 1080p with micro detail, auto-named into "ASCII Clips/"
python ascii_video.py input.mp4 "ASCII Clips" --tall --tall-mode fit --quality 1080p --detail micro

# Pinterest / video URL in Stack mode at 4K
python ascii_video.py "https://pin.it/example" "ASCII Clips" --tall --tall-mode stack --quality 2160p

# Widescreen 1080p to an explicit output file
python ascii_video.py input.mp4 output-wide.mp4
```

### Where Outputs Are Saved

- Using `run_menu.py` or `menu.bat`: clips are saved inside `ASCII Clips/` next to the script, named after the original file or fetched URL title (e.g. `ASCII Clips/My Video-fit.mp4`).
- Using the CLI with a folder as `OUTPUT`: saves `<title>-<mode>.mp4` inside that folder.
- Using the CLI with a `.mp4` path as `OUTPUT`: saves to that exact file path.

---

## Troubleshooting

- **`ffmpeg not found`**: Restart your terminal after installing `ffmpeg`, or check `ffmpeg -version` works on your `PATH`.
- **`No module named 'numpy'` (or `'PIL'` / `'yt_dlp'`)**: Re-run `pip install -r requirements.txt` using the same `python` command you use to run the scripts (`python -m pip install -r requirements.txt`).
- **`warning: no monospace font found`**: Pass a `.ttf` monospace font explicitly with `--font /path/to/font.ttf` (on Linux, installing `fonts-dejavu-core` fixes this).
- **Pinterest static image pins**: Only video/GIF pins (including carousel video pins) can be converted to MP4; image-only pins will exit with `no video found on this Pinterest pin`.
