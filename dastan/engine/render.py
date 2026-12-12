"""Dastan map-story renderer: satellite "game map" Shorts (1080x1920).

Scenes (story.json "scenes", one per narration line):
  map    : camera flies from cam[0] to cam[1] ([lat, lon, width_km]); items appear at t (0..1 of the scene).
           sprite  {sprite, at:[lat,lon], size: km}          3D object that pops in (stays for later map scenes)
           token   {token, at|move, name?, small?}            round portrait with white ring (+ name pill)
           path    {path:[[lat,lon]...], style: dash|solid}  dotted route drawn over time
           territory {key: t}                                 red empire area fades in (story "territories")
           glow [lat,lon], title [line1, line2]
  throne : full picture (bg) with tokens at screen positions, a glowing arrow, a card (parchment map).

usage: python render.py story.json work_dir timing.json out.mp4
  work_dir has base.jpg/base.json (tiles.py) and assets/*.png (assets.py); timing.json has the line starts.
Missing pictures get simple placeholders, so the engine can be tested without network.
"""
import json, math, os, subprocess, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "src"))
import geo  # noqa: E402

W, H, FPS = 1080, 1920, 30
FONT = os.path.join(ROOT, "fonts", "Poppins-Bold.ttf")


def ease(t):
    t = min(1, max(0, t))
    return t * t * (3 - 2 * t)


def ease_out_back(t):
    t = min(1, max(0, t))
    c = 1.70158
    return 1 + (c + 1) * (t - 1) ** 3 + c * (t - 1) ** 2


def merc(lon, lat, z):
    n = 256 * 2 ** z
    x = (lon + 180) / 360 * n
    la = math.radians(lat)
    y = (1 - math.log(math.tan(la) + 1 / math.cos(la)) / math.pi) / 2 * n
    return x, y


# ---------- compositing helpers (uint8, small regions only) ----------
def paste(dst, rgba, cx, cy, alpha=1.0):
    h, w = rgba.shape[:2]
    x0, y0 = int(round(cx - w / 2)), int(round(cy - h / 2))
    xa, ya, xb, yb = max(0, x0), max(0, y0), min(dst.shape[1], x0 + w), min(dst.shape[0], y0 + h)
    if xa >= xb or ya >= yb:
        return
    s = rgba[ya - y0:yb - y0, xa - x0:xb - x0]
    a = s[..., 3:4].astype(np.float32) * (alpha / 255.0)
    d = dst[ya:yb, xa:xb]
    d[:] = (s[..., :3] * a + d * (1 - a)).astype(np.uint8)


def scaled(rgba, scale):
    if scale <= 0.01:
        return None
    h, w = rgba.shape[:2]
    nw, nh = max(2, int(w * scale)), max(2, int(h * scale))
    return cv2.resize(rgba, (nw, nh), interpolation=cv2.INTER_AREA if scale < 1 else cv2.INTER_LINEAR)


_SH = {}


def shadow_for(rgba, blur=9, strength=0.45, dy=0.06):
    key = (rgba.shape, int(rgba[..., 3].sum()) & 0xFFFFFF, blur, strength)
    if key in _SH:
        return _SH[key], int(rgba.shape[0] * dy)
    if len(_SH) > 3000:
        _SH.clear()
    r = _shadow(rgba, blur, strength, dy)
    _SH[key] = r[0]
    return r


def _shadow(rgba, blur, strength, dy):
    h, w = rgba.shape[:2]
    pad = blur * 2
    a = np.zeros((h + pad * 2, w + pad * 2), np.uint8)
    a[pad:pad + h, pad:pad + w] = rgba[..., 3]
    a = cv2.GaussianBlur(a, (0, 0), blur)
    sh = np.zeros((a.shape[0], a.shape[1], 4), np.uint8)
    sh[..., 3] = (a * strength).astype(np.uint8)
    return sh, int(h * dy)


# ---------- text ----------
_fonts = {}


def font(size):
    if size not in _fonts:
        _fonts[size] = ImageFont.truetype(FONT, size)
    return _fonts[size]


def text_rgba(txt, size, fill=(255, 255, 255), stroke=0, stroke_fill=(0, 0, 0)):
    f = font(size)
    b = f.getbbox(txt, stroke_width=stroke)
    im = Image.new("RGBA", (b[2] - b[0] + 8, b[3] - b[1] + 8), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((4 - b[0], 4 - b[1]), txt, font=f, fill=fill + (255,), stroke_width=stroke, stroke_fill=stroke_fill + (255,))
    a = np.array(im)
    return cv2.cvtColor(a, cv2.COLOR_RGBA2BGRA)


def pill(txt, size=30):
    f = font(size)
    b = f.getbbox(txt)
    tw, th = b[2] - b[0], b[3] - b[1]
    pw, ph = tw + size, th + int(size * 0.7)
    im = Image.new("RGBA", (pw + 6, ph + 6), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((3, 3, pw + 2, ph + 2), radius=ph // 2, fill=(255, 255, 255, 255), outline=(20, 20, 20, 255), width=3)
    d.text((3 + (pw - tw) // 2 - b[0], 3 + (ph - th) // 2 - b[1]), txt, font=f, fill=(15, 15, 15, 255))
    return cv2.cvtColor(np.array(im), cv2.COLOR_RGBA2BGRA)


# ---------- assets ----------
class Assets:
    def __init__(self, story, d):
        self.story, self.d, self.cache = story, d, {}

    def raw(self, name):
        p = os.path.join(self.d, name + ".png")
        im = cv2.imread(p, cv2.IMREAD_UNCHANGED) if os.path.exists(p) else None
        kind = self.story["assets"].get(name, {}).get("kind", "sprite")
        if im is None:
            im = self.placeholder(name, kind)
        if im.shape[2] == 3:
            im = np.dstack([im, np.full(im.shape[:2], 255, np.uint8)])
        return im

    def placeholder(self, name, kind):
        rng = np.random.default_rng(abs(hash(name)) % 2 ** 32)
        col = tuple(int(c) for c in rng.integers(60, 220, 3))
        if kind == "scene":
            im = np.zeros((1024, 1024, 3), np.uint8)
            im[:] = col
            cv2.putText(im, name, (40, 512), cv2.FONT_HERSHEY_SIMPLEX, 2, (255, 255, 255), 4)
            return im
        im = np.zeros((300, 300, 4), np.uint8)
        cv2.circle(im, (150, 150), 120, col + (255,), -1, cv2.LINE_AA)
        cv2.putText(im, name[:6], (40, 165), cv2.FONT_HERSHEY_SIMPLEX, 1.2, (255, 255, 255, 255), 3)
        return im

    def get(self, name):
        if name not in self.cache:
            self.cache[name] = self.raw(name)
        return self.cache[name]

    def token(self, name, d, label=None):
        key = ("tok", name, d, label)
        if key in self.cache:
            return self.cache[key]
        src = self.get(name)[..., :3]
        h, w = src.shape[:2]
        s = int(min(h, w) * 0.78)
        x0, y0 = (w - s) // 2, max(0, int(h * 0.06))
        face = cv2.resize(src[y0:y0 + s, x0:x0 + s], (d, d), interpolation=cv2.INTER_AREA)
        ring = max(5, d // 18)
        D = d + ring * 2
        out = np.zeros((D, D, 4), np.uint8)
        cv2.circle(out, (D // 2, D // 2), D // 2 - 1, (255, 255, 255, 255), -1, cv2.LINE_AA)
        m = np.zeros((d, d), np.uint8)
        cv2.circle(m, (d // 2, d // 2), d // 2 - 1, 255, -1, cv2.LINE_AA)
        reg = out[ring:ring + d, ring:ring + d]
        a = m[..., None].astype(np.float32) / 255
        reg[..., :3] = (face * a + reg[..., :3] * (1 - a)).astype(np.uint8)
        if label:
            p = pill(label, max(20, d // 5))
            ph, pw = p.shape[:2]
            CW = max(D, pw)
            canvas = np.zeros((D + ph // 2 + 4, CW, 4), np.uint8)
            ox = (CW - D) // 2
            canvas[:D, ox:ox + D] = out
            paste_rgba(canvas, p, CW // 2, D - 2 + ph // 2 - ph // 4)
            out = canvas
        self.cache[key] = out
        return out


def paste_rgba(dst, src, cx, cy):
    """alpha-over of src onto an RGBA dst (keeps dst alpha as max)."""
    h, w = src.shape[:2]
    x0, y0 = int(cx - w / 2), int(cy - h / 2)
    xa, ya, xb, yb = max(0, x0), max(0, y0), min(dst.shape[1], x0 + w), min(dst.shape[0], y0 + h)
    s = src[ya - y0:yb - y0, xa - x0:xb - x0].astype(np.float32)
    d = dst[ya:yb, xa:xb].astype(np.float32)
    a = s[..., 3:4] / 255
    d[..., :3] = s[..., :3] * a + d[..., :3] * (1 - a)
    d[..., 3] = np.maximum(d[..., 3], s[..., 3])
    dst[ya:yb, xa:xb] = d.astype(np.uint8)


# ---------- base map ----------
class Base:
    def __init__(self, work):
        self.work = work
        meta = json.load(open(os.path.join(work, "base.json")))
        self.z, self.x0, self.y0 = meta["zoom"], meta["x0"], meta["y0"]
        img = cv2.imread(os.path.join(work, "base.jpg"))
        self.levels = [img]
        while self.levels[-1].shape[1] > 900:
            self.levels.append(cv2.pyrDown(self.levels[-1]))
        self.masks = {}

    def px(self, lat, lon):
        x, y = merc(lon, lat, self.z)
        return x - self.x0, y - self.y0

    def kmpp(self, lat):
        return 40075.0 * math.cos(math.radians(lat)) / (256 * 2 ** self.z)

    def add_territory(self, key, t):
        img = self.levels[0]
        m = np.zeros(img.shape[:2], np.uint8)
        if t.get("poly"):  # hand-drawn border [[lat, lon], ...], cut to the land
            pts = np.array([self.px(la, lo) for la, lo in t["poly"]], np.float32)
            cv2.fillPoly(m, [np.round(pts * 4).astype(np.int32)], 255, cv2.LINE_AA, shift=2)
            land = cv2.imread(os.path.join(self.work, "land.png"), 0)
            if land is not None and land.shape == m.shape:
                m = cv2.min(m, land)
        else:
            feats = geo.load_year(t["year"], os.path.join(ROOT, "data"))
            for ft in feats:
                if (ft.get("properties") or {}).get("NAME") not in t["names"]:
                    continue
                for poly in geo.polygons(ft.get("geometry")):
                    pts = np.array([self.px(la, lo) for lo, la in poly[0]], np.float32)
                    cv2.fillPoly(m, [np.round(pts * 4).astype(np.int32)], 255, cv2.LINE_AA, shift=2)
        lv = [m]
        while lv[-1].shape[1] > 900 and len(lv) < len(self.levels):
            lv.append(cv2.pyrDown(lv[-1]))
        self.masks[key] = lv

    def view(self, lat, lon, width_km, extra_masks=()):
        """returns frame (H,W,3) and the screen transform (scale, offset) in level-0 pixels"""
        cx, cy = self.px(lat, lon)
        wpx = width_km / self.kmpp(lat)
        s = W / wpx
        lvl = 0
        while lvl + 1 < len(self.levels) and s * (2 ** (lvl + 1)) < 1.4:
            lvl += 1
        f = 2 ** lvl
        sl = s * f
        M = np.float32([[sl, 0, W / 2 - sl * cx / f], [0, sl, H / 2 - sl * cy / f]])
        fr = cv2.warpAffine(self.levels[lvl], M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        masks = []
        for key, a, col in extra_masks:
            lv = self.masks[key]
            ml = min(lvl, len(lv) - 1)
            fm = 2 ** ml
            Mm = np.float32([[s * fm, 0, W / 2 - s * cx], [0, s * fm, H / 2 - s * cy]])
            masks.append((cv2.warpAffine(lv[ml], Mm, (W, H), flags=cv2.INTER_LINEAR), a, col))
        return fr, (s, cx, cy), masks

    @staticmethod
    def to_screen(T, x, y):
        s, cx, cy = T
        return W / 2 + (x - cx) * s, H / 2 + (y - cy) * s


def apply_territory(fr, m, a, col):
    if a <= 0.01:
        return fr
    mf = (m.astype(np.float32) / 255.0 * a * 0.78)[..., None]
    red = np.empty_like(fr)
    red[:] = (col[2], col[1], col[0])
    tint = cv2.addWeighted(fr, 0.3, red, 0.7, 0)
    out = (fr * (1 - mf) + tint * mf).astype(np.uint8)
    edge = cv2.morphologyEx((m > 127).astype(np.uint8) * 255, cv2.MORPH_GRADIENT, np.ones((5, 5), np.uint8))
    e = (cv2.GaussianBlur(edge, (3, 3), 0).astype(np.float32) / 255 * a)[..., None]
    return (out * (1 - e) + 255 * e).astype(np.uint8)


# ---------- paths ----------
def smooth(pts, n=24):
    if len(pts) < 3:
        return [tuple(p) for p in np.linspace(pts[0], pts[-1], n)]
    P = [pts[0]] + list(pts) + [pts[-1]]
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = map(np.array, P[i - 1:i + 3])
        for t in np.linspace(0, 1, n, endpoint=False):
            out.append(tuple(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3)))
    out.append(tuple(P[-2]))
    return out


def partial(poly, p):
    seg = [math.dist(poly[i], poly[i + 1]) for i in range(len(poly) - 1)]
    total = sum(seg) or 1
    want, acc, out = total * p, 0, [poly[0]]
    for i, L in enumerate(seg):
        if acc + L >= want:
            k = (want - acc) / (L or 1)
            out.append((poly[i][0] + (poly[i + 1][0] - poly[i][0]) * k, poly[i][1] + (poly[i + 1][1] - poly[i][1]) * k))
            return out
        acc += L
        out.append(poly[i + 1])
    return out


def draw_dashes(fr, poly, width=10, dash=34, gap=22, offset=0.0, color=(255, 255, 255)):
    pos = -offset
    for i in range(len(poly) - 1):
        a, b = np.array(poly[i]), np.array(poly[i + 1])
        L = float(np.linalg.norm(b - a))
        if L < 1e-6:
            continue
        d = (b - a) / L
        t = 0.0
        while t < L:
            ph = (pos + t) % (dash + gap)
            if ph < dash:
                e = min(L, t + dash - ph)
                p, q = a + d * t, a + d * e
                cv2.line(fr, (int(p[0] * 4), int(p[1] * 4)), (int(q[0] * 4), int(q[1] * 4)), (40, 40, 40), width + 4, cv2.LINE_AA, 2)
                cv2.line(fr, (int(p[0] * 4), int(p[1] * 4)), (int(q[0] * 4), int(q[1] * 4)), color, width, cv2.LINE_AA, 2)
                t = e
            else:
                t += dash + gap - ph
        pos += L


def glow_arrow(fr, p0, p1, prog, width=26):
    if prog <= 0:
        return
    x0, y0 = p0
    x1, y1 = x0 + (p1[0] - x0) * prog, y0 + (p1[1] - y0) * prog
    layer = np.zeros_like(fr)
    ang = math.atan2(y1 - y0, x1 - x0)
    head = width * 2.4
    bx, by = x1 - math.cos(ang) * head, y1 - math.sin(ang) * head
    cv2.line(layer, (int(x0), int(y0)), (int(bx), int(by)), (255, 255, 255), width, cv2.LINE_AA)
    left = (bx + math.cos(ang + math.pi / 2) * width * 1.5, by + math.sin(ang + math.pi / 2) * width * 1.5)
    right = (bx + math.cos(ang - math.pi / 2) * width * 1.5, by + math.sin(ang - math.pi / 2) * width * 1.5)
    cv2.fillPoly(layer, [np.int32([[x1, y1], left, right])], (255, 255, 255), cv2.LINE_AA)
    xs, ys = [x0, x1, left[0], right[0]], [y0, y1, left[1], right[1]]
    xa, xb = int(max(0, min(xs) - 80)), int(min(W, max(xs) + 80))
    ya, yb = int(max(0, min(ys) - 80)), int(min(H, max(ys) + 80))
    roi = layer[ya:yb, xa:xb]
    g = cv2.GaussianBlur(roi, (0, 0), 18)
    fr[ya:yb, xa:xb] = cv2.add(cv2.add(fr[ya:yb, xa:xb], g), roi // 2)
    fr[ya:yb, xa:xb] = np.maximum(fr[ya:yb, xa:xb], roi)


# ---------- the story ----------
class Story:
    def __init__(self, story, work, timing):
        self.st, self.work = story, work
        self.A = Assets(story, os.path.join(work, "assets"))
        self.base = Base(work)
        for key, t in story.get("territories", {}).items():
            self.base.add_territory(key, t)
        starts = timing["line_starts"]
        self.total = timing["total"]
        n = len(story["scenes"])
        self.spans = []
        for i in range(n):
            a = 0.0 if i == 0 else starts[i]
            b = starts[i + 1] if i + 1 < n else self.total
            self.spans.append((a, b))
        # map items persist across later map scenes: absolute times
        self.map_items, self.terr, self.hide, self.terr_off = [], {}, {}, {}
        for i, sc in enumerate(story["scenes"]):
            a, b = self.spans[i]
            for hid in sc.get("hide", []):
                self.hide.setdefault(hid, a)
            if sc["type"] != "map":
                continue
            for it in sc.get("items", []):
                it = dict(it)
                it["T"] = a + it.get("t", 0) * (b - a)
                it["D"] = it.get("dur", 0.4) * (b - a)
                self.map_items.append(it)
            for k, t in sc.get("territory", {}).items():
                self.terr.setdefault(k, a + t * (b - a))
            for k, t in sc.get("territory_off", {}).items():
                self.terr_off.setdefault(k, a + t * (b - a))
        self.shadows = {}
        self.prev_last = None

    def scene_at(self, T):
        for i, (a, b) in enumerate(self.spans):
            if T < b or i == len(self.spans) - 1:
                return i, (T - a) / max(0.01, b - a)
        return len(self.spans) - 1, 1.0

    def camera(self, i, u):
        sc = self.st["scenes"][i]
        c0, c1 = sc["cam"][0], sc["cam"][-1]
        cs = sc.get("cam_start", 0.0)  # cam_start > 0: hold first, then fly
        k = ease((u - cs) / max(0.05, sc.get("cam_end", 1.0) - cs))  # cam_end < 1: arrive early, then hold
        x0, y0 = merc(c0[1], c0[0], 10)
        x1, y1 = merc(c1[1], c1[0], 10)
        x, y = x0 + (x1 - x0) * k, y0 + (y1 - y0) * k
        n = 256 * 2 ** 10
        lon = x / n * 360 - 180
        lat = math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * y / n))))
        wkm = math.exp(math.log(c0[2]) + (math.log(c1[2]) - math.log(c0[2])) * k)
        return lat, lon, wkm

    def sprite_img(self, name, px):
        im = self.A.get(name)
        h, w = im.shape[:2]
        return scaled(im, px / max(w, h))

    def draw_map(self, i, u, T):
        lat, lon, wkm = self.camera(i, u)
        masks = []
        for k, t0 in self.terr.items():
            off = self.terr_off.get(k)
            if T >= t0 and (off is None or T < off + 1.0):
                al = ease((T - t0) / 1.2) * (1.0 if off is None else 1 - ease((T - off) / 1.0))
                masks.append((k, al, self.st["territories"][k].get("color", [190, 30, 35])))
        fr, Tr, ms = self.base.view(lat, lon, wkm, masks)
        for m, a, col in ms:
            fr = apply_territory(fr, m, a, col)
        kmpx = wkm / W
        sc = self.st["scenes"][i]
        if sc.get("glow"):
            gx, gy = Base.to_screen(Tr, *self.base.px(*sc["glow"]))
            r = int(160 + 40 * math.sin(T * 3))
            q = np.zeros((H // 4, W // 4, 3), np.uint8)
            cv2.circle(q, (int(gx / 4), int(gy / 4)), r // 4, (90, 200, 255), -1, cv2.LINE_AA)
            layer = cv2.resize(cv2.GaussianBlur(q, (0, 0), 15), (W, H), interpolation=cv2.INTER_LINEAR)
            fr = cv2.add(fr, (layer * min(1, u * 3)).astype(np.uint8))
        # paths first, then sprites sorted by latitude (north first = drawn behind), then tokens
        items = []
        for it in self.map_items:
            if T < it["T"]:
                continue
            h = self.hide.get(it.get("id"))
            al = 1.0 if h is None else 1 - ease((T - h) / 0.5)
            if al <= 0.01:
                continue
            it["_al"] = al
            items.append(it)
        for it in items:
            if "path" not in it:
                continue
            pts = [Base.to_screen(Tr, *self.base.px(*p)) for p in it["path"]]
            poly = smooth(pts)
            prog = ease((T - it["T"]) / max(0.2, it["D"]))
            draw_dashes(fr, partial(poly, prog), offset=-(T - it["T"]) * 40 if prog >= 1 else 0)
        spr = sorted([it for it in items if "sprite" in it], key=lambda it: -it["at"][0])
        for it in spr:
            x, y = Base.to_screen(Tr, *self.base.px(*it["at"]))
            px = max(it.get("min_px", 26), it["size"] / kmpx)
            if x < -px or x > W + px or y < -px or y > H + px:
                continue
            pop = ease_out_back((T - it["T"]) / 0.45)
            im = self.sprite_img(it["sprite"], px * pop)
            if im is None:
                continue
            sh, dy = shadow_for(im, blur=max(3, int(px / 18)))
            paste(fr, sh, x + px * 0.04, y + dy, it["_al"])
            paste(fr, im, x, y, it["_al"])
        for it in items:
            if "token" not in it:
                continue
            d = 96 if it.get("small") else 130
            if "move" in it:
                pts = [Base.to_screen(Tr, *self.base.px(*p)) for p in it["move"]]
                poly = smooth(pts)
                k = ease((T - it["T"]) / max(0.3, it["D"]))
                x, y = partial(poly, max(0.001, k))[-1]
            else:
                x, y = Base.to_screen(Tr, *self.base.px(*it["at"]))
            pop = ease_out_back((T - it["T"]) / 0.4)
            tok = self.A.token(it["token"], d, it.get("name"))
            tk = scaled(tok, pop)
            if tk is None:
                continue
            sh, dy = shadow_for(tk, blur=8, strength=0.55, dy=0.05)
            paste(fr, sh, x, y + dy, it["_al"])
            paste(fr, tk, x, y, it["_al"])
        if sc.get("title"):
            a = ease((u - 0.35) / 0.25)
            if a > 0:
                t1 = text_rgba(sc["title"][0], 92, stroke=7, stroke_fill=(60, 20, 10))
                paste(fr, t1, W / 2, H * 0.30, a)
                if len(sc["title"]) > 1:
                    t2 = text_rgba(sc["title"][1], 58, fill=(255, 215, 120), stroke=5, stroke_fill=(40, 15, 5))
                    paste(fr, t2, W / 2, H * 0.30 + 105, a)
        return fr

    def draw_throne(self, i, u, T):
        sc = self.st["scenes"][i]
        a, b = self.spans[i]
        bg = self.A.get(sc["bg"])[..., :3]
        h, w = bg.shape[:2]
        z = 1.0 + 0.07 * u
        if W > H:  # landscape: the square picture in the middle (stage), blurred copy behind it
            s = max(W / w, H / h) * z
            M = np.float32([[s, 0, W / 2 - s * w / 2], [0, s, H / 2 - s * h / 2]])
            fr = cv2.warpAffine(bg, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
            fr = cv2.resize(cv2.GaussianBlur(cv2.resize(fr, (W // 8, H // 8)), (0, 0), 3), (W, H))
            fr = (fr * 0.55).astype(np.uint8)
            S = H
            s2 = S / max(w, h) * z
            st = cv2.resize(bg, (int(w * s2), int(h * s2)), interpolation=cv2.INTER_AREA)
            crop = st[(st.shape[0] - S) // 2:(st.shape[0] - S) // 2 + S, (st.shape[1] - S) // 2:(st.shape[1] - S) // 2 + S]
            x0 = (W - S) // 2
            fr[:, x0:x0 + crop.shape[1]] = crop
            SX, SY, OX = S, S, x0
        else:
            s = max(W / w, H / h) * z
            M = np.float32([[s, 0, W / 2 - s * w / 2], [0, s, H / 2 - s * h / 2]])
            fr = cv2.warpAffine(bg, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
            SX, SY, OX = W, H, 0
        for it in sc.get("items", []):
            t0 = a + it.get("t", 0) * (b - a)
            if T < t0:
                continue
            if "arrow" in it:
                p0 = (OX + it["arrow"][0][0] * SX, it["arrow"][0][1] * SY)
                p1 = (OX + it["arrow"][1][0] * SX, it["arrow"][1][1] * SY)
                glow_arrow(fr, p0, p1, ease((T - t0) / max(0.2, it.get("dur", 0.3) * (b - a))))
            elif "card" in it:
                im = self.A.get(it["card"])
                asp = it.get("aspect", 1.55)
                ih, iw = im.shape[:2]
                ch0 = int(iw / asp)
                if ch0 < ih:
                    im = im[(ih - ch0) // 2:(ih - ch0) // 2 + ch0]
                cw = int(it.get("w", 0.8) * SX)
                pop = ease_out_back((T - t0) / 0.5)
                card = scaled(im, cw / im.shape[1] * pop)
                if card is None:
                    continue
                card = card.copy()
                ch, cww = card.shape[:2]
                cv2.rectangle(card, (0, 0), (cww - 1, ch - 1), (40, 70, 110, 255), max(2, cww // 120))
                sh, dy = shadow_for(card, blur=16, strength=0.6, dy=0.03)
                paste(fr, sh, OX + it["pos"][0] * SX, it["pos"][1] * SY + dy)
                paste(fr, card, OX + it["pos"][0] * SX, it["pos"][1] * SY)
            elif "token" in it:
                d = 190 if it.get("big") else 150
                pop = ease_out_back((T - t0) / 0.4)
                tk = scaled(self.A.token(it["token"], d, it.get("name")), pop)
                if tk is None:
                    continue
                sh, dy = shadow_for(tk, blur=10, strength=0.6, dy=0.05)
                paste(fr, sh, OX + it["pos"][0] * SX, it["pos"][1] * SY + dy)
                paste(fr, tk, OX + it["pos"][0] * SX, it["pos"][1] * SY)
        return fr

    def frame(self, T):
        i, u = self.scene_at(T)
        sc = self.st["scenes"][i]
        fr = self.draw_map(i, u, T) if sc["type"] == "map" else self.draw_throne(i, u, T)
        # crossfade when the scene type changes
        a, b = self.spans[i]
        if i > 0 and self.st["scenes"][i - 1]["type"] != sc["type"] and T - a < 0.45:
            pi = i - 1
            prev = self.draw_map(pi, 1.0, a - 0.001) if self.st["scenes"][pi]["type"] == "map" else self.draw_throne(pi, 1.0, a - 0.001)
            k = ease((T - a) / 0.45)
            fr = cv2.addWeighted(prev, 1 - k, fr, k, 0)
        # fade in / out
        if T < 0.4:
            fr = (fr * (T / 0.4)).astype(np.uint8)
        if T > self.total - 0.6:
            fr = (fr * max(0, (self.total - T) / 0.6)).astype(np.uint8)
        return fr


def main(story_path, work, timing_path, out, preview=None):
    global W, H
    st = json.load(open(story_path))
    if str(st.get("aspect", "9:16")) == "16:9":
        W, H = 1920, 1080
    timing = json.load(open(timing_path))
    S = Story(st, work, timing)
    if preview:
        for t in preview:
            cv2.imwrite(os.path.join(work, f"still_{t:05.1f}.jpg"), S.frame(t), [cv2.IMWRITE_JPEG_QUALITY, 85])
        return
    n = int(S.total * FPS)
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-"]
    if timing.get("audio"):
        cmd += ["-i", timing["audio"], "-c:a", "aac", "-b:a", "192k", "-shortest"]
    cmd += ["-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for f in range(n):
        p.stdin.write(S.frame(f / FPS).tobytes())
        if f % 150 == 0:
            print(f"frame {f}/{n}", flush=True)
    p.stdin.close()
    p.wait()
    print("video:", out)


if __name__ == "__main__":
    args = sys.argv[1:]
    prev = None
    if "--preview" in args:
        k = args.index("--preview")
        prev = [float(x) for x in args[k + 1].split(",")]
        args = args[:k] + args[k + 2:]
    main(*args, preview=prev)
