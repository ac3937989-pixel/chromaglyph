import os
import sys
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))


def is_url(s):
    s = s.strip()
    return s.lower().startswith("http://") or s.lower().startswith("https://")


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
        print("0) Exit")
        choice = ask("Select option: ")
        if choice == "0":
            break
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
    print("Select Detail (ASCII pixel density):")
    print("1) Classic (8x14 - big bold characters)")
    print("2) High    (6x10 - 2x detail)")
    print("3) Ultra   (4x7  - 4x detail)")
    print("4) Micro   (3x5  - 7.5x detail, smallest details)")
    d_map = {
        "1": "normal", "2": "high", "3": "ultra", "4": "micro",
        "normal": "normal", "classic": "normal", "high": "high", "ultra": "ultra", "micro": "micro",
    }
    while True:
        d_choice = (ask("Select option (1-4, default 4): ") or "4").lower()
        if d_choice in d_map:
            d = d_map[d_choice]
            break
        print("Invalid choice. Enter 1, 2, 3, or 4.")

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
    try:
        menu()
    except Quit:
        pass


if __name__ == "__main__":
    main()
