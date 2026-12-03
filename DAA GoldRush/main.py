"""GOLD RUSH - DAA project: Divide and Conquer MIN-MAX as a mining game.""" 

import json                        # save/load high scores and progress
import math                        # math functions (floor, sqrt, sin, cos)
import os                          # file and folder paths (assets/ folder)
import random                      # random numbers (gold values)
import sys                         # system functions (e.g. exit the program)
import time                        # clock for the cinematic intro
import tkinter as tk               # GUI library: window, buttons, canvas
import tkinter.font as tkfont      # set text fonts and sizes
from tkinter import messagebox     # pop-up dialog boxes


# =====================================================================
# THE ALGORITHM  -  Divide and Conquer: minimum + maximum together
# =====================================================================


# Records each algorithm step for the Algorithm Lab visualization.
def log_step(stats, kind, node, low, high, text, vals=(), mid=None, res=None):
    """Record one step of the REAL execution. The Algorithm Lab replays exactly these steps."""
    if res:
        stats["cur"] = res
    stats["trace"].append({"kind": kind, "node": node, "low": low, "high": high, "mid": mid,
                           "text": text, "vals": vals, "comps": stats["comparisons"],
                           "divs": stats["divisions"], "cur": stats["cur"]})

# Finds the smallest and largest numbers in the array.
def find_min_max(arr, low, high, stats):
    """Return (minimum, maximum) of arr[low..high] using Divide and Conquer.
    stats["comparisons"] counts every element-to-element comparison made."""
    
    # Shows how the array is divided into smaller parts.
    node = len(stats["nodes"])
    parent = stats["stack"][-1] if stats["stack"] else None
    stats["nodes"][node] = {"low": low, "high": high, "parent": parent, "kids": [],
                            "depth": len(stats["stack"]), "res": None}
    
    # Links the new node to its parent.
    if parent is not None:
        stats["nodes"][parent]["kids"].append(node)

    
    if low == high:         # BASE CASE 1: one element -> 0 comparisons
        mn = mx = arr[low]
        log_step(stats, "single", node, low, high,
                 f"This group has one nugget: {mn} g. It is both the lightest and heaviest. No comparison is needed.",
                 (mn,), res=(mn, mx))
        
    elif high == low + 1:  # BASE CASE 2: two elements -> 1 comparison
        stats["comparisons"] += 1
        if arr[low] < arr[high]:
            mn, mx = arr[low], arr[high]
        else:
            mn, mx = arr[high], arr[low]
        log_step(stats, "pair", node, low, high,
                 f"Compare {arr[low]} g and {arr[high]} g once. The lighter is {mn} g; the heavier is {mx} g. Add 1 comparison.",
                 (arr[low], arr[high]), res=(mn, mx))
    else:                                            # RECURSIVE CASE
        mid = (low + high) // 2                      # 1. middle index
        stats["divisions"] += 1
        log_step(stats, "divide", node, low, high,
                 f"Split positions {low}-{high} into two groups: {low}-{mid} on the left and {mid + 1}-{high} on the right. "
                 "Splitting does not compare any weights.", mid=mid)
        stats["stack"].append(node)
        lmin, lmax = find_min_max(arr, low, mid, stats)          # 2. conquer the left half
        rmin, rmax = find_min_max(arr, mid + 1, high, stats)     # 3. conquer the right half
        stats["stack"].pop()
        stats["comparisons"] += 1                    # 4. compare the two minimums
        mn = lmin if lmin < rmin else rmin
        log_step(stats, "cmp_min", node, low, high,
                 f"Compare the lightest from each group: {lmin} g and {rmin} g. Keep {mn} g for positions {low}-{high}. Add 1 comparison.",
                 (lmin, rmin), res=(mn, None))
        stats["comparisons"] += 1                    # 5. compare the two maximums
        mx = lmax if lmax > rmax else rmax
        log_step(stats, "cmp_max", node, low, high,
                 f"Compare the heaviest from each group: {lmax} g and {rmax} g. Keep {mx} g for positions {low}-{high}. Add 1 comparison.",
                 (lmax, rmax), res=(mn, mx))
        log_step(stats, "merge", node, low, high,
                 f"Positions {low}-{high} are solved: lightest {mn} g, heaviest {mx} g. Pass these results back. No extra comparison.",
                 (mn, mx), res=(mn, mx))
    stats["nodes"][node]["res"] = (mn, mx)
    return mn, mx


def run_algorithm(arr):
    """Run find_min_max on the whole array and return all statistics + the execution trace."""
    if not arr:
        raise ValueError("The mining area has no nuggets.")
    stats = {"comparisons": 0, "divisions": 0, "trace": [], "nodes": {}, "stack": [], "cur": (None, None)}
    log_step(stats, "original", None, 0, len(arr) - 1,
             f"Start with {len(arr)} nuggets. Find the lightest and heaviest by splitting the list, solving each group, and combining the results.")
    mn, mx = find_min_max(arr, 0, len(arr) - 1, stats)
    log_step(stats, "final", None, 0, len(arr) - 1,
             f"All done! The lightest nugget is {mn} g (green); the heaviest is {mx} g (gold). "
             f"We compared weights {stats['comparisons']} times.", (mn, mx), res=(mn, mx))
    stats["min"], stats["max"] = mn, mx
    return stats


# =====================================================================
# 2. ARTWORK
# =====================================================================
BG, PANEL2, EDGE = "#070C17", "#13213A", "#2B3F5E"
GOLD, BGOLD, DGOLD, CREAM, BROWN = "#F5C542", "#FFD76A", "#A97818", "#F6E7C1", "#2B1A05"
GREEN, RED, WHITE, MUTED = "#3BE38A", "#FF6577", "#F5F7FB", "#9AA6BD"
BLUE, VIOLET = "#4FB3FF", "#C27BFF"            # level colours + the left / right halves in the lab

LEVELS = {
    "BEGINNER":     {"n": 6,  "hi": 100,  "color": GREEN, "style": "green", "art": "beginner", "base": 300,
                     "tip": "A small, friendly tunnel to warm up."},
    "EXPLORER":     {"n": 10, "hi": 500,  "color": BLUE, "style": "blue", "art": "explorer", "base": 600,
                     "tip": "A deeper shaft with heavier gold."},
    "MASTER MINER": {"n": 16, "hi": 1000, "color": VIOLET, "style": "violet", "art": "master", "base": 1000,
                     "tip": "The ultimate challenge for real experts."},
}
SPEEDS = {"Slow": 1500, "Normal": 800, "Fast": 300}      # milliseconds per animation step
NAV = [("Home", "home", "home"), ("Play Game", "play", "gamepad"), ("Levels", "levels", "bars"),
       ("Algorithm Lab", "lab", "code"), ("How to Play", "how", "book"), ("Statistics", "stats", "pie")]
PHASE = {"original": "START WITH THE NUGGETS", "divide": "DIVIDE - SPLIT INTO TWO GROUPS",
         "single": "CONQUER - ONE NUGGET LEFT", "pair": "CONQUER - COMPARE TWO NUGGETS",
         "cmp_min": "COMBINE - KEEP THE LIGHTER ONE", "cmp_max": "COMBINE - KEEP THE HEAVIER ONE",
         "merge": "GROUP SOLVED - RETURN THE RESULTS", "final": "FINAL RESULT - MISSION COMPLETE"}
TIPS = ("Tip: Divide and Conquer finds BOTH the min and the max with only about 3n/2 - 2 comparisons.",
        "Tip: every wrong guess costs 60 points. Look at all the weights before you click!",
        "Tip: open the Algorithm Lab after a round to replay the exact same nuggets step by step.",
        "Tip: Master Miner has 16 nuggets - the recursion tree gets 4 levels deep.")
XP_STEP = 250                                        # XP needed for every new miner level

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, "assets")
SAVE = os.path.join(HERE, "gold_rush_save.json")
DESIGN_W, DESIGN_H = 1280, 720                       # every screen is laid out on this size ...
SCALES = (("s070", .70), ("s085", .85), ("s100", 1.0), ("s120", 1.2), ("s150", 1.5))   # ... then shown at one of these
CL, CR = 272, 1256                                   # left / right edge of the page content
NUG_SIZES = (16, 24, 32, 40, 48, 56, 66, 78, 92)    # pre-rendered nugget sizes
BTN_H = (36, 44, 52, 64)                            # pre-rendered button heights


def mix(a, b, t):
    """Blend colour a towards colour b (t = 0..1)."""
    t = max(0.0, min(1.0, t))
    ca = [int(a[i:i + 2], 16) for i in (1, 3, 5)]
    cb = [int(b[i:i + 2], 16) for i in (1, 3, 5)]
    return "#%02x%02x%02x" % tuple(int(ca[i] + (cb[i] - ca[i]) * t) for i in range(3))


def rrect(c, x1, y1, x2, y2, r=14, **kw):
    """Rounded rectangle (a smoothed polygon)."""
    pts = [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2, x2 - r, y2,
           x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]
    return c.create_polygon(pts, smooth=True, **kw)


def load_fonts():
    """Let Tk use the bundled Cinzel font without installing it (Windows). Elsewhere Georgia is used."""
    if os.name != "nt":
        return
    try:
        import ctypes
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(1)        # sharp, not blurry, on HiDPI screens
        except (AttributeError, OSError):
            ctypes.windll.user32.SetProcessDPIAware()
        for name in ("Cinzel-Bold.ttf", "Cinzel-Black.ttf"):
            ctypes.windll.gdi32.AddFontResourceExW(os.path.join(ASSETS, "fonts", name), 0x10, 0)
    except (AttributeError, OSError):
        pass


class Art:
    """All images for one UI scale. Small pieces live in one sprite sheet; panels and buttons are
    assembled from 9-slice / 3-slice pieces at exactly the size needed (Tk cannot resize images)."""

    def __init__(self, key, scale):
        self.dir, self.s = os.path.join(ASSETS, key), scale
        with open(os.path.join(self.dir, "sprites.json")) as f:
            meta = json.load(f)
        self.boxes, self.pmeta = meta["sprites"], meta["panels"]
        self.sheet = tk.PhotoImage(file=os.path.join(self.dir, "sprites.png"))
        self.blank = tk.PhotoImage(width=1, height=1)
        self.cache = {}                                    # PhotoImages must stay referenced

    def file(self, name):
        if name not in self.cache:
            self.cache[name] = tk.PhotoImage(file=os.path.join(self.dir, name + ".png"))
        return self.cache[name]

    def paste(self, dst, name, x1, y1, x2=None, y2=None):
        sx, sy, w, h = self.boxes[name]
        args = [str(dst), "copy", str(self.sheet), "-from", sx, sy, sx + w, sy + h, "-to", x1, y1]
        if x2 is not None:
            if x2 <= x1 or y2 <= y1:
                return
            args += [x2, y2]                               # a -to box larger than the piece tiles it
        dst.tk.call(*args)

    def sprite(self, name):
        if name not in self.cache:
            _, _, w, h = self.boxes[name]
            im = tk.PhotoImage(width=w, height=h)
            self.paste(im, name, 0, 0)
            self.cache[name] = im
        return self.cache[name]

    def size(self, name):
        return self.boxes[name][2] / self.s, self.boxes[name][3] / self.s

    def panel(self, style, w, h):
        k, m = self.pmeta[style]
        W, H = max(2 * k, round(w * self.s) + 2 * m), max(2 * k, round(h * self.s) + 2 * m)
        key = ("p", style, W, H)
        if key not in self.cache:
            im, p = tk.PhotoImage(width=W, height=H), "p_%s_" % style
            self.paste(im, p + "c", k, k, W - k, H - k)
            self.paste(im, p + "t", k, 0, W - k, k)
            self.paste(im, p + "b", k, H - k, W - k, H)
            self.paste(im, p + "l", 0, k, k, H - k)
            self.paste(im, p + "r", W - k, k, W, H - k)
            for corner, x, y in (("tl", 0, 0), ("tr", W - k, 0), ("bl", 0, H - k), ("br", W - k, H - k)):
                self.paste(im, p + corner, x, y)
            self.cache[key] = im
        return self.cache[key]

    def button(self, style, h, w):
        p = "b_%s_%d_" % (style, h)
        lw, H = self.boxes[p + "l"][2:]
        rw = self.boxes[p + "r"][2]
        W = max(round(w * self.s), lw + rw)
        key = ("b", style, h, W)
        if key not in self.cache:
            im = tk.PhotoImage(width=W, height=H)
            self.paste(im, p + "m", lw, 0, W - rw, H)
            self.paste(im, p + "l", 0, 0)
            self.paste(im, p + "r", W - rw, 0)
            self.cache[key] = im
        return self.cache[key]


# =====================================================================
# 2b. CINEMATIC INTRO  -  plays once at start-up, then fades into the main menu
# =====================================================================
class Cinematic:
    """A 20 second real-time cinematic:  dark mine  ->  night-time reveal of the gold mine  ->  camera
    dives into the tunnel  ->  16 nuggets split and recombine (Divide and Conquer: they are the same 16
    nuggets, and the same split / keep-lightest-and-heaviest steps, as find_min_max)  ->  GOLD RUSH title.

    * Everything is TIME based (not frame counted): a slow PC simply drops frames, the story still ends on
      time and the sound stays in sync.
    * Big pre-rendered images (assets/sXXX/cine_*.png) are streamed just-in-time and freed again, so the
      intro never holds more than a handful of them in memory and never stalls the start-up.
    * Any key / mouse click skips it.  If anything goes wrong the cinematic ends and the menu opens.
    * It only draws on the canvas: no game state, setting or algorithm is touched.
    The tools/build_intro_assets.py script creates the art + sound; its CUE table matches the times below."""

    FPS = 30
    # ---- timeline (seconds from the start) --------------------------------------------------
    T_REVEAL, T_REVEAL_END = 2.8, 5.6          # torch-light spreads over the mountain mine
    T_DIVE, T_TUNNEL, T_CAVE = 7.4, 9.2, 10.8  # push-in on the tunnel / rush through it / break into the cavern
    T_LIFT = 11.55                             # nuggets leave the cart
    SPLITS = (12.3, 12.95, 13.6)               # DIVIDE   16 -> 2x8 -> 4x4 -> 8x2
    MERGES = (14.35, 14.9, 15.45)              # COMBINE  keep the lightest + heaviest of every group
    T_IMPACT = 16.2                            # the last two nuggets collide -> title
    SHINE = (17.0, 18.9)
    T_OUT, T_END = 20.0, 20.6                  # fade out, then the menu
    N_ZOOM, N_MASK, N_FADE, N_WHITE, N_SHINE = 18, 26, 8, 6, 14
    VP = (640, 372)                            # vanishing point of the tunnel
    BAR = 64                                   # letter-box bar height (layout units)
    SKIP_AFTER, SKIP_FADE, MENU_FADE = 1.0, .4, .7      # a click / key in the first second never skips
    LOGO_AT = (640, 338)
    # sparkles on the gold in the painting (layout units, measured on assets/*/intro.png)
    GLINTS = ((931, 371), (974, 367), (881, 385), (867, 359), (1019, 383), (726, 579), (796, 607), (1218, 517),
              (1111, 477), (1051, 460), (856, 454), (813, 472), (1055, 491))
    LANTERNS = ((672, 300), (826, 352))
    SPACING, YOFF, RAD = (0, 430, 250, 134), (0, 6, 22, 52), (92, 54, 34, 17)
    DARK = "#04060b"

    # ------------------------------------------------------------------ set-up
    @classmethod
    def create(cls, app):
        """The cinematic for this app, or None (classic intro screen) if it is switched off or files are missing."""
        if "--no-intro" in sys.argv or os.environ.get("GOLD_RUSH_NO_INTRO"):
            return None
        need = ("cine_zoom_00.png", "cine_mask_00.png", "cine_logo.png", "cine_vig.png")
        for key, _ in SCALES:
            if key != "s150" and not all(os.path.exists(os.path.join(ASSETS, key, f)) for f in need):
                return None                                    # (on 1920x1080 the cinematic reuses the s120 art)
        if not os.path.exists(os.path.join(ASSETS, "cine_tiles", "fade_00.png")):
            return None
        return cls(app)

    def __init__(self, app):
        self.app, self.root, self.cv = app, app.root, app.cv
        self.t0 = self.job = self.skip_t0 = self.end_t0 = None      # None = not started yet
        self.running = self.fading_in = False
        self.guard_until = 0.0                    # clicks are swallowed until then (no accidental menu clicks)
        self.geo = self.art = None
        self.pool, self.layer, self.static, self.held = {}, {}, None, {}
        self.snd = self.proc = self.keyid = None
        self.last, self.cost, self.lite = 0.0, 0.0, False   # lite = slow PC: cheaper effects, same story
        self.errors, self.slow_loads, self.logged = 0, 0, set()
        self.table = self.schedule()
        self.managed = {n for n, _, _ in self.table}
        self.story()
        self.dust, self.sparks, self.fired = [], [], set()
        self.rng = random.Random(5)
        self.glint_t = [(self.rng.uniform(0, 3), self.rng.randrange(len(self.GLINTS))) for _ in range(9)]
        self.stars = [(self.rng.uniform(770, 1270), self.rng.uniform(72, 190), self.rng.uniform(0, 6.3)) for _ in range(34)]
        self.rocks = self.make_rocks()

    def start(self):
        self.running = True
        self.cv.configure(bg="#000000")
        self.keyid = self.root.bind("<Key>", self.on_key, add="+")
        try:
            self.cv.focus_set()
        except tk.TclError:
            pass
        import atexit
        atexit.register(self.audio_stop)
        self.job = self.root.after(16, self.step)

    # ------------------------------------------------------------------ small helpers
    @staticmethod
    def sm(x):
        x = max(0.0, min(1.0, x))
        return x * x * (3 - 2 * x)

    @staticmethod
    def eo(x):
        x = max(0.0, min(1.0, x))
        return 1 - (1 - x) ** 3

    @staticmethod
    def lerp(a, b, k):
        return a + (b - a) * k

    def P(self, x, y):
        return self.ox + x * self.z, self.oy + y * self.z

    def flat(self, pts):
        o = []
        for x, y in pts:
            o += (self.ox + x * self.z, self.oy + y * self.z)
        return o

    def poly(self, pts, fill, tag="cdyn", outline="", w=1):
        return self.cv.create_polygon(self.flat(pts), fill=fill, outline=outline, width=self.app.lw(w), tags=tag)

    def line(self, pts, fill, w=1, tag="cdyn", cap="round"):
        return self.cv.create_line(self.flat(pts), fill=fill, width=self.app.lw(w), capstyle=cap, joinstyle="round", tags=tag)

    def oval(self, x, y, rx, ry=None, fill="", outline="", w=1, tag="cdyn"):
        ry = rx if ry is None else ry
        x1, y1 = self.P(x - rx, y - ry)
        x2, y2 = self.P(x + rx, y + ry)
        return self.cv.create_oval(x1, y1, x2, y2, fill=fill, outline=outline, width=self.app.lw(w), tags=tag)

    def rect(self, x1, y1, x2, y2, fill, tag="cdyn"):
        a, b = self.P(x1, y1)
        c, d = self.P(x2, y2)
        return self.cv.create_rectangle(a, b, c, d, fill=fill, outline="", tags=tag)

    def spr(self, name, x, y, tag="cdyn"):
        return self.cv.create_image(*self.P(x, y), image=self.art.sprite(name), tags=tag)

    def file(self, name):
        im = self.pool.get(name)
        if im is None:
            t0 = time.perf_counter()
            try:
                if name.startswith(("cine_fade_", "cine_white_")):
                    im = self.tiled(name, self.W, self.H)              # covers the whole window, not just the picture area
                else:
                    im = tk.PhotoImage(file=os.path.join(self.art.dir, name + ".png"))
            except (tk.TclError, OSError):
                import traceback
                self.log("cannot load %s\n%s" % (name, traceback.format_exc()))
                im = self.art.blank                              # a missing picture must not end the intro
            self.pool[name] = im
            if time.perf_counter() - t0 > .12:                   # this PC decodes big PNGs slowly
                self.slow_loads += 1
                self.lite = self.lite or self.slow_loads >= 3
        return im

    @staticmethod
    def tiled(name, w, h):
        """A full-screen black (fade) or white (flash) overlay: Tk tiles one 16x16 picture, nothing big is decoded."""
        tile = tk.PhotoImage(file=os.path.join(ASSETS, "cine_tiles", "%s_%s.png" % (name.split("_")[1], name[-2:])))
        im = tk.PhotoImage(width=w, height=h)
        im.tk.call(str(im), "copy", str(tile), "-to", 0, 0, w, h)
        return im

    def pic(self, name, x, y, tag="cdyn"):
        return self.cv.create_image(*self.P(x, y), image=self.file(name), tags=tag)

    def text(self, x, y, s, size, kind, color, anchor="center", tag="cdyn2"):
        px = max(7, round(size * self.z))
        return self.cv.create_text(*self.P(x, y), text=s, font=self.app.font(px, kind), fill=color, anchor=anchor, tags=tag)

    def nug_d(self, d):
        return min(NUG_SIZES, key=lambda v: abs(v - d))

    # ------------------------------------------------------------------ asset streaming
    def schedule(self):
        """(file, first-needed, last-needed) for every big image, so they can be loaded just before they show."""
        R0, R1 = self.T_REVEAL, self.T_REVEAL_END
        tb = [("cine_zoom_00", R0 - 1.6, self.T_DIVE + .25), ("cine_vig", self.T_TUNNEL - 1.8, 99), ("cine_logo", self.T_IMPACT - 1.5, 99)]
        tb += [("cine_zoom_%02d" % i, self.T_DIVE + i * .1 - .05, self.T_DIVE + i * .1 + .2) for i in range(1, self.N_ZOOM)]
        n = self.N_MASK - 1
        tb += [("cine_mask_%02d" % i, R0 + (R1 - R0) * (i / n) - .1, R0 + (R1 - R0) * ((i + 1) / n) + .1) for i in range(n)]
        tb += [("cine_white_%02d" % i, self.T_CAVE - .2 + i * .06, self.T_CAVE + i * .06 + .12) for i in range(self.N_WHITE)]
        tb += [("cine_white_%02d" % i, self.T_IMPACT - .3 + i * .06, self.T_IMPACT + i * .06 + .12) for i in range(self.N_WHITE)]
        tb += [("cine_logo_arrive_%d" % i, self.T_IMPACT - 1.2, self.T_IMPACT + .3) for i in range(3)]
        tb += [("cine_shine_%02d" % i, s - 1.0 + i * .07, s + (i + 1) * .07 + .1) for s in self.SHINE for i in range(self.N_SHINE)]
        n = self.N_FADE
        tb += [("cine_fade_%02d" % i, self.T_OUT + (i - 1) * .07 - .2, self.T_OUT + (i + 1) * .07 + .1) for i in range(n)]
        tb += [("cine_fade_%02d" % i, (n - i - 2) * .11 - .1, (n - i) * .11 + .1) for i in range(n)]
        tb += [("cine_fade_%02d" % i, self.T_REVEAL - .4 + i * .05 - .1, self.T_REVEAL - .4 + (i + 2) * .05 + .1) for i in range(n)]
        return sorted(tb, key=lambda r: r[1])

    def skipped(self, name):
        """In lite mode the camera push-in uses every 2nd frame and the reveal every 3rd mask."""
        if not self.lite:
            return False
        if name.startswith("cine_zoom_"):
            return int(name[-2:]) % 2 == 1
        if name.startswith("cine_mask_"):
            return int(name[-2:]) % 3 != 0
        return False

    def stream(self, t):
        """Load at most ONE upcoming image per frame and free the ones no longer needed."""
        keep = {n for n, a, b in self.table if a - .8 <= t <= b + .15}
        for name in [n for n in self.pool if n in self.managed and n not in keep]:
            del self.pool[name]
        for name, a, b in self.table:
            if name not in self.pool and a - .8 <= t <= b and not self.skipped(name):
                self.file(name)
                break

    # ------------------------------------------------------------------ geometry / layers
    def geometry(self):
        c = self.cv
        W, H = max(c.winfo_width(), 200), max(c.winfo_height(), 150)
        key, z = self.app.pick_scale(W, H)
        if key == "s150":                                      # 1920x1080: play the cinematic at s120, centred (black frame)
            key, z = "s120", 1.2
        if key not in self.app.arts:
            self.app.arts[key] = Art(key, z)
        geo = (W, H, key, z)
        if geo != self.geo:
            if self.geo and self.geo[2] != key:
                self.pool.clear()                              # images of another scale
            self.geo, self.layer, self.static, self.held = geo, {}, None, {}
            c.delete("all")
            for n in [n for n in self.pool if n.startswith(("cine_fade_", "cine_white_"))]:
                del self.pool[n]                               # window size changed: tile them again
        self.W, self.H, self.z = W, H, z
        self.art = self.app.arts[key]
        self.ox, self.oy = (W - DESIGN_W * z) / 2, (H - DESIGN_H * z) / 2

    def put(self, name, name_file, x, y, anchor="center"):
        """A persistent image layer (one canvas item whose picture is swapped, or hidden when name_file is None)."""
        c, it = self.cv, self.layer.get(name)
        if name_file is None:
            if it:                                             # point it at the 1x1 blank so no freed picture is referenced
                self.held[name] = self.art.blank
                c.itemconfigure(it, image=self.art.blank, state="hidden")
            return
        img = self.file(name_file)
        self.held[name] = img                                  # Tk forgets a picture when Python frees it: keep it alive
        if it is None:
            it = self.layer[name] = c.create_image(0, 0, image=img, anchor=anchor, tags="c" + name)
            if name == "plate":
                c.tag_lower(it)
        c.itemconfigure(it, image=img, state="normal")
        c.coords(it, *self.P(x, y))

    def bars(self):
        c, b = self.cv, self.BAR * self.z
        top, bot = self.oy + b, self.oy + (DESIGN_H - self.BAR) * self.z
        if "bars" not in self.layer:
            self.layer["bars"] = [c.create_rectangle(0, 0, 1, 1, fill="#000000", outline="", tags="cbars") for _ in range(2)]
        t, u = self.layer["bars"]
        c.coords(t, -4, -4, self.W + 4, top)
        c.coords(u, -4, bot, self.W + 4, self.H + 4)

    def layers_front(self):
        c = self.cv
        for tag in ("cdyn", "cmask", "cvig", "cdyn2", "cbars", "cwhite", "cfade", "chint"):
            try:
                c.tag_raise(tag)
            except tk.TclError:
                pass

    # ------------------------------------------------------------------ main loop
    def step(self):
        self.job = None
        if not self.running:
            return
        try:
            if self.t0 is None:
                self.geometry()
                if not self.cv.winfo_ismapped() and self.last < 1.5:
                    self.last += .016
                    self.job = self.root.after(16, self.step)
                    return
                self.t0 = time.perf_counter()
                self.audio_start()
            t0 = time.perf_counter()
            t = t0 - self.t0
            self.frame(t)
            self.cost = self.cost * .9 + (time.perf_counter() - t0) * .1
            if self.cost > .034 and t > 1.0:                   # cannot hold ~30 fps -> switch to the light version
                self.lite = True
            if self.skip_t0 is not None and t0 - self.skip_t0 >= self.SKIP_FADE or t >= self.T_END:
                self.finish()
                return
            wait = max(1, int(1000 / self.FPS - (time.perf_counter() - t0) * 1000))
            self.job = self.root.after(wait, self.step)
            self.errors = 0
        except Exception:                                      # never let the intro stop the game from starting
            self.fail()

    def log(self, text):
        """Write a problem to intro_error.log (next to main.py) and to the console."""
        key = text.strip().splitlines()[-1] if text.strip() else text
        if key in self.logged:
            return
        self.logged.add(key)
        try:                                                   # logging must never raise
            print("[GOLD RUSH intro]", text, file=sys.stderr)
            with open(os.path.join(HERE, "intro_error.log"), "a") as f:
                f.write(text + "\n\n")
        except Exception:
            pass

    def fail(self):
        import traceback
        self.log(traceback.format_exc())
        self.errors += 1
        if self.errors >= 8 or not self.running:               # keeps failing -> give up and open the menu
            self.finish()
            return
        self.job = self.root.after(33, self.step)

    def frame(self, t):
        c = self.cv
        self.geometry()
        c.delete("cdyn")
        c.delete("cdyn2")
        c.delete("chint")
        self.stream(t)
        self.draw(t)
        self.overlays(t)
        self.bars()
        self.layers_front()

    def redraw(self):
        """Called by App.redraw() when the window is resized (all canvas items were just deleted)."""
        self.layer, self.static, self.geo, self.held = {}, None, None, {}   # the next frame (<= 33 ms) repaints

    # ------------------------------------------------------------------ input / skipping
    def on_key(self, event):
        if event.keysym in ("Shift_L", "Shift_R", "Control_L", "Control_R", "Alt_L", "Alt_R", "Caps_Lock", "Num_Lock",
                            "Super_L", "Super_R", "Meta_L", "Meta_R", "F11", "Scroll_Lock", "Menu"):
            return
        self.skip()

    def swallow(self):
        """True = App.on_click must ignore this click (it skips the intro, or comes right after it)."""
        if self.running:
            self.skip()
            return True
        return time.perf_counter() < self.guard_until

    def skip(self):
        if self.t0 is None or self.skip_t0 is not None or time.perf_counter() - self.t0 < self.SKIP_AFTER:
            return
        self.skip_t0 = time.perf_counter()
        self.audio_stop()

    def finish(self):
        """Stop everything, open the main menu and fade it in from black."""
        if not self.running:
            return
        self.running = False
        if self.job:
            self.root.after_cancel(self.job)
            self.job = None
        self.audio_stop()
        if self.keyid:
            try:
                self.root.unbind("<Key>", self.keyid)
            except tk.TclError:
                pass
        self.cv.configure(bg=BG)
        self.cv.delete("all")
        self.layer, self.static, self.held = {}, None, {}
        self.pool.clear()
        self.guard_until = time.perf_counter() + .5
        self.app.page = "home"
        self.app.redraw()
        if self.t0 is None:                                    # never really started -> no fade
            return
        self.fading_in, self.end_t0 = True, time.perf_counter()
        self.fade_step()

    def fade_step(self):
        if not self.fading_in:
            return
        k = 1 - (time.perf_counter() - self.end_t0) / self.MENU_FADE
        self.cv.delete("cfade")
        if k <= 0 or self.app.page != "home":
            self.fading_in = False
            self.pool.clear()
            return
        self.cover(k)
        self.root.after(33, self.fade_step)

    def after_redraw(self):
        """A menu redraw during the fade-in deleted the black cover: put it back right away."""
        if self.fading_in:
            self.cv.delete("cfade")
            self.cover(1 - (time.perf_counter() - self.end_t0) / self.MENU_FADE)

    def cover(self, k):
        """Full-screen black at strength k (0..1) on the menu while it fades in."""
        lv = min(self.N_FADE - 1, int(math.ceil(max(0.0, min(1.0, k)) * self.N_FADE)) - 1)
        if k <= 0:
            return
        art = self.app.art
        W, H = max(self.cv.winfo_width(), 200), max(self.cv.winfo_height(), 150)
        key = "m%d_%d_%d" % (lv, W, H)
        im = self.pool.get(key)
        if im is None:
            im = self.pool[key] = self.tiled("cine_fade_%02d" % lv, W, H)
        self.cv.create_image(W / 2, H / 2, image=im, anchor="center", tags="cfade")
        for k2 in [n for n in self.pool if n.startswith("m") and n != key][:-1]:
            del self.pool[k2]

    # ------------------------------------------------------------------ sound (Windows: winsound, others: system player)
    def audio_start(self):
        path = os.path.join(ASSETS, "audio", "gold_rush_intro.wav")
        if not self.app.s.get("sound", True) or not os.path.exists(path):
            return
        try:
            if os.name == "nt":
                import winsound
                winsound.PlaySound(path, winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT)
                self.snd = "win"
            else:
                import shutil
                import subprocess
                for cmd in (["afplay", path], ["paplay", path], ["aplay", "-q", path], ["play", "-q", path]):
                    if shutil.which(cmd[0]):
                        self.proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                        break
        except Exception:
            pass                                               # no sound device -> silent intro

    def audio_stop(self):
        try:
            if self.snd == "win":
                import winsound
                winsound.PlaySound(None, winsound.SND_PURGE)
                self.snd = None
            if self.proc:
                self.proc.terminate()
                self.proc = None
        except Exception:
            pass

    # ------------------------------------------------------------------ overlays (mask / vignette / flash / fade)
    def overlays(self, t):
        """Black torch-light mask, vignette, white flashes, fade to black - picked from the pre-rendered levels."""
        R0, R1 = self.T_REVEAL, self.T_REVEAL_END
        # torch-light reveal mask, glued to the painting
        mask = None
        if R0 <= t < R1:
            m = min(self.N_MASK - 2, int((t - R0) / (R1 - R0) * (self.N_MASK - 1)))
            mask = "cine_mask_%02d" % (m - m % 3 if self.lite else m)
        if mask:
            self.put("mask", mask, 640, 360 + self.crane(t))
        else:
            self.put("mask", None, 0, 0)
        # vignette over the procedural scenes
        self.put("vig", "cine_vig" if t >= self.T_TUNNEL and not self.lite else None, 640, 360)
        # white flashes
        wl = None
        for t0 in (self.T_CAVE, self.T_IMPACT):
            i = int((t - t0) / .06)
            if 0 <= i < self.N_WHITE:
                wl = "cine_white_%02d" % i
        self.put("white", wl, 640, 360)
        # fade: in at the very start, out at the end / when skipping
        k = 0.0
        if t < .5:
            k = 1 - t / .5
        if R0 - .4 <= t < R0:                                  # the dark mine fades to black before the reveal
            k = max(k, (t - (R0 - .4)) / .4)
        if t >= self.T_OUT:
            k = max(k, (t - self.T_OUT) / (self.T_END - self.T_OUT - .05))
        if self.skip_t0 is not None:
            k = max(k, (time.perf_counter() - self.skip_t0) / self.SKIP_FADE)
        k = max(0.0, min(1.0, k))
        if k > .02:
            self.put("fade", "cine_fade_%02d" % min(self.N_FADE - 1, int(math.ceil(k * self.N_FADE)) - 1), 640, 360)
        else:
            self.put("fade", None, 0, 0)
        # skip hint
        if 1.4 < t < self.T_OUT:
            a = self.sm((t - 1.4) / 1.2) * .8
            self.text(1252, 692, "PRESS ANY KEY OR CLICK TO SKIP", 12, "ui", mix("#000000", "#9AA6BD", a), "e", "chint")

    # ------------------------------------------------------------------ scenes
    def crane(self, t):
        """The slow crane-down during the reveal (layout units the painting is shifted by)."""
        return 34 * (1 - self.sm((t - self.T_REVEAL) / (self.T_DIVE - self.T_REVEAL))) if t < self.T_DIVE else 0.0

    def draw(self, t):
        a = self.app.s.get("particles", True)
        self.q = (1.0 if a else .3) * (.45 if self.lite else 1.0)
        if t < self.T_REVEAL:
            self.put("plate", None, 0, 0)
            self.act1(t)
        elif t < self.T_DIVE:
            self.act2(t)
        elif t < self.T_TUNNEL:
            self.act3(t)
        elif t < self.T_CAVE:
            self.put("plate", None, 0, 0)
            self.tunnel(t, (t - self.T_TUNNEL) / (self.T_CAVE - self.T_TUNNEL))
        elif t < self.T_IMPACT:
            self.put("plate", None, 0, 0)
            self.static_for("cave")
            self.act4(t)
        else:
            self.put("plate", None, 0, 0)
            self.static_for("cave")
            self.act5(t)

    def static_for(self, scene):
        """Static (never changing) shapes of a scene; rebuilt only when the scene or window size changes."""
        if self.static == scene:
            return
        self.cv.delete("cstat")
        self.static = scene
        if scene == "cave":
            self.build_cave()
        self.cv.tag_lower("cstat")

    # ---- plate (the painting) with a hand-held camera
    def plate(self, name, t, dy=0.0, shake=1.0):
        dx = shake * (1.1 * math.sin(t * 1.7) + .6 * math.sin(t * 4.3))
        dyy = shake * (.9 * math.sin(t * 1.3 + 1) + .5 * math.sin(t * 3.7))
        self.put("plate", name, 640 + dx, 360 + dy + dyy)
        return dx, dy + dyy

    # ---- ACT I : dark underground
    def act1(self, t):
        self.tunnel(t, 0.0, dark=True)

    # ---- ACT II : reveal of the mountain mine
    def act2(self, t):
        cy = self.crane(t)
        dx, dy = self.plate("cine_zoom_00", t, cy, .9)
        c, z = self.cv, self.z
        lit = self.sm((t - self.T_REVEAL - .4) / 1.6)
        # moon halo, lantern flicker, tunnel pulse (glow sprites = real alpha, they sit on the painting)
        self.spr("glow_gold_92", self.LANTERNS[0][0] + dx, self.LANTERNS[0][1] + dy)
        flick = 66 if math.sin(t * 17 + math.sin(t * 5) * 3) > -.2 else 78
        self.spr("glow_gold_%d" % flick, self.LANTERNS[1][0] + dx, self.LANTERNS[1][1] + dy)
        self.spr("glow_gold_%d" % (92 if math.sin(t * 2.3) > 0 else 78), 730 + dx, 402 + dy)
        self.pic("cine_cool", 1075 + dx, 202 + dy)
        # twinkling stars
        for sx, sy, ph in self.stars:
            tw = math.sin(t * 2.2 + ph)
            if tw > .35:
                r = 1.1 + (tw - .35) * 1.6
                self.oval(sx + dx, sy + dy, r, fill=mix("#6f86b8", "#FFFFFF", tw - .3))
        # sparkles on the gold
        for k, (st, gi) in enumerate(self.glint_t):
            ph = ((t * .55 + st) % 3.0) / 3.0
            if ph < .22 and lit > .2:
                gx, gy = self.GLINTS[(gi + int((t * .55 + st) / 3.0) * 5) % len(self.GLINTS)]
                s = math.sin(ph / .22 * math.pi) * (5 + k % 3 * 2)
                col = "#FFF3C4"
                self.line([(gx + dx - s, gy + dy), (gx + dx + s, gy + dy)], col, 1.4)
                self.line([(gx + dx, gy + dy - s), (gx + dx, gy + dy + s)], col, 1.4)
                self.oval(gx + dx, gy + dy, 1.6, fill="#FFFFFF")
        self.embers(t, 730 + dx, 400 + dy, 220, lit)

    def embers(self, t, cx, cy, spread, k=1.0, n=22):
        """Warm motes drifting up from the mine."""
        n = int(n * self.q)
        while len(self.dust) < n:
            self.dust.append([cx + self.rng.uniform(-spread, spread), cy + self.rng.uniform(0, 160),
                              self.rng.uniform(-6, 6), self.rng.uniform(-22, -8), self.rng.uniform(1, 2.2), self.rng.uniform(0, 6.3)])
        dt = max(0.0, min(.1, t - self.last_e)) if hasattr(self, "last_e") else .03
        self.last_e = t
        for p in self.dust[:n]:
            p[0] += (p[2] + math.sin(t * .9 + p[5]) * 8) * dt
            p[1] += p[3] * dt
            if p[1] < 70 or p[1] > 700:
                p[0], p[1] = cx + self.rng.uniform(-spread, spread), cy + self.rng.uniform(60, 220)
            tw = .55 + .45 * math.sin(t * 3 + p[5])
            if k * tw > .25:
                self.spr("glow_gold_16", p[0], p[1])
                self.oval(p[0], p[1], p[4] * tw, fill="#FFD76A")

    # ---- ACT III : the dive
    def act3(self, t):
        u = t - self.T_DIVE
        i = min(self.N_ZOOM - 1, int(u * 10))
        if self.lite:
            i -= i % 2
        if i < self.N_ZOOM - 1 or t < self.T_TUNNEL:
            sh = 1 + 5 * (i / (self.N_ZOOM - 1)) ** 2
            self.plate("cine_zoom_%02d" % i, t, 0, sh)
        # speed streaks racing out of the tunnel mouth
        f = self.sm(u / 1.8)
        mx, my = self.lerp(730, 640, f ** 1.5), self.lerp(402, 372, f ** 1.5)
        for k in range(int(20 * self.q)):
            ang = k * 2.399 + 1.3
            r0 = 90 + ((u * (240 + 700 * f) + k * 83) % 520) * (.5 + f)
            r1 = r0 + 20 + 120 * f
            if f > .3:
                col = mix("#3a2a10", "#F2C879", min(1, (f - .3) * 1.4))
                self.line([(mx + math.cos(ang) * r0, my + math.sin(ang) * r0 * .75),
                           (mx + math.cos(ang) * r1, my + math.sin(ang) * r1 * .75)], col, 1 + 1.5 * f)

    # ---- the tunnel (used dark and slow for ACT I, bright and fast for the rush of ACT III)
    def tunnel(self, t, tau, dark=False):
        VX, VY = self.VP
        if dark:
            b, cam = .46 + .07 * math.sin(t * 3.1) + .05 * math.sin(t * 8.3), .30 * t
            sky = "#03050a"
            self.rect(-200, -100, 1500, 900, sky)
            appear = 1.0
        else:
            adapt = self.sm(tau / .55)
            b = self.lerp(1.0, .62, adapt)
            cam = 7.0 + 3.0 * (t - self.T_TUNNEL) + 8.6 * (t - self.T_TUNNEL) ** 2
            sky = mix("#FFC95A", "#0b0603", self.sm(tau / .4))
            self.rect(-200, -100, 1500, 900, sky)
            appear = 1.0
        glow = "#FF9A2E"
        for k in range(11):                                   # the exit light at the far end
            r = 520 - k * 46
            a = ((k + 1) / 11) ** 1.7 * b
            col = mix(sky, mix(glow, "#FFF2C8", max(0, (k - 7) / 4)), min(1, a * (1.0 if not dark else .8)))
            self.oval(VX, VY, r, r * .62, fill=col)
        L, gap, hw, top, fl = 10, 1.0, 340, 250, 128
        order = []
        for k in range(L):
            z = (k * gap - cam) % (L * gap) + .22
            order.append((z, k))
        order.sort(reverse=True)
        steel = "#3d3a33"
        for z, k in order:                                    # far -> near
            s = .75 / z
            if s > 3.2:
                continue
            fog = max(0.0, min(1.0, 1 - z / (L * gap * .8)))
            near = mix(mix(sky, "#2c1a0c", .75), mix("#4a2c12", "#a06a2c", .35 if not dark else .3), min(1, b * 1.4))
            wood = mix(near, mix(glow, "#2c1a0c", .5), (1 - fog) * .6 * min(1, b + .3))
            w = max(1.2, 34 * s)
            x0, x1, yt, yb, ch = VX - hw * s, VX + hw * s, VY - top * s, VY + fl * s, 60 * s
            self.poly([(x0 - w * .6, yb), (x0 - w * .6, yt + ch), (x0 + ch, yt - w * .6), (x1 - ch, yt - w * .6),
                       (x1 + w * .6, yt + ch), (x1 + w * .6, yb), (x1 - w * .5, yb), (x1 - w * .5, yt + ch * .9),
                       (x1 - ch * .8, yt + w * .35), (x0 + ch * .8, yt + w * .35), (x0 + w * .5, yt + ch * .9), (x0 + w * .5, yb)],
                      wood, outline=mix(wood, "#e9ad55", .28 * min(1, b + .2)), w=1)
            if (k % 3) == 0 and s > .09:                      # sleeper + hanging lantern
                sl = mix(near, "#120b05", .4)
                self.poly([(VX - 150 * s, yb - 5 * s), (VX + 150 * s, yb - 5 * s), (VX + 160 * s, yb + 7 * s), (VX - 160 * s, yb + 7 * s)], sl)
                for sx in (-1, 1):
                    lx, ly = VX + sx * (hw - 70) * s, VY - (top - 52) * s
                    self.line([(lx, VY - top * s), (lx, ly)], "#1a120a", max(1, 2 * s))
                    d = self.nug_d(max(16, min(92, 64 * s * 1.5)))
                    self.spr("glow_gold_%d" % d, lx, ly)
                    self.oval(lx, ly, max(1.2, 6 * s), max(1.6, 8 * s), fill="#FFE9A6")
        for sx in (-1, 1):                                    # rails
            self.poly([(VX + sx * 4, VY + 6), (VX + sx * 120 * 1.0, 900), (VX + sx * 120 * 1.0 + sx * 26, 900), (VX + sx * 7, VY + 6)], steel)
            self.line([(VX + sx * 5, VY + 6), (VX + sx * 120 + sx * 8, 900)], mix(steel, "#d0b070", .35 * min(1, b + .3)), 1.5)
        # dust streaks in the wind of the camera
        if not dark and tau > .15:
            for k in range(30):
                ang = k * 2.399 + 1.3
                v = (tau * 5 + k * .137) % 1
                r0, r1 = 80 + v ** 2 * 800, 80 + v ** 2 * 800 + 20 + 160 * tau * v
                self.line([(VX + math.cos(ang) * r0, VY + math.sin(ang) * r0 * .7), (VX + math.cos(ang) * r1, VY + math.sin(ang) * r1 * .7)],
                          mix(sky, "#ffd890", .35 * tau), 1 + tau)
        if dark:                                              # drifting dust + fog bands in the darkness
            n = int(30 * self.q)
            while len(self.dust) < n:
                self.dust.append([self.rng.uniform(150, 1130), self.rng.uniform(150, 640), 0, self.rng.uniform(-9, -3),
                                  self.rng.uniform(.8, 1.8), self.rng.uniform(0, 6.3)])
            for p in self.dust[:n]:
                p[1] += p[3] * .033
                p[0] += math.sin(t * .8 + p[5]) * .25
                if p[1] < 70:
                    p[1] = 650
                near_light = max(0, 1 - math.hypot(p[0] - VX, (p[1] - VY) * 1.4) / 520)
                tw = .5 + .5 * math.sin(t * 2.6 + p[5])
                self.oval(p[0], p[1], p[4] * (.6 + tw * .5), fill=mix("#05070b", "#FFC878", .15 + .7 * near_light * tw))

    # ---- ACT IV : the cavern, the cart and the nuggets that divide and conquer ----------------
    def make_rocks(self):
        r, out = random.Random(9), []
        for side in (-1, 1):                                   # side walls (jagged polygons) + stalactites
            pts, y = [], 40
            while y < 700:
                pts.append((r.uniform(60, 230), y))
                y += r.uniform(28, 70)
            out.append(("wall", side, pts))
        out.append(("stal", 0, [(r.uniform(60, 1220), r.uniform(26, 86), r.uniform(60, 190)) for _ in range(16)]))
        return out

    def build_cave(self):
        DK = self.DARK
        for i in range(24):                                    # soft vertical gradient behind everything
            y = 60 + i * 28
            self.rect(-200, y, 1500, y + 29, mix("#020307", "#0a1426", math.sin(i / 23 * math.pi) * .7), "cstat")
        for kind, side, pts in self.rocks:
            if kind == "wall":
                x0 = -60 if side < 0 else 1340
                edge = [(640 + side * (640 - px) if False else (px if side < 0 else 1280 - px), py) for px, py in pts]
                self.poly([(x0, 40)] + edge + [(x0, 700)], "#010204", "cstat", outline=mix("#010204", "#c98a35", .22), w=1.4)
            else:
                for sx, sy, ln in pts:
                    w = 18 + ln * .12
                    self.poly([(sx - w, 40), (sx + w, 40), (sx + (sx % 7 - 3) * 2, 40 + sy + ln * .55)], "#010204", "cstat",
                              outline=mix("#010204", "#c98a35", .15), w=1)
        for y0, hgt, shade in ((590, 150, "#04050a"),):
            self.poly([(-60, y0), (1340, y0 + 6), (1340, 760), (-60, 760)], shade, "cstat")
        for sx in range(-40, 1320, 58):                         # sleepers + rails
            self.poly([(sx, 640), (sx + 40, 640), (sx + 46, 662), (sx - 6, 662)], "#0b0907", "cstat")
        for y, c in ((646, "#4a4030"), (660, "#2a241a")):
            self.line([(-60, y), (1340, y)], c, 3, "cstat")

    def groups(self, i, d):
        return i >> (4 - d)

    def story(self):
        """The 16 nuggets and the recursion tree - the same split / keep-lightest+heaviest logic as find_min_max."""
        r = random.Random(2026)
        self.w = r.sample(range(10, 1000), 16)
        surv, elim = {}, {}
        for g in range(8):
            a, b = 2 * g, 2 * g + 1
            surv[(3, g)] = (a, b) if self.w[a] < self.w[b] else (b, a)
        for d in (2, 1, 0):
            for g in range(1 << d):
                cand = list(surv[(d + 1, 2 * g)]) + list(surv[(d + 1, 2 * g + 1)])
                mn, mx = min(cand, key=lambda i: self.w[i]), max(cand, key=lambda i: self.w[i])
                surv[(d, g)] = (mn, mx)
                for i in cand:
                    if i not in (mn, mx):
                        elim[i] = d
        self.surv, self.elim = surv, elim
        self.role = {}
        for (d, g), (mn, mx) in surv.items():
            if d == 3:
                self.role[mn], self.role[mx] = "green", "bright"
        self.size = [22 + self.w[i] / 1000 * 40 for i in range(16)]

    def center(self, d, g):
        n = 1 << d
        return 640 + (g - (n - 1) / 2) * self.SPACING[d], 322 + self.YOFF[d] + 12 * math.sin(g * 1.9 + d * .7)

    def pos_at(self, i, d):
        """Where nugget i sits when the 16 are split into 2**d groups."""
        g, m = self.groups(i, d), 16 >> d
        cx, cy = self.center(d, g)
        j = i & (m - 1)
        if m == 2:
            return cx + (-self.RAD[3] if j == 0 else self.RAD[3]), cy
        a, rr = j * 2.39996, self.RAD[d] * math.sqrt((j + .5) / m)
        return cx + rr * math.cos(a), cy + rr * math.sin(a) * .8

    def surv_at(self, i, d):
        cx, cy = self.center(d, self.groups(i, d))
        return cx + (-15 if self.role[i] == "green" else 15), cy

    def heap(self, i, cx, cy):
        row, col = divmod(i, 5)
        return cx + (col - 2) * 21 + (row % 2) * 10 + (i * 7 % 5 - 2), cy - 40 - row * 15

    def nugget(self, i, t):
        """(x, y, size, kind, alpha-of-glow) of nugget i at time t."""
        cart_x, cart_y = self.cart_pos(t)
        hx, hy = self.heap(i, cart_x, cart_y)
        size, kind = self.size[i] * .92, "gold"
        if t < self.T_LIFT + i * .02:
            return hx, hy, size, kind
        # lift off the cart and gather in the middle (an arc, staggered per nugget)
        u = self.eo((t - self.T_LIFT - i * .02) / .7)
        gx, gy = self.pos_at(i, 0)
        if u < 1:
            return self.lerp(hx, gx, u), self.lerp(hy, gy, u) - math.sin(u * math.pi) * (90 + i % 4 * 14), size, kind
        # DIVIDE
        D = sum(self.sm((t - s) / .55) for s in self.SPLITS)
        k0 = min(2, int(D))
        x0, y0 = self.pos_at(i, k0)
        x1, y1 = self.pos_at(i, k0 + 1)
        f = D - k0
        x, y = self.lerp(x0, x1, f), self.lerp(y0, y1, f) - math.sin(f * math.pi) * 18 * (1 if i % 2 else -1)
        if D < 3 or t < self.MERGES[0] - .25:
            return x, y, size, kind
        # roles show up (lightest = green, heaviest = bright) once the pairs are compared
        if t >= self.SPLITS[2] + .6:
            kind = self.role[i]
        e = self.elim.get(i)
        x, y = self.pos_at(i, 3)
        for k in range(3):                                     # COMBINE
            d = 2 - k
            mp = self.sm((t - self.MERGES[k]) / .5)
            if mp <= 0:
                break
            if e == d:
                cx, cy = self.center(d, self.groups(i, d))
                x, y = self.lerp(x, cx, mp), self.lerp(y, cy, mp)
                return x, y, size * (1 - mp) , "dim" if mp > .02 else kind
            tx, ty = self.surv_at(i, d)
            x, y = self.lerp(x, tx, mp), self.lerp(y, ty, mp)
        if t >= self.MERGES[2] + .55:                          # the last two spiral into each other
            u = self.sm((t - self.MERGES[2] - .55) / (self.T_IMPACT - self.MERGES[2] - .55))
            sgn = -1 if kind == "green" else 1
            ang = (1 - u) * 3.2
            rr = 15 * (1 - u)
            x, y = 640 + sgn * rr * math.cos(ang), 322 + sgn * rr * math.sin(ang) * .6
            return x, y, size * (1 + .5 * u), kind
        return x, y, size * (1.15 if self.role[i] else 1), kind

    def cart_pos(self, t):
        if t < self.T_LIFT:
            return self.lerp(-230, 330, self.eo((t - self.T_CAVE) / .75)), 590
        return self.lerp(330, -330, self.sm((t - 12.15) / 1.2) ** 1.4), 590

    def draw_cart(self, x, y, t):
        s = 1.55
        body = "#16110c"
        rim = "#6a5428"
        self.poly([(x - 70 * s * .62, y - 34 * s * .62), (x + 70 * s * .62, y - 34 * s * .62), (x + 56 * s * .62, y + 26 * s * .62),
                   (x - 56 * s * .62, y + 26 * s * .62)], body, outline=mix(body, "#9c7a38", .45), w=2)
        self.line([(x - 70 * s * .62, y - 34 * s * .62), (x + 70 * s * .62, y - 34 * s * .62)], rim, 3)
        for k in (-1, 0, 1):
            self.line([(x + k * 30, y - 32 * s * .62), (x + k * 25, y + 24 * s * .62)], mix(body, "#7c6330", .5), 2)
        spin = (x * .04) % 6.28
        for wx in (-36, 36):
            self.oval(x + wx, y + 33, 15, fill="#0b0907", outline="#6a5428", w=2)
            for a in (0, 1.05, 2.1):
                self.line([(x + wx + math.cos(spin + a) * 13, y + 33 + math.sin(spin + a) * 13),
                           (x + wx - math.cos(spin + a) * 13, y + 33 - math.sin(spin + a) * 13)], "#4a3c20", 1.5)

    def act4(self, t):
        ts = max(0.0, t - self.T_CAVE)
        # --- slow drifting dust
        n = int(26 * self.q)
        while len(self.dust) < n:
            self.dust.append([self.rng.uniform(100, 1180), self.rng.uniform(90, 650), 0, self.rng.uniform(-8, -2),
                              self.rng.uniform(.8, 1.7), self.rng.uniform(0, 6.3)])
        # --- nuggets
        ns = [self.nugget(i, t) for i in range(16)]
        alive = [n for n in ns if n[2] > 3]
        if alive:
            cx = sum(n[0] for n in alive) / len(alive)
            cy = sum(n[1] for n in alive) / len(alive)
        else:
            cx, cy = 640, 322
        # --- tree lines (the recursion tree), light spreading from the groups
        self.tree(t)
        # --- light pools under each group
        D = sum(self.sm((t - s) / .55) for s in self.SPLITS) - sum(self.sm((t - s) / .5) for s in self.MERGES)
        ds = max(0, min(3, int(round(D)))) if t >= self.T_LIFT + .9 else 0
        if t >= self.T_LIFT:
            for g in range(1 << ds):
                mem = [ns[i] for i in range(16) if self.groups(i, ds) == g and ns[i][2] > 3]
                if mem:
                    gx, gy = sum(m[0] for m in mem) / len(mem), sum(m[1] for m in mem) / len(mem)
                    self.pic("cine_bloom" if ds < 2 else "cine_bloom_s", gx, gy)
        else:
            self.pic("cine_bloom_s", cx, cy - 30)
        for p in self.dust[:n]:
            p[1] += p[3] * .033
            p[0] += math.sin(t * .7 + p[5]) * .2
            if p[1] < 70:
                p[1] = 660
            lit = max(0, 1 - math.hypot(p[0] - cx, (p[1] - cy) * 1.3) / 480)
            tw = .5 + .5 * math.sin(t * 2.4 + p[5])
            self.oval(p[0], p[1], p[4], fill=mix("#05070b", "#FFC878", .12 + .75 * lit * tw))
        # --- rails + cart
        cart_x, cart_y = self.cart_pos(t)
        if cart_x > -300:
            self.draw_cart(cart_x, cart_y, t)
        # --- the nugget sprites (+ glow), biggest last
        for i in sorted(range(16), key=lambda k: ns[k][2]):
            x, y, size, kind = ns[i]
            if size <= 3:
                continue
            D2 = self.nug_d(size * 1.0)
            if kind == "dim":
                self.spr("n_dim%d_%d" % (i % 2, D2), x, y)
                continue
            if D2 >= 24:
                self.spr("glow_%s_%d" % ("green" if kind == "green" else "gold", D2), x, y)
            self.spr("n_%s%d_%d" % (kind, i % 2, D2), x, y)
        # --- the cavern light "breathing" + divide flashes
        for s in self.SPLITS:
            u = (t - s) / .7
            if 0 <= u < 1:
                xm = 640
                col = mix("#05070b", "#FFD76A", (1 - u) * .6)
                self.line([(xm, 120 + 40 * u), (xm, 600 - 40 * u)], col, 2.2 * (1 - u) + .8)
        for s in self.MERGES:
            u = (t - s) / .6
            if 0 <= u < 1:
                self.oval(640, 322, 60 + 520 * u, 40 + 260 * u, outline=mix("#05070b", "#8CF0B6", (1 - u) * .45), w=2 * (1 - u) + .6)
        if t > self.MERGES[2] + .55:                           # the final two spiral together: a growing light
            u = self.sm((t - self.MERGES[2] - .55) / (self.T_IMPACT - self.MERGES[2] - .55))
            self.pic("cine_flash" if u > .75 else "cine_bloom", 640, 322)

    def tree(self, t):
        """Thin golden lines from every group to its two halves (the recursion tree), drawn as the nuggets divide."""
        for k, s in enumerate(self.SPLITS):
            u = self.sm((t - s) / .55)
            if u <= 0:
                continue
            fade = 1.0
            if t > self.MERGES[2 - k]:
                fade = max(0.0, 1 - (t - self.MERGES[2 - k]) / .5)
            if fade <= 0:
                continue
            col = mix("#05070b", "#E8B84A", .5 * fade)
            for g in range(1 << k):
                px, py = self.center(k, g)
                for ch in (2 * g, 2 * g + 1):
                    qx, qy = self.center(k + 1, ch)
                    self.line([(px, py + 6), (self.lerp(px, qx, u), self.lerp(py + 6, qy, u))], col, 1.4)

    # ---- ACT V : the title ----------------------------------------------------------------
    def act5(self, t):
        u = t - self.T_IMPACT
        LX, LY = self.LOGO_AT
        if "impact" not in self.fired:
            self.fired.add("impact")
            self.burst(640, 322, 120, 760)
        if u > .2 and "b2" not in self.fired:
            self.fired.add("b2")
            self.burst(640, 330, 46, 420)
        for k, s in enumerate(self.SHINE):
            if t > s + .55 and ("s%d" % k) not in self.fired:
                self.fired.add("s%d" % k)
                self.burst(LX + (160 if k == 0 else -150), LY - 60, 30, 260)
        # god rays + glow behind the title
        pulse = .85 + .15 * math.sin(t * 2.2)
        for k in range(0 if self.lite else 14):
            ang = k * 0.4488 + t * .05
            w = .035 + .01 * (k % 3)
            a = self.lerp(.0, .085, self.sm(u / .8)) * (.6 + .4 * math.sin(t * 1.3 + k))
            self.poly([(LX, LY), (LX + math.cos(ang - w) * 1100, LY + math.sin(ang - w) * 1100),
                       (LX + math.cos(ang + w) * 1100, LY + math.sin(ang + w) * 1100)], mix("#0a1426", "#D9962B", a * .95))
        self.pic("cine_bloom", LX, LY - 10)
        if u < .5:
            self.pic("cine_flash", LX, LY - 10)
        else:
            self.pic("cine_bloom_s" if pulse < .93 else "cine_bloom", LX, LY - 10)
        # shock-wave rings
        for k in range(3):
            v = (u - k * .11) / 1.0
            if 0 <= v < 1:
                r = 40 + 1100 * self.eo(v)
                self.oval(LX, 322, r, r * .55, outline=mix(self.DARK, "#FFE9A6", (1 - v) ** 1.6 * .8), w=3 * (1 - v) + .6, tag="cdyn")
        if .0 <= u < .25:                                      # anamorphic lens streak
            a = 1 - u / .25
            self.line([(LX - 760 * (.4 + u * 2), 322), (LX + 760 * (.4 + u * 2), 322)], mix(self.DARK, "#FFF1C4", a * .9), 3 * a + 1)
        # title: focus-pull arrival, then the settled logo with sweeping shine
        if u < 0:
            return
        if u < .24:
            i = 0 if u < .07 else 1 if u < .15 else 2
            self.pic("cine_logo_arrive_%d" % i, LX, LY, "cdyn2")
        else:
            self.pic("cine_logo", LX, LY, "cdyn2")
        for s in self.SHINE:
            i = int((t - s) / 1.0 * self.N_SHINE)
            if 0 <= i < self.N_SHINE:
                self.pic("cine_shine_%02d" % i, LX, LY, "cdyn2")
        for s, (gx, gy) in zip(self.SHINE, ((LX + 190, LY - 76), (LX - 205, LY - 70))):
            v = (t - s - .55) / .3
            if 0 <= v < 1:
                self.pic("cine_star", gx, gy, "cdyn2")
        # sparks / embers
        self.sparks_draw(t)
        # tagline
        a = self.sm((t - 17.9) / 1.0)
        if a > 0:
            self.text(640, 614, "Dig Deep.   Discover Gold.   Master the Algorithm.", 20, "disp2", mix("#000000", CREAM, a), "center", "cdyn2")

    def burst(self, x, y, n, speed):
        n = int(n * self.q)
        for _ in range(n):
            a = self.rng.uniform(0, 6.2832)
            sp = speed * (.15 + self.rng.random() ** .6 * .95)
            self.sparks.append([x, y, math.cos(a) * sp, math.sin(a) * sp * .8 - 60, self.rng.uniform(.7, 1.9), 0.0, self.rng.uniform(1, 2.4)])
        del self.sparks[:-170]

    def sparks_draw(self, t):
        dt = max(0.0, min(.08, t - getattr(self, "last_s", t)))
        self.last_s = t
        keep = []
        for p in self.sparks:
            p[5] += dt
            if p[5] >= p[4]:
                continue
            p[3] += 430 * dt
            p[2] *= (1 - .9 * dt)
            p[0] += p[2] * dt
            p[1] += p[3] * dt
            k = p[5] / p[4]
            col = mix("#FFF6D0", "#F5C542", self.sm(k * 2.2)) if k < .45 else mix("#F5C542", "#6a3a10", self.sm((k - .45) / .55))
            self.line([(p[0], p[1]), (p[0] - p[2] * .035, p[1] - p[3] * .035)], col, p[6] * (1 - k * .6))
            keep.append(p)
        self.sparks = keep


# =====================================================================
# 3. THE GAME
# =====================================================================
class App:
    # ------------------------------------------------------------ setup
    def __init__(self, root):
        self.root = root
        root.title("GOLD RUSH - The Ultimate Mining Adventure")
        root.configure(bg=BG)
        sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
        _, z = self.pick_scale(sw - 40, sh - 100)
        w, h = round(DESIGN_W * z), round(DESIGN_H * z)
        root.geometry(f"{w}x{h}+{max(0, (sw - w) // 2)}+{max(0, (sh - h) // 2 - 20)}")
        root.minsize(round(DESIGN_W * SCALES[0][1]), round(DESIGN_H * SCALES[0][1]))
        self.fullscreen = False
        self.set_fullscreen(True)                           # starts full screen; F11 switches, Esc leaves full screen
        root.bind("<F11>", lambda e: self.set_fullscreen(not self.fullscreen))
        root.bind("<Escape>", lambda e: self.set_fullscreen(False) if self.fullscreen and not (self.cine and self.cine.running) else None)
        self.cv = tk.Canvas(root, bg=BG, highlightthickness=0, width=w, height=h)
        self.cv.pack(fill="both", expand=True)
        fams = set(tkfont.families())
        pick = lambda *opts: next((o for o in opts if o[0] in fams), opts[-1])
        self.fam = {"disp": pick(("Cinzel Black", "normal"), ("Cinzel", "bold"), ("Georgia", "bold"), ("Times", "bold")),
                    "disp2": pick(("Cinzel", "bold"), ("Georgia", "bold"), ("Times", "bold")),
                    "ui": pick(("Segoe UI", "normal"), ("Helvetica Neue", "normal"), ("Arial", "normal"), ("Helvetica", "normal")),
                    "uib": pick(("Segoe UI Semibold", "normal"), ("Segoe UI", "bold"), ("Arial", "bold"), ("Helvetica", "bold")),
                    "mono": pick(("Consolas", "normal"), ("Courier New", "normal"), ("Courier", "normal"))}
        self.fonts, self.arts = {}, {}
        self.art, self.z, self.ox, self.oy = None, 1.0, 0.0, 0.0
        self.s = self.load()                                # settings + statistics
        self.rng = random.Random(7)
        self.page, self.t, self.progress, self.loaded = "intro", 0, 0.0, False
        self.cine = Cinematic.create(self)                  # cinematic intro (None -> the classic intro screen is used)
        if self.cine:
            self.page = "cine"
        elif "--no-intro" in sys.argv or os.environ.get("GOLD_RUSH_NO_INTRO"):
            self.page = "home"
        self.hits, self.hover, self.mouse = [], None, (-1, -1)
        self.parts, self.conf, self.fxbox, self.bar = [], [], None, (0, 0, 1, 1)
        self.lab_job, self.playing, self.step = None, False, 0
        self.toast, self.bell_seen, self.tip_i = None, False, -1
        self.level = "BEGINNER"
        self.new_area()
        self.cv.bind("<Configure>", lambda e: self.redraw())
        self.cv.bind("<Motion>", lambda e: self.set_mouse(e.x, e.y))
        self.cv.bind("<Leave>", lambda e: self.set_mouse(-1, -1))
        self.cv.bind("<Button-1>", self.on_click)
        self.root.after(60, self.redraw)
        self.tick()
        if self.cine:
            self.cine.start()

    def set_fullscreen(self, on):
        self.fullscreen = bool(on)
        try:
            self.root.attributes("-fullscreen", self.fullscreen)
        except tk.TclError:
            self.fullscreen = False

    @staticmethod
    def pick_scale(w, h):
        """The biggest pre-rendered scale that fits the window."""
        best = SCALES[0]
        for key, z in SCALES:
            if DESIGN_W * z <= w + 1 and DESIGN_H * z <= h + 1:
                best = (key, z)
        return best

    def load(self):
        data = {"games": 0, "nuggets": 0, "best": 0, "comps": 0, "done": 0, "xp": 0, "history": [],
                "levels": {k: 0 for k in LEVELS}, "speed": "Normal", "sound": True, "particles": True}
        try:
            with open(SAVE) as f:
                data.update(json.load(f))
        except (OSError, ValueError):
            pass                                            # first run or damaged file -> defaults
        return data

    def save(self):
        try:
            with open(SAVE, "w") as f:
                json.dump(self.s, f)
        except OSError:
            pass

    def beep(self, freq=900, ms=80):
        if not self.s["sound"]:
            return
        try:
            import winsound                                 # Windows only (built in)
            winsound.Beep(freq, ms)
        except Exception:
            self.root.bell()

    # ------------------------------------------------------- game state
    def new_area(self, start=False):
        """Create a new mining area and run the algorithm on it."""
        self.lab_pause()
        cfg = LEVELS[self.level]
        try:
            arr = random.sample(range(10, cfg["hi"] + 1), cfg["n"])      # unique weights
            res = run_algorithm(arr)
        except (ValueError, IndexError) as err:
            messagebox.showerror("Gold Rush", f"Could not create a mining area:\n{err}")
            return
        self.arr, self.res = arr, res
        self.found, self.mode, self.wrong, self.flash = {}, None, 0, None
        self.started, self.done, self.revealed, self.score, self.step = start, False, False, 0, 0
        self.reveal = 0 if start else 99
        self.msg = ("Nuggets uncovered! Press FIND LIGHTEST or FIND HEAVIEST, then click a nugget." if start
                    else "A new mining area is ready. Press START MINING to dig up the nuggets.")

    def set_level(self, name):
        self.level = name
        self.new_area()
        self.redraw()

    def play_level(self, name):
        self.level = name
        self.new_area(start=True)
        self.go("play")

    def start_mining(self):
        if self.done:
            self.new_area(start=True)
        elif not self.started:
            self.started, self.reveal = True, 0
            self.msg = "Nuggets uncovered! Press FIND LIGHTEST or FIND HEAVIEST, then click a nugget."
        self.go("play")

    def find_mode(self, mode):
        self.mode = mode
        self.msg = f"Click the nugget you think is the {'lightest' if mode == 'min' else 'heaviest'}."
        self.redraw()

    def pick(self, i):
        if not self.started or self.done or i in self.found.values():
            return
        if self.mode is None:
            self.msg = "First press FIND LIGHTEST or FIND HEAVIEST, then click a nugget."
        else:
            want = self.res["min"] if self.mode == "min" else self.res["max"]
            name = "lightest" if self.mode == "min" else "heaviest"
            if self.arr[i] == want:
                self.found[self.mode] = i
                self.msg = f"Correct! Nugget #{i + 1} ({want} g) is the {name} nugget."
                self.mode = None
                self.beep(1100, 90)
                if len(self.found) == 2:
                    self.finish()
            else:
                self.wrong += 1
                self.flash = [i, 14]
                self.msg = f"Not the {name}! " + ("A lighter nugget exists - keep digging."
                                                  if self.mode == "min" else "A heavier nugget exists - keep digging.")
                self.beep(300, 120)
        self.redraw()

    def reveal_answer(self):
        if self.done:
            return
        self.started, self.reveal, self.mode, self.revealed = True, 99, None, True
        self.found = {"min": self.arr.index(self.res["min"]), "max": self.arr.index(self.res["max"])}
        self.msg = (f"Answer revealed: lightest = {self.res['min']} g, heaviest = {self.res['max']} g, found with "
                    f"{self.res['comparisons']} comparisons. Open ALGORITHM LAB to watch how!")
        self.finish()
        self.redraw()

    def finish(self):
        """Round over: update statistics; show the victory screen if the player found both nuggets."""
        if self.done:
            return
        self.done = True
        s, comps = self.s, self.res["comparisons"]
        s["games"] += 1
        s["nuggets"] += len(self.arr)
        s["comps"] += comps
        s["history"] = (s["history"] + [comps])[-10:]
        if not self.revealed:
            cfg = LEVELS[self.level]
            self.score = max(cfg["base"] // 5, cfg["base"] - 60 * self.wrong)
            s["best"] = max(s["best"], self.score)
            s["done"] += 1
            s["levels"][self.level] += 1
            s["xp"] += self.score // 4
            self.beep(1300, 160)
            self.root.after(900, lambda: self.go("victory") if self.page == "play" and self.done else None)
        else:
            s["xp"] += 10
        self.save()

    def reset_round(self):
        self.found, self.mode, self.wrong, self.flash = {}, None, 0, None
        self.started = self.done = self.revealed = False
        self.reveal, self.score = 99, 0
        self.msg = "Round reset. Press START MINING to dig up the same nuggets again."
        self.redraw()

    def new_area_button(self):
        self.new_area(start=self.started and not self.done)
        self.redraw()

    def reset_stats(self):
        if messagebox.askyesno("Reset statistics", "Erase ALL game statistics?\nThis cannot be undone.", icon="warning"):
            self.s.update({"games": 0, "nuggets": 0, "best": 0, "comps": 0, "done": 0, "xp": 0, "history": [],
                           "levels": {k: 0 for k in LEVELS}})
            self.save()
        self.redraw()

    def setopt(self, key, val):
        self.s[key] = val
        self.save()
        self.redraw()

    def go(self, page):
        self.lab_pause()
        self.page = page
        if page == "lab":
            self.step = 0
        if page == "victory":
            self.conf = []
        self.redraw()

    def ring_bell(self):
        self.bell_seen = True
        self.tip_i = (self.tip_i + 1) % len(TIPS)
        self.toast = [TIPS[self.tip_i], 110]
        self.redraw()

    def miner(self):
        """(miner level, XP inside the current level)."""
        return 1 + self.s["xp"] // XP_STEP, self.s["xp"] % XP_STEP

    # ---------------------------------------------------- lab controls
    def lab_pause(self):
        self.playing = False
        if self.lab_job:
            self.root.after_cancel(self.lab_job)
            self.lab_job = None

    def lab_play(self):
        self.lab_pause()
        if self.step >= len(self.res["trace"]) - 1:
            self.step = 0
        self.playing = True
        self.lab_tick()

    def lab_tick(self):
        self.lab_job = None
        if not self.playing:
            return
        last = len(self.res["trace"]) - 1
        if self.step < last:
            self.step += 1
        if self.step < last:
            self.lab_job = self.root.after(SPEEDS[self.s["speed"]], self.lab_tick)
        else:
            self.playing = False
            self.beep(1200, 120)
        self.redraw()

    def lab_move(self, d):
        self.lab_pause()
        self.step = max(0, min(len(self.res["trace"]) - 1, self.step + d))
        self.redraw()

    def lab_restart(self):
        self.lab_pause()
        self.step = 0
        self.redraw()

    def lab_new_data(self):
        self.new_area()
        self.redraw()

    # ----------------------------------------------- hover / click / loop
    def hit(self, box, cmd, hv=()):
        """Register a clickable area. hv = [(item, option, normal, hover)] changes on mouse-over."""
        self.hits.append({"box": box, "cmd": cmd, "hv": hv})

    def hit_at(self, x, y):
        x, y = (x - self.ox) / self.z, (y - self.oy) / self.z      # screen pixels -> layout units
        for h in reversed(self.hits):
            b = h["box"]
            if b[0] <= x <= b[2] and b[1] <= y <= b[3]:
                return h
        return None

    def set_mouse(self, x, y):
        self.mouse = (x, y)
        self.apply_hover()

    def apply_hover(self):
        h = self.hit_at(*self.mouse)
        if h is self.hover:
            return
        c = self.cv
        if self.hover:
            for item, opt, normal, _ in self.hover["hv"]:
                c.itemconfig(item, **{opt: normal})
        self.hover = h
        if h:
            for item, opt, _, hot in h["hv"]:
                c.itemconfig(item, **{opt: hot})
        c.config(cursor="hand2" if h else "")

    def on_click(self, e):
        if self.cine and self.cine.swallow():               # a click that skips the intro never reaches the menu
            return
        h = self.hit_at(e.x, e.y)
        if h:
            h["cmd"]()

    def tick(self):
        """Runs about 25 times per second: moves particles, loading bar and small animations."""
        self.t += 1
        c, p = self.cv, self.page
        c.delete("fx")
        if p == "intro":
            if not self.loaded:
                self.progress = min(1.0, self.progress + .012)
                if self.progress >= 1:
                    self.loaded = True
                    self.redraw()                           # shows the ENTER THE MINE button
            self.fx_particles((0, 0, DESIGN_W, DESIGN_H), 55)
            if not self.loaded:
                self.draw_progress()
        elif p == "home":
            self.fx_particles(self.fxbox, 26)
        elif p == "victory":
            self.fx_confetti()
        elif p == "play" and (self.reveal < 60 or self.flash):
            if self.reveal < 60:
                self.reveal += 1
            if self.flash:
                self.flash[1] -= 1
                if self.flash[1] <= 0:
                    self.flash = None
            self.redraw()
        if self.toast:
            self.toast[1] -= 1
            if self.toast[1] <= 0:
                self.toast = None
                self.redraw()
        c.scale("fx", 0, 0, self.z, self.z)
        c.move("fx", self.ox, self.oy)
        try:
            c.tag_raise("fx", "bgl")                        # particles sit above the scenery, below the UI
        except tk.TclError:
            pass
        self.root.after(40, self.tick)

    def fx_particles(self, box, n):
        if not self.s["particles"] or not box:
            return
        x1, y1, x2, y2 = box
        while len(self.parts) < n:
            self.parts.append([self.rng.uniform(x1, x2), self.rng.uniform(y1, y2), self.rng.uniform(.3, 1.2),
                               self.rng.uniform(1.2, 3.2), self.rng.uniform(0, 6.3)])
        del self.parts[n:]
        for q in self.parts:
            q[1] -= q[2]
            q[0] += math.sin(self.t * .05 + q[4]) * .4
            if not (x1 <= q[0] <= x2 and y1 <= q[1] <= y2):
                q[0], q[1] = self.rng.uniform(x1, x2), y2
            r = q[3] * (.65 + .35 * math.sin(self.t * .2 + q[4]))
            self.cv.create_oval(q[0] - r * 2.2, q[1] - r * 2.2, q[0] + r * 2.2, q[1] + r * 2.2,
                                fill=mix(BG, GOLD, .18), outline="", tags="fx")
            self.cv.create_oval(q[0] - r, q[1] - r, q[0] + r, q[1] + r, fill=BGOLD, outline="", tags="fx")

    def fx_confetti(self):
        if not self.s["particles"]:
            return
        W, H = DESIGN_W, DESIGN_H
        while len(self.conf) < 70:
            self.conf.append([self.rng.uniform(0, W), self.rng.uniform(-H, 0), self.rng.uniform(2, 5),
                              self.rng.uniform(3, 8), self.rng.uniform(0, 6.3),
                              self.rng.choice((GOLD, BGOLD, DGOLD, "#FFE9A6", GREEN))])
        for q in self.conf:
            q[1] += q[2]
            q[0] += math.sin(self.t * .07 + q[4]) * 1.2
            if q[1] > H + 10:
                q[0], q[1] = self.rng.uniform(0, W), -10
            wd = q[3] * abs(math.cos(self.t * .15 + q[4])) + 1       # width shrinks and grows = spinning coin
            self.cv.create_oval(q[0] - wd, q[1] - q[3], q[0] + wd, q[1] + q[3], fill=q[5], outline="", tags="fx")

    def draw_progress(self):
        x1, y1, x2, y2 = self.bar
        fx = max(x1 + 6, x1 + (x2 - x1) * self.progress - 3)
        rrect(self.cv, x1 + 3, y1 + 3, fx, y2 - 3, 5, fill=GOLD, outline="", tags="fx")
        self.cv.create_line(x1 + 8, y1 + 5, fx - 4, y1 + 5, fill="#FFF0B8", width=self.lw(1.5), tags="fx")
        label = ("Sharpening pickaxes...", "Polishing gold nuggets...", "Calibrating the algorithm...", "The mine is ready!")
        self.cv.create_text((x1 + x2) / 2, y2 + 26, text=f"{label[min(3, int(self.progress * 4))]}   {int(self.progress * 100)}%",
                            fill=CREAM, font=self.font(round(14 * self.z), "ui"), tags="fx")

    # ---------------------------------------------------- drawing helpers
    def lw(self, w):
        """Line width in screen pixels (canvas.scale() does not scale line widths)."""
        return max(1, round(w * self.z))

    def font(self, px, kind="uib"):
        key = (px, kind)
        if key not in self.fonts:
            fam, weight = self.fam[kind]
            self.fonts[key] = tkfont.Font(family=fam, size=-px, weight=weight)
        return self.fonts[key]

    def fit(self, s, size, kind, maxw=None):
        """Font for text s; maxw shrinks it until the text fits, so nothing is ever clipped."""
        px = max(7, round(size * self.z))
        while maxw and px > 7 and self.font(px, kind).measure(s) > maxw * self.z:
            px -= 1
        return self.font(px, kind)

    def text(self, x, y, s, size=14, kind="uib", color=WHITE, anchor="center", maxw=None, wrap=0, shadow=False):
        f = self.fit(s, size, kind, maxw)
        opts = dict(text=s, font=f, anchor=anchor, width=wrap * self.z,
                    justify="center" if anchor in ("center", "n", "s") else "left")
        if shadow:
            self.cv.create_text(x, y + 2, fill="#000000", **opts)
        return self.cv.create_text(x, y, fill=color, **opts)

    def para(self, x, y, s, size, color, width, kind="ui", gap=10):
        """Wrapped paragraph; returns the y position below it."""
        b = self.cv.bbox(self.text(x, y, s, size, kind, color, "nw", wrap=width))
        return y + (b[3] - b[1]) / self.z + gap

    def img(self, name, x, y, anchor="center", tags=None):
        return self.cv.create_image(x, y, image=self.art.sprite(name), anchor=anchor, tags=tags)

    def panel(self, x1, y1, x2, y2, style="card"):
        return self.cv.create_image((x1 + x2) / 2, (y1 + y2) / 2, image=self.art.panel(style, x2 - x1, y2 - y1))

    def nug(self, x, y, d, kind="gold", seed=0, glow=False):
        """A gold nugget sprite of (about) diameter d. kind: gold / bright / green / red / dim / rock."""
        D = min(NUG_SIZES, key=lambda v: abs(v - d))
        if glow:
            self.img("glow_%s_%d" % ("green" if kind == "green" else "gold", D), x, y)
        return self.img("n_rock_%d" % D if kind == "rock" else "n_%s%d_%d" % (kind, seed % 2, D), x, y)

    def button(self, x1, y1, x2, y2, label, cmd, kind="gold", on=True, active=False, size=None, icon=None):
        """Image button with hover glow. kind: gold / dark / danger. on=False -> greyed out."""
        A, h = self.art, y2 - y1
        hk = min(BTN_H, key=lambda v: abs(v - h))
        style = "off" if not on else "amber" if active else "dark" if kind == "danger" else kind
        normal = A.button(style, hk, x2 - x1)
        cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
        item = self.cv.create_image(cx, cy, image=normal)
        fg = {"gold": BROWN, "amber": WHITE, "off": "#56627A"}.get(style, CREAM)
        if kind == "danger" and on:
            fg = "#FF9AA5"
        f = self.fit(label, size or max(11, h * .32), "disp2", x2 - x1 - h * 1.15)
        tw = f.measure(label) / self.z
        tx = cx
        if icon:
            iw = A.size("i_" + icon)[0]
            tx = cx + (iw + 10) / 2
            self.img("i_" + icon, tx - tw / 2 - 10 - iw / 2, cy)
        self.cv.create_text(tx, cy + 1, text=label, font=f, fill=fg)
        if on:
            hot = A.button(style + "_hot", hk, x2 - x1) if style != "off" else normal
            self.hit((x1, y1, x2, y2), cmd, [(item, "image", normal, hot)])

    def row(self, x1, y1, x2, y2, items, gap=10):
        """Place several buttons side by side, all with the same width."""
        w = (x2 - x1 - gap * (len(items) - 1)) / len(items)
        for i, it in enumerate(items):
            a = x1 + i * (w + gap)
            self.button(a, y1, a + w, y2, *it)

    def square(self, x1, y1, x2, y2, icon, cmd):
        normal, hot = self.art.panel("sq", x2 - x1, y2 - y1), self.art.panel("sq_hot", x2 - x1, y2 - y1)
        item = self.cv.create_image((x1 + x2) / 2, (y1 + y2) / 2, image=normal)
        self.img("i_" + icon, (x1 + x2) / 2, (y1 + y2) / 2)
        self.hit((x1, y1, x2, y2), cmd, [(item, "image", normal, hot)])

    def stat_card(self, x1, y1, x2, y2, label, value, color=GOLD, style="card"):
        h = y2 - y1
        self.panel(x1, y1, x2, y2, style)
        self.text((x1 + x2) / 2, y1 + 14, label, 11, "uib", MUTED, "n", wrap=x2 - x1 - 20)
        self.text((x1 + x2) / 2, y1 + h * .72, str(value), 27, "disp", color, maxw=x2 - x1 - 22, shadow=True)

    def toggle(self, x, y, on, cmd):
        edge = DGOLD if on else EDGE
        pill = rrect(self.cv, x, y, x + 64, y + 30, 15, fill="#1E9E62" if on else "#1C2840", outline=edge, width=self.lw(1.5))
        kx = x + 48 if on else x + 16
        self.cv.create_oval(kx - 11, y + 4, kx + 11, y + 26, fill=CREAM if on else "#8D97AB", outline="")
        self.text(x - 14, y + 15, "ON" if on else "OFF", 13, "uib", GREEN if on else MUTED, "e")
        self.hit((x, y, x + 64, y + 30), cmd, [(pill, "outline", edge, BGOLD)])

    def bars(self, x1, y1, x2, y2, data):
        """Simple bar chart. data = [(label, value, colour)]."""
        c = self.cv
        if not data:
            self.nug((x1 + x2) / 2, (y1 + y2) / 2 - 24, 48, "dim", 1)
            self.text((x1 + x2) / 2, (y1 + y2) / 2 + 22, "Play a game to see your chart!", 14, "ui", MUTED)
            return
        biggest = max(v for _, v, _ in data) or 1
        slot = (x2 - x1) / len(data)
        bw = min(64, slot * .56)
        base = y2 - 24
        c.create_line(x1, base, x2, base, fill=mix(DGOLD, BG, .3), width=self.lw(2))
        for i, (lab, v, col) in enumerate(data):
            cx = x1 + slot * (i + .5)
            bh = max(2, (base - y1 - 26) * v / biggest)
            rrect(c, cx - bw / 2, base - bh, cx + bw / 2, base, min(6, bw / 3, bh / 2), fill=mix(col, BG, .25), outline=col,
                  width=self.lw(1))
            c.create_rectangle(cx - bw / 2 + 3, base - bh + 3, cx - bw / 2 + bw * .32, base - 1, fill=mix(col, WHITE, .3),
                               outline="")
            self.text(cx, base - bh - 13, str(v), 13, "disp2", WHITE)
            self.text(cx, base + 13, lab, 11, "uib", MUTED, maxw=slot - 4)

    def heading(self, title, sub, right=CR):
        self.img(title, CL - 2, 104, anchor="w")
        self.text(CL + 1, 141, sub, 14, "ui", MUTED, "w", maxw=right - CL)

    # ------------------------------------------------------ whole screen
    def redraw(self):
        c = self.cv
        c.delete("all")
        self.hits, self.hover, self.fxbox = [], None, None
        if self.page == "cine":
            self.cine.redraw()                              # the cinematic paints itself (class Cinematic); the menu art
            return                                          # is NOT loaded yet, so the start-up stays light
        W, H = max(c.winfo_width(), 200), max(c.winfo_height(), 150)
        key, z = self.pick_scale(W, H)
        if key not in self.arts:
            self.arts[key] = Art(key, z)
        self.art, self.z = self.arts[key], z
        self.ox, self.oy = (W - DESIGN_W * z) / 2, (H - DESIGN_H * z) / 2
        if self.page == "intro":
            self.pg_intro()
        else:
            c.create_image(0, 0, image=self.art.file("bg"), anchor="nw", tags="bgl")
            if self.page == "home":
                c.create_image(DESIGN_W, 0, image=self.art.file("hero"), anchor="ne", tags="bgl")
            self.shell()
            getattr(self, "pg_" + self.page)()
            self.draw_toast()
        c.scale("all", 0, 0, z, z)                          # layout units -> screen pixels
        c.move("all", self.ox, self.oy)
        self.apply_hover()
        if self.cine:
            self.cine.after_redraw()                        # keeps the fade-in cover on top of the menu

    def shell(self):
        """Left navigation sidebar and the top-right player profile, bell and settings buttons."""
        c, A = self.cv, self.art
        self.panel(12, 10, 246, 494, "side")
        self.img("logo", 129, 84)
        active = {"learn": "lab", "victory": "play"}.get(self.page, self.page)
        y = 160
        for i, (label, page, icon) in enumerate(NAV):
            on, cy = page == active, y + 26
            if on:
                c.create_image(129, cy, image=A.button("amber", 52, 230))
                self.hit((16, y, 242, y + 52), lambda p=page: self.go(p))
            else:
                plate = c.create_image(129, cy, image=A.blank)
                self.hit((16, y, 242, y + 52), lambda p=page: self.go(p), [(plate, "image", A.blank, A.button("dark", 52, 230))])
            self.img("i_" + icon, 46, cy)
            self.text(70, cy, label, 17, "uib", WHITE if on else "#E2E6EE", "w", maxw=160, shadow=on)
            if i < len(NAV) - 1 and not on and NAV[i + 1][1] != active:
                c.create_line(44, y + 53, 226, y + 53, fill="#2A2A26", width=self.lw(1))
            y += 54
        self.panel(790, 12, 1130, 66, "pill")
        self.img("avatar", 821, 39)
        lvl, xp = self.miner()
        self.text(856, 27, "Miner", 17, "uib", WHITE, "w")
        self.text(856, 50, f"Level {lvl}", 15, "ui", GOLD, "w")
        self.text(1112, 27, f"{xp} / {XP_STEP} XP", 12, "ui", "#D5DAE4", "e")
        rrect(c, 948, 43, 1112, 54, 5, fill="#03070E", outline="#4A3F25", width=self.lw(1))
        fw = max(8, 162 * xp / XP_STEP)
        rrect(c, 949, 44, 949 + fw, 53, 4, fill=GOLD, outline="")
        c.create_line(953, 46.5, 945 + fw, 46.5, fill="#FFEDB0", width=self.lw(1.5))
        self.square(1146, 13, 1198, 65, "bell", self.ring_bell)
        if not self.bell_seen:
            c.create_oval(1182, 19, 1194, 31, fill="#FF3B3B", outline="#FFD3D3", width=self.lw(1))
        self.square(1210, 13, 1262, 65, "gear", lambda: self.go("settings"))

    def draw_toast(self):
        if not self.toast:
            return
        self.panel(770, 76, 1262, 132, "card_hi")
        self.img("i_bell", 798, 104)
        self.text(822, 104, self.toast[0], 13, "ui", WHITE, "w", wrap=424)

    # ------------------------------------------------------ INTRO SCREEN
    def pg_intro(self):
        self.cv.create_image(0, 0, image=self.art.file("intro"), anchor="nw", tags="bgl")
        self.img("logo_big", 640, 236)
        self.text(640, 442, "Dig Deep.   Discover Gold.   Master the Algorithm.", 20, "disp2", CREAM, shadow=True)
        self.bar = (380, 492, 900, 508)
        if self.loaded:
            self.button(450, 472, 830, 536, "ENTER THE MINE", lambda: self.go("home"), size=24, icon="play_dark")
        else:
            rrect(self.cv, *self.bar, 8, fill="#05080F", outline=DGOLD, width=self.lw(2))

    # ------------------------------------------------------ HOME
    def pg_home(self):
        c, A, s = self.cv, self.art, self.s
        self.fxbox = (560, 20, 1270, 340)
        cx = 456
        self.img("i_pickaxes", cx, 92)
        self.img("t_home1", cx, 137)
        self.img("t_home2", cx, 183)
        self.text(cx, 222, "Explore hidden treasures and discover", 17, "ui", "#E8EBF2", shadow=True)
        self.text(cx, 245, "the lightest and heaviest gold nuggets.", 17, "ui", "#E8EBF2", shadow=True)
        self.button(300, 268, 612, 332, "START MINING", self.start_mining, size=25, icon="play_dark")
        cw, g = 318, 15
        y = 352
        for i, (lab, val, em) in enumerate((("TOTAL NUGGETS DISCOVERED", s["nuggets"], "nugget"),
                                            ("BEST MINING SCORE", s["best"], "trophy"),
                                            ("CHALLENGES COMPLETED", s["done"], "medal"))):
            a = CL + i * (cw + g)
            self.panel(a, y, a + cw, y + 82, "card")
            self.img("em_" + em, a + 50, y + 41)
            self.text(a + 96, y + 25, lab, 13, "uib", "#E9EBF1", "w", maxw=cw - 110)
            self.text(a + 96, y + 56, f"{val:,}", 32, "disp", GOLD, "w", maxw=cw - 110, shadow=True)
        ty, mid = 468, (CL + CR) / 2
        half = A.size("t_select")[0] / 2
        self.img("t_select", mid, ty)
        for x1, x2, tip in ((CL + 30, mid - half - 18, mid - half - 18), (mid + half + 18, CR - 30, mid + half + 18)):
            c.create_line(x1, ty, x2, ty, fill=mix(DGOLD, BG, .15), width=self.lw(1.3))
            c.create_polygon(tip - 6, ty, tip, ty - 6, tip + 6, ty, tip, ty + 6, fill=GOLD, outline="")
        y = 496
        for i, (name, cfg) in enumerate(LEVELS.items()):
            a, sel = CL + i * (cw + g), name == self.level
            m = a + cw / 2
            hot = A.file("card_%s_hot" % cfg["art"])
            normal = hot if sel else A.file("card_" + cfg["art"])
            item = c.create_image(m, y + 92, image=normal)
            self.hit((a, y, a + cw, y + 184), lambda n=name: self.set_level(n), [(item, "image", normal, hot)])
            self.img("i_goldbars", m - 64, y + 146)
            self.text(m - 46, y + 146, f"{cfg['n']} Nuggets", 14, "uib", WHITE, "w")
            self.img("i_bag", m - 64, y + 168)
            self.text(m - 46, y + 168, f"10 \u2013 {cfg['hi']} g", 14, "ui", "#D9DDE6", "w")
            if sel:
                self.img("badge_sel", m, y)
        self.text(mid, 704, "Click a mine to select it, then press START MINING.", 12, "ui", MUTED)

    # ------------------------------------------------------ PLAY
    def pg_play(self):
        n, cfg = len(self.arr), LEVELS[self.level]
        L, R = CL, CR
        self.heading("t_play", f"{self.level.title()}   |   {n} nuggets   |   weights 10 - {cfg['hi']} g", R - 280)
        pot = 0 if self.revealed else max(cfg["base"] // 5, cfg["base"] - 60 * self.wrong)
        for k, (lab, val, col) in enumerate((("MISTAKES", self.wrong, RED if self.wrong else WHITE), ("SCORE", pot, GOLD))):
            a = R - 252 + k * 130
            self.panel(a, 84, a + 122, 136, "card")
            self.text(a + 61, 99, lab, 11, "uib", MUTED)
            self.text(a + 61, 121, str(val), 21, "disp", col, maxw=106, shadow=True)
        self.panel(L, 154, R, 198, "strip")
        self.img("i_pickaxes_s", L + 24, 176)
        self.text(L + 44, 176, self.msg, 15, "ui", BGOLD if self.mode else WHITE, "w", maxw=R - L - 64)
        can = self.started and not self.done
        self.row(L, 602, R, 646, [("START MINING", self.start_mining, "gold", (not self.started) or self.done),
                                  ("NEW MINING AREA", self.new_area_button, "dark"),
                                  ("FIND LIGHTEST", lambda: self.find_mode("min"), "dark", can and "min" not in self.found, self.mode == "min"),
                                  ("FIND HEAVIEST", lambda: self.find_mode("max"), "dark", can and "max" not in self.found, self.mode == "max")])
        self.row(L, 654, R, 698, [("REVEAL ANSWER", self.reveal_answer, "dark", not self.done),
                                  ("RESET", self.reset_round, "dark"),
                                  ("MAIN MENU", lambda: self.go("home"), "dark")])
        fx1, fy1, fx2, fy2 = L, 208, R, 590                 # the field of nuggets
        self.panel(fx1, fy1, fx2, fy2, "card")
        cols = {6: 3, 10: 5, 16: 8}.get(n, 5)
        rows, g = -(-n // cols), 12
        ix1, iy1 = fx1 + 14, fy1 + 14
        cw = (fx2 - fx1 - 28 - g * (cols - 1)) / cols
        ch = (fy2 - fy1 - 28 - g * (rows - 1)) / rows
        d = min(cw * .5, ch * .52, 92)
        for i, wgt in enumerate(self.arr):
            a, b = ix1 + (i % cols) * (cw + g), iy1 + (i // cols) * (ch + g)
            is_min, is_max = self.found.get("min") == i, self.found.get("max") == i
            flash = bool(self.flash and self.flash[0] == i)
            style = "red" if flash else "green" if is_min else "card_hi" if is_max else "cell"
            normal = self.art.panel(style, cw, ch)
            box = self.cv.create_image(a + cw / 2, b + ch / 2, image=normal)
            cx, cy = a + cw / 2, b + ch * .44
            self.text(a + 14, b + 18, f"#{i + 1}", 13, "uib", MUTED, "w")
            grow = 1 if self.reveal >= 60 else max(0, min(1, (self.reveal - i * 2) / 10))
            if not self.started or grow <= 0:
                self.nug(cx, cy, d * .9, "rock", i)
                self.text(cx, cy, "?", 24, "disp", CREAM, shadow=True)
                continue
            kind = "red" if flash else "green" if is_min else "bright" if is_max else "gold"
            self.nug(cx, cy, d * (.3 + .7 * grow), kind, i, glow=is_min or is_max)
            if grow < 1:
                continue
            self.text(cx, b + ch * .85, f"{wgt} g", 18, "disp2", WHITE, maxw=cw - 16, shadow=True)
            if is_min or is_max:
                self.text(a + cw - 12, b + 18, "LIGHTEST" if is_min else "HEAVIEST", 11, "uib",
                          GREEN if is_min else BGOLD, "e")
            if self.started and not self.done:
                hot = self.art.panel("cell_hi", cw, ch) if style == "cell" else normal
                self.hit((a, b, a + cw, b + ch), lambda i=i: self.pick(i), [(box, "image", normal, hot)])

    # ------------------------------------------------------ LEVELS
    def pg_levels(self):
        c, A, g = self.cv, self.art, 16
        self.heading("t_levels", "Deeper mines hold more nuggets and heavier gold. The algorithm handles them all!")
        top, bot, cw = 174, 700, (CR - CL - 2 * g) / 3
        for i, (name, cfg) in enumerate(LEVELS.items()):
            a, sel = CL + i * (cw + g), name == self.level
            b, mid = a + cw, a + cw / 2
            normal = A.panel(cfg["style"] if sel else "card", cw, bot - top)
            box = c.create_image(mid, (top + bot) / 2, image=normal)
            self.hit((a, top, b, bot), lambda n=name: self.set_level(n), [(box, "image", normal, A.panel(cfg["style"], cw, bot - top))])
            c.create_image(mid, top + 10, image=A.file("lvlart_" + cfg["art"]), anchor="n")
            if sel:
                self.img("badge_sel", mid, top)
            self.img("t_lvl_" + cfg["art"], mid, top + 188)
            comps = run_algorithm(list(range(cfg["n"])))["comparisons"]       # same count for every array of this size
            y = top + 226
            for lab, val in (("NUGGETS", cfg["n"]), ("WEIGHTS", f"10 - {cfg['hi']} g"),
                             ("COMPARISONS NEEDED", comps), ("TIMES COMPLETED", self.s["levels"][name])):
                self.text(a + 22, y, lab, 12, "uib", MUTED, "w", maxw=cw * .55)
                self.text(b - 22, y, str(val), 16, "disp2", WHITE, "e", maxw=cw * .38)
                c.create_line(a + 20, y + 16, b - 20, y + 16, fill=mix(EDGE, BG, .3), width=self.lw(1))
                y += 34
            self.text(mid, y + 6, cfg["tip"], 14, "ui", mix(MUTED, WHITE, .3), "n", wrap=cw - 44)
            self.button(a + 22, bot - 66, b - 22, bot - 14, "SELECT & PLAY", lambda n=name: self.play_level(n), size=17)

    # ------------------------------------------------------ HOW TO PLAY
    def pg_how(self):
        c, L, R = self.cv, CL, CR
        self.heading("t_how", "Find the lightest and heaviest nugget - then watch the algorithm do it with Divide and Conquer.")
        top, bot = 160, 700
        lw = (R - L - 16) * .56
        self.panel(L, top, L + lw, bot, "card")
        self.text(L + 26, top + 30, "YOUR MISSION", 18, "disp2", GOLD, "w")
        steps = ("Press START MINING. A field of gold nuggets appears. Each nugget shows its ID and its weight in grams.",
                 "Press FIND LIGHTEST, then click the nugget you think is the lightest. Do the same with FIND HEAVIEST.",
                 "A wrong guess tells you if a lighter or heavier nugget exists. Every mistake lowers your score.",
                 "Stuck? REVEAL ANSWER shows the result the algorithm calculated (no score for that round).",
                 "Find both nuggets to win. Then open ALGORITHM LAB to watch Divide and Conquer solve the very same field.")
        y = top + 62
        for k, s in enumerate(steps, 1):
            c.create_oval(L + 26, y, L + 56, y + 30, fill=GOLD, outline=BGOLD, width=self.lw(1.5))
            self.text(L + 41, y + 15, str(k), 15, "disp", BROWN)
            y = max(self.para(L + 72, y + 4, s, 15, WHITE, lw - 100, gap=18), y + 48)
        rx = L + lw + 16
        self.panel(rx, top, R, bot, "card")
        self.text(rx + 24, top + 30, "THE BUTTONS", 18, "disp2", GOLD, "w")
        y = top + 60
        for name, desc in (("START MINING", "Dig up the nuggets of this area."), ("NEW MINING AREA", "Create a fresh set of nuggets."),
                           ("FIND LIGHTEST / HEAVIEST", "Choose what you are looking for, then click a nugget."),
                           ("REVEAL ANSWER", "Let the algorithm show the result."), ("RESET", "Start this area again."),
                           ("MAIN MENU", "Back to the home screen.")):
            self.text(rx + 24, y + 6, name, 14, "disp2", BGOLD, "w", maxw=R - rx - 48)
            y = self.para(rx + 24, y + 18, desc, 14, MUTED, R - rx - 48, gap=12)
        if bot - y > 60:
            self.panel(rx + 18, y + 6, R - 18, y + 62, "green")
            self.text((rx + R) / 2, y + 34, "SCORE = base (300 / 600 / 1000)\nminus 60 for every mistake.", 14, "uib", GREEN)

    # ------------------------------------------------------ STATISTICS
    def pg_stats(self):
        L, R, s = CL, CR, self.s
        self.heading("t_stats", "Your mining career at a glance.")
        avg = s["comps"] / s["games"] if s["games"] else 0
        top, ch = 160, 106
        gw = (R - L - 48) / 5
        for i, (lab, val) in enumerate((("TOTAL GAMES PLAYED", s["games"]), ("TOTAL NUGGETS ANALYZED", s["nuggets"]),
                                        ("BEST SCORE", s["best"]), ("AVERAGE COMPARISONS", f"{avg:.1f}"),
                                        ("COMPLETED DIFFICULTY LEVELS", f"{sum(1 for v in s['levels'].values() if v)} / 3"))):
            a = L + i * (gw + 12)
            self.stat_card(a, top, a + gw, top + ch, lab, val)
        cy, bot, half = top + ch + 16, 700, (R - L - 16) / 2
        self.panel(L, cy, L + half, bot, "card")
        self.text(L + 24, cy + 30, "GAMES COMPLETED BY DIFFICULTY", 15, "disp2", GOLD, "w", maxw=half - 48)
        self.bars(L + 30, cy + 58, L + half - 30, bot - 16,
                  [(name, s["levels"][name], cfg["color"]) for name, cfg in LEVELS.items()] if s["done"] else [])
        self.panel(L + half + 16, cy, R, bot, "card")
        self.text(L + half + 40, cy + 30, "COMPARISONS IN YOUR LAST GAMES", 15, "disp2", GOLD, "w", maxw=half - 48)
        self.bars(L + half + 46, cy + 58, R - 30, bot - 16, [(f"#{i + 1}", v, GOLD) for i, v in enumerate(s["history"])])

    # ------------------------------------------------------ SETTINGS
    def pg_settings(self):
        w = 720
        L = (CL + CR) / 2 - w / 2
        R = L + w
        self.heading("t_settings", "Tune the mine to your taste. Changes are saved automatically.")
        y = 172
        rows = (("ANIMATION SPEED", "How fast AUTO PLAY runs in the Algorithm Lab."),
                ("SOUND EFFECTS", "Short beeps for correct and wrong picks."),
                ("PARTICLE EFFECTS", "Floating gold dust and victory confetti."),
                ("RESET GAME STATISTICS", "Erase games, scores and charts."))
        for i, (name, desc) in enumerate(rows):
            self.panel(L, y, R, y + 74, "card")
            self.text(L + 24, y + 27, name, 16, "disp2", WHITE, "w", maxw=w * .44)
            self.text(L + 24, y + 51, desc, 13, "ui", MUTED, "w", maxw=w * .46)
            if i == 0:
                for j, sp in enumerate(SPEEDS):
                    a = R - 20 - 3 * 108 - 2 * 8 + j * 116
                    self.button(a, y + 19, a + 108, y + 55, sp.upper(), lambda v=sp: self.setopt("speed", v),
                                "dark", True, self.s["speed"] == sp, 13)
            elif i == 1:
                self.toggle(R - 92, y + 22, self.s["sound"], lambda: self.setopt("sound", not self.s["sound"]))
            elif i == 2:
                self.toggle(R - 92, y + 22, self.s["particles"], lambda: self.setopt("particles", not self.s["particles"]))
            else:
                self.button(R - 172, y + 19, R - 20, y + 55, "RESET", self.reset_stats, "danger", True, False, 14)
            y += 86
        self.button(L + 140, y + 14, R - 140, y + 66, "BACK TO MENU", lambda: self.go("home"), size=18)

    # ------------------------------------------------------ ALGORITHM TREE
    def draw_tree(self, x1, y1, x2, y2, res, step=None, lab=False):
        """Draw the recursion tree from the recorded execution. step=None draws the finished tree."""
        c, nodes, tr = self.cv, res["nodes"], res["trace"]
        first, done, partial = {}, {}, {}
        for i, e in enumerate(tr):
            if e["node"] is not None:
                first.setdefault(e["node"], i)
                if e["kind"] in ("single", "pair", "merge"):
                    done[e["node"]] = i
                if lab and (step is None or i <= step) and e["kind"] in ("single", "pair", "cmp_min", "cmp_max", "merge"):
                    partial[e["node"]] = e["cur"]
        pos, slot = {}, [0]

        def place(nd):                                      # leaves get slots, parents sit in the middle
            kids = nodes[nd]["kids"]
            if not kids:
                pos[nd] = slot[0]
                slot[0] += 1
            else:
                for k in kids:
                    place(k)
                pos[nd] = (pos[kids[0]] + pos[kids[-1]]) / 2
        place(0)
        levels = max(v["depth"] for v in nodes.values()) + 1
        sw, lh = (x2 - x1) / slot[0], (y2 - y1) / levels
        bw, bh = min(sw * .92, 120), min(lh * .72, 44)
        xy = lambda nd: (x1 + (pos[nd] + .5) * sw, y1 + nodes[nd]["depth"] * lh + lh / 2)
        cur = tr[step]["node"] if step is not None else None
        if lab and step is not None and tr[step]["kind"] == "final":
            cur = 0
        show = [nd for nd in nodes if step is None or first[nd] <= step]
        for nd in show:
            par = nodes[nd]["parent"]
            if par is not None:
                (px, py), (qx, qy) = xy(par), xy(nd)
                line = (px, py + bh / 2, qx, qy - bh / 2)
                if lab:
                    c.create_line(*line, fill="#1D392D", width=self.lw(7))
                    c.create_line(*line, fill="#AD7F1F", width=self.lw(3))
                    c.create_line(*line, fill=BGOLD, width=self.lw(1))
                else:
                    c.create_line(*line, fill=DGOLD, width=self.lw(2))
        for nd in show:
            v, (x, y) = nodes[nd], xy(nd)
            fin = step is None or done.get(nd, 10 ** 9) <= step
            if lab:
                style = "lab_active" if nd == cur else "lab_solved" if fin else "lab_idle"
                self.panel(x - bw / 2, y - bh / 2, x + bw / 2, y + bh / 2, style)
                self.text(x, y - bh * .22, f"[{v['low']} - {v['high']}]", 11, "uib", "#B1D9DD", maxw=bw - 12)
                values = v["res"] if fin else partial.get(nd)
                if values is None:
                    self.text(x, y + bh * .22, "Finding...", 12, "uib", MUTED, maxw=bw - 12)
                else:
                    left, right = ("-" if value is None else str(value) for value in values)
                    f = self.fit(left + " / " + right, 15, "uib", bw - 12)
                    start = x - f.measure(left + " / " + right) / self.z / 2
                    for label, color in ((left, GREEN), (" / ", "#9BC6CE"), (right, BGOLD)):
                        c.create_text(start, y + bh * .22, text=label, font=f, fill=color, anchor="w")
                        start += f.measure(label) / self.z
            else:
                border = BGOLD if nd == cur else GREEN if fin else EDGE
                fill = "#2A2410" if nd == cur else "#0E2A22" if fin else PANEL2
                rrect(c, x - bw / 2, y - bh / 2, x + bw / 2, y + bh / 2, 8, fill=fill, outline=border,
                      width=self.lw(2 if nd == cur else 1.2))
                self.text(x, y - bh * .21, f"[{v['low']}-{v['high']}]", 11, "ui", MUTED, maxw=bw - 6)
                self.text(x, y + bh * .22, f"{v['res'][0]} / {v['res'][1]}" if fin else "...", 12, "uib",
                          WHITE if fin else MUTED, maxw=bw - 6)

    def tabs(self, active):
        bw = 130
        self.button(CR - 2 * bw - 10, 86, CR - bw - 10, 122, "VISUALIZER", lambda: self.go("lab"), "dark", True, active == "lab", 13)
        self.button(CR - bw, 86, CR, 122, "LEARN", lambda: self.go("learn"), "dark", True, active == "learn", 13)

    # ------------------------------------------------------ ALGORITHM LAB
    def pg_lab(self):
        c, A, L, R = self.cv, self.art, CL, CR
        tr = self.res["trace"]
        ev, last, n = tr[self.step], len(tr) - 1, len(self.arr)
        self.heading("t_lab", f"Divide, solve, combine. Replay the actual comparisons for {n} nuggets.", R - 290)
        self.tabs("lab")
        top, cy1, cy2 = 156, 656, 700
        my1, my2, sx1, mx2 = 578, 646, R - 200, R - 212
        k, low, high, mid = ev["kind"], ev["low"], ev["high"], ev["mid"]
        final = k == "final"
        for name, x, y in (("lab_array", (L + mx2) / 2, top + 70),
                           ("lab_tree", (L + mx2) / 2, top + 281),
                           ("lab_stats", (sx1 + R) / 2, top + 206),
                           ("lab_success" if final else "lab_step", (L + R) / 2, (my1 + my2) / 2)):
            c.create_image(x, y, image=A.file(name))
        cell = (mx2 - L - 20) / n
        d = min(cell * .66, 64)
        mnv, mxv = self.res["min"], self.res["max"]
        px = lambda i: L + 10 + cell * (i + .5)
        ny = top + 56
        for i, wgt in enumerate(self.arr):
            inside = low <= i <= high
            kind, ring = "gold", None
            if final:
                kind = "green" if wgt == mnv else "bright" if wgt == mxv else "gold"
            elif k == "divide" and inside:
                ring = BLUE if i <= mid else VIOLET
            elif k == "merge" and inside:
                ring = GREEN if wgt == ev["vals"][0] else GOLD if wgt == ev["vals"][1] else None
            elif k in ("single", "pair", "cmp_min", "cmp_max") and inside and wgt in ev["vals"]:
                ring = BGOLD
            self.img("lab_podium_%d" % n, px(i), ny + d * .42)
            glow = final and wgt in (mnv, mxv)
            self.nug(px(i), ny, d, kind, i, glow=glow)
            if ring:
                r = d * .64
                c.create_oval(px(i) - r, ny - r, px(i) + r, ny + r, outline=ring, width=self.lw(1.5), dash=(2, 4))
            self.text(px(i), top + 16, str(i), 12, "uib", WHITE if inside else MUTED)
            chipw = min(64, cell * .78)
            style = "lab_chip_green" if final and wgt == mnv else "lab_chip_gold" if final and wgt == mxv else "lab_chip"
            self.panel(px(i) - chipw / 2, top + 88, px(i) + chipw / 2, top + 108, style)
            self.text(px(i), top + 98, str(wgt), 13, "uib", WHITE if inside else MUTED, maxw=chipw - 8)
        yb = top + 114

        def bracket(a, b, col, label):
            xa, xb = px(a) - cell * .44, px(b) + cell * .44
            line = (xa, yb - 7, xa, yb, xb, yb, xb, yb - 7)
            c.create_line(*line, fill=mix(col, BG, .75), width=self.lw(5))
            c.create_line(*line, fill=col, width=self.lw(1.5))
            self.text((xa + xb) / 2, yb + 13, label, 11, "uib", col, maxw=xb - xa)
        if k == "divide":
            bracket(low, mid, BLUE, f"LEFT {low}-{mid}")
            bracket(mid + 1, high, VIOLET, f"RIGHT {mid + 1}-{high}")
        else:
            bracket(low, high, GOLD, "WHOLE ARRAY" if (low, high) == (0, n - 1) else f"GROUP {low}-{high}")
        self.draw_tree(L + 22, top + 164, mx2 - 22, my1 - 26, self.res, self.step, lab=True)
        self.text(L + 22, top + 391, "Each node shows: lightest / heaviest", 10, "ui", "#86B5BF", "w")
        self.img("lab_i_check" if final else "lab_i_layers", L + 33, (my1 + my2) / 2)
        change = ev["comps"] - (tr[self.step - 1]["comps"] if self.step else 0)
        badge = f"+{change} COMPARISON" if change else "NO NEW COMPARISON"
        self.text(L + 64, my1 + 17, PHASE[k], 14, "uib", GREEN if final else GOLD, "w", maxw=R - L - 270)
        self.text(R - 18, my1 + 17, f"STEP {self.step + 1}/{len(tr)}  |  {badge}", 10, "uib", "#A2CDD3", "e", maxw=250)
        self.text(L + 64, my1 + 31, ev["text"], 13, "ui", WHITE, "nw", wrap=R - L - 84)
        cm = lambda v: "-" if v is None else str(v)
        items = (("CURRENT STEP", f"{self.step + 1} / {len(tr)}", WHITE, "target"),
                 ("COMPARISONS", ev["comps"], GOLD, "compare"),
                 ("FINAL MINIMUM" if final else "LATEST MINIMUM", cm(ev["cur"][0]), GREEN, "down"),
                 ("FINAL MAXIMUM" if final else "LATEST MAXIMUM", cm(ev["cur"][1]), GOLD, "up"),
                 ("GROUP SPLITS", ev["divs"], BLUE, "layers"))
        rh = 70
        for i, (label, val, col, icon) in enumerate(items):
            yy = top + 8 + i * rh
            self.panel(sx1 + 12, yy + 12, sx1 + 52, yy + 52, "lab_icon")
            self.img("lab_i_" + icon, sx1 + 32, yy + 32)
            self.text(sx1 + 64, yy + 17, label, 10, "uib", "#B8CBD3", "w", maxw=R - sx1 - 74)
            self.text(sx1 + 64, yy + 43, str(val), 25, "uib", col, "w", maxw=R - sx1 - 74, shadow=True)
            c.create_line(sx1 + 14, yy + 64, R - 14, yy + 64, fill="#263B43", width=self.lw(1))
        note = "These are the final results\nfor the whole array." if final else "Latest values are local,\nnot the whole-array answer."
        self.text((sx1 + R) / 2, top + 380, note, 10, "ui", "#7DA1B2", wrap=176)
        self.row(L, cy1, R, cy2, [("PREVIOUS", lambda: self.lab_move(-1), "dark", self.step > 0),
                                   ("NEXT STEP", lambda: self.lab_move(1), "gold", self.step < last),
                                   ("AUTO PLAY", self.lab_play, "dark", not self.playing),
                                   ("PAUSE", lambda: (self.lab_pause(), self.redraw()), "dark", self.playing),
                                   ("RESTART", self.lab_restart, "dark"),
                                   ("NEW DATA", self.lab_new_data, "dark")], gap=8)

    # ------------------------------------------------------ EDUCATION CENTER
    def pg_learn(self):
        L, R, g = CL, CR, 12
        w = R - L
        self.heading("t_learn", "Divide and Conquer: finding the minimum and maximum together.", R - 290)
        self.tabs("learn")
        top, bot = 156, 700
        cw, chh = (w - 2 * g) / 3, 116
        for i, (name, col, style, body) in enumerate((
                ("DIVIDE", BLUE, "blue", "Break the array into smaller parts: cut the nugget list in the middle into a left half and a right half."),
                ("CONQUER", VIOLET, "violet", "Solve each smaller part recursively. Stop when a part has 1 nugget (0 comparisons) or 2 nuggets (1 comparison)."),
                ("COMBINE", GOLD, "card_hi", "Compare the results: the smaller of the two minimums and the larger of the two maximums (2 comparisons)."))):
            a = L + i * (cw + g)
            self.panel(a, top, a + cw, top + chh, style)
            self.text(a + 18, top + 24, name, 17, "disp", col, "w")
            self.para(a + 18, top + 42, body, 13, WHITE, cw - 36)
        py = top + chh + g
        lw = w * .46
        self.panel(L, py, L + lw, bot, "card")
        self.text(L + 20, py + 26, "WHAT IS DIVIDE AND CONQUER?", 15, "disp2", GOLD, "w", maxw=lw - 40)
        y = self.para(L + 20, py + 46, "A big problem is split into smaller copies of itself. We solve the small copies, "
                      "then combine their answers. Here the problem is: find the lightest and heaviest nugget.", 13, WHITE, lw - 40)
        for head, body in (("TIME COMPLEXITY:  O(n)", "T(n) = 2T(n/2) + 2, about 3n/2 - 2 comparisons."),
                           ("AUXILIARY SPACE:  O(log n)", "Only the recursion stack is used (balanced split).")):
            self.text(L + 20, y + 8, head, 14, "disp2", GREEN, "w", maxw=lw - 40)
            y = self.para(L + 20, y + 22, body, 13, MUTED, lw - 40)
        if bot - y > 140:                                    # pseudo-code only if there is room
            lines = ("find_min_max(arr, low, high):", " if low == high: return arr[low], arr[low]",
                     " if high == low+1: compare once, return", " mid = (low + high) // 2",
                     " left  = find_min_max(arr, low, mid)", " right = find_min_max(arr, mid+1, high)",
                     " return smaller min, larger max")
            rrect(self.cv, L + 16, y, L + lw - 16, y + 18 * len(lines) + 16, 8, fill="#050A14", outline=mix(DGOLD, BG, .4),
                  width=self.lw(1))
            for line in lines:
                self.text(L + 28, y + 17, line, 12, "mono", BGOLD, "w", maxw=lw - 56)
                y += 18
        rx = L + lw + g
        self.panel(rx, py, R, bot, "card")
        ex = [45, 12, 78, 23]
        er = run_algorithm(ex)
        self.text(rx + 20, py + 26, "PRACTICAL EXAMPLE", 15, "disp2", GOLD, "w")
        self.text(rx + 20, py + 50, "Array = " + str(ex), 14, "uib", WHITE, "w")
        step = (R - rx - 100) / 3
        for i, v in enumerate(ex):
            kind = "green" if v == er["min"] else "bright" if v == er["max"] else "gold"
            self.nug(rx + 50 + i * step, py + 88, 32, kind, i, glow=kind != "gold")
            self.text(rx + 50 + i * step, py + 88 + 28, f"{v} g", 13, "uib", WHITE, maxw=step - 6)
        self.draw_tree(rx + 14, py + 136, R - 14, bot - 66, er)
        self.text(rx + 20, bot - 44, f"Minimum = {er['min']}     Maximum = {er['max']}", 15, "disp2", GREEN, "w", maxw=R - rx - 40)
        self.text(rx + 20, bot - 20, f"Comparisons = {er['comparisons']}  (1 + 1 for the pairs, 2 to combine)", 13,
                  "ui", MUTED, "w", maxw=R - rx - 40)

    # ------------------------------------------------------ VICTORY
    def pg_victory(self):
        w, cx = 840, (CL + CR) / 2
        L, R = cx - w / 2, cx + w / 2
        self.img("t_victory", cx, 112)
        self.text(cx, 152, "You found the treasure with a Divide and Conquer algorithm.", 15, "ui", MUTED)
        top, nh = 178, 170
        for j, (lab, val, kind, col, style) in enumerate((("SMALLEST NUGGET", self.res["min"], "green", GREEN, "green"),
                                                          ("LARGEST NUGGET", self.res["max"], "bright", BGOLD, "card_hi"))):
            a = L + j * (w / 2 + 8)
            b = a + w / 2 - 8
            idx = self.arr.index(val)
            self.panel(a, top, b, top + nh, style)
            self.nug(a + 90, top + nh / 2, 92, kind, idx, glow=True)
            self.text(a + 166, top + nh * .27, lab, 14, "disp2", col, "w", maxw=b - a - 180)
            self.text(a + 166, top + nh * .53, f"{val} g", 38, "disp", WHITE, "w", maxw=b - a - 180, shadow=True)
            self.text(a + 166, top + nh * .78, f"Nugget #{idx + 1}", 14, "ui", MUTED, "w")
        y = top + nh + 16
        tw = (w - 36) / 4
        for i, (lab, val) in enumerate((("TOTAL COMPARISONS", self.res["comparisons"]), ("NUGGETS ANALYZED", len(self.arr)),
                                        ("DIFFICULTY", self.level), ("SCORE", self.score))):
            a = L + i * (tw + 12)
            self.stat_card(a, y, a + tw, y + 92, lab, val)
        y += 108
        self.panel(L, y, R, y + 66, "card_hi")
        self.img("em_medal_s", L + 40, y + 33)
        title = "MASTER MINER" if self.wrong == 0 else "SKILLED DIGGER" if self.wrong <= 2 else "ROOKIE PROSPECTOR"
        self.text(L + 76, y + 21, "MINING ACHIEVEMENT UNLOCKED", 12, "uib", MUTED, "w")
        self.text(L + 76, y + 44, title, 20, "disp", BGOLD, "w", maxw=w - 100, shadow=True)
        y += 84
        self.row(L, y, R, y + 52, [("PLAY AGAIN", self.start_mining, "gold"),
                                   ("EXPLORE ALGORITHM", lambda: self.go("lab"), "dark"),
                                   ("MAIN MENU", lambda: self.go("home"), "dark")], gap=14)


if __name__ == "__main__":
    load_fonts()
    window = tk.Tk()
    if not os.path.exists(os.path.join(ASSETS, "s100", "sprites.json")):
        window.withdraw()
        messagebox.showerror("Gold Rush", "The art files in the 'assets' folder are missing.\n"
                                          "Keep the assets folder next to main.py.")
        sys.exit(1)
    App(window)
    window.mainloop()
