# chromaglyph

Turn local videos, GIFs, and web/Pinterest links into high-detail colored ASCII-art MP4 videos — with vertical Reels/Shorts modes, 1080p–4K presets, micro-glyph detail, and hardware-accelerated streaming encoding.

## Features

- **Local files & URLs**: Convert `.mp4`/`.gif` files or paste web/Pinterest video links (including Pinterest carousel pins via `yt-dlp` + fallback extractor).
- **Auto-named outputs**: Saves clips into `ASCII Clips/` using the original file name or fetched link title.
- **Vertical & Widescreen modes**:
  - `fit` — full picture centered on black bars
  - `blur` — full picture centered over a darkened blurred background
  - `crop` — 9:16 vertical crop with optional `--crop-x` offset
  - Widescreen (`16:9`) default when `--tall` is omitted
- **Cinematic Dream Glow & Beat-Reactive Pulse (enabled on all resolutions)**: Soft Pro-Mist halation bloom around bright ASCII characters, a fluid diagonal glossy light sweep across the code, and subtle **audio-reactive beat pulsing** when the video has music/audio (disable via `--no-glow` on CLI).
- **Edge-Aware Silhouette Pop, OLED Vignette & CRT Micro-Scanlines**: Enhances object outlines so subjects read clearly even in `Bold Code`, adds a gentle OLED corner vignette, and applies a faint monitor scanline texture directly on glyph strokes.
- **Auto Color Grading (enabled on all export options)**: Adaptive white balance, percentile contrast stretch, filmic S-curve, and smart vibrance (protects saturated highlights while lifting muted tones; disable via `--no-autograde` on CLI).
- **Resolution / Export presets (`--quality`)**:
  - `reels` (`1080x1920`, default — Instagram Reels optimized: `High@L4.1`, `BT.709` color space, AAC 192k, `+faststart`, sharp edges capped ~10–12 Mbps so 24s clips stay ~20–35 MB instead of getting crushed by IG)
  - `1080p`, `1440p`, `2160p` (4K) — higher bitrate local archives with full `BT.709` color metadata and auto color grading
- **ASCII size presets (`--detail`)** *(scales cleanly with `--quality` so 4K stays bold & sharp instead of shrinking characters)*:
  - `xl` (`14x24` base — giant unmistakable code)
  - `large` (`12x20` base, default — bold coded look with crisp spacing)
  - `normal` (`10x18` base — medium-large coded letters)
  - `high` (`8x14` base — smaller ASCII letters)
  - `fine` (`6x10` base — high detail, small letters)
- **Code style presets (`--style`)**: `color` (vibrant source colors, default), `matrix`, `cyan`, `amber`, `mono`, plus dual-tone cinema grades `teal_orange` and `ice_violet`.
- **Fast streaming pipeline**: Pipes decoded frames directly between `ffmpeg` and Python (`numpy`/`Pillow`) without temporary PNG disk I/O, and auto-detects `h264_qsv` (Intel QuickSync) or `h264_mf` before falling back to `libx264`.

---

## What You Need Before Starting

| Requirement | Purpose |
|---|---|
| **Python 3.10+** | Runs `ascii_video.py` and `run_menu.py` |
| **FFmpeg & FFprobe** | Decodes input videos/GIFs and encodes the final MP4 |
| **Python packages (`requirements.txt`)** | `numpy` (frame math), `pillow` (glyphs & resizing), `yt-dlp` (downloading video URLs) |
| **Git** *(optional)* | For cloning the repository (`Download ZIP` works without Git) |
| **Monospace `.ttf` font** | Built into Windows & macOS (`Consolas`, `Menlo`); on Linux install `fonts-dejavu-core` |

---

## Quick Copy & Paste Setup

Use the copy button on the top-right of each block to set everything up in seconds.

### Windows (PowerShell)

**1. Install Python, FFmpeg, and Git** *(skip any you already have, then open a new PowerShell window)*:
```powershell
winget install --id Python.Python.3.13 -e --accept-source-agreements --accept-package-agreements
winget install --id Gyan.FFmpeg -e --accept-source-agreements --accept-package-agreements
winget install --id Git.Git -e --accept-source-agreements --accept-package-agreements
```

**2. Download, install dependencies, and launch** *(paste in the new PowerShell window)*:
```powershell
git clone https://github.com/ac3937989-pixel/chromaglyph.git
cd chromaglyph
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe run_menu.py
```

**Run again later:**
```powershell
cd chromaglyph
.\.venv\Scripts\python.exe run_menu.py
```

### macOS (Terminal)

```bash
brew install python ffmpeg git
git clone https://github.com/ac3937989-pixel/chromaglyph.git && cd chromaglyph
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python run_menu.py
```

**Run again later:**
```bash
cd chromaglyph && source .venv/bin/activate && python run_menu.py
```

### Linux — Ubuntu / Debian (Terminal)

```bash
sudo apt update && sudo apt install -y python3 python3-pip python3-venv ffmpeg fonts-dejavu-core git
git clone https://github.com/ac3937989-pixel/chromaglyph.git && cd chromaglyph
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python run_menu.py
```

**Run again later:**
```bash
cd chromaglyph && source .venv/bin/activate && python run_menu.py
```

---

## Step-by-Step Setup Guide (Detailed)

### Step 1: Install Python (3.10 or newer)

- **Windows**:
  1. Download the installer from [python.org/downloads](https://www.python.org/downloads/).
  2. Run the installer and **check the box `"Add python.exe to PATH"`** at the bottom before clicking **Install Now**.
- **macOS**:
  ```bash
  brew install python
  ```
  *(Or download the macOS installer from [python.org/downloads](https://www.python.org/downloads/).)*
- **Linux (Ubuntu/Debian)**:
  ```bash
  sudo apt update && sudo apt install -y python3 python3-pip python3-venv
  ```

Verify Python works (open a **new** terminal and run):
```bash
python --version
```
*(On macOS/Linux, use `python3 --version` if `python` isn't aliased.)*

---

### Step 2: Install FFmpeg (and FFprobe)

`chromaglyph` needs both `ffmpeg` and `ffprobe` to read videos and encode MP4s.

- **Windows (Option A — recommended, automatic PATH)**:
  ```powershell
  winget install Gyan.FFmpeg
  ```
  Close your terminal and open a new one after it finishes.
- **Windows (Option B — manual ZIP)**:
  1. Download `ffmpeg-release-essentials.zip` from [gyan.dev/ffmpeg/builds](https://www.gyan.dev/ffmpeg/builds/).
  2. Extract it into `C:\Users\<YourUsername>\ffmpeg\` (so `ffmpeg.exe` is at `C:\Users\<YourUsername>\ffmpeg\ffmpeg-...\bin\ffmpeg.exe`). `ascii_video.py` searches there automatically even if it's not on `PATH`.
- **macOS**:
  ```bash
  brew install ffmpeg
  ```
- **Linux (Ubuntu/Debian)**:
  ```bash
  sudo apt update && sudo apt install -y ffmpeg fonts-dejavu-core
  ```

Verify FFmpeg works:
```bash
ffmpeg -version
ffprobe -version
```

---

### Step 3: Download `chromaglyph`

- **With Git**:
  ```bash
  git clone https://github.com/ac3937989-pixel/chromaglyph.git
  cd chromaglyph
  ```
- **Without Git**:
  1. Click the green **`<> Code`** button at the top of the GitHub page → **Download ZIP**.
  2. Extract the ZIP folder and open a terminal inside the extracted `chromaglyph` folder.

---

### Step 4: Set Up a Python Environment & Install Dependencies

Creating a virtual environment (`.venv`) keeps packages isolated from the rest of your system.

- **Windows (PowerShell)**:
  ```powershell
  python -m venv .venv
  .\.venv\Scripts\python.exe -m pip install -r requirements.txt
  ```
  *(Using `.\.venv\Scripts\python.exe` avoids PowerShell execution-policy errors. Or in Command Prompt run `.\.venv\Scripts\activate.bat` then `pip install -r requirements.txt`.)*
- **macOS / Linux**:
  ```bash
  python3 -m venv .venv
  source .venv/bin/activate
  pip install -r requirements.txt
  ```

Verify the packages installed:
```bash
python -c "import numpy, PIL, yt_dlp; print('Ready!')"
```
You should see `Ready!`.

---

### Step 5: Run Your First Video

#### Option A — Interactive Python Menu (Windows / macOS / Linux)
```bash
python run_menu.py
```
Follow the prompts:
1. Pick a framing mode (`1` Fit, `2` Blur, `3` Crop, `4` Custom).
2. Paste a local file path (e.g. `myvideo.mp4`) **or** a video/Pinterest link.
3. Choose export quality (`1` Instagram Reels [recommended], `2` 1080p High Bitrate, `3` 1440p, `4` 2160p / 4K).
4. Choose ASCII size (`1` Extra Bold `14x24`, `2` Bold Code `12x20` [recommended], `3` Classic `10x18`, `4` Dense `8x14`, `5` Fine `6x10`).
5. Choose Code style (`1` Colored Code, `2` Matrix Green, `3` Cyber Cyan, `4` Retro Amber, `5` White Terminal, `6` Teal & Orange, `7` Ice & Violet).

#### Option B — Windows Batch Menu
Double-click `menu.bat` (if using `.venv`, activate `.venv` in a terminal first and run `menu.bat` from there, or install `requirements.txt` globally).

#### Option C — Command Line
```bash
python ascii_video.py INPUT OUTPUT [--tall] [--tall-mode MODE] [--quality PRESET] [--detail PRESET] [--style STYLE] [--crop-x PIXELS] [--fps 30] [--font PATH]
```

Examples:
```bash
# Instagram Reels-ready Vertical Fit mode (1080p, BT.709, Bold 12x20), saved into "ASCII Clips/"
python ascii_video.py input.mp4 "ASCII Clips" --tall --tall-mode fit --quality reels --detail large

# Matrix Green terminal code style in 4K Blur mode
python ascii_video.py "https://pin.it/example" "ASCII Clips" --tall --tall-mode blur --quality 2160p --style matrix

# Widescreen 1080p to an explicit output file
python ascii_video.py input.mp4 output-wide.mp4
```

---

### Step 6: Find Your Saved Videos

- Using `run_menu.py` or `menu.bat`: clips are saved inside the **`ASCII Clips/`** folder next to the script, named after the original file or fetched URL title (e.g. `ASCII Clips/My Video-fit.mp4`).
- Using the CLI with a folder as `OUTPUT`: saves `<title>-<mode>.mp4` inside that folder.
- Using the CLI with a `.mp4` path as `OUTPUT`: saves to that exact file path.

---

## Updating to the Latest Version

Your saved videos in `ASCII Clips/` are preserved when updating.

### Option 1 — Built-in Updater (Easiest, works for both Git & ZIP installs)
Open `run_menu.py` (or `menu.bat`) and pick **`6) Update from GitHub`**, or run:
```bash
python run_menu.py --update
```

### Option 2 — Copy & Paste Terminal Commands

- **Windows (PowerShell):**
  ```powershell
  cd chromaglyph
  git pull
  .\.venv\Scripts\python.exe -m pip install -r requirements.txt --upgrade
  ```
- **macOS / Linux:**
  ```bash
  cd chromaglyph && git pull && source .venv/bin/activate && pip install -r requirements.txt --upgrade
  ```

---

## Troubleshooting

- **`ffmpeg not found`**: Close and reopen your terminal after installing `ffmpeg`, then verify `ffmpeg -version` runs without errors.
- **`No module named 'numpy'` / `'PIL'` / `'yt_dlp'`**: Make sure your `.venv` is activated (or run `python -m pip install -r requirements.txt`).
- **`warning: no monospace font found`**: Pass a `.ttf` monospace font with `--font /path/to/font.ttf`, or install `fonts-dejavu-core` on Linux.
- **Pinterest static image pins**: Only video/GIF pins (including carousel video pins) can be rendered to MP4; image-only pins will stop with `no video found on this Pinterest pin`.
