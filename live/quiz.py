"""LIVE quiz clips "Which empire is this?" (16:9, 1080p30, exactly 51.2 s each, so they join without gaps). Owner, 27 Dec 2026: 12 hours of live a day.
  python quiz.py list                      -> questions.json (every question: empire, year, clues, answers)
  python quiz.py make <i> <out.ts>         -> one clip      (FAKE_TTS=1: silent voice for tests)
  python quiz.py still <i> <t> <out.png>   -> one picture
Borders: historical-basemaps by Andre Ourednik (GPL-3.0). Voice: free Edge voice. Music: music/tunes.py (our own tunes)."""
import json, math, os, random, subprocess, sys, urllib.request
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
sys.path.insert(0, os.environ.get('MUSIC_DIR', os.path.join(HERE, '..', 'music')))
from empires import E, ALIKE, MODERN, SKIP
DATA = os.environ.get('HB', os.path.join(HERE, 'hb')); URL = 'https://raw.githubusercontent.com/aourednik/historical-basemaps/master/geojson/'
MIR = 'https://cdn.jsdelivr.net/gh/aourednik/historical-basemaps@master/geojson/'
YEARS = [-1500, -700, -500, -400, -323, -300, -200, -100, -1, 100, 200, 300, 400, 500, 600, 700, 800, 900, 1000, 1100, 1200, 1279, 1300, 1400, 1492, 1500, 1530, 1600, 1650, 1700, 1715, 1783, 1800, 1815, 1880, 1900, 1914, 1930]
FPS, DUR = 30, 51.2; N = 1536; SR = 48000
MW, MH, PW = 1360, 1080, 560          # map width, height, panel width
T = dict(year=2.2, size=7.0, lands=12.5, opts=19.0, count=24.0, reveal=36.0, end=50.4)
F = lambda s, b=True: ImageFont.truetype(os.path.join(HERE, 'Poppins-Bold.ttf' if b else 'Poppins-Medium.ttf'), s)
NAVY, PANEL, GOLD, CREAM, DIM = (11, 21, 38), (15, 29, 51), (240, 190, 84), (245, 238, 222), (150, 164, 188)

_c = {}
def feats(y):
    if y not in _c:
        f = 'world_%s.geojson' % ('bc%d' % -y if y < 0 else y); p = os.path.join(DATA, f)
        if not os.path.exists(p):
            os.makedirs(DATA, exist_ok=True)
            for k in range(6):
                try: urllib.request.urlretrieve((URL, MIR)[k % 2] + f, p + '.part'); json.load(open(p + '.part', encoding='utf-8')); os.replace(p + '.part', p); break
                except Exception:
                    if k == 5: raise
                    import time; time.sleep(3 * (k + 1))
        _c[y] = json.load(open(p, encoding='utf-8'))['features']
    return _c[y]

def polys(g):
    if not g: return
    for poly in ([g['coordinates']] if g['type'] == 'Polygon' else g['coordinates'] if g['type'] == 'MultiPolygon' else []):
        out = []
        for ring in poly:
            a = np.array([[p[0], p[1]] for p in ring], float)
            if len(a) < 3: continue
            if np.abs(np.diff(a[:, 0])).max() > 180: a[a[:, 0] < 0, 0] += 360     # a ring that crosses the 180 degree line
            out.append(a)
        if out: yield out
def mine(f, names): p = f.get('properties') or {}; return p.get('NAME') in names or p.get('SUBJECTO') in names

# --- numbers from the map: equal-area grid of 0.1 degree
GW, GH = 3600, 1800; COS = np.cos(np.radians(90 - (np.arange(GH) + .5) / 10)); CELL = (111.195 * .1) ** 2 * COS[:, None]
def grid(fs):
    m = np.zeros((GH, GW), np.uint8)
    for f in fs:
        for rings in polys(f.get('geometry')):
            for o in (0, -360): cv2.fillPoly(m, [np.round(np.c_[(r[:, 0] + 180 + o) * 10, (90 - r[:, 1]) * 10]).astype(np.int32) for r in rings], 1)
    return m
_m = {}
def modern():
    if not _m:
        idx = {}
        for f in feats(2010):
            n = f['properties'].get('NAME')
            if n and 'area' not in n: idx.setdefault(MODERN.get(n, n), []).append(f)
        lab = np.zeros((GH, GW), np.uint8); names = ['']
        for n, fs in idx.items():
            if len(names) < 256: names.append(n); lab[grid(fs) > 0] = len(names) - 1
        _m['lab'], _m['names'] = lab, names; _m['land'] = np.bincount(lab.ravel(), weights=np.broadcast_to(CELL, lab.shape).ravel(), minlength=len(names))
    return _m

def area(m): return float((m * CELL).sum())
def nice(a):
    if a >= 1e6: s = ('%.1f' % (a / 1e6)); return 'about %s million km²' % (s[:-2] if s.endswith('.0') else s)
    k = 10 ** max(3, int(math.log10(a)) - 1); return 'about {:,} km²'.format(int(round(a / k) * k))
def ytxt(y): return '%d BC' % -y if y < 0 else str(y)
def yshow(y): return ytxt(-1 if y == -1 else y) if y != -1 else '1 BC'

def questions():
    rnd = random.Random(7); Q = []; G = {}; M = modern(); LAND = dict(zip(M['names'], M['land']))
    info = {}
    for id, e in E.items():
        last = None
        for y in YEARS:
            if not e['a'] <= y <= e['b'] or SKIP.get(id) == 'all' or y in SKIP.get(id, []): continue
            m = grid([f for f in feats(y) if mine(f, set(e['names']))]).astype(bool); a = area(m)
            if a < 9000: continue
            if last is not None and (last & m).sum() / (last | m).sum() > .90: continue        # nearly the same picture as the question before
            last = m; ys, xs = np.nonzero(m); info.setdefault(id, []).append((y, a, float(np.average(xs, weights=COS[ys])) / 10 - 180, 90 - float(np.average(ys, weights=COS[ys])) / 10))
            cov = sorted(((c, n) for c, n in zip(np.bincount(M['lab'][m], weights=np.broadcast_to(CELL, m.shape)[m], minlength=len(M['names'])), M['names']) if n and c), reverse=True)
            G[id, y] = [n for c, n in cov if c > .12 * a or (c > .35 * LAND[n] and c > .03 * a)][:4]
    for id, L in info.items():
        e = E[id]; used = {}
        for y, a, lon, lat in L:
            c = []
            for o, K in info.items():
                if o == id or any(id in s and o in s for s in ALIKE): continue
                k = min(K, key=lambda q: abs(q[0] - y)); d = abs(k[0] - y) / 250 + math.hypot((k[2] - lon) * .6, k[3] - lat) / 25 + abs(math.log(k[1] / a)) * .35
                c.append((d, o))
            c.sort(); wrong = []
            for o in rnd.sample([o for _, o in c[:7]], 7):
                if len(wrong) < 3 and not any(o in s and w in s for s in ALIKE for w in wrong): wrong.append(o)
            op = wrong + [id]; rnd.shuffle(op)
            fs = [f if isinstance(f, str) else f[0] for f in e['facts'] if isinstance(f, str) or f[1] <= y <= f[2]]
            f = min(fs, key=lambda f: used.get(f, 0)); used[f] = used.get(f, 0) + 1
            Q.append(dict(id=id, year=y, name=e['name'], say=e['say'], size=nice(a), lands=G[id, y], options=[E[o]['name'] for o in op], answer=op.index(id), fact=f, all=[q[0] for q in L]))
    rnd.shuffle(Q)
    for i, q in enumerate(Q): q['tune'] = i % 8 + 1
    return Q

# --- map picture
S = 1.18                                # the map layer is a little larger than the window, for the slow zoom
def layers(q):
    names = set(E[q['id']]['names']); ys = q['all'] if len(q['all']) < 7 else sorted(set([q['all'][0], q['year'], q['all'][-1]] + q['all'][::2]))[:7]
    if q['year'] not in ys: ys = sorted(ys + [q['year']])
    m = grid([f for f in feats(q['year']) if mine(f, names)]).astype(float) * COS[:, None]
    for y in ys: m += .15 * grid([f for f in feats(y) if mine(f, names)]) * COS[:, None]
    def pct(v, off, st):
        c = np.cumsum(v) / v.sum(); return off + st * np.searchsorted(c, .006), off + st * np.searchsorted(c, .994)
    col = m.sum(0); w0 = pct(col, -180, .1); sh = np.r_[col[800:], col[:800]]; w1 = pct(sh, -100, .1); lo, hi = w1 if (w1[1] - w1[0]) < .7 * (w0[1] - w0[0]) else w0
    b, t = pct(m.sum(1), 0, .1); t, b = 90 - b, 90 - t; b, t = min(t, b), max(t, b)
    lc = np.clip((b + t) / 2, -55, 58); k = math.cos(math.radians(lc)); W, H = int(MW * S), int(MH * S)
    ppd = min(W * .60 / max((hi - lo) * k, 1), H * .60 / max(t - b, 1), 60); ppd = max(ppd, W / (360 * k) * 1.0)
    cx, cy = (lo + hi) / 2, (b + t) / 2
    half = H / 2 / ppd; cy = np.clip(cy, -84 + half, 84 - half) if half < 84 else 0
    def P(r, o): return np.round(np.c_[((r[:, 0] + o - cx) * k * ppd + W / 2), ((cy - r[:, 1]) * ppd + H / 2)] * 16).astype(np.int32)
    def draw(img, fs, col, line=0):
        for f in fs:
            for rings in polys(f.get('geometry')):
                for o in (-360, 0, 360):
                    pp = [P(r, o) for r in rings]
                    if pp[0][:, 0].max() < 0 or pp[0][:, 0].min() > W * 16 or pp[0][:, 1].max() < 0 or pp[0][:, 1].min() > H * 16: continue
                    if line: cv2.polylines(img, pp, True, col, line, cv2.LINE_AA, 4)
                    else: cv2.fillPoly(img, pp, col, cv2.LINE_AA, 4)
    rng = np.random.default_rng(3); noise = cv2.resize(rng.normal(0, 1, (H // 6, W // 6)).astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC) * 2.6 + rng.normal(0, 1.6, (H, W)).astype(np.float32)
    out = []
    for y in ys:
        land = np.zeros((H, W), np.uint8); draw(land, feats(2010), 255); draw(land, feats(y), 255)
        sea = np.empty((H, W, 3), np.float32); sea[:] = (26, 50, 80); near = cv2.GaussianBlur(cv2.resize(land, (W // 4, H // 4)), (0, 0), 9); near = cv2.resize(near, (W, H)).astype(np.float32)[..., None] / 255
        sea += near * np.array([18, 30, 34], np.float32)
        L = land[..., None].astype(np.float32) / 255; g = np.empty((H, W, 3), np.float32); g[:] = (218, 203, 166); im = sea * (1 - L) + g * L + noise[..., None] * (.6 + .9 * L)
        im = np.clip(im, 0, 255).astype(np.uint8).copy(); draw(im, feats(y), (170, 150, 112), 1)
        em = np.zeros((H, W), np.uint8); fs = [f for f in feats(y) if mine(f, names)]; draw(em, fs, 255)
        glow = cv2.GaussianBlur(em, (0, 0), 14).astype(np.float32)[..., None] / 255 * .55 * (1 - em[..., None].astype(np.float32) / 255); im = im * (1 - glow) + np.array([255, 214, 120], np.float32) * glow
        a = em[..., None].astype(np.float32) / 255 * .86; im = im * (1 - a) + np.array([196, 52, 40], np.float32) * a
        ed = cv2.morphologyEx(em, cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8)); ed = cv2.GaussianBlur(ed, (0, 0), .8)[..., None].astype(np.float32) / 255; im = im * (1 - ed) + np.array([255, 240, 214], np.float32) * ed
        out.append(np.clip(im, 0, 255).astype(np.uint8))
    return ys, out

# --- text
def wrap(d, s, f, w):
    L = ['']
    for x in s.split():
        if d.textlength((L[-1] + ' ' + x).strip(), font=f) <= w: L[-1] = (L[-1] + ' ' + x).strip()
        else: L.append(x)
    return L
def fit(d, s, size, w, b=True):
    while d.textlength(s, font=F(size, b)) > w and size > 20: size -= 1
    return F(size, b)
def panel(q, st, left=1.0):
    """st: 0 question, 1 year, 2 size, 3 lands, 4 options, 5 counting, 6 answer"""
    im = Image.new('RGB', (PW, MH), PANEL); d = ImageDraw.Draw(im); x, w = 40, PW - 80; d.rectangle((0, 0, 4, MH), fill=GOLD)
    if st < 6:
        for i, s in enumerate(('Which empire', 'is this?')): d.text((x, 44 + i * 66), s, font=F(58), fill=CREAM)
        y = 208
        for i, (k, v) in enumerate((('Year', yshow(q['year'])), ('Size', q['size']), ('Land in today\'s', ', '.join(q['lands'])))):
            if st > i:
                d.text((x, y), k, font=F(24, False), fill=DIM); f = F(44) if i == 0 else F(34)
                for j, s in enumerate(wrap(d, v, f, w)[:3]): d.text((x, y + 30 + j * 42), s, font=f, fill=GOLD if i == 0 else CREAM)
            y += (98, 92, 0)[i]
    else:
        d.text((x, 44), 'The answer', font=F(26, False), fill=DIM); f = F(54); L = wrap(d, q['name'], f, w)
        if len(L) > 2: f = F(44); L = wrap(d, q['name'], f, w)
        for j, s in enumerate(L): d.text((x, 80 + j * 62), s, font=f, fill=GOLD)
        y = 80 + len(L) * 62 + 24
        for j, s in enumerate(wrap(d, q['fact'], F(30, False), w)): d.text((x, y + j * 42), s, font=F(30, False), fill=CREAM)
    if st >= 4:
        for i, o in enumerate(q['options']):
            y = 566 + i * 92; ok = i == q['answer']; on = st < 6 or ok
            d.rounded_rectangle((x, y, x + w, y + 78), 14, fill=(34, 104, 74) if st == 6 and ok else (28, 48, 80) if on else (19, 34, 58))
            d.text((x + 22, y + 39), 'ABCD'[i], font=F(34), fill=GOLD if on else (90, 102, 124), anchor='lm')
            d.text((x + 66, y + 39), o, font=fit(d, o, 31, w - 84), fill=CREAM if on else (90, 102, 124), anchor='lm')
    if 4 <= st < 6:
        d.rounded_rectangle((x, 950, x + w, 962), 6, fill=(28, 48, 80)); 
        if left > .012: d.rounded_rectangle((x, 950, x + max(12, int(w * left)), 962), 6, fill=GOLD if left > .4 else (226, 96, 66))
    d.text((x, 1000), 'Type A, B, C or D in the chat' if st < 6 else ('Next empire coming up', 'Subscribe: new maps every day')[q['tune'] % 2], font=F(27, False), fill=CREAM)
    return np.asarray(im).copy()

ease = lambda x: x * x * (3 - 2 * x) if 0 < x < 1 else float(x >= 1)
class Scene:
    def __init__(s, q):
        s.q = q; s.ys, s.L = layers(q); s.at = s.ys.index(q['year']); s.pn = [panel(q, k) for k in range(5)]; s.ans = panel(q, 6); s.cnt = {}
        n = len(s.ys); s.step = min(2.4, 11.0 / max(1, n)); s.lab = {}
    def label(s, txt, size=46, col=CREAM):
        if (txt, size) not in s.lab:
            f = F(size); w = int(f.getlength(txt)) + 52; im = Image.new('RGB', (w, size + 34), NAVY); ImageDraw.Draw(im).text((26, (size + 34) / 2), txt, font=f, fill=col, anchor='lm'); s.lab[txt, size] = np.asarray(im)
        return s.lab[txt, size]
    def frame(s, t):
        q = s.q; a = b = s.at; mix = 0
        if t > T['reveal'] + 1.6 and len(s.ys) > 1:           # after the answer: how it grew and shrank
            u = (t - T['reveal'] - 1.6) / s.step; k = int(u); a = min(k, len(s.ys) - 1); b = min(k + 1, len(s.ys) - 1); mix = ease((u - k - .7) / .3) if b != a else 0
            if k == 0 and u < .3: b, a, mix = 0, s.at, ease(u / .3)
        z = (1 / S) * (1 + .16 * ease(t / 9)) * (1 + .05 * t / DUR) * (1 - .10 * ease((t - T['reveal']) / 2)); H, W = s.L[0].shape[:2]
        M = np.float32([[z, 0, MW / 2 - z * W / 2], [0, z, MH / 2 - z * H / 2]]); src = s.L[a] if mix < .002 else cv2.addWeighted(s.L[a], 1 - mix, s.L[b], mix, 0)
        mp = cv2.warpAffine(src, M, (MW, MH), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        def put(im, x, y): h, w = im.shape[:2]; mp[y:y + h, x:x + w] = im
        if t > T['reveal'] + .3:
            yy = s.ys[b if mix > .5 else a]; l = s.label(yshow(yy), 64, GOLD); put(l, 40, MH - 40 - l.shape[0])
            n = s.label(q['name'], 46); put(n, 40, 40)
        l = s.label('Borders are approximate · historical-basemaps, A. Ourednik (GPL-3.0)', 17, DIM); put(l, MW - l.shape[1] - 18, MH - l.shape[0] - 14)
        # panel
        ks = [0, T['year'], T['size'], T['lands'], T['opts']]
        if t >= T['reveal']:
            pr = s.count(0); m = ease((t - T['reveal']) / .35); p = s.ans if m >= 1 else cv2.addWeighted(pr, 1 - m, s.ans, m, 0)
        elif t >= T['count']: p = s.count(1 - (t - T['count']) / (T['reveal'] - T['count']))
        else:
            k = max(i for i, v in enumerate(ks) if t >= v); m = ease((t - ks[k]) / .4) if k else 1; p = s.pn[k] if m >= 1 else cv2.addWeighted(s.pn[k - 1], 1 - m, s.pn[k], m, 0)
        im = np.concatenate([mp, p], 1)
        if T['reveal'] <= t < T['reveal'] + .25: im = cv2.addWeighted(im, 1, np.full_like(im, 255), .22 * (1 - (t - T['reveal']) / .25), 0)
        fd = min(1, t / .35, (DUR - t) / .45)
        if fd < 1: im = cv2.convertScaleAbs(im, alpha=max(0, fd))
        return im
    def count(s, left):
        if s.cnt.get('b') is None: s.cnt['b'] = panel(s.q, 5, 0)
        p = s.cnt['b'].copy(); w = PW - 80; x2 = 40 + int(w * left)
        if left > .012: cv2.rectangle(p, (40, 950), (x2, 962), GOLD if left > .4 else (226, 96, 66), -1)
        return p

# --- sound
ASK = ['Which empire is this?', 'Do you know this empire?', 'Look at the map. Which empire is this?', 'Can you name this empire?']
def syear(y): return ('%d BC' % -y) if y < 0 else str(y)
async def _tts(t, p, voice, rate):
    import edge_tts; await edge_tts.Communicate(t, voice, rate=rate).save(p)
def say(t, tmp, i, voice='en-US-ChristopherNeural', rate='+0%'):
    p = f'{tmp}/v{i}.mp3'
    if os.environ.get('FAKE_TTS'): subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', f'sine=f=170:d={.3 + .062 * len(t)}', p], check=True)
    else:
        import asyncio, time
        for k in range(6):
            try: asyncio.run(_tts(t, p, voice, rate)); assert os.path.getsize(p) > 1500; break
            except Exception as e:
                print('voice retry', k, str(e)[:120])
                if k == 5: raise
                time.sleep(5 * (k + 1))
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True); return np.frombuffer(r.stdout, np.float32)
def sound(q, i, tmp, extra=None):        # extra: other noises than the ticks and the bell (paper.py)
    from voicefirst import under; import tunes, wave
    n = int(DUR * SR); v = np.zeros(n, np.float32); o = q['options']; name = {e['name']: e['say'] for e in E.values()}
    def put(x, t): k = int(t * SR); x = x[:n - k]; v[k:k + len(x)] += x
    put(say(ASK[i % 4], tmp, 0), .7); L = [name[x] for x in o]
    x = say('Is it %s, %s, %s, or %s?' % tuple(L), tmp, 1); put(x, T['opts'] + .2)
    end = T['opts'] + .2 + len(x) / SR
    r = say('It is %s, in %s. %s' % (q['say'], syear(q['year']), q['fact']), tmp, 2)
    room = (T['end'] - T['reveal'] - .5)
    if len(r) / SR > room: r = say('It is %s, in %s. %s' % (q['say'], syear(q['year']), q['fact']), tmp, 2, rate='+14%')
    r_ans = r; put(r, T['reveal'] + .45); fx = np.zeros(n)
    for k in range(5):                                                     # soft ticks in the last five seconds
        tt = T['reveal'] - 5 + k; m = np.arange(int(.09 * SR)) / SR; y = np.sin(2 * np.pi * (1050 if k < 4 else 1400) * m) * np.exp(-m * 60) * .5; j = int(tt * SR); fx[j:j + len(y)] += y
    m = np.arange(int(1.6 * SR)) / SR; ding = sum(np.sin(2 * np.pi * f * m) * np.exp(-m * 4.5) for f in (784, 1175, 1568)) * .16; j = int(T['reveal'] * SR); fx[j:j + len(ding)] += ding
    if extra is not None: fx = extra
    if v.any(): v *= .16 / np.sqrt((v[np.abs(v) > .01] ** 2).mean())
    if extra is not None and not hasattr(tunes.Song, 'soft'):      # live in the paper style (28 Dec: "karr karr" on small speakers): no snares, shakers, clicks and no deep booms
        tunes.Song.soft = True; n0, h0 = tunes.Song.note, tunes.Song.hit
        tunes.Song.note = lambda o, p, *a, **k: None if p in (-1, 116) else n0(o, p, *a, **k); tunes.Song.hit = lambda o, *a: None
        tunes.drums = lambda o: np.zeros((int((o.X.T + 3) * SR), 2))
    f = f'{tmp}/m.wav'; tunes.make(DUR, f, drop=T['reveal'], hit=DUR - 2.2, pick=q['tune'])
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', f] + (['-af', 'highpass=f=130,highpass=f=130,lowpass=f=4200'] if extra is not None else []) + ['-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True); mu = np.frombuffer(r.stdout, np.float32).reshape(-1, 2)[:n]
    mu = np.pad(mu, ((0, n - len(mu)), (0, 0))); mu = under(v, mu, SR, *((-21, -13) if extra is None else (-26, -15))); fx = under(v, fx, SR, *((-12, -7) if extra is None else (-24, -13))); mix = mu + (v + fx)[:, None]   # paper style, 27 Dec: owner heard the voice not clearly, so music and noises went down
    fade = np.ones(n); k = int(.25 * SR); fade[:k] = np.linspace(0, 1, k); k = int(.6 * SR); fade[-k:] = np.linspace(1, 0, k); mix *= fade[:, None]
    if extra is not None: mix *= min(1, .9 / np.abs(mix).max())      # never cut off the peaks
    import wave as w; raw = f'{tmp}/a.wav'
    with w.open(raw, 'wb') as z: z.setnchannels(2); z.setsampwidth(2); z.setframerate(SR); z.writeframes((np.clip(mix, -1, 1) * 32000).astype('<i2').tobytes())
    out = f'{tmp}/n.wav'
    if extra is None: subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', raw, '-af', 'loudnorm=I=-15:TP=-1.5:LRA=9', '-ar', str(SR), out], check=True)
    else:                                                                  # one steady gain and a soft limiter: loudnorm's moving gain made the voice sound rough
        t = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', raw, '-af', 'ebur128=framelog=quiet', '-f', 'null', '-'], capture_output=True, text=True).stderr
        g = -15.5 - float(t[t.rindex('I:') + 2:].split()[0]); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', raw, '-af', f'volume={g:.2f}dB,aresample=192000,alimiter=limit=0.82:attack=4:release=60:level=false,aresample={SR}', '-ar', str(SR), out], check=True)
    print('options end %.1f (count from %.0f), answer ends %.1f (max %.1f)' % (end, T['count'], T['reveal'] + .45 + len(r_ans) / SR, T['end'])); return out

def make(q, i, out):
    import tempfile, time; t0 = time.time()
    with tempfile.TemporaryDirectory() as tmp:
        a = sound(q, i, tmp); s = Scene(q)
        p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '1920x1080', '-r', str(FPS), '-i', '-', '-i', a, '-map', '0:v', '-map', '1:a', '-frames:v', str(N),
            '-c:v', 'libx264', '-preset', 'veryfast', '-profile:v', 'high', '-level', '4.1', '-pix_fmt', 'yuv420p', '-crf', '21', '-maxrate', '4500k', '-bufsize', '9000k', '-g', '60', '-keyint_min', '60', '-sc_threshold', '0', '-bf', '2',
            '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p', '-c:a', 'aac', '-b:a', '160k', '-ar', str(SR), '-ac', '2', '-t', str(DUR), '-f', 'mpegts', out], stdin=subprocess.PIPE)
        for f in range(N): p.stdin.write(s.frame(f / FPS).tobytes())
        p.stdin.close()
        if p.wait(): raise SystemExit('ffmpeg failed')
    print(i, q['name'], q['year'], '%.0f s' % (time.time() - t0), os.path.getsize(out) // 1024, 'KB', flush=True)

if __name__ == '__main__':
    c = sys.argv[1]; QF = os.path.join(HERE, 'questions.json')
    if c == 'list':
        Q = questions(); json.dump(Q, open(QF, 'w'), indent=0, ensure_ascii=False); print(len(Q), 'questions', round(len(Q) * DUR / 3600, 2), 'hours')
    else:
        Q = json.load(open(QF)); i = int(sys.argv[2]); q = Q[i]
        if c == 'make': make(q, i, sys.argv[3])
        if c == 'still':
            s = Scene(q)
            for t, o in zip(sys.argv[3].split(','), sys.argv[4].split(',')): Image.fromarray(s.frame(float(t))).save(o)
