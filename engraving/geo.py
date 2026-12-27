"""Map shapes for one engraving Short: for every map year, the land, the hero state and its neighbours (pixels at zoom 1)."""
import json, math, os, re, urllib.request
import shapely, pyproj
from shapely.geometry import shape, box, Polygon, Point
from shapely.ops import unary_union, linemerge, polylabel
BASE = 'https://raw.githubusercontent.com/aourednik/historical-basemaps/master/geojson/'
HERE = os.path.dirname(os.path.abspath(__file__))
FX, FY0, FY1 = 930, 1000, 1240   # half width / up / down of the drawn sheet (px at zoom 1; (0,0) sits at screen 540,800)

def fname(y): return f'world_bc{-y}.geojson' if y < 0 else f'world_{y}.geojson'
def raw(y):
    d = os.path.join(os.environ.get('MAP_CACHE', os.path.join(HERE, 'cache'))); os.makedirs(d, exist_ok=True); p = os.path.join(d, fname(y))
    if not os.path.exists(p):
        for k in range(4):
            try: b = urllib.request.urlopen(BASE + fname(y), timeout=60).read(); json.loads(b); break
            except Exception as e:
                if k == 3: raise RuntimeError(f'map {y}: {e}')
                import time; time.sleep(3 * (k + 1))
        open(p, 'wb').write(b)
    return json.load(open(p))['features']
polys = lambda g: [q for q in getattr(g, 'geoms', [g]) if q.geom_type == 'Polygon']

def build(spec):
    names = set(spec['hero']['names']); years = []
    for b in spec['beats']:
        if b.get('map') is not None and b['map'] not in years: years.append(b['map'])
    if spec.get('hook_map') is not None and spec['hook_map'] not in years: years.append(spec['hook_map'])
    R = {y: raw(y) for y in years}; geo = {}
    for y, fs in R.items():
        d = {}
        for f in fs:
            if f.get('geometry'):
                g = shape(f['geometry']); g = g if g.is_valid else g.buffer(0)
                d.setdefault(f['properties'].get('NAME') or '?', []).append(g)
        geo[y] = {k: unary_union(v) for k, v in d.items()}
        if not names & set(d): raise ValueError(f'none of {sorted(names)} is on the map of {y}')
    clipbox = box(*spec['clip']) if spec.get('clip') else None
    H = {y: unary_union([g for k, g in geo[y].items() if k in names]) for y in years}
    if clipbox: H = {y: g.intersection(clipbox) for y, g in H.items()}
    allh = unary_union(list(H.values())); x0, y0, x1, y1 = allh.bounds
    lon, lat = spec.get('center') or [(x0 + x1) / 2, (y0 + y1) / 2]
    T = pyproj.Transformer.from_crs(4326, f'+proj=laea +lat_0={lat} +lon_0={lon}', always_xy=True)
    pj = lambda g: shapely.transform(g, lambda a, b: T.transform(a, b), interleaved=False)
    hp = pj(shapely.segmentize(allh, .5)); a, b, c, d = hp.bounds
    wkm = spec.get('width_km') or max((c - a) / 1e3 * 1.18, (d - b) / 1e3 * 1.18 * 1080 / 1000, 700)
    S = 1080 / (wkm * 1e3); cx, cy = ((a + c) / 2, (b + d) / 2) if not spec.get('center') else (0, 0)
    px = lambda g: shapely.transform(g, lambda X, Y: ((X - cx) * S, -(Y - cy) * S), interleaved=False)
    inv = pyproj.Transformer.from_crs(f'+proj=laea +lat_0={lat} +lon_0={lon}', 4326, always_xy=True)
    frame = box(-FX, -FY0, FX, FY1)
    rad = min(math.hypot(FX, FY1) / S / 111e3 * 1.15, 85)   # only the part of the world near the frame
    dl = min(rad / max(.2, math.cos(math.radians(min(80, abs(lat) + rad * .5)))), 120); near = box(max(-180, lon - dl), max(-85, lat - rad), min(180, lon + dl), min(85, lat + rad))
    tol = .8
    def P(g):
        g = g.intersection(near)
        if g.is_empty: return g
        g = px(pj(shapely.segmentize(g, .4))); g = g if g.is_valid else g.buffer(0)
        return g.intersection(frame.buffer(30))
    def rings(g, mina=10):
        o = []
        for q in polys(g.simplify(tol)):
            if q.area < mina: continue
            o += [[[round(u, 1), round(v, 1)] for u, v in r.coords] for r in [q.exterior] + [i for i in q.interiors if Polygon(i).area > mina]]
        return o
    def lab(g, core=box(-470, -520, 470, 520)):
        g = g.intersection(core); qs = polys(g)
        if not qs: return None
        q = max(qs, key=lambda q: q.area)
        if q.area < 900: return None
        p = polylabel(q.simplify(2), 4); r = p.distance(q.exterior); best = (0, p)
        for dy in range(-160, 161, 16):    # widest horizontal run around the middle
            run = q.intersection(shapely.LineString([(-2000, p.y + dy), (2000, p.y + dy)]))
            for s in getattr(run, 'geoms', [run]):
                if s.geom_type == 'LineString':
                    w = min(s.length, *(max([k.length for k in getattr(z, 'geoms', [z]) if k.geom_type == 'LineString' and k.distance(s) < 40] or [0]) for z in [q.intersection(shapely.LineString([(-2000, p.y + dy + e), (2000, p.y + dy + e)])) for e in (-18, 18)]))
                    if w * (1 - abs(dy) / 700) > best[0]: best = (w * (1 - abs(dy) / 700), s.interpolate(.5, normalized=True))
        return dict(x=round(best[1].x, 1), y=round(best[1].y, 1), w=round(best[0]), r=round(r))
    pal = ['R', 'B', 'A', 'V', 'T', 'O']; fixed = dict(spec.get('colors') or {}); col = dict(fixed); show = spec.get('names_show') or {}
    out = {}; prev = None; prevH = None; order = years if spec.get('hook_map') is None else years
    for y in order:
        G = {k: P(g) for k, g in geo[y].items()}; G = {k: g for k, g in G.items() if not g.is_empty and g.area > 25}
        hero = unary_union([g for k, g in G.items() if k in names])
        if clipbox: hero = hero.intersection(px(pj(shapely.segmentize(clipbox, .5))).buffer(1))
        land = unary_union([g.buffer(.6) for g in G.values()]).buffer(-.5)
        nb = []
        for k, g in sorted(G.items(), key=lambda t: -t[1].area):
            if k in names or k == '?' or re.search(r'hunter|gatherer|nomad|pastoral|cultur|cultivat|farmers|foragers', k, re.I): continue
            g = g.difference(hero)
            if g.is_empty or g.area < 120: continue
            if k not in col:
                used = {n['c'] for n in nb if n['g'].distance(g) < 8}; col[k] = next((c for c in pal[(sum(map(ord, k)) % 3):] + pal if c not in used), pal[len(col) % 6])
            nb.append(dict(n=k, g=g, c=col[k]))
        sea = []; dd = 0
        for i in range(14):
            dd += 1.9 * 1.15 ** i; L = land.simplify(.8).buffer(dd, quad_segs=3).boundary.intersection(frame.buffer(-1)).simplify(.6); L = linemerge(L) if L.geom_type == 'MultiLineString' else L
            sea.append([[[round(u, 1), round(v, 1)] for u, v in l.coords] for l in getattr(L, 'geoms', [L]) if l.geom_type == 'LineString' and l.length > 14])
        o = dict(land=rings(land), sea=sea, hero=rings(hero, 6), nb=[dict(n=n['n'], c=n['c'], r=rings(n['g'])) for n in nb], heroLab=lab(hero), hb=[round(v) for v in hero.bounds], area=round(hero.area))
        o['labels'] = [dict(s=show[n['n']], **L) for n in nb if n['n'] in show for L in [lab(n['g'])] if L]
        out[str(y)] = o; out[str(y)]['_h'] = hero
    trans = {}; seq = [b['map'] for b in spec['beats'] if b.get('map') is not None]
    for p, q in zip(seq, seq[1:]):
        if p == q: continue
        A, B = out[str(p)]['_h'], out[str(q)]['_h']; ch = A.symmetric_difference(B).buffer(-1).buffer(1)
        cut = B.simplify(.8).boundary.difference(A.boundary.buffer(4)); cut = linemerge(cut) if cut.geom_type == 'MultiLineString' else cut
        L = sorted([l for l in getattr(cut, 'geoms', [cut]) if l.geom_type == 'LineString' and l.length > 18], key=lambda l: -l.length)[:14]
        pts = sorted([q_ for q_ in polys(ch) if not q_.is_empty and q_.area > 0], key=lambda q_: -q_.area)[:5]
        trans[f'{p}>{q}'] = dict(cut=[[[round(u, 1), round(v, 1)] for u, v in l.coords] for l in L], pts=[[round(r.representative_point().x), round(r.representative_point().y)] for r in pts] or [[0, 0]], ch=rings(ch, 20), grow=round(B.difference(A).area), lost=round(A.difference(B).area))
    for v in out.values(): v.pop('_h')
    ll = lambda lo, la: [round(v, 1) for v in (lambda q: ((q[0] - cx) * S, -(q[1] - cy) * S))(T.transform(lo, la))]
    for b in spec['beats']:
        for k in ('cities', 'notes'):
            for c in b.get(k) or []: c['xy'] = ll(c['lon'], c['lat'])
    return dict(years=out, trans=trans, width_km=round(wkm))
