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
        print("1) Tall Stack (1080x1920)")
        print("2) Fit Mode (keep whole picture)")
        print("3) Blur Mode (blurred background)")
        print("4) Crop Mode (set pixel offset)")
        print("5) Custom (enter args)")
        print("6) Update from GitHub")
        print("0) Exit")
        choice = ask("Select option: ")
        if choice == "0":
            break
        if choice == "6":
            if update_self():
                print("Reloading menu...", flush=True)
                subprocess.call([sys.executable, os.path.abspath(__file__)])
                sys.exit(0)
            continue
        if choice not in {"1", "2", "3", "4", "5"}:
            print("Invalid choice.")
            continue
        process(choice)


def process(choice, extra=None):
    url = ask("Enter video file name or page URL (e.g., myvideo.mp4 or https://pin.it/...):")
    if not url:
        return
    url = url.strip('"')
    is_url_input = is_url(url)

    # Ask for resolution preset
    print("----------------------------------------")
    print("Select Resolution:")
    print("1) 1080p (1080x1920)")
    print("2) 1440p (1440x2560)")
    print("3) 2160p / 4K (2160x3840)")
    q_map = {
        "1": "1080p", "2": "1440p", "3": "2160p",
        "1080p": "1080p", "1440p": "1440p", "2160p": "2160p", "4k": "2160p",
    }
    while True:
        q_choice = (ask("Select option (1-3, default 1): ") or "1").lower()
        if q_choice in q_map:
            q = q_map[q_choice]
            break
        print("Invalid choice. Enter 1, 2, or 3.")

    # Ask for detail / pixel density preset
    print("----------------------------------------")
    print("Select Detail (ASCII character size):")
    print("1) Classic (8x14 - large ASCII letters)")
    print("2) Crisp   (6x10 - clear ASCII look + sharp detail) [recommended]")
    print("3) Fine    (5x9  - higher detail, smaller ASCII)")
    print("4) Ultra   (4x7  - very fine detail, tiny ASCII)")
    print("5) Micro   (3x5  - pixel-like density, letters barely visible)")
    d_map = {
        "1": "normal", "2": "high", "3": "fine", "4": "ultra", "5": "micro",
        "normal": "normal", "classic": "normal",
        "high": "high", "crisp": "high",
        "fine": "fine", "ultra": "ultra", "micro": "micro",
    }
    while True:
        d_choice = (ask("Select option (1-5, default 2): ") or "2").lower()
        if d_choice in d_map:
            d = d_map[d_choice]
            break
        print("Invalid choice. Enter 1, 2, 3, 4, or 5.")

    mode_names = {"1": "stack", "2": "fit", "3": "blur", "4": "crop", "5": "custom"}
    if choice in {"1", "2", "3", "4"}:
        args = ["--tall", "--tall-mode", mode_names[choice], "--quality", q, "--detail", d]
    else:
        custom_args = extra if extra is not None else ask("Enter custom arguments (e.g., --tall --tall-mode stack): ")
        args = ["--quality", q, "--detail", d] + custom_args.split()

    if choice == "4":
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
