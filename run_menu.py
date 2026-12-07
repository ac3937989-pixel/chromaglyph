import io
import os
import shutil
import subprocess
import sys
import urllib.request
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO_ZIP_URL = "https://github.com/ac3937989-pixel/chromaglyph/archive/refs/heads/main.zip"
REPO_FILES = {"ascii_video.py", "run_menu.py", "menu.bat", "requirements.txt", "README.md", ".gitignore"}


def is_url(s):
    s = s.strip()
    return s.lower().startswith("http://") or s.lower().startswith("https://")


def update_self():
    """Update scripts from GitHub (via git pull or ZIP fallback) and upgrade dependencies."""
    print("Checking for updates...", flush=True)
    if os.path.isdir(os.path.join(HERE, ".git")) and shutil.which("git"):
        res = subprocess.run(["git", "-C", HERE, "pull", "--ff-only"])
        if res.returncode != 0:
            print("Git update failed. Try running `git pull` manually.")
            return False
    else:
        print("Downloading latest release from GitHub...", flush=True)
        try:
            req = urllib.request.Request(REPO_ZIP_URL, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = resp.read()
            with zipfile.ZipFile(io.BytesIO(data)) as zf:
                updated = 0
                for info in zf.infolist():
                    parts = info.filename.split("/", 1)
                    if len(parts) == 2 and parts[1] in REPO_FILES and not info.is_dir():
                        dest = os.path.join(HERE, parts[1])
                        with zf.open(info) as src, open(dest, "wb") as dst:
                            shutil.copyfileobj(src, dst)
                        updated += 1
            print(f"Updated {updated} file(s).", flush=True)
        except Exception as exc:
            print(f"Update failed: {exc}")
            return False

    req_path = os.path.join(HERE, "requirements.txt")
    if os.path.exists(req_path):
        print("Updating Python dependencies...", flush=True)
        subprocess.run([sys.executable, "-m", "pip", "install", "-r", req_path, "--upgrade"])
    print("Update complete!", flush=True)
    return True


class Quit(Exception):
    pass


def ask(prompt):
    try:
        return input(prompt).strip()
    except EOFError:
        raise Quit()


def menu():
    while True:
        print("=" * 40)
        print("ASCII Video Maker")
        print("=" * 40)
        print("1) Fit Mode (keep whole picture)")
        print("2) Blur Mode (blurred background)")
        print("3) Crop Mode (set pixel offset)")
        print("4) Custom (enter args)")
        print("5) Update from GitHub")
        print("0) Exit")
        choice = ask("Select option: ")
        if choice == "0":
            break
        if choice == "5":
            if update_self():
                print("Reloading menu...", flush=True)
                subprocess.call([sys.executable, os.path.abspath(__file__)])
                sys.exit(0)
            continue
        if choice not in {"1", "2", "3", "4"}:
            print("Invalid choice.")
            continue
        process(choice)


def process(choice, extra=None):
    url = ask("Enter video file name or page URL (e.g., myvideo.mp4 or https://pin.it/...):")
    if not url:
        return
    url = url.strip('"')
    is_url_input = is_url(url)

    # Ask for resolution / export preset
    print("----------------------------------------")
    print("Select Resolution / Export (all include Auto Color Grading):")
    print("1) Instagram Reels (1080x1920, sharp ~20-35 MB/24s, auto-graded) [recommended]")
    print("2) 1080p High Bitrate (1080x1920, larger local archive, auto-graded)")
    print("3) 1440p (1440x2560, auto-graded)")
    print("4) 2160p / 4K (2160x3840, auto-graded)")
    q_map = {
        "1": "reels", "2": "1080p", "3": "1440p", "4": "2160p",
        "reels": "reels", "ig": "reels", "instagram": "reels",
        "1080p": "1080p", "1440p": "1440p", "2160p": "2160p", "4k": "2160p",
    }
    while True:
        q_choice = (ask("Select option (1-4, default 1): ") or "1").lower()
        if q_choice in q_map:
            q = q_map[q_choice]
            break
        print("Invalid choice. Enter 1, 2, 3, or 4.")

    # Ask for ASCII character size preset
    print("----------------------------------------")
    print("Select ASCII Size (coded look vs detail):")
    print("1) Extra Bold (14x24 - giant unmistakable code)")
    print("2) Bold Code  (10x16 - crisp coded look + spacing)")
    print("3) Classic    (9x15  - medium-large coded letters)")
    print("4) Dense      (7x12  - sharp, detailed ASCII) [recommended]")
    print("5) Fine       (5x9   - ultra-high detail, tiny letters)")
    d_map = {
        "1": "xl", "2": "large", "3": "normal", "4": "high", "5": "fine",
        "xl": "xl", "large": "large", "bold": "large",
        "normal": "normal", "classic": "normal",
        "high": "high", "dense": "high", "fine": "fine",
    }
    while True:
        d_choice = (ask("Select option (1-5, default 4): ") or "4").lower()
        if d_choice in d_map:
            d = d_map[d_choice]
            break
        print("Invalid choice. Enter 1, 2, 3, 4, or 5.")

    # Ask for terminal color style
    print("----------------------------------------")
    print("Select Code Style:")
    print("1) Colored Code   (vibrant source colors) [recommended]")
    print("2) Matrix Green   (glowing green terminal code)")
    print("3) Cyber Cyan     (electric cyan code)")
    print("4) Retro Amber    (classic amber terminal)")
    print("5) White Terminal (monochrome code)")
    print("6) Teal & Orange  (dual-tone cinema grade)")
    print("7) Ice & Violet   (dual-tone synthwave)")
    s_map = {
        "1": "color", "2": "matrix", "3": "cyan", "4": "amber", "5": "mono",
        "6": "teal_orange", "7": "ice_violet",
        "color": "color", "matrix": "matrix", "cyan": "cyan", "amber": "amber",
        "mono": "mono", "teal_orange": "teal_orange", "ice_violet": "ice_violet",
    }
    while True:
        s_choice = (ask("Select option (1-7, default 1): ") or "1").lower()
        if s_choice in s_map:
            st = s_map[s_choice]
            break
        print("Invalid choice. Enter a number from 1 to 7.")

    # Ask for FPS / smoothness
    print("----------------------------------------")
    print("Select Smoothness (FPS):")
    print("1) 30 fps   (Standard Reels) [recommended for IG]")
    print("2) 60 fps   (Smooth 60fps, motion-interpolated)")
    print("3) 120 fps  (Ultra-Smooth 120fps, motion-interpolated)")
    f_map = {"1": "30", "2": "60", "3": "120", "30": "30", "60": "60", "120": "120"}
    while True:
        f_choice = (ask("Select option (1-3, default 1): ") or "1").lower()
        if f_choice in f_map:
            fps = f_map[f_choice]
            break
        print("Invalid choice. Enter 1, 2, or 3.")

    mode_names = {"1": "fit", "2": "blur", "3": "crop", "4": "custom"}
    if choice in {"1", "2", "3"}:
        args = ["--tall", "--tall-mode", mode_names[choice], "--quality", q, "--detail", d, "--style", st, "--fps", fps]
    else:
        custom_args = extra if extra is not None else ask("Enter custom arguments (e.g., --tall --tall-mode fit): ")
        args = ["--quality", q, "--detail", d, "--style", st, "--fps", fps] + custom_args.split()

    if choice == "3":
        cropx = ask("Enter crop-x pixel value (empty for default): ")
        if cropx:
            args += ["--crop-x", cropx]

    out_dir = os.path.join(HERE, "ASCII Clips")
    os.makedirs(out_dir, exist_ok=True)

    cmd = [sys.executable, os.path.join(HERE, "ascii_video.py"), url, out_dir] + args
    print("Running:", " ".join(cmd), flush=True)
    res = subprocess.run(cmd)
    if res.returncode != 0:
        print("Failed to process video.")


def main():
    if "--update" in sys.argv:
        sys.exit(0 if update_self() else 1)
    try:
        menu()
    except Quit:
        pass


if __name__ == "__main__":
    main()
