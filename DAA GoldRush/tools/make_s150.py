"""Creates assets/s150 (the 1920x1080 / full-screen-on-a-1080p-monitor UI set) from assets/s120.

DEV-ONLY (the generated folder is already in the project).   python tools/make_s150.py
Every sprite is enlarged on its own (alpha pre-multiplied, so no dark halos) and re-packed into a new
sprite sheet; the other pictures are enlarged as a whole; sprites.json gets the new boxes / panel sizes.
"""
import json
import os
from PIL import Image

ASSETS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets")
SRC, DST, K, SCALE = "s120", "s150", 1.25, 1.5


def big(img, size):
    """Lanczos enlarge, with premultiplied alpha for RGBA images."""
    if img.mode == "RGBA":
        return img.convert("RGBa").resize(size, Image.LANCZOS).convert("RGBA")
    return img.convert("RGB").resize(size, Image.LANCZOS)


def main():
    src, dst = os.path.join(ASSETS, SRC), os.path.join(ASSETS, DST)
    os.makedirs(dst, exist_ok=True)
    for f in sorted(os.listdir(src)):
        if not f.endswith(".png") or f.startswith("cine_") or f == "sprites.png":
            continue
        im = Image.open(os.path.join(src, f))
        im = big(im, (round(im.width * K), round(im.height * K)))
        im.save(os.path.join(dst, f), "PNG", optimize=True)
    meta = json.load(open(os.path.join(src, "sprites.json")))
    sheet = Image.open(os.path.join(src, "sprites.png")).convert("RGBA")
    pieces = {}
    for name, (x, y, w, h) in meta["sprites"].items():
        pieces[name] = big(sheet.crop((x, y, x + w, y + h)), (max(1, round(w * K)), max(1, round(h * K))))
    # shelf-pack (1px gap) into a new sheet
    order = sorted(pieces, key=lambda n: -pieces[n].height)
    W, x, y, row_h, boxes = 3072, 0, 0, 0, {}
    for n in order:
        w, h = pieces[n].size
        if x + w > W:
            x, y, row_h = 0, y + row_h + 1, 0
        boxes[n] = [x, y, w, h]
        x, row_h = x + w + 1, max(row_h, h)
    out = Image.new("RGBA", (W, y + row_h), (0, 0, 0, 0))
    for n, (bx, by, w, h) in boxes.items():
        out.paste(pieces[n], (bx, by))
    out.save(os.path.join(dst, "sprites.png"), "PNG", optimize=True)
    panels = {}
    for style, (k, m) in meta["panels"].items():
        left = boxes.get("p_%s_l" % style)
        panels[style] = [left[2] if left else round(k * K), round(m * K)]   # corner size = real width of the new edge piece
    json.dump({"scale": SCALE, "sprites": boxes, "panels": panels}, open(os.path.join(dst, "sprites.json"), "w"))
    print("s150 ready:", sum(os.path.getsize(os.path.join(dst, f)) for f in os.listdir(dst)) // 1024, "KB")


if __name__ == "__main__":
    main()
