"""python collage/make.py <spec.json> <out.mp4> [--stills [t1,t2,...]]   Makes one COLLAGE Short (see README.md). FAKE_TTS=1 = no voice, for tests."""
import json, math, os, re, subprocess, sys, wave
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '..', 'music')]
import importlib.util as _il
import numpy as np, cv2, cairocffi as C
import cutouts as K, maps
_e = _il.spec_from_file_location('voice_common', os.path.join(HERE, '..', 'engraving', 'common.py')); common = _il.module_from_spec(_e); _e.loader.exec_module(common)
W, H, FPS, SR, FY = 1080, 1920, 30, 48000, 800
nm = lambda s: re.sub(r'[^\w]', '', s, flags=re.U).lower()
io = lambda x: 4 * min(max(x, 0), 1) ** 3 if x < .5 else 1 - (-2 * min(x, 1) + 2) ** 3 / 2
out = lambda x: 1 - (1 - min(max(x, 0), 1)) ** 3


class Story:
    def __init__(s, spec, work):
        s.q = spec; s.B = spec['beats']; vo = common.speak([b['say'] for b in s.B], work, spec.get('voice'), spec.get('rate', '+8%')); t = .12; s.L = []
        for i, (b, v) in enumerate(zip(s.B, vo)):
            off = t - v['words'][0][1] + .03; ws = [[w, a + off, d] for w, a, d in v['words']]; l = dict(text=v['text'], words=ws, mp3=v['mp3'], off=off, t0=t, end=ws[-1][1] + ws[-1][2]); l['tw'] = [(k['s'], k['t']) for k in common.tokens(l)]; s.L.append(l); t = l['end'] + b.get('gap', .3)
        s.T = t - s.B[-1].get('gap', .3) + 1.6; s.N = int(s.T * FPS)
        if not 20 <= s.T <= 59: raise SystemExit(f'length {s.T:.1f} s is outside 20-59 s: change the text')
        s.sheets = []   # one piece of paper on the table: [start, sheet name, [(time, dur, lon, lat, zoom)], [items], state changes]
        prev = None
        for i, b in enumerate(s.B):
            l = s.L[i]
            if b.get('sheet', prev) != prev or b.get('cut') or not s.sheets:
                prev = b.get('sheet', prev); s.sheets.append(dict(t=0 if not i else l['t0'] - .15, name=prev, cams=[], items=[], state=b.get('state', 0), paint=[]))
            S = s.sheets[-1]
            for c in b.get('cam', []): S['cams'].append((s.when(i, c.get('at', 'start')), c.get('dur', 1.4), *c['to']))
            for p in b['paint'] if isinstance(b.get('paint'), list) else [b['paint']] if b.get('paint') else []: S['paint'].append(dict(p, t=s.when(i, p['at']) - .3))   # several on one sheet: one after the other
            for it in b.get('items', []):
                it = dict(it); it['a'] = s.when(i, it.get('at', 'start')) - (.08 if it.get('at', 'start') != 'start' else -.12); it['a'] = -1 if not i and it.get('at', 'start') in (0, 'start') else it['a']; hold = it.get('hold', 0); j = min(i + hold, len(s.B) - 1)
                it['b'] = s.when(i, it['until']) - .05 if it.get('until') else (s.L[j + 1]['t0'] - .12 if j + 1 < len(s.B) else 1e9); it['id'] = (i, len(S['items'])); S['items'].append(it)
        for S in s.sheets:
            if not S['cams']: raise SystemExit('every new sheet needs a "cam"')
        b = [(i, x['drop']) for i, x in enumerate(s.B) if x.get('drop')]; s.drop = s.when(*b[0]) - .1 if b else None; s.quiet = [(s.L[i]['t0'] - .15, s.L[i]['end'] + .3) for i, x in enumerate(s.B) if x.get('quiet')]; s.hit = s.when(len(s.B) - 1, s.B[-1].get('hit', 'last')) - .02
    def when(s, i, w):
        l = s.L[i]
        if isinstance(w, (int, float)): return l['t0'] + w
        if w == 'start': return l['t0']
        if w == 'end': return l['end']
        if w == 'last': return l['tw'][-1][1]
        w, _, n = w.partition('#'); m = [t for x, t in l['tw'] if nm(x) == nm(w)]
        if len(m) < int(n or 1): raise SystemExit(f'beat {i + 1}: word "{w}" is not in: {l["text"]}')
        return m[int(n or 1) - 1]


# ------------------------------------------------ map view
MAP = {}


def load_maps(st):
    for k in {S['name'] for S in st.sheets}:
        sh, ims = maps.paint(st.q['sheets'][k]); L = []
        for im in ims:
            m = [im]; [m.append(cv2.resize(m[-1], None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA)) for _ in range(3)]; L.append(m)
        MAP[k] = (sh, L); print('sheet', k, sh.w, sh.h, flush=True)


def view(m, X, Y, z):
    i = 0
    while z * 2 ** i < .62 and i < 3: i += 1
    q = z * 2 ** i; return cv2.warpAffine(m[i], np.float32([[q, 0, W / 2 - X / 2 ** i * q], [0, q, FY - Y / 2 ** i * q]]), (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(74, 98, 128))   # outside the sheet: the desk


def camera(S, sh, t):
    c = None
    for a, d, lo, la, z in S['cams']:
        X, Y = sh(lo, la); k = np.array([float(X), float(Y), math.log(z)])
        if c is None: c = k; last = a; continue
        if t <= a: break
        c = c + (k - c) * io((t - a) / d); last = a
    c = c.copy(); c[2] += .010 * min(6, max(0, t - S['t'])) + .004 * math.sin((t - S['t']) * .8); return c[0], c[1], math.exp(c[2])   # the camera never stands still


NOI = cv2.resize(np.random.default_rng(5).normal(size=(60, 34)).astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC); YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)


def ground(S, t):
    sh, L = MAP[S['name']]; X, Y, z = camera(S, sh, t); P = lambda lo, la: (lambda q: (W / 2 + (float(q[0]) - X) * z, FY + (float(q[1]) - Y) * z))(sh(lo, la)); base = ([S['state']] + [p['to'] for p in S['paint'] if t >= p['t'] + p.get('dur', 2.4)])[-1]; im = view(L[base], X, Y, z)
    for p in S['paint']:   # colour spreading over the map like wet paint
        if p['t'] < t < p['t'] + p.get('dur', 2.4):
            r = io((t - p['t']) / p.get('dur', 2.4)); b = view(L[p['to']], X, Y, z); px, py = P(*p['from']); d = np.sqrt((XX - px) ** 2 + (YY - py) ** 2) + NOI * 38 + 14 * np.sin((XX * .8 + YY) * .09); m = np.clip((r * p.get('reach', 1500) - d) / 7 + .5, 0, 1); m = cv2.merge([(m * 255).astype(np.uint8)] * 3); im = cv2.add(cv2.multiply(im, 255 - m, scale=1 / 255), cv2.multiply(b, m, scale=1 / 255))
    return im, P


# ------------------------------------------------ things on the paper
CACHE = {}
RED, INK = (.84, .18, .15), (.10, .10, .12)
STY = dict(paper=((.93, .965, .975), INK), yellow=((.17, .71, .94), INK), black=((.13, .11, .11), (.95, .96, .96)), red=((.18, .20, .82), (.95, .96, .97)))


def things(it):
    k = it['id']
    if k in CACHE: return CACHE[k]
    y = it['type']
    if y == 'tiles':
        pal = {'dark': 1, 'yellow': 2}.get(it.get('style')); L = K.word(it['text'], it.get('size', 150), sum(map(ord, it['text'])) % 7, pal); w = 2 * max(abs(q[1]) + it.get('size', 150) * .45 for q in L); r = (L, min(1, 1010 / w))
    elif y == 'card': bg, ink = STY[it.get('style', 'paper')]; r = K.card(it['text'], it.get('size', 78), 'Anton' if it.get('style', 'paper') != 'paper' else 'IM FELL English', bg, ink)
    elif y == 'pic':
        K.TREATY[:] = it.get('words', ['Treaty', '']) if it['pic'] == 'treaty' else K.TREATY; K.BANK[0] = it.get('word', 'BANK'); K.COIN[0] = it.get('coin', '$'); r = K.cut(K.PICS[it['pic']]())
    else: r = None
    CACHE[k] = r; return r


def put(c, s, x, y, sc=1, rot=0, al=1):
    c.save(); c.translate(x, y); c.rotate(rot); c.scale(sc, sc); c.translate(-s.get_width() / 2, -s.get_height() / 2); c.set_source_surface(s); c.get_source().set_filter(C.FILTER_BILINEAR); c.paint_with_alpha(al) if al < 1 else c.paint(); c.restore()


def slap(c, s, t, a, b, x, y, sc=1, rot=0):
    """paper slapped onto the table at a, pulled away at b; 12 moves a second like stop motion"""
    if t < a or t > b + .22: return
    q = math.floor((t - a) * 12) / 12; k = out(q / .17); e = out((t - b) / .22) if t > b else 0
    put(c, s, x + e * 900 * (1 if x > 540 else -1), y, sc * (1.38 - .38 * k), rot + (1 - k) * .12 + .010 * math.sin(math.floor(t * 6) * 2.4 + x), min(1, .35 + k))


def marker(c, pts, p, w=13, col=RED):
    if p <= 0: return
    pts = np.array(pts, float); d = np.r_[0, np.cumsum(np.hypot(*np.diff(pts, axis=0).T))]; L = d[-1] * min(p, 1); c.new_path(); c.set_line_cap(C.LINE_CAP_ROUND); c.set_line_join(C.LINE_JOIN_ROUND); c.move_to(*pts[0])
    for q, s in zip(pts[1:], d[1:]):
        if s > L: break
        c.line_to(*q)
    c.line_to(np.interp(L, d, pts[:, 0]), np.interp(L, d, pts[:, 1])); c.set_source_rgba(*col, .92); c.set_line_width(w); c.stroke()


def draw(c, it, t, P):
    a, b, y = it['a'], it['b'], it['type']
    if t < a or t > b + .25: return
    x, v = P(*it['ll']) if it.get('ll') else (it.get('x', 540), it.get('y', 700)); x += it.get('dx', 0); v += it.get('dy', 0); th = things(it); q = math.floor(t * 12) / 12; m = it.get('move')
    if m == 'sail': x += 14 * (t - a) * it.get('dir', 1); v += 7 * math.sin(q * 3 + x * .01); rot = .03 * math.sin(q * 2.6)
    elif m == 'buzz': x += 26 * math.sin(q * 5); v += 22 * math.sin(q * 7.3); rot = .06 * math.sin(q * 6)
    elif m == 'shake': x += 9 * math.sin(q * 31); rot = .02 * math.sin(q * 27)
    else: rot = 0
    rot += it.get('rot', 0)
    if y == 'tiles':
        L, f = th; f *= it.get('s', 1); hw = max(abs(e[1]) for e in L) * f + 70; x = min(max(x, hw), W - hw) if hw < 540 else 540
        for i, (s, dx, dy, r) in enumerate(L): slap(c, s, t, a + i * it.get('step', min(.1, .55 / len(L))), b + i * .02, x + dx * f, v + dy * f, f, r)
    elif y in ('card', 'pic'):
        f = it.get('s', 1); hw = (th.get_width() - 100) * f / 2
        if y == 'card': x = min(max(x, hw + 24), W - hw - 24) if hw < 516 else 540; f = min(f, 1030 / (th.get_width() - 100))
        slap(c, th, t, a, b, x, v, f, rot)
        if y == 'pic' and it['pic'] == 'treaty' and it.get('sign') and t < b: marker(c, [(x + ((u - .5) * 320 - 83) * f, v + (322 + 47 * math.sin(u * 21) * (1 - u * .6) - u * 20) * f) for u in np.linspace(0, 1, 60)], (t - it['sign_t']) / .5, 9, (.10, .12, .35))
    elif y == 'pin':
        if t > b: return
        k = out((t - a) / .18); c.save(); c.translate(x, v - (1 - k) * 150); c.new_path(); c.set_source_rgba(0, 0, 0, .3); c.arc(8, 8, 17, 0, 7); c.fill(); c.set_source_rgb(.84, .16, .14); c.move_to(0, 0); c.line_to(-24, -62); c.arc(0, -74, 28, math.pi, 0); c.line_to(0, 0); c.fill(); c.set_source_rgb(.98, .96, .92); c.arc(0, -74, 11, 0, 7); c.fill(); c.restore()
    elif t > b: return
    elif y == 'ring': rx, ry = it.get('r', [160, 100]); marker(c, [(x + rx * (1 + .03 * k) * math.cos(-2 + k * 6.9), v + ry * (1 + .05 * k) * math.sin(-2 + k * 6.9)) for k in np.linspace(0, 1, 50)], (t - a) / .5)
    elif y == 'cross': w, h = it.get('r', [190, 90]); marker(c, [(x - w, v - h), (x + w, v + h)], (t - a) / .25, 20); marker(c, [(x + w, v - h), (x - w, v + h)], (t - a - .22) / .25, 20)
    elif y == 'line': marker(c, [P(*z) for z in it['pts']], (t - a) / it.get('dur', .7), it.get('w', 11), (.13, .42, .72) if it.get('blue') else RED)
    elif y == 'arrow':
        (x0, y0), (x1, y1) = [P(*z) for z in it['pts']]; p = (t - a) / it.get('dur', .7); nx, ny = -(y1 - y0), x1 - x0; bend = it.get('bend', .2); A = [(x0 + (x1 - x0) * k + nx * 4 * k * (1 - k) * bend, y0 + (y1 - y0) * k + ny * 4 * k * (1 - k) * bend) for k in np.linspace(0, 1, 30)]; marker(c, A, p / .75, 14)
        if p > .75: g = math.atan2(A[-1][1] - A[-4][1], A[-1][0] - A[-4][0]); [marker(c, [(x1, y1), (x1 + 52 * math.cos(g + h), y1 + 52 * math.sin(g + h))], (p - .75) * 4, 14) for h in (2.6, -2.6)]
    elif y == 'names':
        for j, (tx, lo, la) in enumerate(it['list']):
            k = a + j * .17
            if t > k: x, v = P(lo, la); c.new_path(); c.select_font_face('IM FELL English'); c.set_font_size(it.get('size', 70)); w = c.text_extents(tx)[4]; al = out((t - k) / .25); c.move_to(x - w / 2, v); c.text_path(tx); c.set_source_rgba(.97, .95, .88, .9 * al); c.set_line_width(13); c.set_line_join(C.LINE_JOIN_ROUND); c.stroke_preserve(); c.set_source_rgba(.10, .08, .08, al); c.fill(); marker(c, [(x - w / 2, v + 20), (x - w * .1, v + 14), (x + w / 2, v + 21)], (t - k - .1) / .25, 8)


CAP = {}


def groups(st):
    G = []
    for l in st.L:
        cur = []
        for w, s in l['tw']:
            cur.append((w, s))
            if w[-1] in '.,?!:' or len(' '.join(q for q, _ in cur)) > 15: G.append((cur, l['end'])); cur = []
        if cur: G.append((cur, l['end']))
    return G


def caption(c, G, t):
    g, e = G[0]
    for q in G:
        if t >= q[0][0][1] - .05: g, e = q
    if t > e + .5: return
    tx = ' '.join(w for w, _ in g); c.new_path(); c.select_font_face('Anton'); sz = 84; c.set_font_size(sz); w = c.text_extents(tx)[4]
    if w > 860: sz = int(sz * 860 / w); c.set_font_size(sz); w = c.text_extents(tx)[4]
    key = (int(w), tx); y = 1470
    if key not in CAP:
        r = np.random.default_rng(len(tx)); tw = int(w + 76); Q = 50; pm = np.zeros((130 + 2 * Q, tw + 2 * Q), np.uint8); cv2.fillPoly(pm, [np.int32([[Q + r.uniform(-7, 7), Q + u] for u in np.linspace(130, 0, 9)] + [[Q + tw + r.uniform(-7, 7), Q + u] for u in np.linspace(0, 130, 9)])], 255, cv2.LINE_AA); CAP[key] = K.pack(np.float32([.95, .975, .985]) + r.normal(size=pm.shape)[..., None] * .012, pm)
    put(c, CAP[key], 540, y); x = 540 - w / 2; c.select_font_face('Anton'); c.set_font_size(sz)
    for i, (q, s) in enumerate(g): on = t >= s - .03 and (i + 1 == len(g) or t < g[i + 1][1] - .03); c.move_to(x, y + sz * .36); c.set_source_rgb(*(RED if on else INK)); c.show_text(q); c.new_path(); x += c.text_extents(q + ' ')[4]


_r = np.random.default_rng(6); VG = cv2.merge([(np.clip(1.08 - .42 * (((XX - 540) / W) ** 2 * 1.5 + ((YY - 900) / H) ** 2 * 1.7), .6, 1) * 255).astype(np.uint8)] * 3); GN = [cv2.merge([cv2.resize(_r.integers(0, 10, (H // 2, W // 2), np.uint8), (W, H))] * 3) for _ in range(5)]
EDGE = 18 * np.sin(np.arange(H) * .021) + np.cumsum(_r.normal(size=H)) * .5; EDGE = EDGE - EDGE.mean() + _r.normal(size=H) * 2.2
sur = lambda im: C.ImageSurface.create_for_data(bytearray(cv2.cvtColor(im, cv2.COLOR_BGR2BGRA).tobytes()), C.FORMAT_ARGB32, W, H); arr = lambda s: np.frombuffer(s.get_data(), np.uint8).reshape(H, W, 4)[..., :3].copy()


def shot(S, t):
    im, P = ground(S, t); s = sur(im); c = C.Context(s); [draw(c, it, t, P) for it in S['items']]; return s


def frame(st, G, n):
    t = n / FPS; i = max(k for k, S in enumerate(st.sheets) if t >= S['t']); u = (t - st.sheets[i]['t']) / .34; s = shot(st.sheets[i], t)
    if i and u < 1:   # the next sheet of paper slides over
        a, b = arr(shot(st.sheets[i - 1], t)), arr(s); off = int((1 - out(u)) * (W + 60)); d = np.arange(W)[None, :] - np.clip(off + EDGE, -40, W + 40)[:, None]; bb = np.roll(b, off, 1) if off < W else a; sh = np.clip(1 - np.clip(-d, 0, 46) / 46, 0, 1)[..., None] * .5 * (d < 0)[..., None]; s = sur(np.where((d >= 0)[..., None], np.where(((d >= 0) & (d < 13))[..., None], 245, bb), a * (1 - sh)).astype(np.uint8))
    caption(C.Context(s), G, t); return cv2.add(cv2.multiply(arr(s), VG, scale=1 / 255), GN[(n // 2) % 5])


# ------------------------------------------------ sound
def sound(st, path, work):
    n = int(st.T * SR); v = np.zeros(n + SR * 3); fx = np.zeros_like(v); rng = np.random.default_rng(8); e = lambda d: np.arange(int(d * SR)) / SR
    def add(a, s, b=fx): i = int(a * SR); s = s[max(0, -i):]; i = max(0, i); s = s[:max(0, len(b) - i)]; b[i:i + len(s)] += s
    for l in st.L: add(l['off'], np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', l['mp3'], '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'], capture_output=True, check=True).stdout, np.float32), v)
    x = np.abs(v) > .01; v *= .135 / (np.sqrt((v[x] ** 2).mean()) + 1e-9) if x.any() else 1
    def hit(a, g=1): x = e(.16); add(a, g * (.30 * rng.normal(size=len(x)) * np.exp(-x * 60) + .45 * np.sin(2 * np.pi * (150 - 300 * x) * x) * np.exp(-x * 32)))
    def swish(a, d=.4, g=.12): x = e(d); add(a, g * 2.4 * np.convolve(rng.normal(size=len(x)), np.ones(9) / 9, 'same') * np.sin(np.pi * x / d) ** 2)
    def scr(a, d=.45): x = e(d); add(a, .07 * np.diff(rng.normal(size=len(x) + 1)) * (.5 + .5 * np.sin(2 * np.pi * 13 * x)) * np.sin(np.pi * x / d) ** .5)
    for S in st.sheets:
        if S['t'] > 0: swish(S['t'] - .05)
        for p in S['paint']: swish(p['t'], 2.2, .09)
        for it in S['items']:
            a, y = it['a'], it['type']
            if y == 'tiles': m = len(it['text'].replace(' ', '')); [hit(a + q * it.get('step', min(.1, .55 / m)) + .05, 1 if m < 5 else .55) for q in range(m)]
            elif y in ('card', 'pic', 'pin'): hit(a + .05)
            else: scr(a, 1.4 if y == 'names' else .5)
            p = it.get('pic')
            if p in ('coins', 'gold'):
                for q in range(5): x = e(.35); add(a + q * .07, .09 * (np.sin(2 * np.pi * (2900 + q * 330) * x) + np.sin(2 * np.pi * (4300 + q * 200) * x)) * np.exp(-x * 16))
            if p == 'fly': x = e(1.7); add(a, .05 * np.sin(2 * np.pi * (610 + 40 * np.sin(x * 9)) * x) * np.sin(np.pi * x / 1.7))
            if p == 'cannon' or it.get('boom'): x = e(1.3); z = np.convolve(rng.normal(size=len(x)), np.ones(40) / 40, 'same'); add(a + .05, (1.9 * z * np.exp(-x * 5) + .5 * np.sin(2 * np.pi * (70 - 25 * x) * x) * np.exp(-x * 4)))
            if it.get('sign'): scr(it['sign_t'], .55)
    v, fx = v[:n], fx[:n]
    try:
        import tunes
        mw = os.path.join(work, 'music.wav'); tunes.make(st.T, mw, drop=st.drop, quiet=st.quiet, hit=st.hit, pick=st.q.get('music'), start2=st.L[1]['t0'] if len(st.L) > 1 else None); w = wave.open(mw); m = np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, 2)[:n] / 32768.; m = np.r_[m, np.zeros((n - len(m), 2))]
    except Exception as ex: print('NO MUSIC:', str(ex)[:200], flush=True); m = np.zeros((n, 2))
    import voicefirst as VF   # 26 Dec (owner): the voice clearly over music and effects
    v = v * 1.15; a = v[:, None] + VF.under(v, fx * .42, SR, *VF.FX, win=.15)[:, None] + VF.under(v, m * .72, SR, *VF.MUSIC); k = int(.4 * SR); a[-k:] *= np.linspace(1, 0, k)[:, None]
    with wave.open(path, 'wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(a, -1, 1) * 32000).astype('<i2').tobytes())


def part(st, G, a, b, f):
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'fast', '-crf', '21', '-maxrate', '9M', '-bufsize', '18M', '-pix_fmt', 'yuv420p', '-threads', '1', f], stdin=subprocess.PIPE)
    for i in range(a, b): p.stdin.write(cv2.cvtColor(frame(st, G, i), cv2.COLOR_BGR2RGB).tobytes())
    p.stdin.close()
    if p.wait(): sys.exit(1)


def main():
    sp, dst = sys.argv[1:3]; q = json.load(open(sp)); work = os.path.join(os.path.dirname(os.path.abspath(dst)), 'work'); os.makedirs(work, exist_ok=True); st = Story(q, work)
    for i, b in enumerate(st.B):
        for S in st.sheets:
            for it in S['items']:
                if it.get('sign') and it['id'][0] == i: it['sign_t'] = st.when(i, it['sign']) - .1
    G = groups(st); print('length', round(st.T, 1), [round(l['t0'], 1) for l in st.L], flush=True); load_maps(st); [things(it) for S in st.sheets for it in S['items']]
    ts = [0, *[l['end'] - .05 for l in st.L], st.T - .5]; stills = '--stills' in sys.argv; k = sys.argv.index('--stills') if stills else 0
    if stills and len(sys.argv) > k + 1: ts = [float(x) for x in sys.argv[k + 1].split(',')]
    o = [cv2.resize(frame(st, G, min(st.N - 1, int(x * FPS))), (324, 576), interpolation=cv2.INTER_AREA) for x in ts]
    while len(o) % 7: o.append(np.zeros((576, 324, 3), np.uint8))
    cv2.imwrite(os.path.join(os.path.dirname(os.path.abspath(dst)), 'sheet.jpg'), np.vstack([np.hstack(o[i:i + 7]) for i in range(0, len(o), 7)]))
    if stills: return
    from multiprocessing import Process
    cv2.setNumThreads(1); n = max(1, os.cpu_count() or 1); cut = [st.N * i // n for i in range(n + 1)]; pr = [Process(target=part, args=(st, G, cut[i], cut[i + 1], os.path.join(work, f'p{i}.mp4'))) for i in range(n)]; [p.start() for p in pr]; wav = os.path.join(work, 'a.wav'); sound(st, wav, work); [p.join() for p in pr]
    if any(p.exitcode for p in pr): raise SystemExit('a part failed')
    open(os.path.join(work, 'l.txt'), 'w').write(''.join(f"file 'p{i}.mp4'\n" for i in range(n)))
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-i', os.path.join(work, 'l.txt'), '-i', wav, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11', '-ar', '48000', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', dst], check=True)
    d = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', dst], capture_output=True, text=True, check=True).stdout)
    if abs(d - st.T) > .6: raise SystemExit(f'bad length {d} (wanted {st.T})')
    json.dump({x: q[x] for x in ('id', 'title', 'description', 'tags')}, open(os.path.join(os.path.dirname(os.path.abspath(dst)), 'script.json'), 'w'), ensure_ascii=False, indent=1); print('done', dst, round(d, 2), 's', os.path.getsize(dst) // 1048576, 'MB')


if __name__ == '__main__': main()
