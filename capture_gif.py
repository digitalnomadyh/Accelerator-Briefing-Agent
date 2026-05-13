# capture_gif.py
# Captures screenshots on a timer and compiles into an animated GIF
# Run: python capture_gif.py

import time
import os
import sys
sys.stdout.reconfigure(encoding="utf-8")
from pathlib import Path
from PIL import ImageGrab, Image

FRAMES_DIR = Path(__file__).parent / "gif_frames"
OUTPUT_GIF = Path(__file__).parent / "demo.gif"
INTERVAL    = 0.6   # seconds between frames
MAX_SECONDS = 60    # stop after this many seconds
# Crop to browser content area only (removes taskbar + any debug bars)
# Format: (left, top, right, bottom) in screen pixels — None = full screen
# 3240x2160 physical pixels (high-DPI display); taskbar ~80px at bottom
CROP = (0, 0, 3240, 2080)   # full Chrome window, removes taskbar at bottom

def capture_frames():
    FRAMES_DIR.mkdir(exist_ok=True)
    # Clear old frames
    for f in FRAMES_DIR.glob("*.png"):
        f.unlink()

    print(f"📸 Capturing every {INTERVAL}s for up to {MAX_SECONDS}s...")
    print("   Switch to Chrome now! Press Ctrl+C to stop early.\n")

    frames = []
    start = time.time()
    i = 0
    try:
        while time.time() - start < MAX_SECONDS:
            img = ImageGrab.grab()
            path = FRAMES_DIR / f"frame_{i:04d}.png"
            img.save(path)
            frames.append(path)
            elapsed = time.time() - start
            print(f"  Frame {i:03d}  ({elapsed:.1f}s)", end="\r")
            i += 1
            time.sleep(INTERVAL)
    except KeyboardInterrupt:
        print(f"\n⏹  Stopped at frame {i}")

    print(f"\n✅ Captured {len(frames)} frames")
    return frames

def compile_gif(frame_paths: list, crop: tuple = None):
    if not frame_paths:
        print("No frames to compile.")
        return

    print(f"\n🎞  Compiling {len(frame_paths)} frames into GIF...")
    images = []
    for path in frame_paths:
        img = Image.open(path).convert("RGB")
        if crop:
            img = img.crop(crop)
        # Resize to 1000px wide for LinkedIn (keeps file small)
        w, h = img.size
        new_w = 1280
        new_h = int(h * new_w / w)
        img = img.resize((new_w, new_h), Image.LANCZOS)
        images.append(img)

    images[0].save(
        OUTPUT_GIF,
        save_all=True,
        append_images=images[1:],
        optimize=True,
        duration=int(INTERVAL * 1000),
        loop=0,
    )
    size_mb = OUTPUT_GIF.stat().st_size / 1_000_000
    print(f"✅ GIF saved: {OUTPUT_GIF}")
    print(f"   Size: {size_mb:.1f} MB  |  Frames: {len(images)}  |  Width: 1000px")

if __name__ == "__main__":
    frames = capture_frames()
    if frames:
        compile_gif(frames, crop=CROP)
