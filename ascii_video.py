"""Turn any video, GIF, or video URL (e.g. Pinterest) into a colored ASCII-art video.

Usage:
  python ascii_video.py INPUT OUTPUT [--tall] [--tall-mode MODE] [--crop-x PIXELS]

INPUT         local video/GIF path, or a video URL (Pinterest, etc.)
OUTPUT        output .mp4 file path, or a destination folder (auto-names from source/URL title)
--tall        makes a 1080x1920 vertical video for Instagram Reels / TikTok / Shorts
--tall-mode   how the picture fills the vertical frame:
                crop   cut out a vertical slice (default) - sharp, but the sides are lost
                fit    keep the whole picture, centered, with plain dark fill above and below
                blur   keep the whole picture over a blurred, zoomed copy of itself
--crop-x      left edge (in source pixels) of the vertical crop; default is centered
--font        path to a monospace .ttf font, if no system monospace is found
Example:
  python ascii_video.py goku.mp4 goku-ascii-reel.mp4 --tall --tall-mode fit

Needs: ffmpeg, and `pip install numpy pillow yt-dlp`.
"""
import argparse, glob, html, importlib.util, json, math, os, re, shutil, subprocess, sys, tempfile, urllib.request
from collections import deque
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

CHARS = " .'`^,:;Il!i><~+_-?][}{1)(|/tfjrxnuvczXYUJCLQ0OZmwqpdbkhao*#MW&8%B@$"
CW, CH = 8, 14  # default character cell size in output pixels
WIDE_W, WIDE_H = 1920, 1080
TALL_W, TALL_H = 1080, 1920
QUALITY_PRESETS = {
    "reels": (1920, 1080, 1080, 1920, 1.0),
    "1080p": (1920, 1080, 1080, 1920, 1.0),
    "1440p": (2560, 1440, 1440, 2560, 4 / 3),
    "2160p": (3840, 2160, 2160, 3840, 2.0),
}
DETAIL_PRESETS = {
    "xl": (14, 24, 20),
    "large": (12, 20, 17),
    "normal": (10, 18, 15),
    "high": (8, 14, 13),
    "fine": (6, 10, 10),
}
STYLE_TINTS = {
    "color": None,
    "matrix": (0.15, 1.0, 0.42),
    "cyan": (0.15, 0.90, 1.0),
    "amber": (1.0, 0.72, 0.15),
    "mono": (0.95, 0.95, 0.95),
    "teal_orange": ((0.06, 0.72, 0.80), (1.0, 0.56, 0.16)),
    "ice_violet": ((0.55, 0.18, 0.95), (0.45, 0.92, 1.0)),
}


FONT_CANDIDATES = [
    # Linux
    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
    "/usr/share/fonts/TTF/DejaVuSansMono-Bold.ttf",
    "/usr/share/fonts/dejavu/DejaVuSansMono-Bold.ttf",
    "~/.local/share/fonts/DejaVuSansMono-Bold.ttf",
    "~/.fonts/DejaVuSansMono-Bold.ttf",
    # macOS
    "/System/Library/Fonts/Menlo.ttc",
    "/System/Library/Fonts/Supplementals/Andale Mono.ttf",
    "/System/Library/Fonts/Supplementals/Courier New Bold.ttf",
    "/Library/Fonts/Arial Mono.ttf",
    "/opt/homebrew/opt/dejavu/libexec/DejaVuSansMono-Bold.ttf",
    "/usr/local/opt/dejavu/libexec/DejaVuSansMono-Bold.ttf",
    # Windows
    "C:/Windows/Fonts/consolab.ttf",
    "C:/Windows/Fonts/consola.ttf",
    "C:/Windows/Fonts/courb.ttf",
    "C:/Windows/Fonts/cour.ttf",
    "C:/Windows/Fonts/lucon.ttf",
]


def load_font(path=None, size=13):
    """Pick a monospace font: --font first, then a system monospace, then Pillow's default."""
    for p in ([path] if path else []) + FONT_CANDIDATES:
        p = os.path.expanduser(p)
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except OSError:
                continue
    print("warning: no monospace font found, using Pillow's default - pass --font /path/to/font.ttf",
          file=sys.stderr)
    try:
        return ImageFont.load_default(size=size)
    except TypeError:  # Pillow older than 10.1 has no size argument
        return ImageFont.load_default()


def glyphs(font_path=None, cw=CW, ch=CH, font_size=13, scanlines=True):
    font = load_font(font_path, size=font_size)
    g = np.zeros((len(CHARS), ch, cw), np.float32)
    for i, c in enumerate(CHARS):
        im = Image.new("L", (cw, ch))
        ImageDraw.Draw(im).text((0, 0), c, font=font, fill=255)
        g[i] = np.asarray(im) / 255
    peak = g.max()
    if peak > 0:
        g /= peak
    if scanlines and ch >= 6:
        g[:, 1::2, :] *= 0.90  # subtle CRT micro-scanline texture
    return g


def auto_grade_frame(a):
    """Apply adaptive auto color grading: gentle white balance, levels, S-curve, and smart vibrance."""
    ch_mean = a.mean(axis=(0, 1))
    gray_mean = ch_mean.mean()
    if gray_mean > 5.0:
        wb_gain = np.clip(gray_mean / np.maximum(ch_mean, 1.0), 0.85, 1.18)
        a = a * (0.70 + 0.30 * wb_gain)

    gray = 0.299 * a[..., 0] + 0.587 * a[..., 1] + 0.114 * a[..., 2]
    lo, hi = np.percentile(gray, (2, 98))
    if hi - lo > 12.0:
        stretched = np.clip((a - lo) * (242.0 / (hi - lo)) + 6.0, 0, 255)
        a = 0.65 * np.clip(a, 0, 255) + 0.35 * stretched

    x = np.clip(a / 255.0, 0.0, 1.0)
    scurve = x * x * (3.0 - 2.0 * x)
    a = (0.72 * x + 0.28 * scurve) * 255.0

    gray = 0.299 * a[..., 0] + 0.587 * a[..., 1] + 0.114 * a[..., 2]
    mx = a.max(axis=-1)
    mn = a.min(axis=-1)
    sat_ratio = (mx - mn) / np.maximum(mx, 1e-5)
    vib = (1.35 + 0.65 * (1.0 - sat_ratio))[..., None]
    graded = np.clip(gray[..., None] + (a - gray[..., None]) * vib, 0, 255)
    return graded


def dream_glow(frame, pulse=0.0):
    """Add soft cinematic Pro-Mist halation bloom around bright ASCII glyphs."""
    h, w, _ = frame.shape
    bw, bh = max(1, w // 6), max(1, h // 6)
    gain = 0.92 + 0.38 * pulse
    lut = [max(0, min(255, int((v - 40) * gain))) for v in range(256)] * 3
    base_im = Image.fromarray(frame)
    hi = base_im.resize((bw, bh), Image.BILINEAR).point(lut)
    glow = hi.filter(ImageFilter.GaussianBlur(5.5)).resize((w, h), Image.BILINEAR)
    return np.asarray(ImageChops.screen(base_im, glow))


def extract_audio_energy(ffmpeg_path, src_path, fps):
    """Return normalized [0..1] smoothed per-frame audio beat envelope, or [] if silent/no audio."""
    res = subprocess.run(
        [ffmpeg_path, "-v", "error", "-i", src_path, "-vn", "-ac", "1", "-ar", "8000", "-f", "s16le", "-"],
        capture_output=True,
    )
    if res.returncode != 0 or len(res.stdout) < 16:
        return []
    samples = np.frombuffer(res.stdout, dtype=np.int16).astype(np.float32) / 32768.0
    spf = max(1, round(8000 / fps))
    n = len(samples) // spf
    if n == 0:
        return []
    rms = np.sqrt((samples[: n * spf].reshape(n, spf) ** 2).mean(axis=1))
    ref = float(np.percentile(rms, 95))
    if ref <= 1e-4:
        return []
    norm = np.clip(rms / ref, 0.0, 1.0)
    env = np.empty(n, dtype=np.float32)
    cur = 0.0
    for i, val in enumerate(norm):
        rate = 0.45 if val > cur else 0.20
        cur += (float(val) - cur) * rate
        env[i] = cur
    return env.tolist()


def render(img, W, H, G, tint=None, autograde=True, t=None, pulse=0.0):
    """Draw a PIL frame as colored (or tinted terminal) ASCII and return it as a numpy array."""
    _, ch, cw = G.shape
    cols, rows = W // cw, H // ch
    if cols == 0 or rows == 0:
        raise ValueError(f"target size {W}x{H} is smaller than one character cell ({cw}x{ch})")
    a = np.asarray(img.convert("RGB").resize((cols, rows), Image.LANCZOS)).astype(np.float32)
    if autograde:
        a = auto_grade_frame(a)
    gray = 0.299 * a[..., 0] + 0.587 * a[..., 1] + 0.114 * a[..., 2]
    lum = gray / 255

    # Edge-aware silhouette boost so contours stay sharp even in Bold 12x20
    gx = np.abs(np.diff(gray, axis=1, prepend=gray[:, :1]))
    gy = np.abs(np.diff(gray, axis=0, prepend=gray[:1, :]))
    edge = np.clip((gx + gy) / 140.0, 0.0, 1.0)
    lum_sharp = np.clip(lum + edge * 0.18 * (0.25 + 0.75 * lum), 0.0, 1.0)

    idx = np.clip((lum_sharp ** 0.8 * (len(CHARS) - 1)).astype(int), 0, len(CHARS) - 1)
    idx[gray < 14] = 0  # keep near-blacks pure #000000 to prevent dusty compression haze
    mask = G[idx].transpose(0, 2, 1, 3).reshape(rows * ch, cols * cw)

    if tint is not None and isinstance(tint[0], tuple):
        dark, bright = np.array(tint[0], np.float32), np.array(tint[1], np.float32)
        grad = np.clip(lum_sharp[..., None], 0.0, 1.0)
        palette = dark * (1.0 - grad) + bright * grad
        cell_rgb = np.clip(gray[..., None] * 1.60, 0, 255) * palette
    elif tint is not None:
        cell_rgb = np.clip(gray[..., None] * 1.65, 0, 255) * np.array(tint, np.float32)
    elif autograde:
        cell_rgb = np.clip(a * 1.40, 0, 255)
    else:
        sat = np.clip(gray[..., None] + (a - gray[..., None]) * 1.75, 0, 255)
        cell_rgb = np.clip(sat * 1.50, 0, 255)

    # Subtle edge pop + OLED radial vignette
    yy, xx = np.mgrid[0:rows, 0:cols].astype(np.float32)
    nx = (xx / max(1, cols - 1)) * 2.0 - 1.0 if cols > 1 else xx * 0.0
    ny = (yy / max(1, rows - 1)) * 2.0 - 1.0 if rows > 1 else yy * 0.0
    vig = 1.0 - 0.22 * np.power(np.clip((nx * nx + ny * ny) * 0.5, 0.0, 1.0), 1.2)
    cell_rgb = cell_rgb * (1.0 + edge[..., None] * 0.18) * vig[..., None]

    if t is not None:
        coord = (xx / max(1, cols)) * 0.85 + (yy / max(1, rows)) * 0.55
        wave = np.power(0.5 + 0.5 * np.cos((coord - t * 0.35) * math.pi * 2.0), 5.0)[..., None]
        lit = np.clip(lum, 0.0, 1.0)[..., None]
        sheen_gain = 0.30 + 0.32 * pulse
        cell_rgb = cell_rgb * (1.0 + wave * sheen_gain + pulse * 0.14) + wave * lit * (30.0 + 20.0 * pulse)

    cell_rgb = np.clip(cell_rgb, 0, 255)
    color = np.repeat(np.repeat(cell_rgb, ch, 0), cw, 1)
    out = np.zeros((H, W, 3), np.uint8)
    out[: rows * ch, : cols * cw] = (color * mask[..., None]).astype(np.uint8)
    return out


def compose_tall(src, mode, G, tall_w=TALL_W, tall_h=TALL_H, tint=None, autograde=True, t=None, pulse=0.0):
    """Render and place ASCII views of src inside the vertical canvas."""
    _, ch, cw = G.shape
    if mode == "blur":
        bg_w, bg_h = max(1, tall_w // 4), max(1, tall_h // 4)
        bg_scale = max(bg_w / src.width, bg_h / src.height)
        cover_w = max(bg_w, int(src.width * bg_scale) + 1)
        cover_h = max(bg_h, int(src.height * bg_scale) + 1)
        cover = src.resize((cover_w, cover_h), Image.BILINEAR)
        left = (cover.width - bg_w) // 2
        top = (cover.height - bg_h) // 2
        bg = cover.crop((left, top, left + bg_w, top + bg_h)).filter(ImageFilter.GaussianBlur(7.5))
        canvas = bg.point(lambda v: int(v * 0.55)).resize((tall_w, tall_h), Image.BILINEAR)
    else:
        canvas = Image.new("RGB", (tall_w, tall_h), (0, 0, 0))

    fit_scale = min(tall_w / src.width, tall_h / src.height)
    fit_w = max(cw, round(src.width * fit_scale))
    fit_h = max(ch, round(src.height * fit_scale))
    fg = render(src, fit_w, fit_h, G, tint, autograde, t, pulse)
    canvas.paste(Image.fromarray(fg), ((tall_w - fit_w) // 2, (tall_h - fit_h) // 2))
    return np.asarray(canvas)


def find_ffmpeg():
    """Locate ffmpeg on PATH or in common local install folders."""
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    patterns = [
        os.path.expanduser("~/ffmpeg/*/bin/ffmpeg.exe"),
        os.path.expanduser("~/ffmpeg/bin/ffmpeg.exe"),
        "C:/ffmpeg/bin/ffmpeg.exe",
    ]
    for pat in patterns:
        matches = sorted(glob.glob(pat))
        if matches:
            return matches[-1]
    raise FileNotFoundError("ffmpeg not found on PATH or in ~/ffmpeg")


RESERVED_WIN_NAMES = {
    "CON", "PRN", "AUX", "NUL",
    *(f"COM{i}" for i in range(1, 10)),
    *(f"LPT{i}" for i in range(1, 10)),
}


def safe_filename(name, fallback="video"):
    """Sanitize a video title for use as a Windows filename stem."""
    cleaned = re.sub(r'[\\/:*?"<>|\r\n\t]+', " ", (name or "")).strip(" .")
    cleaned = re.sub(r"\s+", " ", cleaned)[:120].strip(" .")
    if not cleaned or cleaned.upper() in RESERVED_WIN_NAMES:
        return fallback
    return cleaned


def resolve_output_path(output_arg, title, tall, tall_mode):
    """Return final .mp4 path, auto-naming inside output_arg when it is a directory."""
    is_dir = os.path.isdir(output_arg) or output_arg.endswith(("/", "\\")) or not os.path.splitext(output_arg)[1]
    if is_dir:
        os.makedirs(output_arg, exist_ok=True)
        mode_tag = tall_mode if tall else "wide"
        return os.path.join(output_arg, f"{safe_filename(title)}-{mode_tag}.mp4")
    parent = os.path.dirname(os.path.abspath(output_arg))
    if parent:
        os.makedirs(parent, exist_ok=True)
    return output_arg


def _best_pinterest_video(vlist):
    """Pick the highest-quality direct MP4 (or HLS) entry from a Pinterest video_list."""
    if not isinstance(vlist, dict):
        return None
    for key in ("V_1080P", "V_720P", "V_EXP7", "V_480P", "V_HLSV4", "V_HLSV3_MOBILE"):
        item = vlist.get(key)
        if isinstance(item, dict) and item.get("url"):
            return item
    for item in vlist.values():
        if isinstance(item, dict) and item.get("url"):
            return item
    return None


def _extract_pinterest_carousel(page_html):
    """Extract (title, video_slots) from a Pinterest pin page, including carousel pins."""
    title = None
    m_og = (
        re.search(r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']', page_html)
        or re.search(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:title["\']', page_html)
    )
    if m_og:
        title = html.unescape(m_og.group(1))
    elif m_t := re.search(r"<title>(.*?)</title>", page_html, re.S):
        title = html.unescape(m_t.group(1))

    dec = json.JSONDecoder()
    slots, seen = [], set()
    for sm in re.finditer(r"<script[^>]*>(.*?)</script>", page_html, re.S):
        s = sm.group(1)
        for cm in re.finditer(r'"carousel_data"\s*:\s*\{', s):
            try:
                cdata, _ = dec.raw_decode(s, cm.end() - 1)
            except ValueError:
                continue
            for slot in cdata.get("carousel_slots") or []:
                vlist = (slot.get("videos") or {}).get("video_list")
                best = _best_pinterest_video(vlist)
                if best and best["url"] not in seen:
                    seen.add(best["url"])
                    slots.append(best)
    return title, slots


def download_pinterest_fallback(url, tmp_dir, ffmpeg_path):
    """Fallback downloader for Pinterest carousel/video pins unsupported by yt-dlp."""
    print("Trying Pinterest carousel/page fallback...", flush=True)
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        page_html = resp.read().decode("utf-8", "ignore")

    title, slots = _extract_pinterest_carousel(page_html)
    if not slots:
        raise RuntimeError("no video found on this Pinterest pin (it may be a static image pin)")

    idx = 1
    if len(slots) > 1:
        print(f"Found {len(slots)} video clips in this Pinterest carousel:", flush=True)
        for i, s in enumerate(slots, 1):
            dur = f"{s['duration'] / 1000:.1f}s" if s.get("duration") else "?"
            dims = f"{s.get('width', '?')}x{s.get('height', '?')}"
            print(f"  {i}) {dims} ({dur})", flush=True)
        if sys.stdin.isatty():
            while True:
                raw = input(f"Select clip (1-{len(slots)}, default 1): ").strip() or "1"
                if raw.isdigit() and 1 <= int(raw) <= len(slots):
                    idx = int(raw)
                    break
                print(f"Enter a number between 1 and {len(slots)}.")

    chosen = slots[idx - 1]
    video_url = chosen["url"]
    out_file = os.path.join(tmp_dir, "source.mp4")
    if ".m3u8" in video_url.split("?", 1)[0].lower():
        subprocess.run(
            [ffmpeg_path, "-y", "-loglevel", "error", "-stats", "-i", video_url, "-c", "copy", out_file],
            check=True,
        )
    else:
        vreq = urllib.request.Request(video_url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(vreq, timeout=30) as vr, open(out_file, "wb") as f:
            total = int(vr.headers.get("Content-Length") or 0)
            done = 0
            while chunk := vr.read(65536):
                f.write(chunk)
                done += len(chunk)
                if total:
                    pct = min(100, done * 100 // total)
                    print(f"\r      Downloading clip: {pct:3d}% ({done // 1024} KB)", end="", flush=True)
            if total:
                print(flush=True)

    stem = safe_filename(title, fallback="pinterest_video")
    if len(slots) > 1:
        stem = safe_filename(f"{stem} (clip {idx})", fallback=stem)
    return out_file, stem


def download_url(url, tmp_dir, ffmpeg_path):
    """Download a video/GIF from a URL (e.g. Pinterest) into tmp_dir using yt-dlp."""
    if importlib.util.find_spec("yt_dlp") is None:
        raise RuntimeError("yt-dlp is required for URL inputs: run `pip install yt-dlp`")
    print("Downloading video from URL...", flush=True)
    out_tpl = os.path.join(tmp_dir, "source.%(ext)s")
    cmd = [
        sys.executable, "-m", "yt_dlp",
        "--no-playlist",
        "--write-info-json",
        "--ffmpeg-location", os.path.dirname(ffmpeg_path),
        "-f", "bv*+ba/b",
        "--merge-output-format", "mp4",
        "-o", out_tpl,
        url,
    ]
    try:
        subprocess.run(cmd, check=True)
    except subprocess.CalledProcessError:
        if "pinterest." in url.lower() or "pin.it/" in url.lower():
            return download_pinterest_fallback(url, tmp_dir, ffmpeg_path)
        raise
    files = [
        p for p in sorted(glob.glob(os.path.join(tmp_dir, "source.*")))
        if not p.endswith((".json", ".part", ".ytdl"))
    ]
    if not files:
        raise RuntimeError(f"no video file downloaded from {url}")
    title = None
    info_path = os.path.join(tmp_dir, "source.info.json")
    if os.path.exists(info_path):
        with open(info_path, encoding="utf-8") as f:
            info = json.load(f)
        title = safe_filename(info.get("title"), fallback="") or safe_filename(info.get("id"), fallback="video")
    return files[0], title


def find_ffprobe(ffmpeg_path):
    """Locate ffprobe alongside ffmpeg or on PATH."""
    ext = ".exe" if os.name == "nt" else ""
    sibling = os.path.join(os.path.dirname(ffmpeg_path), f"ffprobe{ext}")
    if os.path.exists(sibling):
        return sibling
    return shutil.which("ffprobe")


def probe_frame_count(ffmpeg_path, src_path, target_fps):
    """Estimate output frame count for the progress bar (0 if unknown)."""
    ffprobe = find_ffprobe(ffmpeg_path)
    if not ffprobe:
        return 0
    res = subprocess.run(
        [
            ffprobe, "-v", "error", "-select_streams", "v:0",
            "-show_entries", "stream=nb_frames,duration:format=duration",
            "-of", "json", src_path,
        ],
        capture_output=True, text=True,
    )
    if res.returncode != 0:
        return 0
    try:
        data = json.loads(res.stdout)
    except ValueError:
        return 0
    stream = (data.get("streams") or [{}])[0]
    dur = stream.get("duration") or (data.get("format") or {}).get("duration")
    try:
        if dur and float(dur) > 0:
            return max(1, round(float(dur) * target_fps))
    except ValueError:
        pass
    try:
        nb = stream.get("nb_frames")
        if nb and int(nb) > 0:
            return int(nb)
    except ValueError:
        pass
    return 0


def detect_encoder(ffmpeg_path, out_w, out_h, quality="reels"):
    """Pick the best H.264 encoder for out_w x out_h and target quality preset."""
    if quality == "reels":
        # Instagram Reels sweet spot: High@L4.1, sharp libx264 edges capped ~10-12 Mbps (~20-35 MB/24s)
        candidates = [
            ("libx264", ["-c:v", "libx264", "-preset", "fast", "-crf", "19", "-maxrate", "12M", "-bufsize", "24M", "-profile:v", "high", "-level", "4.1", "-deblock", "-1:-1"]),
            ("h264_qsv", ["-c:v", "h264_qsv", "-b:v", "10M", "-maxrate", "14M", "-bufsize", "20M", "-look_ahead", "0", "-profile:v", "high"]),
            ("h264_mf", ["-c:v", "h264_mf", "-b:v", "10M", "-maxrate", "14M", "-bufsize", "20M"]),
        ]
    else:
        maxrate = "45M" if quality == "2160p" else "25M"
        bufsize = "70M" if quality == "2160p" else "40M"
        candidates = [
            ("h264_qsv", ["-c:v", "h264_qsv", "-global_quality", "14", "-maxrate", maxrate, "-bufsize", bufsize, "-look_ahead", "0", "-profile:v", "high"]),
            ("h264_mf", ["-c:v", "h264_mf", "-q:v", "90"]),
            ("libx264", ["-c:v", "libx264", "-preset", "fast", "-crf", "15", "-maxrate", maxrate, "-bufsize", bufsize, "-profile:v", "high"]),
        ]
    for name, flags in candidates:
        res = subprocess.run(
            [
                ffmpeg_path, "-y", "-v", "error",
                "-f", "lavfi", "-i", f"color=c=black:s={out_w}x{out_h}:d=0.04:r=25",
                *flags, "-pix_fmt", "yuv420p", "-f", "null", "-",
            ],
            capture_output=True,
        )
        if res.returncode == 0:
            return name, flags
    return "libx264", ["-c:v", "libx264", "-preset", "fast", "-crf", "19", "-maxrate", "12M", "-bufsize", "24M"]


def read_ppm_frame(stream):
    """Read one binary P6 PPM frame from an ffmpeg stdout pipe."""
    tokens = []
    while len(tokens) < 4:
        line = stream.readline()
        if not line:
            return None
        if line.startswith(b"#"):
            continue
        tokens.extend(line.split())
    w, h = int(tokens[1]), int(tokens[2])
    size = w * h * 3
    raw = stream.read(size)
    if len(raw) < size:
        return None
    return Image.frombytes("RGB", (w, h), raw)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("input"); ap.add_argument("output")
    ap.add_argument("--tall", action="store_true")
    ap.add_argument("--tall-mode", choices=["crop", "fit", "blur"], default="crop")
    ap.add_argument("--crop-x", type=int)
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--no-smooth", action="store_true", help="disable motion interpolation for 60/120fps")
    ap.add_argument("--font", help="path to a monospace .ttf font (optional)")
    ap.add_argument("--quality", choices=list(QUALITY_PRESETS), default="reels")
    ap.add_argument("--detail", choices=list(DETAIL_PRESETS), default="large")
    ap.add_argument("--style", choices=list(STYLE_TINTS), default="color")
    ap.add_argument("--no-autograde", action="store_true", help="disable auto color grading")
    ap.add_argument("--no-glow", action="store_true", help="disable dream glow & glossy shine animation")
    args = ap.parse_args()
    autograde = not args.no_autograde
    glow = not args.no_glow

    wide_w, wide_h, tall_w, tall_h, q_scale = QUALITY_PRESETS[args.quality]
    base_cw, base_ch, base_fsz = DETAIL_PRESETS[args.detail]
    cw = max(2, round(base_cw * q_scale))
    ch = max(4, round(base_ch * q_scale))
    font_size = max(5, round(base_fsz * q_scale))
    tint = STYLE_TINTS[args.style]
    ffmpeg = find_ffmpeg()
    is_url = args.input.lower().startswith(("http://", "https://"))
    if not is_url and not os.path.exists(args.input):
        raise FileNotFoundError(f"input file not found: {args.input}")

    if args.tall and args.tall_mode == "crop":
        W, H = tall_w, tall_h
        x = "(iw-ih*9/16)/2" if args.crop_x is None else str(args.crop_x)
        crop_f = f"crop=ih*9/16:ih:{x}:0,"
    elif args.tall:
        W, H = tall_w, tall_h
        crop_f = ""
    else:
        W, H = wide_w, wide_h
        crop_f = ""

    if args.fps >= 60 and not args.no_smooth:
        # Downscale before minterpolate so 60/120fps optical-flow motion interpolation is fast
        vf = (
            f"{crop_f}scale='min(360,iw)':-2:flags=bilinear,"
            f"minterpolate=fps={args.fps}:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1"
        )
    else:
        vf = f"{crop_f}fps={args.fps}".rstrip(",")

    tmp = tempfile.mkdtemp()
    try:
        if is_url:
            src_path, title = download_url(args.input, tmp, ffmpeg)
        else:
            src_path = args.input
            title = os.path.splitext(os.path.basename(args.input))[0]
        out_path = resolve_output_path(args.output, title, args.tall, args.tall_mode)

        total = probe_frame_count(ffmpeg, src_path, args.fps)
        audio_env = extract_audio_energy(ffmpeg, src_path, args.fps) if glow else []
        enc_name, enc_flags = detect_encoder(ffmpeg, W, H, args.quality)
        est_label = f"~{total} frames, " if total else ""
        grade_tag = ", auto-graded" if autograde else ""
        glow_tag = ", beat-reactive glow" if audio_env else (", dream-glow" if glow else "")
        print(
            f"Generating ASCII art & encoding ({est_label}{enc_name}, {args.quality}, {args.detail} {cw}x{ch}, {args.style}{grade_tag}{glow_tag})...",
            flush=True,
        )

        G = glyphs(args.font, cw=cw, ch=ch, font_size=font_size)
        dec = subprocess.Popen(
            [ffmpeg, "-y", "-v", "error", "-i", src_path, "-vf", vf, "-f", "image2pipe", "-vcodec", "ppm", "-"],
            stdout=subprocess.PIPE,
            bufsize=10**7,
        )
        enc = subprocess.Popen(
            [
                ffmpeg, "-y", "-v", "error",
                "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(args.fps), "-i", "-",
                "-i", src_path,
                "-filter_complex",
                "[0:v]scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,"
                "setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv[v]",
                "-map", "[v]", "-map", "1:a?", "-shortest",
                *enc_flags,
                "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
                "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                "-movflags", "+faststart",
                out_path,
            ],
            stdin=subprocess.PIPE,
            bufsize=10**7,
        )

        def render_one(src, idx):
            t = (idx / args.fps) if glow else None
            pulse = audio_env[idx] if glow and idx < len(audio_env) else 0.0
            if args.tall and args.tall_mode != "crop":
                frame = compose_tall(src, args.tall_mode, G, tall_w, tall_h, tint, autograde, t, pulse)
            else:
                frame = render(src, W, H, G, tint, autograde, t, pulse)
            return dream_glow(frame, pulse) if glow else frame

        count = 0
        submit_idx = 0

        def write_progress(fut):
            nonlocal count
            enc.stdin.write(fut.result().tobytes())
            count += 1
            if total:
                pct = min(100, count * 100 // total)
                filled = min(24, count * 24 // total)
                bar = "#" * filled + "-" * (24 - filled)
                print(f"\r      [{bar}] {pct:3d}% ({count}/{total})", end="", flush=True)
            else:
                print(f"\r      Rendered {count} frames...", end="", flush=True)

        workers = min(4, os.cpu_count() or 2)
        in_flight = deque()
        try:
            with ThreadPoolExecutor(max_workers=workers) as pool:
                while True:
                    src = read_ppm_frame(dec.stdout)
                    if src is None:
                        break
                    in_flight.append(pool.submit(render_one, src, submit_idx))
                    submit_idx += 1
                    if len(in_flight) >= workers * 2:
                        write_progress(in_flight.popleft())
                while in_flight:
                    write_progress(in_flight.popleft())
        finally:
            if dec.stdout:
                dec.stdout.close()
            if enc.stdin:
                enc.stdin.close()
        print(flush=True)

        dec.wait()
        enc.wait()
        if count == 0:
            raise RuntimeError(f"no frames extracted from {args.input}")
        if dec.returncode != 0:
            raise RuntimeError(f"ffmpeg decode failed with code {dec.returncode}")
        if enc.returncode != 0:
            raise RuntimeError(f"ffmpeg encode failed with code {enc.returncode}")
        print(f"Done! Saved: {out_path}", flush=True)
    finally:
        shutil.rmtree(tmp)


if __name__ == "__main__":
    try:
        main()
    except (FileNotFoundError, RuntimeError, ValueError, subprocess.CalledProcessError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        sys.exit(1)
