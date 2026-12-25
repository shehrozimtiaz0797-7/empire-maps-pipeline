"""Paper maps for the COLLAGE Shorts, painted from a story's "sheets" (see README.md). Natural Earth and historical-basemaps data."""
import json, math, os, time, urllib.request, warnings
warnings.filterwarnings('ignore')
import numpy as np, cv2, cairocffi as C
from shapely.geometry import shape, box, LineString, Polygon
from shapely.ops import unary_union
HERE = os.path.dirname(os.path.abspath(__file__)); CACHE = os.environ.get('MAP_CACHE', os.path.join(HERE, 'cache'))
NE = ['https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/', 'https://cdn.jsdelivr.net/gh/nvkelso/natural-earth-vector@master/geojson/']
HB = ['https://raw.githubusercontent.com/aourednik/historical-basemaps/master/geojson/', 'https://cdn.jsdelivr.net/gh/aourednik/historical-basemaps@master/geojson/']
COL = dict(yellow=((44, 182, 240), .80), red=((52, 62, 214), .70), blue=((150, 120, 80), .72), green=((112, 150, 74), .66), purple=((150, 84, 118), .62), grey=((120, 118, 116), .55), dark=((60, 52, 50), .74))   # BGR, strength


def load(base, f):
    os.makedirs(CACHE, exist_ok=True); p = os.path.join(CACHE, f)
    if not os.path.exists(p):
        for k in range(6):
            try: b = urllib.request.urlopen(base[k % 2] + f, timeout=90).read(); json.loads(b); break
            except Exception as e:
                if k == 5: raise RuntimeError(f'{f}: {e}')
                time.sleep(3 * (k + 1))
        open(p, 'wb').write(b)
    return [(shape(x['geometry']), x['properties']) for x in json.load(open(p))['features'] if x.get('geometry')]


fix = lambda g: g if g.is_valid else g.buffer(0)
_shp = {}


def region(q):
    """{"src": 1800 | "now" | "shape:louisiana/purchase", "names": [...], "clip": [w, s, e, n], "minus": {...}} -> shape"""
    src = q.get('src', 'now')
    if str(src).startswith('shape:'):
        f, k = src[6:].split('/'); g = shape(json.load(open(os.path.join(HERE, 'shapes', f + '.json')))[k])
    else:
        key = str(src)
        if key not in _shp:
            fs = load(NE, 'ne_50m_admin_0_countries.geojson') if src == 'now' else load(HB, f'world_bc{-src}.geojson' if src < 0 else f'world_{src}.geojson'); d = {}
            for g, p in fs: d.setdefault((p.get('ADMIN') if src == 'now' else p.get('NAME')) or '?', []).append(fix(g))
            _shp[key] = d
        d = _shp[key]; miss = [n for n in q['names'] if n not in d]
        if miss: raise SystemExit(f'not on the map of {src}: {miss}. There is: {sorted(d)}')
        g = unary_union([x for n in q['names'] for x in d[n]])
    if q.get('clip'): g = g.intersection(box(*q['clip']))
    if q.get('minus'): g = g.difference(region(q['minus']))
    if g.is_empty: raise SystemExit(f'empty region {q}')
    return g


class Sheet:
    def __init__(s, q):
        w, so, e, n = q['ext']; l0, p0 = q.get('center', [(w + e) / 2, (so + n) / 2]); p1, p2 = q.get('par', [so + (n - so) * .25, so + (n - so) * .75])
        a, b, c = map(math.radians, (p0, p1, p2)); m = (math.sin(b) + math.sin(c)) / 2; m = m if abs(m) > .02 else .02; K = math.cos(b) ** 2 + 2 * m * math.sin(b); r0 = math.sqrt(K - 2 * m * math.sin(a)) / m
        def f(x, y): r = np.sqrt(np.maximum(K - 2 * m * np.sin(np.radians(y)), 0)) / m; th = m * np.radians(np.asarray(x) - l0); return r * np.sin(th), -(r0 - r * np.cos(th))
        s.f, s.q, s.ext = f, q, q['ext']; xs, ys = np.linspace(w, e, 60), np.linspace(so, n, 60); u, v = f(np.r_[xs, xs, np.full(60, w), np.full(60, e)], np.r_[np.full(60, so), np.full(60, n), ys, ys])
        s.S = q.get('scale') or min(7400 / (u.max() - u.min()), math.sqrt(3.4e7 / ((u.max() - u.min()) * (v.max() - v.min())))); s.x0, s.y0 = u.min() * s.S, v.min() * s.S; s.w, s.h = int((u.max() - u.min()) * s.S), int((v.max() - v.min()) * s.S)
        if s.w * s.h > 4.4e7: raise SystemExit(f'sheet too big: {s.w}x{s.h}, use a smaller scale')
    def __call__(s, x, y): u, v = s.f(np.asarray(x, float), np.asarray(y, float)); return u * s.S - s.x0, v * s.S - s.y0


def path(c, sh, g):
    for p in getattr(g, 'geoms', [g]):
        rs = [p.exterior, *p.interiors] if p.geom_type == 'Polygon' else [p] if p.geom_type == 'LineString' else []
        for r in rs:
            a = np.array(r.coords); X, Y = sh(a[:, 0], a[:, 1]); c.move_to(X[0], Y[0]); [c.line_to(q, w) for q, w in zip(X[1:], Y[1:])]
            if p.geom_type == 'Polygon': c.close_path()


def mask(sh, g):
    s = C.ImageSurface(C.FORMAT_A8, sh.w, sh.h); c = C.Context(s); path(c, sh, g); c.set_fill_rule(C.FILL_RULE_EVEN_ODD); c.fill(); return np.frombuffer(s.get_data(), np.uint8).reshape(sh.h, s.get_stride())[:, :sh.w].copy()


def label(c, sh, x, y, t, size, sp=0, rot=0, col=(.16, .16, .18)):
    c.select_font_face('IM FELL English'); c.set_font_size(size); X, Y = map(float, sh(x, y)); w = sum(c.text_extents(q)[4] + sp for q in t) - sp; c.save(); c.translate(X, Y); c.rotate(rot); q = -w / 2
    for ch in t: c.move_to(q, 0); c.text_path(ch); q += c.text_extents(ch)[4] + sp
    c.set_source_rgba(.93, .90, .84, .75); c.set_line_width(size * .12); c.set_line_join(C.LINE_JOIN_ROUND); c.stroke_preserve(); c.set_source_rgba(*col, .95); c.fill(); c.restore()


def tint(im, m, col, k):
    h, w = m.shape; Y, X = np.ogrid[:h, :w]; f = (m / 255. * (k + (((X + Y) % 22) < 6) * .10))[..., None].astype(np.float32); o = im * (1 - f) + im * np.float32(col) / 255 * f
    e = (cv2.morphologyEx(m, cv2.MORPH_GRADIENT, np.ones((9, 9), np.uint8))[..., None] / 255.).astype(np.float32); return o * (1 - e * .75) + np.float32(col) * .35 * e * .75


def flat(im, s): a = np.frombuffer(s.get_data(), np.uint8).reshape(im.shape[0], -1, 4)[:, :im.shape[1]].astype(np.float32); return np.clip(im * (1 - a[..., 3:] / 255) + a[..., :3], 0, 255).astype(np.uint8)


def paint(q):
    """-> Sheet, [image of state 0, image of state 1, ...]"""
    rng = np.random.default_rng(3); sh = Sheet(q); w, s0, e, n = sh.ext; bx = box(w - 8, max(-89, s0 - 6), e + 8, min(89, n + 6)); hi = '10m' if (e - w) < 34 else '50m'
    land = unary_union([fix(g).intersection(bx) for g, _ in load(NE, f'ne_{hi}_land.geojson')] + ([fix(g).intersection(bx) for g, _ in load(NE, 'ne_10m_minor_islands.geojson')] if hi == '10m' else [])); land = unary_union([land] + [Polygon([(float(x) + r / sh.S * 57.3 * (1 + .25 * math.sin(a * 3 + x * 40)) * math.cos(a), float(y) + r / sh.S * 57.3 * (1 + .25 * math.sin(a * 2 + y * 90)) * math.sin(a)) for a in np.linspace(0, 6.28, 24)[:-1]]) for x, y, r in q.get('dots', [])])   # "dots": islands too small for the map data, [lon, lat, size]
    lm = mask(sh, land); d = cv2.distanceTransform(255 - lm, cv2.DIST_L2, 5)
    im = np.empty((sh.h, sh.w, 3), np.float32); im[:] = (205, 216, 217); lf = (lm / 255.)[..., None].astype(np.float32); im = im * (1 - lf) + np.float32([211, 228, 238]) * lf; edge = 0
    for k in range(1, 15): edge = np.maximum(edge, np.clip(1.6 - np.abs(d - (7 * k + 1.1 * k * k)), 0, 1) * (.62 * (1 - k / 15)))
    im *= 1 - (edge[..., None] * .62).astype(np.float32); im += sum(cv2.resize(rng.normal(size=(sh.h // g + 2, sh.w // g + 2)).astype(np.float32), (sh.w, sh.h), interpolation=cv2.INTER_CUBIC) * a for g, a in ((3, 2.2), (24, 2.2), (160, 3.2)))[..., None]
    s = C.ImageSurface(C.FORMAT_ARGB32, sh.w, sh.h); c = C.Context(s); c.set_line_join(C.LINE_JOIN_ROUND); step = 5 if e - w > 30 else 2; c.set_source_rgba(.25, .27, .28, .30); c.set_line_width(2); c.set_dash([14, 12])
    for x in range(-180, 181, step): path(c, sh, LineString([(x, y) for y in np.linspace(s0, n, 30)])) if w < x < e else 0
    for y in range(-88, 89, step): path(c, sh, LineString([(x, y) for x in np.linspace(w, e, 60)])) if s0 < y < n else 0
    c.stroke(); c.set_dash([]); path(c, sh, land); c.set_source_rgba(.13, .13, .15, .95); c.set_line_width(4.5); c.stroke()
    for g, p in load(NE, 'ne_10m_rivers_lake_centerlines.geojson'):
        r = p.get('scalerank', 9)
        if r <= q.get('rivers', 5) and g.intersects(bx): path(c, sh, g); c.set_source_rgba(.22, .30, .36, .75); c.set_line_width(6 if p.get('name') in q.get('bold_rivers', []) else 3.4 if r <= 3 else 2); c.stroke()
    for g, p in load(NE, 'ne_50m_lakes.geojson'):
        if g.intersects(bx) and g.area > .05: path(c, sh, g); c.set_source_rgb(.85, .85, .80); c.fill_preserve(); c.set_source_rgba(.13, .13, .15, .8); c.set_line_width(3); c.stroke()
    for m in q.get('mountains', []):   # {"line": [[lon, lat], ...], "spread": 1.5, "n": 300}
        P = np.array(m['line'], float); t = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
        for _ in range(m.get('n', 200)):
            u = rng.uniform(0, t[-1]); sp = m.get('spread', 1.2); X, Y = map(float, sh(np.interp(u, t, P[:, 0]) + rng.normal() * sp, np.interp(u, t, P[:, 1]) + rng.normal() * sp * .35)); h = rng.uniform(26, 58); c.move_to(X - h * .7, Y); c.line_to(X, Y - h); c.line_to(X + h * .75, Y); c.set_source_rgba(.16, .16, .18, .62); c.set_line_width(3); c.stroke()
            for k in range(4): c.move_to(X + h * .06 * k, Y - h + h * .12 * k); c.line_to(X + h * (.14 + .15 * k), Y - 2); c.set_line_width(1.5); c.stroke()
    out = []
    for st in q['states']:
        x = im
        for f in st.get('fills', []): col, k = COL[f['color']]; x = tint(x, mask(sh, region(f).intersection(land.buffer(.02))), col, k)
        s2 = C.ImageSurface(C.FORMAT_ARGB32, sh.w, sh.h); c2 = C.Context(s2)
        for l in q.get('labels', []) + st.get('labels', []): label(c2, sh, *l[:6], **({'col': (.36, .03, .04)} if len(l) > 6 and l[6] == 'red' else {}))
        out.append(flat(flat(x, s).astype(np.float32), s2))
    return sh, out
