"""Generate README media from anteprima.html (fake demo data): docs/media/demo.gif + PNG screenshots.

Needs: pip install playwright pillow, and Microsoft Edge or Chrome installed (no browser download).
Usage: python tools/screenshots.py [edge|chrome]
"""
import io
import sys
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "media"
URL = (ROOT / "anteprima.html").as_uri()
GIF_PAGES = [0, 1, 4, 6, 7, 12, 25, 26]
SHOTS = {"intro": 0, "automations": 1, "neon-house": 4, "temperature-year": 6, "solar": 7, "weather": 12,
         "personality": 25, "summary": 26}
FRAME_MS = 150
FRAMES_PER_PAGE = 14


def main() -> None:
    channel = "msedge" if (sys.argv[1:] or ["edge"])[0] == "edge" else "chrome"
    OUT.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel=channel)
        # animated GIF, portrait phone size
        page = browser.new_page(viewport={"width": 300, "height": 534}, device_scale_factor=1)
        frames = []
        for p in GIF_PAGES:
            page.goto(f"{URL}?lang=en&p={p}")
            page.wait_for_timeout(150)
            for _ in range(FRAMES_PER_PAGE):
                frames.append(Image.open(io.BytesIO(page.screenshot())).convert("RGB"))
                page.wait_for_timeout(FRAME_MS - 40)
        pal = [f.quantize(colors=64, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE) for f in frames]
        durations = [FRAME_MS] * len(pal)
        for i in range(FRAMES_PER_PAGE - 1, len(pal), FRAMES_PER_PAGE):
            durations[i] = 1600  # pause on the finished page
        pal[0].save(OUT / "demo.gif", save_all=True, append_images=pal[1:], duration=durations, loop=0, optimize=True)
        page.close()
        # sharp screenshots
        page = browser.new_page(viewport={"width": 360, "height": 640}, device_scale_factor=2)
        for name, p in SHOTS.items():
            page.goto(f"{URL}?lang=en&p={p}")
            page.wait_for_timeout(3500)
            Image.open(io.BytesIO(page.screenshot())).convert("RGB").resize((360, 640), Image.LANCZOS).save(
                OUT / f"{name}.png", optimize=True)
        page.close()
        # TV / landscape
        page = browser.new_page(viewport={"width": 1280, "height": 720})
        for name, p in {"tv-temperature": 6, "tv-automations": 1}.items():
            page.goto(f"{URL}?lang=en&p={p}")
            page.wait_for_timeout(3500)
            page.screenshot(path=str(OUT / f"{name}.png"))
        browser.close()
    for f in sorted(OUT.iterdir()):
        print(f.name, f.stat().st_size // 1024, "KB")


if __name__ == "__main__":
    main()
