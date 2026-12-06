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

## Requirements

- Python 3.10+
- `ffmpeg` (on `PATH`, or in `~/ffmpeg/*/bin/`)
- Python packages:
  ```bash
  pip install -r requirements.txt
  ```

## Usage

### Interactive Menus

Python menu (includes mode, resolution, and detail selectors):
```bash
python run_menu.py
```

Windows batch menu:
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
