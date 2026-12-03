"""Builds the pre-rendered art + sound for the GOLD RUSH cinematic intro.

This is a DEV-ONLY tool.  The game itself does NOT need it (all generated files are already
inside assets/).  Run it only if you want to regenerate / tweak the cinematic art or sound:

    pip install pillow numpy scipy
    python tools/build_intro_assets.py            # art for every scale + the sound
    python tools/build_intro_assets.py --no-audio # art only

Everything is derived from the game's own files (assets/sX/intro.png, the logo in sprites.png)
and the bundled Cinzel font - nothing is downloaded.
"""
import io
import json
import math
import os
import sys
import wave

import numpy as np
from PIL import Image, ImageFilter
from scipy import signal
from scipy.ndimage import gaussian_filter

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(os.path.dirname(HERE), "assets")
SCALES = (("s070", .70), ("s085", .85), ("s100", 1.0), ("s120", 1.2))
DESIGN_W, DESIGN_H = 1280, 720
MOUTH = (730, 402)            # the glowing end of the tunnel in the painting (design units)

# ---- timeline constants that the game (main.py, class Cinematic) shares ----------------------
N_ZOOM = 18                   # camera push-in frames (played at 10 fps)
N_MASK = 26                   # "torch-light" reveal masks
N_WHITE = 6                   # white impact-flash levels
N_FADE = 8                    # flat black fade levels
N_ARRIVE = 3                  # logo focus-pull frames
N_SHINE = 14                  # logo specular-sweep layers
LOGO_FACTOR = 1.30            # the logo is shown 1.3x bigger than in the old intro screen


def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def save_png(img, path, colors=None, dither=False):
    """Opaque frames can be palette-quantised (much smaller); anything with alpha stays RGBA.
    dither=True hides banding in the very dark gradients of the early frames."""
    if colors and img.mode == "RGB":
        pal = img.quantize(colors, method=Image.Quantize.MEDIANCUT)
        img = img.quantize(palette=pal, dither=Image.Dither.FLOYDSTEINBERG if dither else Image.Dither.NONE)
    img.save(path, "PNG", optimize=True)
    return os.path.getsize(path)


def grid(W, H):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    return xx, yy


def vignette_alpha(W, H, strength=.62):
    xx, yy = grid(W, H)
    nx, ny = (xx - W / 2) / (W / 2), (yy - H / 2) / (H / 2)
    d = np.sqrt(nx * nx * .9 + ny * ny * 1.15)
    return smooth(.55, 1.45, d) * strength


# ---------------------------------------------------------------------------- painting frames
def grade(src):
    """Cool, moody grade + warm bloom + baked vignette (kept identical for every frame)."""
    a = np.asarray(src).astype(np.float32) / 255
    a = a ** 1.12                                              # deeper shadows
    a *= np.array([.93, .98, 1.07], np.float32)                # teal-ish night
    hi = np.clip(a - .55, 0, 1) * np.array([1.0, .78, .35], np.float32)
    bloom = np.stack([gaussian_filter(hi[..., i], 9 * src.size[0] / 1280) for i in range(3)], -1)
    a = 1 - (1 - np.clip(a, 0, 1)) * (1 - np.clip(bloom * .9, 0, 1))
    W, H = src.size
    a *= (1 - vignette_alpha(W, H, .55))[..., None]
    return np.clip(a, 0, 1)


def crop_zoom(img, z, cx, cy):
    W, H = img.size
    cw, ch = W / z, H / z
    x0 = min(max(cx - cw / 2, 0), W - cw)
    y0 = min(max(cy - ch / 2, 0), H - ch)
    return img.resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + cw, y0 + ch))


def zoom_path(u):
    e = u ** 2.1
    return float(np.exp(np.log(3.6) * e)), e ** .8


def build_zoom(key, z):
    d = os.path.join(ASSETS, key)
    src = Image.open(os.path.join(d, "intro.png")).convert("RGB")
    W, H = src.size
    g = Image.fromarray((grade(src) * 255).astype(np.uint8))
    cx0, cy0, mx, my = W / 2, H / 2, MOUTH[0] * z, MOUTH[1] * z
    total = 0
    for i in range(N_ZOOM):
        u = i / (N_ZOOM - 1)
        subs = []
        for s in np.linspace(-.5, .5, 5 if i else 1):            # sub-frames -> real zoom motion blur
            uu = min(max(u + s * .055 * min(1, u * 4), 0), 1)
            zz, kk = zoom_path(uu)
            subs.append(np.asarray(crop_zoom(g, zz, cx0 + (mx - cx0) * kk, cy0 + (my - cy0) * kk)).astype(np.float32))
        a = np.mean(subs, 0) / 255
        wash = smooth(.55, 1.0, u)                                # blow out to warm light at the end
        glow = np.array([1.0, .74, .32], np.float32)
        xx, yy = grid(W, H)
        r = np.hypot(xx - W / 2, yy - H / 2) / (W * .6)
        a = a * (1 - wash * .85) + glow * wash * (.55 + .45 * (1 - np.clip(r, 0, 1)) ** 1.5)[..., None] * .98
        a = np.clip(a, 0, 1)
        early = u < .55
        total += save_png(Image.fromarray((a * 255).astype(np.uint8)), os.path.join(d, "cine_zoom_%02d.png" % i),
                          112 if early else 96, dither=early)
    return total


# ---------------------------------------------------------------------------- masks / fades / glows
def build_masks(key, z):
    d = os.path.join(ASSETS, key)
    W, H = round(DESIGN_W * z), round(DESIGN_H * z)
    xx, yy = grid(W, H)
    dist = np.hypot((xx - MOUTH[0] * z), (yy - MOUTH[1] * z) * 1.12)
    far = np.hypot(W, H) * .95
    total = 0
    for i in range(N_MASK):
        u = i / (N_MASK - 1)
        r = (1 - (1 - u) ** 2.2) * far * 1.08 + 1
        hole = 1 - smooth(r * .18, r, dist)
        alpha = 1 - hole if i < N_MASK - 1 else np.zeros((H, W), np.float32)
        rgba = np.zeros((H, W, 4), np.uint8)
        rgba[..., 3] = (np.clip(alpha, 0, 1) * 255).astype(np.uint8)
        total += save_png(Image.fromarray(rgba, "RGBA"), os.path.join(d, "cine_mask_%02d.png" % i))
    rgba = np.zeros((H, W, 4), np.uint8)
    rgba[..., 3] = (vignette_alpha(W, H, .78) * 255).astype(np.uint8)
    total += save_png(Image.fromarray(rgba, "RGBA"), os.path.join(d, "cine_vig.png"))
    return total


def radial_sprite(size, color, power=2.2, peak=1.0, core=0.0):
    xx, yy = grid(size, size)
    r = np.hypot(xx - size / 2 + .5, yy - size / 2 + .5) / (size / 2)
    a = np.clip(1 - r, 0, 1) ** power * peak
    if core:
        a = np.maximum(a, np.clip(1 - r / .18, 0, 1) * core)
    rgba = np.zeros((size, size, 4), np.uint8)
    rgba[..., 0], rgba[..., 1], rgba[..., 2] = color
    rgba[..., 3] = (np.clip(a, 0, 1) * 255).astype(np.uint8)
    return Image.fromarray(rgba, "RGBA")


def star_sprite(size):
    """4-point glint used on the title."""
    xx, yy = grid(size, size)
    dx, dy = np.abs(xx - size / 2 + .5) / (size / 2), np.abs(yy - size / 2 + .5) / (size / 2)
    a = np.maximum(np.clip(1 - dx, 0, 1) ** 9 * np.clip(1 - dy * 14, 0, 1),
                   np.clip(1 - dy, 0, 1) ** 9 * np.clip(1 - dx * 14, 0, 1))
    a = np.maximum(a, np.clip(1 - np.hypot(dx, dy) * 3.2, 0, 1) ** 1.6)
    rgba = np.zeros((size, size, 4), np.uint8)
    rgba[..., :3] = (255, 244, 205)
    rgba[..., 3] = (np.clip(a, 0, 1) * 255).astype(np.uint8)
    return Image.fromarray(rgba, "RGBA")


def build_tiles():
    """Flat fade / flash overlays are 16x16 tiles that the game tiles up at run time (nothing big to decode)."""
    d = os.path.join(ASSETS, "cine_tiles")
    os.makedirs(d, exist_ok=True)
    for i in range(N_FADE):
        Image.new("RGBA", (16, 16), (0, 0, 0, round(255 * (i + 1) / N_FADE))).save(os.path.join(d, "fade_%02d.png" % i))
    for i in range(N_WHITE):
        Image.new("RGBA", (16, 16), (255, 244, 214, round(255 * (.92 - .8 * i / (N_WHITE - 1))))).save(os.path.join(d, "white_%02d.png" % i))


def build_glows(key, z):
    d = os.path.join(ASSETS, key)
    total = 0
    for name, size, col, pw, peak, core in (("bloom", 520, (255, 190, 70), 2.0, .85, .0),
                                            ("bloom_s", 260, (255, 200, 90), 2.2, .9, .0),
                                            ("flash", 760, (255, 236, 190), 1.6, 1.0, .9),
                                            ("cool", 420, (110, 150, 255), 2.4, .5, .0)):
        total += save_png(radial_sprite(max(8, round(size * z)), col, pw, peak, core), os.path.join(d, "cine_%s.png" % name))
    total += save_png(star_sprite(max(8, round(300 * z))), os.path.join(d, "cine_star.png"))
    return total


# ---------------------------------------------------------------------------- logo / title frames
def load_logo(key):
    d = os.path.join(ASSETS, key)
    with open(os.path.join(d, "sprites.json")) as f:
        x, y, w, h = json.load(f)["sprites"]["logo_big"]
    return Image.open(os.path.join(d, "sprites.png")).convert("RGBA").crop((x, y, x + w, y + h))


def build_logo(key, z):
    d = os.path.join(ASSETS, key)
    logo = load_logo(key)
    w0, h0 = logo.size
    fw, fh = round(w0 * LOGO_FACTOR), round(h0 * LOGO_FACTOR)
    base = logo.resize((fw, fh), Image.LANCZOS).filter(ImageFilter.UnsharpMask(1.2, 70, 2))
    # a touch of extra metal contrast + warm rim so it reads "polished gold" next to the glow
    arr = np.asarray(base).astype(np.float32) / 255
    rgb, al = arr[..., :3], arr[..., 3:]
    rgb = np.clip((rgb - .5) * 1.08 + .5 + .015, 0, 1)
    base = Image.fromarray((np.concatenate([rgb, al], -1) * 255).astype(np.uint8), "RGBA")
    total = save_png(base, os.path.join(d, "cine_logo.png"))
    # focus-pull arrival frames: big + blurry + translucent -> sharp
    for i, (sc, bl, op) in enumerate(((1.55, 11, .55), (1.28, 5, .82), (1.09, 1.6, 1.0))):
        im = base.resize((round(fw * sc), round(fh * sc)), Image.LANCZOS)
        pad = int(bl * 3 + 2)
        canvas = Image.new("RGBA", (im.width + 2 * pad, im.height + 2 * pad), (0, 0, 0, 0))
        canvas.paste(im, (pad, pad))
        canvas = canvas.filter(ImageFilter.GaussianBlur(bl * z))
        a = np.asarray(canvas).copy()
        a[..., 3] = (a[..., 3] * op).astype(np.uint8)
        total += save_png(Image.fromarray(a, "RGBA"), os.path.join(d, "cine_logo_arrive_%d.png" % i))
    # specular sweep layers (transparent except for the moving glint, masked by the logo's own alpha)
    al = np.asarray(base)[..., 3].astype(np.float32) / 255
    lum = np.asarray(base)[..., :3].astype(np.float32).mean(2) / 255
    xx, yy = grid(fw, fh)
    theta = math.radians(24)
    s = xx * math.cos(theta) + yy * math.sin(theta)
    s0, s1 = s.min() - 70, s.max() + 70
    for i in range(N_SHINE):
        c = s0 + (s1 - s0) * i / (N_SHINE - 1)
        band = np.exp(-((s - c) / (fw * .05)) ** 2) * .95 + np.exp(-((s - c) / (fw * .16)) ** 2) * .22
        a = np.clip(band * al * (.55 + .6 * lum), 0, 1)
        rgba = np.zeros((fh, fw, 4), np.uint8)
        rgba[..., :3] = (255, 246, 214)
        rgba[..., 3] = (a * 255).astype(np.uint8)
        total += save_png(Image.fromarray(rgba, "RGBA"), os.path.join(d, "cine_shine_%02d.png" % i))
    return total


def build_visuals():
    build_tiles()
    for key, z in SCALES:
        sizes = [build_zoom(key, z), build_masks(key, z), build_glows(key, z), build_logo(key, z)]
        print(f"{key}: zoom {sizes[0] // 1024} KB, masks {sizes[1] // 1024} KB, glows {sizes[2] // 1024} KB, "
              f"logo {sizes[3] // 1024} KB")


# ---------------------------------------------------------------------------- cinematic sound
SR = 32000
LENGTH = 21.2
# (seconds)  - must stay in sync with class Cinematic in main.py
CUE = dict(reveal=2.8, dive=7.4, tunnel=9.2, cave=10.8, cart=10.9, lift=11.55,
           splits=(12.3, 12.95, 13.6), merges=(14.35, 14.9, 15.45), impact=16.2,
           shine=(17.0, 18.9), out=20.0)


def build_audio():
    rng = np.random.default_rng(11)
    N = int(LENGTH * SR)
    t = np.arange(N) / SR
    dry = np.zeros((2, N), np.float32)
    send = np.zeros(N, np.float32)

    def sos(kind, fc):
        return signal.butter(2, fc, kind, fs=SR, output="sos")

    def lp(x, fc):
        return signal.sosfilt(sos("low", fc), x)

    def hp(x, fc):
        return signal.sosfilt(sos("high", fc), x)

    def bp(x, lo, hi):
        return signal.sosfilt(signal.butter(2, [lo, hi], "band", fs=SR, output="sos"), x)

    def noise(n):
        return rng.standard_normal(n).astype(np.float32)

    def put(sig, t0, gain=1.0, pan=0.0, rev=0.0):
        i0 = int(t0 * SR)
        if i0 >= N:
            return
        sig = sig[:N - i0] * gain
        a = (pan + 1) * math.pi / 4
        dry[0, i0:i0 + len(sig)] += sig * math.cos(a)
        dry[1, i0:i0 + len(sig)] += sig * math.sin(a)
        if rev:
            send[i0:i0 + len(sig)] += sig * rev

    def tl(dur):
        return np.arange(int(dur * SR)) / SR

    def env_ad(dur, att, dec):
        x = tl(dur)
        return np.minimum(1, x / max(att, 1e-4)) * np.exp(-np.maximum(0, x - att) / dec)

    def curve(points, dur):
        xs, ys = zip(*points)
        return np.interp(tl(dur), xs, ys).astype(np.float32)

    def bell(f, dur=1.6, partials=(1, 2.0, 3.01, 4.2), dec=.55):
        x = tl(dur)
        out = np.zeros_like(x)
        for k, p in enumerate(partials):
            out += np.sin(2 * math.pi * f * p * x) * math.exp(-k * .45) * np.exp(-x / (dec / (1 + k * .6)))
        return (out * np.minimum(1, x / .004)).astype(np.float32)

    def sine_sweep(f0, f1, dur, expo=True):
        x = tl(dur)
        f = f0 * (f1 / f0) ** (x / dur) if expo else f0 + (f1 - f0) * x / dur
        return np.sin(2 * math.pi * np.cumsum(f) / SR).astype(np.float32)

    def swept_noise(dur, f0, f1, width=.7):
        """band-limited noise whose centre frequency glides f0 -> f1 (cross-faded filter bank)."""
        cs = np.geomspace(f0, f1, 7)
        base = noise(int(dur * SR))
        out = np.zeros_like(base)
        x = tl(dur) / dur
        for k, c in enumerate(cs):
            w = np.exp(-((x - k / 6) / .18) ** 2)
            out += bp(base, c / 1.5, min(c * 1.5, SR / 2 - 100)) * w
        return out

    # ---- Act I : dark underground ---------------------------------------------------------
    drone = np.zeros(N, np.float32)
    for f, a in ((41.2, 1.0), (55.0, .7), (82.4, .35), (61.7, .25)):
        drone += (np.sin(2 * math.pi * f * t + 2 * np.sin(2 * math.pi * .07 * t)) * a).astype(np.float32)
    drone += lp(noise(N), 140) * 6
    de = np.interp(t, [0, 2.8, 6.8, 9.0, 10.8, 15.0, 16.1, 16.4, 20.2, 21.2],
                   [0, .30, .40, .62, .30, .36, .50, .12, .10, 0]).astype(np.float32)
    put(drone * de, 0, .55)
    for t0, f, pan in ((.9, 2150, -.5), (1.75, 1760, .4), (2.3, 2480, -.2), (4.6, 1980, .6), (6.1, 2200, -.4)):
        x = tl(.5)
        put(np.sin(2 * math.pi * (f - 300 * x) * x) * np.exp(-x / .05), t0, .28, pan, .9)
    for t0, f in ((1.3, 95), (2.35, 120)):
        x = tl(.9)
        saw = signal.sawtooth(2 * math.pi * np.cumsum(f * (1 + .35 * x / .9) * (1 + .03 * np.sin(2 * math.pi * 23 * x))) / SR)
        put(lp(saw.astype(np.float32), 500) * env_ad(.9, .25, .3), t0, .16, .3, .5)

    # ---- Act II : the reveal --------------------------------------------------------------
    saws = sum(signal.sawtooth(2 * math.pi * f * tl(5) ) for f in (55, 55.5, 82.5, 110.2)).astype(np.float32)
    braam = (lp(saws, 260) * np.exp(-tl(5) / 4) + lp(saws, 1400) * np.exp(-tl(5) / .9)) * np.minimum(1, tl(5) / .25)
    put(braam, CUE["reveal"], .26, 0, .35)
    x = tl(3.2)
    shim = sum(np.sin(2 * math.pi * f * x) for f in (2093, 2637, 3136, 3951)) * (.5 + .5 * np.sin(2 * math.pi * 5.5 * x))
    put(shim.astype(np.float32) * env_ad(3.2, 1.2, 1.4), CUE["reveal"] + .15, .05, 0, 1.0)
    put(swept_noise(4.5, 300, 900) * curve([(0, 0), (1, .5), (3.2, .5), (4.5, 0)], 4.5), CUE["reveal"], .13, 0, .3)
    put(swept_noise(1.1, 500, 6500) * curve([(0, 0), (1.0, 1), (1.1, 0)], 1.1), 6.3, .22, 0, .4)
    put(sine_sweep(180, 1500, 1.1) * curve([(0, 0), (1.0, .7), (1.1, 0)], 1.1), 6.3, .10, 0, .5)

    # ---- Act III : the dive ---------------------------------------------------------------
    put(swept_noise(3.0, 220, 4200) * curve([(0, 0), (1.5, .5), (1.8, 1), (2.2, .55), (3.0, 0)], 3.0), CUE["dive"], .34, 0, .35)
    put(sine_sweep(90, 700, 1.9) * curve([(0, 0), (1.7, .8), (1.9, 0)], 1.9), CUE["dive"], .13, 0, .3)
    rumble = lp(noise(int(2.4 * SR)), 170) * curve([(0, 0), (.4, 1), (1.7, 1.3), (2.4, 0)], 2.4)
    put(rumble, 8.7, 1.1, 0, .15)
    tk, gap = 8.95, .24
    while tk < CUE["cave"] - .05:                               # rail clacks that accelerate
        x = tl(.07)
        put(bp(noise(len(x)), 900, 3200) * np.exp(-x / .012), tk, .32, rng.uniform(-.4, .4), .25)
        put(np.sin(2 * math.pi * 70 * x) * np.exp(-x / .03), tk, .22, 0)
        tk += gap
        gap = max(.085, gap * .93)
    # ---- break-through ---------------------------------------------------------------------
    x = tl(1.2)
    put(sine_sweep(110, 42, 1.2) * np.exp(-x / .5), CUE["cave"], .55, 0, .3)
    put(swept_noise(1.4, 4000, 500) * env_ad(1.4, .01, .4), CUE["cave"], .2, 0, .6)
    for k, f in enumerate((392, 587, 784)):
        put(bell(f, 2.4, dec=.9), CUE["cave"] + .05 + k * .09, .10, (-.5, 0, .5)[k], 1.0)

    # ---- Act IV : divide & conquer ----------------------------------------------------------
    pad = (lp(signal.sawtooth(2 * math.pi * 55 * t) + signal.sawtooth(2 * math.pi * 82.4 * t * 1.003), 420)
           * np.interp(t, [10.8, 12.0, 15.6, 16.1], [0, .7, 1.0, 0])).astype(np.float32)
    put(pad, 0, .09, 0, .4)
    cart = lp(noise(int(.9 * SR)), 420) * curve([(0, .3), (.5, .9), (.9, 0)], .9)
    put(cart, CUE["cart"], .22, -.2, .2)
    tk, gap = CUE["cart"], .13
    while tk < CUE["lift"] - .04:
        put(bp(noise(int(.06 * SR)), 800, 2600) * np.exp(-tl(.06) / .011), tk, .22, -.3, .2)
        tk += gap
        gap *= 1.12
    x = tl(.4)
    put(np.sin(2 * math.pi * 75 * x) * np.exp(-x / .12), CUE["lift"] - .02, .5, 0, .1)
    put(sine_sweep(500, 3200, .28) * env_ad(.28, .02, .2), CUE["lift"], .12, 0, .7)
    for k, t0 in enumerate(CUE["splits"]):
        x = tl(.25)
        put(hp(noise(len(x)), 1400) * np.exp(-x / .04), t0, .5, 0, .35)
        put(sine_sweep(160, 55, .3) * np.exp(-tl(.3) / .1), t0, .5, 0)
        for s, pan in ((1, -.7), (1.5, .7)):
            put(bell((293.66, 349.23, 440)[k] * s, 1.5, (1, 2.76, 5.4), .5), t0 + .02, .13, pan, .8)
    for k, t0 in enumerate(CUE["merges"]):
        f = (523.25, 659.25, 783.99)[k]
        put(bell(f, 2.2, (1, 2, 3, 4.2), .8), t0, .17, (-.4, .4, 0)[k], 1.0)
        put(bell(f * 1.5, 2.0, (1, 2, 3), .6), t0 + .06, .09, (.5, -.5, 0)[k], 1.0)
        put(sine_sweep(f * .5, f * 2, .5) * env_ad(.5, .4, .1), t0 - .2, .05, 0, .6)
    for t0 in np.sort(rng.uniform(11.9, 15.9, 26)):             # nugget tinkles
        f = rng.choice([2093, 2349, 2637, 3136, 3520])
        x = tl(.35)
        put(np.sin(2 * math.pi * f * x) * np.exp(-x / .07), float(t0), .05, rng.uniform(-.8, .8), .8)
    put(swept_noise(2.1, 300, 7000) * curve([(0, 0), (1.7, 1), (2.1, 0)], 2.1), 14.15, .26, 0, .3)
    put(sine_sweep(220, 2200, 2.1) * curve([(0, 0), (1.9, .8), (2.1, 0)], 2.1), 14.15, .09, 0, .5)
    put(swept_noise(.38, 7000, 400) * curve([(0, 0), (.38, 1)], .38), CUE["impact"] - .4, .22, 0, .2)

    # ---- Act V : the title ----------------------------------------------------------------
    T0 = CUE["impact"]
    x = tl(3.2)
    put(np.sin(2 * math.pi * np.cumsum(28 + 38 * np.exp(-x / .35)) / SR) * np.exp(-x / 1.15), T0, 1.0, 0, .25)
    put(lp(noise(int(1.2 * SR)), 900) * np.exp(-tl(1.2) / .3), T0, .6, 0, .3)
    x = tl(3.4)
    metal = sum(np.sin(2 * math.pi * 196 * p * x) * np.exp(-x / (2.4 / (1 + i * .5))) / (1 + i * .5)
                for i, p in enumerate((1, 2.756, 5.404, 8.933, 13.34)))
    put((metal * np.minimum(1, x / .003)).astype(np.float32), T0, .22, 0, .8)
    put(hp(noise(int(2.4 * SR)), 3200) * np.exp(-tl(2.4) / .55), T0, .13, 0, .6)
    x = tl(4.4)
    chord = sum(lp(signal.sawtooth(2 * math.pi * f * x + ph).astype(np.float32), 900) for f, ph in
                ((65.4, 0), (98.0, 1), (130.8, 2), (164.8, 3), (196.0, 4)))
    put(chord * env_ad(4.4, 1.1, 3.0) * np.interp(x, [0, 3.6, 4.4], [1, 1, 0]), T0 + .15, .06, 0, .7)
    for t0 in np.sort(np.concatenate([rng.uniform(T0 + .05, T0 + 1.4, 34), rng.uniform(T0 + 1.4, T0 + 3.6, 22)])):
        put(hp(noise(int(.03 * SR)), 3500) * np.exp(-tl(.03) / .006), float(t0), .2, rng.uniform(-.9, .9), .3)
    for t0 in np.sort(rng.uniform(T0 + .3, T0 + 3.4, 12)):
        f = rng.choice([3136, 3951, 4699, 5274])
        x = tl(.4)
        put(np.sin(2 * math.pi * f * x) * np.exp(-x / .09), float(t0), .045, rng.uniform(-.8, .8), 1.0)
    for k, t0 in enumerate(CUE["shine"]):
        put(swept_noise(.95, 1200, 9000) * curve([(0, 0), (.5, 1), (.95, 0)], .95), t0 - .05, .12 - k * .04, 0, .5)
        put(bell(2637 if k == 0 else 3136, 1.8, (1, 2, 3.01), .6), t0 + .78, .09, .3, 1.0)

    # ---- reverb + master ---------------------------------------------------------------------
    ir_n = int(2.2 * SR)
    ir = [lp(noise(ir_n), 5500) * np.exp(-np.arange(ir_n) / SR / .6) for _ in range(2)]
    wet = np.stack([signal.fftconvolve(send, ir[c])[:N] for c in range(2)]) * .045
    mix = dry + wet.astype(np.float32)
    mix *= np.interp(t, [0, .3, CUE["out"] - .1, CUE["out"] + .95, LENGTH], [0, 1, 1, 0, 0]).astype(np.float32)
    mix = np.tanh(mix * 1.15)
    mix *= .72 / max(1e-6, np.abs(mix).max())
    pcm = (mix.T * 32767).astype("<i2")
    out = os.path.join(ASSETS, "audio")
    os.makedirs(out, exist_ok=True)
    path = os.path.join(out, "gold_rush_intro.wav")
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    print("audio:", os.path.getsize(path) // 1024, "KB", f"{LENGTH:.1f}s")


if __name__ == "__main__":
    if "--no-audio" not in sys.argv:
        build_audio()
    if "--no-art" not in sys.argv:
        build_visuals()
