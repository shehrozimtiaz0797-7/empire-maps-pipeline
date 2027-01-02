"""Empire Maps: draws the animated map Short (1080x1920, 30 fps) and pipes the frames to ffmpeg.

Usage: python render.py spec.json
spec: topic {label, names, years}, scenes [{year, markers, arrow}], lines, line_starts, line_ends,
      hook_text, intro, voice_end, total, fonts, ffmpeg, out, data_dir
"""
import json
import math
import os
import subprocess
import sys
import time

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(__file__))
from geo import Topic, edge_glow, mask_box  # noqa: E402

spec = json.load(open(sys.argv[1]))
W, H, FPS = 1080, 1920, 30
TOTAL = float(spec["total"])
INTRO = float(spec["intro"])
VEND = float(spec["voice_end"])
scenes = spec["scenes"]
BRANDS = spec.get("mode") == "brands"
VERSUS = spec.get("mode") == "versus" and bool(spec.get("topic2"))
WORLD = spec.get("mode") == "world"  # "where is X banned": countries light up in red group by group (reuses BIGGEST)
BIGGEST = spec.get("mode") in ("biggest", "world")  # countries today (blue) -> their biggest empire (red); scene "year" = step number
starts = spec["line_starts"]
ends = spec["line_ends"]
lines = spec["lines"]
t0 = time.time()


def log(*a):
    print("[render]", *a, flush=True)


# ---------------- colours ----------------
OCEAN_TOP = np.array([10, 30, 44], np.float32)
OCEAN_BOT = np.array([16, 48, 66], np.float32)
LAND = np.array([214, 196, 152], np.float32)
LAND_DARK = np.array([186, 166, 120], np.float32)
BORDER = (110, 88, 58)
EMPIRE = (176, 32, 38)
EMPIRE2 = (34, 86, 190)  # versus mode: the second empire
GLOW2 = (140, 200, 255)
GLOW = (255, 206, 92)
NEW = (255, 228, 120)
GOLD = (242, 193, 78)
WHITE = (255, 255, 255)

# ---------------- fonts ----------------
def font(path, size, weight=None):
    f = ImageFont.truetype(path, size)
    if weight:
        try:
            f.set_variation_by_name(weight)
        except Exception:
            pass
    return f


F_SERIF = spec["font_serif"]
F_BOLD = spec["font_bold"]
F_MED = spec["font_medium"]
f_title = font(F_SERIF, 76, "Bold")
f_title_big = font(F_SERIF, 96, "Bold")
f_year = font(F_SERIF, 168, "Bold")
f_label = font(F_SERIF, 64, "Bold")
f_brand = font(F_BOLD, 30)
f_cap = font(F_BOLD, 56)
f_marker = font(F_BOLD, 34)
f_nb = font(F_MED, 28)
f_small = font(F_MED, 22)
f_tick = font(F_MED, 26)

# ---------------- map layers ----------------
topic = spec["topic"]
years = sorted(set(s["year"] for s in scenes))
topic2 = spec.get("topic2") if VERSUS else None
names_a = list(topic["names"])
names_b = [n for n in (topic2 or {}).get("names", []) if n not in names_a]
steps = {}
if BIGGEST:
    for sc in scenes:
        steps[sc["year"]] = sc
    names_a = sorted({n for sc in scenes for n in sc["names"]})
    names_b = []
    geo = Topic(names_a, sorted({sc["real_year"] for sc in scenes}), spec["data_dir"], log=log)
else:
    geo = Topic(names_a + names_b, years, spec["data_dir"], log=log)
land = geo.land()
log("land drawn", round(time.time() - t0, 1), "s")

# base picture: ocean gradient + parchment land with a soft shadow and coast line
gy = np.linspace(0, 1, geo.H, dtype=np.float32)[:, None, None]
ocean = OCEAN_TOP * (1 - gy) + OCEAN_BOT * gy
ocean = np.broadcast_to(ocean, (geo.H, geo.W, 3)).copy()
la = np.asarray(land, np.float32)[:, :, None] / 255.0
rng = np.random.default_rng(7)
small_noise = rng.normal(0, 1, (geo.H // 16 + 1, geo.W // 16 + 1)).astype(np.float32)
noise = np.asarray(Image.fromarray(((small_noise + 3) * 40).clip(0, 255).astype(np.uint8)).resize((geo.W, geo.H), Image.BICUBIC), np.float32)[:, :, None] / 255.0
land_col = LAND_DARK * (1 - noise) + LAND * noise
shadow = np.asarray(land.filter(ImageFilter.GaussianBlur(max(2, geo.ppd / 6))), np.float32)[:, :, None] / 255.0
base = ocean * (1 - 0.35 * shadow)
base = base * (1 - la) + land_col * la
coast = np.asarray(edge_glow(land, geo.ppd * 0.6), np.float32)[:, :, None] / 255.0
base = base * (1 - 0.35 * coast) + np.array([60, 50, 36], np.float32) * 0.35 * coast
base_img = Image.fromarray(base.clip(0, 255).astype(np.uint8))
del ocean, la, base, noise, shadow, coast, land_col, small_noise

layers = {}
prev_mask = None
rowsw = geo.area_weights() if VERSUS else None


def union_box(a, b):
    if a is None or b is None:
        return a or b
    return (min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3]), (a[4] + b[4]) / 2, (a[5] + b[5]) / 2)


empty = Image.new("L", (geo.W, geo.H), 0) if BIGGEST else None
for y in years:
    if BIGGEST:
        st_ = steps[y]
        m = geo.empire(st_["real_year"], st_["names"])
        g = edge_glow(m, geo.ppd)
        red = st_["kind"] == "empire"
        layers[y] = {"mask": m if red else empty, "glow": g if red else empty, "mask2": empty if red else m,
                     "glow2": empty if red else g, "borders": geo.borders(st_["real_year"]), "new": None,
                     "box": mask_box(m), "nb": geo.neighbours(st_["real_year"])}
        if WORLD:
            # the camera goes to the countries of this line, which flash brighter as they light up
            nm = geo.empire(st_["real_year"], st_.get("new_names") or st_["names"])
            layers[y]["new"] = nm.filter(ImageFilter.MinFilter(3))
            layers[y]["box"] = mask_box(nm) or layers[y]["box"]
        continue
    m = geo.empire(y, names_a)
    new = None
    if VERSUS:
        m2 = geo.empire(y, names_b)
        ba, bb = mask_box(m), mask_box(m2)
        wa = float((np.asarray(m, np.float32).sum(axis=1) * rowsw).sum())
        wb = float((np.asarray(m2, np.float32).sum(axis=1) * rowsw).sum())
        layers[y] = {"mask": m, "glow": edge_glow(m, geo.ppd), "mask2": m2, "glow2": edge_glow(m2, geo.ppd),
                     "borders": geo.borders(y), "new": None, "box": union_box(ba, bb), "boxA": ba, "boxB": bb,
                     "share": wa / max(1.0, wa + wb), "nb": geo.neighbours(y)}
        prev_mask = m
        continue
    if prev_mask is not None:
        new = Image.fromarray(np.clip(np.asarray(m, np.int16) - np.asarray(prev_mask, np.int16), 0, 255).astype(np.uint8))
        new = new.filter(ImageFilter.MinFilter(3))
    layers[y] = {
        "mask": m,
        "glow": edge_glow(m, geo.ppd),
        "borders": geo.borders(y),
        "new": new,
        "box": mask_box(m),
        "nb": geo.neighbours(y),
    }
    prev_mask = m
if VERSUS and spec.get("focus"):
    # 2 Jan 2027: the camera stays on the part of the world where the two empires met
    (fx0, fy1), (fx1, fy0) = geo.xy(*spec["focus"][:2]), geo.xy(*spec["focus"][2:])
    fx0, fx1, fy0, fy1 = max(0, fx0), min(geo.W, fx1), max(0, fy0), min(geo.H, fy1)
    for y in years:
        for k in ("boxA", "boxB"):
            b = layers[y][k]
            if b and not (fx0 < b[4] < fx1 and fy0 < b[5] < fy1):   # the name stands on the part that is in the picture
                part = np.asarray(layers[y]["mask" if k == "boxA" else "mask2"])[int(fy0):int(fy1), int(fx0):int(fx1)]
                py, px = np.nonzero(part > 127)
                if len(px):
                    layers[y][k] = (b[0], b[1], b[2], b[3], float(np.median(px)) + fx0, float(np.median(py)) + fy0)
        layers[y]["box"] = (fx0, fy0, fx1, fy1, (fx0 + fx1) / 2, (fy0 + fy1) / 2)
log("layers ready", round(time.time() - t0, 1), "s")

# ---------------- camera ----------------
VIEW = (70, 390, 1010, 1280)  # where the empire should fit on screen (below the title, above the year)
VCX, VCY = (VIEW[0] + VIEW[2]) / 2, (VIEW[1] + VIEW[3]) / 2
MIN_DEG = 22.0  # never zoom closer than this many degrees across


def camera_for(year, extra=1.0):
    b = layers[year]["box"]
    if b is None:
        b = (geo.W * 0.4, geo.H * 0.4, geo.W * 0.6, geo.H * 0.6, geo.W * 0.5, geo.H * 0.5)
    x0, y0, x1, y1, _, _ = b
    bw, bh = max(1.0, x1 - x0), max(1.0, y1 - y0)
    s = min((VIEW[2] - VIEW[0]) / (bw * 1.12), (VIEW[3] - VIEW[1]) / (bh * 1.12))
    s = min(s, W / (MIN_DEG * geo.ppd))  # frame px per canvas px
    s /= extra
    # smallest zoom that still fits in the canvas
    s = max(s, W / geo.W, H / geo.H)
    return [(x0 + x1) / 2, (y0 + y1) / 2, s]


def crop_box(cam):
    cx, cy, s = cam
    # 16 Dec: a very wide story (Rome vs Persia) pulls back to the smallest zoom; the eased camera can land a hair
    # below it (float rounding), which gave a box wider than the canvas and a negative offset ("box offset can't be
    # negative"). Never zoom out past the canvas and never start left/above it.
    s = max(s, W / geo.W, H / geo.H) * (1 + 1e-9)
    left = cx - VCX / s
    top = cy - VCY / s
    w, h = W / s, H / s
    left = max(0.0, min(left, geo.W - w))
    top = max(0.0, min(top, geo.H - h))
    return (left, top, left + w, top + h)


def ease(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def lerp_cam(a, b, t):
    t = ease(t)
    return [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, math.exp(math.log(a[2]) + (math.log(b[2]) - math.log(a[2])) * t)]


cams = [camera_for(s["year"]) for s in scenes]
# the last line pulls back to show the whole story
all_box = None
for y in years:
    b = layers[y]["box"]
    if b:
        all_box = b if all_box is None else (min(all_box[0], b[0]), min(all_box[1], b[1]), max(all_box[2], b[2]), max(all_box[3], b[3]), 0, 0)
if len(cams) > 1:
    x0, y0, x1, y1 = all_box[:4]
    mg = 1.35 if WORLD else 1.1  # world maps: room around the whole set for the final look
    s = min((VIEW[2] - VIEW[0]) / ((x1 - x0) * mg), (VIEW[3] - VIEW[1]) / ((y1 - y0) * mg))
    s = max(s, W / geo.W, H / geo.H)
    cams[-1] = [(x0 + x1) / 2, (y0 + y1) / 2, min(cams[-1][2], s)]
wide = list(cams[0])
wide[2] = max(cams[0][2] / 2.6, W / geo.W, H / geo.H)


def camera_at(t):
    if t < INTRO:
        return lerp_cam(wide, cams[0], (t - 0.2) / max(0.5, INTRO + 0.6))
    i = scene_at(t)
    st = starts[i]
    prev = cams[i - 1] if i > 0 else lerp_cam(wide, cams[0], 1.0)
    cam = lerp_cam(prev, cams[i], (t - st) / 1.3)
    # slow push-in during the scene
    nxt = starts[i + 1] if i + 1 < len(starts) else TOTAL
    push = 1 + 0.035 * ease((t - st) / max(1, nxt - st))
    return [cam[0], cam[1], cam[2] * push]


def scene_at(t):
    i = 0
    for k, s in enumerate(starts):
        if t >= s - 0.05:
            i = k
    return i


# ---------------- overlays drawn once ----------------
def vignette():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.sqrt(((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H * 0.45) / (H * 0.7)) ** 2)
    a = np.clip((d - 0.55) * 1.2, 0, 1) ** 1.6 * 200
    # dark bands for text: top title, bottom year + captions
    top = np.clip(1 - yy / 470, 0, 1) ** 1.3 * 235
    bot = np.clip((yy - 1250) / 420, 0, 1) ** 1.1 * 225
    a = np.maximum(a, np.maximum(top, bot))
    img = np.zeros((H, W, 4), np.uint8)
    img[:, :, 3] = a.clip(0, 255).astype(np.uint8)
    img[:, :, :3] = (6, 10, 16)
    return Image.fromarray(img, "RGBA")


VIG = vignette()


def wrap(text, f, width):
    words, out, cur = text.split(), [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if f.getlength(trial) <= width or not cur:
            cur = trial
        else:
            out.append(cur)
            cur = w
    if cur:
        out.append(cur)
    return out


def year_text(y):
    y = int(round(y))
    if y == 0:
        y = 1  # there is no year 0
    if y < 0:
        return "%d BC" % (-y)
    if y < 1000:
        return "%d AD" % y
    return str(y)


# word timing for the captions: inside each line, words share the time by their length
word_times = []
for i, ln in enumerate(lines):
    ws = ln.split()
    st, en = starts[i], ends[i]
    weights = [len(w) + 2 for w in ws]
    tot = float(sum(weights)) or 1.0
    acc, wt = 0.0, []
    for w, k in zip(ws, weights):
        wt.append((w, st + (en - st) * acc / tot))
        acc += k
    word_times.append(wt)

hook = spec["hook_text"].upper()
first_year, last_year = years[0], years[-1]


PORTRAITS = {}


def draw_portrait(frame, d, mx, my, m, ap, ts):
    """Round portrait (gold ring, soft shadow) that pops in above a marker, with the name under it."""
    R = 125
    if m["img"] not in PORTRAITS:
        try:
            im = Image.open(m["img"]).convert("RGB")
            s_ = min(im.size)
            im = im.crop(((im.width - s_) // 2, int((im.height - s_) * 0.2), (im.width - s_) // 2 + s_, int((im.height - s_) * 0.2) + s_))
            PORTRAITS[m["img"]] = im.resize((2 * R, 2 * R), Image.LANCZOS)
        except Exception:
            PORTRAITS[m["img"]] = None
    im = PORTRAITS[m["img"]]
    pop = min(1.0, ap * 1.15) if ap < 0.87 else 1.0 + 0.0 * ap
    sc_ = 0.6 + 0.4 * ease(ap) + 0.06 * math.sin(min(ap, 1) * math.pi)
    r = int(R * sc_)
    cx, cy = int(min(max(mx, r + 30), W - r - 30)), int(max(my - r - 40, 420 + r))
    a = int(255 * ap)
    d.line((mx, my, cx, cy + r), fill=(255, 214, 90, a), width=4)
    d.ellipse((mx - 10, my - 10, mx + 10, my + 10), fill=(255, 214, 90, a), outline=(30, 16, 6, a), width=4)
    if im is not None and r > 4:
        pic = im.resize((2 * r, 2 * r), Image.LANCZOS)
        mask = Image.new("L", (2 * r, 2 * r), 0)
        ImageDraw.Draw(mask).ellipse((0, 0, 2 * r - 1, 2 * r - 1), fill=a)
        d.ellipse((cx - r - 8, cy - r + 4, cx + r + 8, cy + r + 16), fill=(0, 0, 0, int(a * 0.45)))
        frame.paste(pic, (cx - r, cy - r), mask)
    d.ellipse((cx - r - 6, cy - r - 6, cx + r + 6, cy + r + 6), outline=(242, 193, 78, a), width=9)
    name = str(m.get("name", ""))
    d.text((cx, cy + r + 38), name, font=f_marker, fill=(255, 240, 200, a), stroke_width=6, stroke_fill=(20, 10, 4, a), anchor="mm")


def text_c(d, xy, txt, f, fill, stroke=4, sfill=(0, 0, 0), anchor="mm", spacing=0):
    d.text(xy, txt, font=f, fill=fill, stroke_width=stroke, stroke_fill=sfill, anchor=anchor)


def spaced(d, cx, cy, txt, f, fill, gap, stroke=0, sfill=(0, 0, 0)):
    widths = [f.getlength(c) for c in txt]
    total = sum(widths) + gap * (len(txt) - 1)
    x = cx - total / 2
    for c, w in zip(txt, widths):
        d.text((x, cy), c, font=f, fill=fill, anchor="lm", stroke_width=stroke, stroke_fill=sfill)
        x += w + gap


def draw_arrow(d, p0, p1, prog, col=(255, 222, 120)):
    if prog <= 0:
        return
    (x0, y0), (x1, y1) = p0, p1
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy) or 1
    cx, cy = mx - dy / L * L * 0.22, my + dx / L * L * 0.22
    n = 40
    pts = []
    for k in range(int(n * prog) + 1):
        u = k / n
        pts.append(((1 - u) ** 2 * x0 + 2 * (1 - u) * u * cx + u * u * x1, (1 - u) ** 2 * y0 + 2 * (1 - u) * u * cy + u * u * y1))
    if len(pts) < 2:
        return
    d.line(pts, fill=(20, 10, 8), width=17, joint="curve")
    d.line(pts, fill=col, width=10, joint="curve")
    hx, hy = pts[-1]
    px, py = pts[-2]
    ang = math.atan2(hy - py, hx - px)
    size = 34
    head = [(hx + math.cos(ang) * size * 0.6, hy + math.sin(ang) * size * 0.6),
            (hx + math.cos(ang + 2.5) * size, hy + math.sin(ang + 2.5) * size),
            (hx + math.cos(ang - 2.5) * size, hy + math.sin(ang - 2.5) * size)]
    d.polygon(head, fill=col, outline=(20, 10, 8))


def to_frame(lon, lat, box):
    x, y = geo.xy(lon, lat)
    sx = W / (box[2] - box[0])
    return ((x - box[0]) * sx, (y - box[1]) * sx)


# ---------------- frames ----------------
nframes = int(TOTAL * FPS)
cmd = [spec["ffmpeg"], "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (W, H), "-r", str(FPS), "-i", "-",
       "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", "-r", str(FPS), spec["out"]]
ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)

year_order = {y: i for i, y in enumerate(years)}
border_col = Image.new("RGB", (W, H), BORDER)
empire_col = Image.new("RGB", (W, H), EMPIRE)
glow_col = Image.new("RGB", (W, H), GLOW)
new_col = Image.new("RGB", (W, H), NEW)
empire2_col = Image.new("RGB", (W, H), EMPIRE2)
glow2_col = Image.new("RGB", (W, H), GLOW2)


def layer(y, key, box):
    im = layers[y][key]
    return im.resize((W, H), Image.BILINEAR, box=box)


for fi in range(nframes):
    t = fi / FPS
    i = scene_at(t) if t >= INTRO - 0.05 else 0
    sc = scenes[i]
    y_now = sc["year"]
    y_prev = scenes[i - 1]["year"] if i > 0 else y_now
    st = starts[i] if t >= INTRO - 0.05 else 0.0
    trans = ease((t - st) / 1.1) if y_prev != y_now else 1.0

    cam = camera_at(t)
    box = crop_box(cam)
    frame = base_img.resize((W, H), Image.BILINEAR, box=box)

    def blended(key):
        a = layer(y_now, key, box)
        if trans >= 1.0 or y_prev == y_now:
            return a
        return Image.blend(layer(y_prev, key, box), a, trans)

    bmask = blended("borders").point(lambda v: v * 0.55)
    frame = Image.composite(border_col, frame, bmask)
    emask = blended("mask").point(lambda v: v * 0.80)
    frame = Image.composite(empire_col, frame, emask)
    gmask = blended("glow").point(lambda v: min(255, v * 1.1))
    frame = Image.composite(glow_col, frame, gmask)
    if VERSUS or BIGGEST:
        frame = Image.composite(empire2_col, frame, blended("mask2").point(lambda v: v * 0.80))
        frame = Image.composite(glow2_col, frame, blended("glow2").point(lambda v: min(255, v * 1.1)))
    new = layers[y_now]["new"]
    if new is not None and y_prev != y_now:
        fl = max(0.0, 1 - (t - st) / 2.2) * min(1.0, (t - st) / 0.35)
        if fl > 0.01:
            nmask = new.resize((W, H), Image.BILINEAR, box=box).point(lambda v, f=fl: v * 0.6 * f)
            frame = Image.composite(new_col, frame, nmask)

    d = ImageDraw.Draw(frame, "RGBA")
    sx = W / (box[2] - box[0])

    # neighbour names (small, quiet)
    shown = 0
    for name, nx, ny, area in layers[y_now]["nb"]:
        fx, fy = (nx - box[0]) * sx, (ny - box[1]) * sx
        if not (60 < fx < W - 60 and 430 < fy < 1250):
            continue
        if area * sx * sx < 9000:
            continue
        label = name if len(name) <= 22 else name[:21] + "."
        d.text((fx, fy), label.upper(), font=f_nb, fill=(70, 52, 30, 200), anchor="mm")
        shown += 1
        if shown >= 5:
            break

    # empire name on the map (versus: both names, each in its own colour)
    if VERSUS and t >= INTRO:
        a = int(255 * ease((t - st - 0.3) / 0.6))
        placed = []
        for bk, lab, sc_ in (("boxA", topic["label"], (90, 6, 10)), ("boxB", topic2["label"], (6, 22, 70))):
            bx = layers[y_now][bk]
            if not bx or a <= 0:
                continue
            fsz = f_label if f_label.getlength(lab) < 700 else font(F_SERIF, 46, "Bold")
            hw = fsz.getlength(lab) / 2 + 4 * len(lab) / 2 + 30
            ex = min(max((bx[4] - box[0]) * sx, hw), W - hw)
            ey = min(max((bx[5] - box[1]) * sx, 470), 1220)
            for px, py in placed:
                if abs(py - ey) < 90 and abs(px - ex) < 700:
                    ey = py + 100 if py < 1100 else py - 100
            for m in sc.get("markers") or []:   # 2 Jan 2027: the name makes room for a city
                try:
                    mx, my = to_frame(float(m["lon"]), float(m["lat"]), box)
                except Exception:
                    continue
                if abs(mx - ex) < hw + 60 and -75 < ey - my < 55:
                    ey = my - 95 if bk == "boxB" else my + 80
            ey = min(max(ey, 470), 1220)
            placed.append((ex, ey))
            spaced(d, ex, ey, lab, fsz, (255, 244, 225, a), 4, stroke=6, sfill=sc_ + (a,))
    b = None if (VERSUS or BIGGEST) else layers[y_now]["box"]
    if b:
        ex, ey = (b[4] - box[0]) * sx, (b[5] - box[1]) * sx
        ex = min(max(ex, 230), W - 230)
        ey = min(max(ey, 470), 1220)
        a = int(255 * ease((t - st - 0.3) / 0.6)) if t >= INTRO else 0
        for m in (sc.get("markers") or []) if t >= INTRO else []:
            try:
                mx, my = to_frame(float(m["lon"]), float(m["lat"]), box)
            except Exception:
                continue
            if abs(my - ey) < 85 and abs(mx - ex) < 330:
                ey = my + 95 if my < 1100 else my - 140
        if a > 0:
            lab = topic["label"]
            fsz = f_label if f_label.getlength(lab) < 860 else font(F_SERIF, 46, "Bold")
            spaced(d, ex, ey, lab, fsz, (255, 240, 200, a), 4, stroke=5, sfill=(40, 8, 8, a))

    # markers and arrow for this scene
    if t >= INTRO:
        cur_k = 0
        for k, m in enumerate(sc.get("markers") or []):
            try:
                mx, my = to_frame(float(m["lon"]), float(m["lat"]), box)
            except Exception:
                continue
            if m.get("old"):
                # a company from an earlier line: small dot and a quiet label
                if -50 < mx < W + 50 and 380 < my < 1300:
                    d.ellipse((mx - 8, my - 8, mx + 8, my + 8), fill=(255, 214, 90, 210), outline=(30, 16, 6, 220), width=3)
                    nm = str(m.get("name", ""))[:18]
                    d.text((mx, my - 30), nm, font=f_nb, fill=(255, 255, 255, 200), stroke_width=4, stroke_fill=(10, 8, 6, 200), anchor="mm")
                continue
            k = cur_k
            cur_k += 1
            ap = ease((t - st - 0.5 - 0.3 * k) / 0.4)
            if ap <= 0 or not (-50 < mx < W + 50 and 380 < my < 1300):
                continue
            if m.get("img"):
                # Dastan-e-Saltanat: a ruler's portrait in a gold ring pops up over his city
                draw_portrait(frame, d, mx, my, m, ap, t - st)
                continue
            pulse = (t * 1.6 + k * 0.3) % 1.0
            r = 14 + 26 * pulse
            d.ellipse((mx - r, my - r, mx + r, my + r), outline=(255, 230, 140, int(200 * (1 - pulse) * ap)), width=4)
            d.ellipse((mx - 11, my - 11, mx + 11, my + 11), fill=(255, 214, 90, int(255 * ap)), outline=(30, 16, 6, int(255 * ap)), width=4)
            name = str(m.get("name", ""))[:22]
            lx = min(max(mx, 40 + f_marker.getlength(name) / 2), W - 40 - f_marker.getlength(name) / 2)
            d.text((lx, my - 42), name, font=f_marker, fill=(255, 255, 255, int(255 * ap)), stroke_width=5, stroke_fill=(10, 8, 6, int(255 * ap)), anchor="mm")
        ar = sc.get("arrow")
        if ar:
            try:
                p0 = to_frame(float(ar["from"]["lon"]), float(ar["from"]["lat"]), box)
                p1 = to_frame(float(ar["to"]["lon"]), float(ar["to"]["lat"]), box)
                draw_arrow(d, p0, p1, ease((t - st - 0.5) / 1.3))
            except Exception:
                pass

    # dark bands, vignette
    frame.paste(VIG, (0, 0), VIG)
    d = ImageDraw.Draw(frame, "RGBA")

    # brand
    spaced(d, W / 2, 62, spec.get("brand", "EMPIRE MAPS"), f_brand, (242, 193, 78, 230), 10)

    # title: big in the middle during the intro, then at the top
    if t < INTRO + 0.4:
        flash = max(0.0, 1 - t / 0.35)
        if flash > 0:
            d.rectangle((0, 0, W, H), fill=(255, 245, 220, int(200 * flash)))
        a = int(255 * min(1.0, t / 0.25))
        y_mid = 860 - 30 * ease(t / INTRO)
        lines_t = wrap(hook, f_title_big, 940)
        move = ease((t - INTRO + 0.25) / 0.65)
        y_top = 150
        for k, ln in enumerate(lines_t):
            yy = (y_mid + (k - (len(lines_t) - 1) / 2) * 108) * (1 - move) + (y_top + k * 84) * move
            ff_ = f_title_big if move < 0.5 else f_title
            text_c(d, (W / 2, yy), ln, ff_, (255, 248, 230, a), stroke=6, sfill=(0, 0, 0, a))
    else:
        for k, ln in enumerate(wrap(hook, f_title, 960)[:3]):
            text_c(d, (W / 2, 150 + k * 84), ln, f_title, (255, 248, 230), stroke=6)

    # world maps: a red legend pill under the title ("ROBLOX BLOCKED")
    if WORLD and t >= INTRO and topic.get("legend"):
        a_ = int(255 * ease((t - INTRO) / 0.5))
        ly = 150 + len(wrap(hook, f_title, 960)[:3]) * 84 + 4
        txt = topic["legend"]
        fp = font(F_BOLD, 34)
        tw = fp.getlength(txt)
        d.rounded_rectangle((W / 2 - tw / 2 - 58, ly - 30, W / 2 + tw / 2 + 30, ly + 30), 30, fill=(20, 14, 10, int(a_ * 0.75)))
        d.rounded_rectangle((W / 2 - tw / 2 - 44, ly - 13, W / 2 - tw / 2 - 18, ly + 13), 6, fill=EMPIRE + (a_,))
        text_c(d, (W / 2 + 14, ly), txt, fp, (255, 255, 255, a_), stroke=0)

    # year counter + timeline
    if BRANDS and t >= INTRO - 0.2:
        nb_ = len(scenes) - 1
        bn = str(sc.get("brand") or "").upper()
        if bn and t >= INTRO:
            a_ = int(255 * ease((t - st) / 0.5))
            fb = f_year
            for sz in (150, 128, 108, 92, 78, 66):
                fb = font(F_SERIF, sz, "Bold")
                if fb.getlength(bn) < 980:
                    break
            d.text((W / 2 + 4, 1402), bn, font=fb, fill=(0, 0, 0, int(160 * a_ / 255)), anchor="mm")
            text_c(d, (W / 2, 1396), bn, fb, GOLD + (a_,), stroke=3, sfill=(40, 22, 4, a_))
        x0, x1, ty = 200, 880, 1508
        for k in range(nb_):
            tx = x0 + (x1 - x0) * k / max(1, nb_ - 1)
            on = k <= min(i, nb_ - 1)
            d.ellipse((tx - 11, ty - 11, tx + 11, ty + 11), fill=(242, 193, 78, 255) if on else (255, 255, 255, 110), outline=(40, 22, 4), width=2)
    elif BIGGEST and t >= INTRO - 0.2:
        a_ = int(255 * ease((t - st - 0.15) / 0.45)) if (t >= INTRO and y_prev != y_now) else 255
        lab = steps[y_now]["label"]
        if WORLD and i == len(scenes) - 1:  # closing line: the total
            lab = topic.get("total_label") or "%d COUNTRIES" % len(steps[y_now]["names"])
        sub = ("AS OF " + topic.get("as_of", "").upper()) if (WORLD and i == len(scenes) - 1) else steps[y_now].get("sub", "") if WORLD else ("TODAY" if steps[y_now]["kind"] == "country" else "AT ITS PEAK · " + year_text(steps[y_now]["real_year"]))
        for sz in (120, 104, 90, 78, 66, 56):
            fb = font(F_SERIF, sz, "Bold")
            if fb.getlength(lab) < 980:
                break
        colr = (255, 120, 110) if WORLD else (GOLD if steps[y_now]["kind"] == "empire" else (190, 215, 255))
        d.text((W / 2 + 4, 1392), lab, font=fb, fill=(0, 0, 0, int(160 * a_ / 255)), anchor="mm")
        text_c(d, (W / 2, 1386), lab, fb, colr + (a_,), stroke=3, sfill=(20, 14, 4, a_))
        text_c(d, (W / 2, 1468), sub, f_cap, (255, 255, 255, a_), stroke=4, sfill=(0, 0, 0, a_))
        pair_of, j_, prev_ = {}, -1, None
        for k_ in years:  # a country step starts a new pair; an empire step after an empire step too
            if steps[k_]["kind"] == "country" or prev_ != "country":
                j_ += 1
            pair_of[k_], prev_ = j_, steps[k_]["kind"]
        npair = j_ + 1
        x0, x1, ty = 330, 750, 1530
        for k in range(npair):
            tx = x0 + (x1 - x0) * k / max(1, npair - 1)
            on = k <= pair_of[y_now]
            d.ellipse((tx - 11, ty - 11, tx + 11, ty + 11), fill=(242, 193, 78, 255) if on else (255, 255, 255, 110), outline=(40, 22, 4), width=2)
    elif VERSUS and t >= INTRO - 0.2:
        yv = y_prev + (y_now - y_prev) * ease((t - st) / 0.9) if t >= INTRO else y_now
        txt = year_text(yv)
        d.text((W / 2 + 4, 1402), txt, font=f_year, fill=(0, 0, 0, 160), anchor="mm")
        text_c(d, (W / 2, 1396), txt, f_year, GOLD, stroke=3, sfill=(40, 22, 4))
        sh0 = layers[y_prev]["share"]
        sh = sh0 + (layers[y_now]["share"] - sh0) * (trans if y_prev != y_now else 1.0)
        x0, x1, ty = 110, 970, 1512
        xm = x0 + (x1 - x0) * sh
        d.rounded_rectangle((x0 - 4, ty - 22, x1 + 4, ty + 22), 22, fill=(0, 0, 0, 150))
        d.rounded_rectangle((x0, ty - 18, max(x0 + 36, xm), ty + 18), 18, fill=EMPIRE + (255,))
        d.rounded_rectangle((min(x1 - 36, xm), ty - 18, x1, ty + 18), 18, fill=EMPIRE2 + (255,))
        d.line((xm, ty - 26, xm, ty + 26), fill=(255, 248, 230), width=5)
        d.text((x0, ty + 46), "%d%%" % round(100 * sh), font=f_tick, fill=(255, 190, 190), anchor="lm")
        d.text((x1, ty + 46), "%d%%" % round(100 * (1 - sh)), font=f_tick, fill=(180, 210, 255), anchor="rm")
        d.text((W / 2, ty + 46), "SHARE OF LAND", font=f_tick, fill=(255, 255, 255, 150), anchor="mm")
    elif t >= INTRO - 0.2:
        yv = y_prev + (y_now - y_prev) * ease((t - st) / 0.9) if t >= INTRO else y_now
        txt = year_text(yv)
        d.text((W / 2 + 4, 1402), txt, font=f_year, fill=(0, 0, 0, 160), anchor="mm")
        text_c(d, (W / 2, 1396), txt, f_year, GOLD, stroke=3, sfill=(40, 22, 4))
        x0, x1, ty = 120, 960, 1508
        d.line((x0, ty, x1, ty), fill=(255, 255, 255, 90), width=4)
        span = (last_year - first_year) or 1
        for y in years:
            tx = x0 + (x1 - x0) * (y - first_year) / span
            on = y <= y_now
            d.ellipse((tx - 7, ty - 7, tx + 7, ty + 7), fill=(242, 193, 78, 255) if on else (255, 255, 255, 110))
        px = x0 + (x1 - x0) * (yv - first_year) / span
        d.line((x0, ty, px, ty), fill=(242, 193, 78, 255), width=5)
        d.ellipse((px - 13, ty - 13, px + 13, ty + 13), fill=(255, 226, 140), outline=(40, 22, 4), width=3)
        d.text((x0, ty + 36), year_text(first_year), font=f_tick, fill=(255, 255, 255, 150), anchor="lm")
        d.text((x1, ty + 36), year_text(last_year), font=f_tick, fill=(255, 255, 255, 150), anchor="rm")

    # captions: the current line, the spoken word in gold
    if INTRO <= t <= VEND + 0.3:
        li = None
        for k in range(len(lines)):
            if starts[k] - 0.1 <= t <= (starts[k + 1] - 0.1 if k + 1 < len(lines) else VEND + 0.3):
                li = k
        if li is not None:
            wt = word_times[li]
            cur = 0
            for k, (w, wt0) in enumerate(wt):
                if t >= wt0:
                    cur = k
            rows, row = [], []
            for k, (w, _) in enumerate(wt):
                trial = " ".join(x for x, _ in row + [(w, 0)])
                if row and f_cap.getlength(trial) > 960:
                    rows.append(row)
                    row = []
                row.append((w, k))
            rows.append(row)
            # show at most two rows: the ones around the current word
            ri = next(r for r, rw in enumerate(rows) if any(k == cur for _, k in rw))
            first = min(ri, max(0, len(rows) - 2)) if ri < len(rows) - 1 else max(0, ri - 1)
            for rr, rw in enumerate(rows[first:first + 2]):
                widths = [f_cap.getlength(w + " ") for w, _ in rw]
                x = W / 2 - sum(widths) / 2
                yy = 1648 + rr * 74
                for (w, k), wd in zip(rw, widths):
                    col = GOLD if k == cur else ((255, 255, 255) if k < cur else (255, 255, 255, 170))
                    d.text((x, yy), w, font=f_cap, fill=col, stroke_width=5, stroke_fill=(0, 0, 0), anchor="lm")
                    x += wd

    # outro
    if t > VEND + 0.2:
        a = int(255 * ease((t - VEND - 0.2) / 0.5))
        text_c(d, (W / 2, 1660), spec["outro"][0] if spec.get("outro") else "WHERE DO YOU LIVE?" if WORLD else ("WHICH WAS THE GREATEST?" if BIGGEST and all(sc.get("kind") == "empire" for sc in scenes) else "WHICH COUNTRY NEXT?") if (BRANDS or BIGGEST) else ("WHICH RIVALS NEXT?" if VERSUS else "WHICH EMPIRE NEXT?"), f_title, (255, 248, 230, a), stroke=6, sfill=(0, 0, 0, a))
        text_c(d, (W / 2, 1752), spec["outro"][1] if spec.get("outro") else "Tell me in the comments", f_cap, (242, 193, 78, a), stroke=5, sfill=(0, 0, 0, a))
        # 3 Dec Studio: 99.3% of viewers are new and subscribers are 0.7% of watch time, so ask for the follow
        a2 = int(255 * ease((t - VEND - 0.7) / 0.5))
        if a2 > 0:
            txt = spec["outro"][2] if spec.get("outro") else "FOLLOW FOR A NEW MAP EVERY DAY"
            fp = font(F_BOLD, 36)
            tw = fp.getlength(txt)
            d.rounded_rectangle((W / 2 - tw / 2 - 30, 1802, W / 2 + tw / 2 + 30, 1854), 26, fill=(204, 0, 0, int(a2 * 0.92)))
            text_c(d, (W / 2, 1828), txt, fp, (255, 255, 255, a2), stroke=0)

    d.text((W / 2, 1885), "Borders: historical-basemaps (A. Ourednik, GPL-3.0)", font=f_small, fill=(255, 255, 255, 70), anchor="mm")

    ff.stdin.write(frame.tobytes())
    if fi % 300 == 0:
        log("frame", fi, "/", nframes, round(time.time() - t0, 1), "s")

ff.stdin.close()
ff.wait()
if ff.returncode != 0:
    sys.exit("ffmpeg failed")
log("done", round(time.time() - t0, 1), "s")
