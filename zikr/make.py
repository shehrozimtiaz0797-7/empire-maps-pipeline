"""Zikr Minute: one film from one item of zikr/items/*.txt. python zikr/make.py ITEM OUT.mp4 [still t1 t2 ...]
Item: hook (3 texts) + hook_ur, intro [{ur,big,small}], source, recite [{ar,tr}], times, meaning [{ur,big,small,ar}], end {ur,a,b,c}, scenes [4 names]. Rules: zikr/README.md"""
import json, math, os, re, subprocess, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); W, H, FPS = 1080, 1920, 30
PLATES = os.environ.get('ZIKR_PLATES', 'plates'); FONT = os.environ.get('ZIKR_FONTS', 'fonts')
GOLD = (255, 214, 130); CREAM = (255, 244, 222); ARG = (255, 226, 150); DIM = (150, 122, 78)
GAIN = {'mihrab': .62, 'lamps': 1.05, 'desert': .80, 'arch-dawn': .85, 'palm': .92, 'sea': .85}
FF = {}
def fo(k, s):
    if (k, s) not in FF: FF[k, s] = ImageFont.truetype(os.path.join(FONT, {'ar': 'Amiri-Bold.ttf'}.get(k, 'Poppins-%s.ttf' % k)), s)
    return FF[k, s]
sm = lambda x: max(0, min(1, x)) ** 2 * (3 - 2 * max(0, min(1, x)))
vis = lambda t, a, b, i=.35, o=.3: sm((t - a) / i) * sm((b - t) / o)

def text(lines, glow=(255, 170, 60), g=.55, wide=960):
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for t, k, s, c, y in lines:
        if not t: continue
        kw = {'direction': 'rtl', 'language': 'ar'} if k == 'ar' else {}; f = fo(k, s)
        while d.textlength(t, font=f, **kw) > wide: s -= 2; f = fo(k, s)
        if k != 'ar' and 'ﷺ' in t:          # Poppins has no ﷺ (an empty box stood there, 31 Dec): this sign comes from the Arabic font
            q = [(x, fo('ar', int(s * 1.25)) if x == 'ﷺ' else f) for x in re.split('(ﷺ)', t) if x]; u = [d.textlength(x, font=z) for x, z in q]; x0 = W / 2 - sum(u) / 2
            for (x, z), v in zip(q, u): d.text((x0, y), x, font=z, fill=(*c, 255), anchor='lm'); x0 += v
            continue
        d.text((W / 2, y), t, font=f, fill=(*c, 255), anchor='mm', **kw)
    a = np.asarray(im).astype(np.float32) / 255; al = a[..., 3:]; sh = cv2.GaussianBlur(al, (0, 0), 14)
    gl = cv2.GaussianBlur(al, (0, 0), 26)[..., None] * np.array(glow, np.float32) / 255 * g
    ys = np.where(al.max((1, 2)) > 0)[0]; y0, y1 = max(0, ys[0] - 90), min(H, ys[-1] + 90)
    return y0, y1, a[y0:y1, :, :3], al[y0:y1], np.clip(sh.reshape(H, W, 1) * 1.5, 0, .85)[y0:y1], gl[y0:y1]

def pill(t, y, s=38):
    f = fo('Medium', s); w = ImageDraw.Draw(Image.new('L', (9, 9))).textlength(t, font=f); im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((W / 2 - w / 2 - 38, y - s * .95, W / 2 + w / 2 + 38, y + s * .95), s, fill=(14, 16, 40, 205), outline=(*GOLD, 255), width=3); d.text((W / 2, y), t, font=f, fill=(*CREAM, 255), anchor='mm')
    a = np.asarray(im).astype(np.float32) / 255; y0, y1 = int(y - 90), int(y + 90); return y0, y1, a[y0:y1, :, :3], a[y0:y1, :, 3:], a[y0:y1, :, 3:] * 0, a[y0:y1, :, 3:] * 0

def put(fr, L, o, dy=0):
    if o <= 0: return
    y0, y1, c, al, sh, gl = L; dy = int(dy); r = fr[y0 + dy:y1 + dy]; r *= 1 - sh * o; r += gl * o; r *= 1 - al * o; r += c * al * o

def plate(name):
    p = next(p for p in (os.path.join(PLATES, name + x) for x in ('.jpg', '.png')) if os.path.exists(p)); i = cv2.imread(p)[..., ::-1].astype(np.float32) / 255
    if i.shape[1] != W: i = cv2.resize(i, (W, H), interpolation=cv2.INTER_CUBIC).clip(0, 1)
    s = cv2.resize(np.clip(i - .62, 0, 1) * 1.6, (270, 480), interpolation=cv2.INTER_AREA); b = cv2.GaussianBlur(s, (0, 0), 7) * .55 + cv2.GaussianBlur(s, (0, 0), 24) * .7
    return ((i + cv2.resize(b, (W, H))) * GAIN.get(re.sub(r'_\d+$', '', name), 1)).astype(np.float16)

class Scene:
    N = {'scale': 40, 'sea': 24}
    def __init__(s, name): s.name = name; s.n = 16 if name.startswith('beads') else s.N.get(name, 1); s.f = {}
    def fr(s, i):
        if i not in s.f: s.f[i] = plate('%s_%03d' % (s.name, i))
        return s.f[i].astype(np.float32)
    def at(s, t, t0, moves, tilt):
        """picture at time t; t0 = start of the scene; moves = times at which a bead moves; tilt = time the scales tip"""
        k = t - t0; cy = .35
        if s.name == 'scale': i = max(0, min(39, (t - tilt) / 1.33 * 39)); im = s.fr(int(round(i))); z, cy = 1 + .008 * k, .5
        elif s.n == 16:
            f = 0
            for r in moves:
                if t >= r: f = sm((t - r) / .6) * 16
            im = s.fr(int(round(f)) % 16); z, cy = 1 + .004 * k, .2
        elif s.name == 'sea':
            u = (t * 9) % 46; u = 46 - u if u > 23 else u; i = int(u); w = u - i; im = s.fr(i) * (1 - w) + s.fr(min(23, i + 1)) * w; z = 1 + .01 * k
        else: im = s.fr(0); z = 1 + .014 * k
        M = np.float32([[z, 0, W * .5 * (1 - z)], [0, z, H * cy * (1 - z)]]); im = cv2.warpAffine(im, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        if s.name != 'scale': fl = 1 + .05 * math.sin(t * 11.3) * math.sin(t * 4.1) + .03 * math.sin(t * 23); im = im * np.array([fl, 1 + (fl - 1) * .7, 1], np.float32)
        return im

def items():
    """{name: item} from zikr/items/*.txt, in order"""
    import glob
    D = {}
    for f in sorted(glob.glob(os.path.join(HERE, 'items', '*.txt'))):
        for b in re.split(r'(?m)^# ', open(f, encoding='utf8').read())[1:]:
            n, _, b = b.partition('\n'); it = dict(intro=[], recite=[], meaning=[])
            for l in b.strip().split('\n'):
                k, _, v = l.partition(':'); k, v = k.strip(), v.strip(); p = [x.strip() for x in v.split('|')]; q = p + [''] * 4; small = '' if q[2] == '.' else q[2]
                if k == 'intro':
                    if 'tilt' in q[3]: it['tilt'] = len(it['intro'])
                    it['intro'].append(dict(ur=q[0], big=q[1], small=small, saw='saw' in q[3], swap='swap' in q[3]))
                elif k == 'recite': it['recite'].append(dict(ar=q[0], tr=q[1]))
                elif k == 'meaning': it['meaning'].append(dict(ur=q[0], big=q[1], small=small, ar=int(q[3]) - 1 if q[3] else None))
                elif k == 'hook': it[k] = p
                elif k == 'end': it[k] = dict(ur=q[0], a=q[1], b=q[2], c=q[3])
                elif k == 'scenes': it[k] = v.split()
                elif k == 'times': it[k] = int(v)
                elif k == 'tags': it[k] = [x.strip() for x in v.split(',')]
                elif k == 'verify': it[k] = [x.split() for x in v.split(';')]
                elif k == 'precut': it[k] = [(a, float(c), None if e == '-' else float(e)) for a, c, e in (x.split() for x in v.split(';'))]
                elif k: it[k] = v
            if n.strip() in D: raise RuntimeError('two items are called ' + n)
            D[n.strip()] = it
    return D

def lines(it):
    """every spoken line in order: (kind, index, text)"""
    return [('hook', 0, it['hook_ur'])] + [('intro', i, x['ur']) for i, x in enumerate(it['intro'])] + [('inv', 0, 'میرے ساتھ پڑھیے۔')] + [('ar', i, x['ar']) for i, x in enumerate(it['recite'])] + [('mean', i, x['ur']) for i, x in enumerate(it['meaning'])] + [('end', 0, it['end']['ur'])]

def rd(p, a=0, b=None):
    x = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-ac', '1', '-ar', '48000', '-f', 'f32le', '-'], capture_output=True, check=True).stdout, np.float32).astype(float)
    x = x[int(a * 48000):None if b is None else int(b * 48000)]; x = x * (.13 / np.sqrt((x[np.abs(x) > .01] ** 2).mean())); m = min(700, len(x) // 5); x[:240] *= np.linspace(0, 1, 240); x[-m:] *= np.linspace(1, 0, m); return x

def plan(it, wav):
    """wav: {(kind, i): samples} -> times"""
    D = {k: len(v) / 48000 for k, v in wav.items()}; P = dict(say=[]); t = .3; say = lambda k, t: P['say'].append((k, t))
    say(('hook', 0), t); P['hook'] = (-.4, t + D['hook', 0] + .35); t += D['hook', 0] + .5; P['cut'] = [t - .2]; P['intro'] = []
    for i in range(len(it['intro'])): say(('intro', i), t); e = t + D['intro', i]; P['intro'].append((t - .02, e + .24)); t = e + .27
    t += .15; P['cut'].append(t - .1); say(('inv', 0), t + .1); P['inv'] = (t - .05, t + D['inv', 0] + .45); t += D['inv', 0] + .65
    R = it['recite']; T = it.get('times', 3); P['round'] = []; P['seg'] = []; P['wait'] = []; P['moves'] = []
    for r in range(T):
        P['round'].append(t); last = r == T - 1
        for i in range(len(R)):
            say(('ar', i), t); e = t + D['ar', i]; P['seg'].append((r, i, t, e))
            if T > 1 and i == 0 or T == 1: P['moves'].append(t)
            if T == 1: w = min(2.2, D['ar', i] * .62 + .25); P['wait'].append((e + .1, e + w)); t = e + w + .15
            else: t = e + .42
        if T > 1: w = 1.35 if not last else 1.2; P['wait'].append((t - .3, t - .3 + w)); t += w - .1
    P['rec'] = (P['round'][0] - .3, t); P['cut'].append(t - .1); t += .2; P['mean'] = []
    for i in range(len(it['meaning'])): say(('mean', i), t); e = t + D['mean', i]; P['mean'].append((t - .05, e + .28)); t = e + .35
    t += .2; say(('end', 0), t); P['end'] = t; P['T'] = round(t + D['end', 0] + 1.5, 2); return P

def sound(P, wav, out):
    import wave
    n = int(P['T'] * 48000); dry = np.zeros(n)
    for k, t in P['say']: x = wav[k]; a = int(t * 48000); x = x[:n - a]; dry[a:a + len(x)] += x
    w = dry.copy()
    for d, g in ((.043, .16), (.081, .12), (.127, .09), (.191, .06), (.283, .04)): k = int(d * 48000); w[k:] += dry[:-k] * g
    r = np.random.default_rng(5); t = np.arange(n) / 48000; wind = np.convolve(r.standard_normal(n), np.hanning(400) / 200, 'same') * (.6 + .4 * np.sin(t * .5) * np.sin(t * .23 + 1)); w += wind * .006 / wind.std()
    w += np.sin(2 * np.pi * 4150 * t) * np.clip(np.sin(2 * np.pi * 27 * t), 0, 1) * (np.sin(2 * np.pi * .72 * t) > .55) * .0022
    for q in P['moves']:
        m = 2600; c = sum(np.sin(2 * np.pi * f * np.arange(m) / 48000) * np.exp(-np.arange(m) / d) * g for f, d, g in ((2300, 260, .5), (3700, 150, .3), (1250, 420, .35))) * .10; a = int((q + .42) * 48000); w[a:a + m] += c
    f = np.ones(n); f[-20000:] = np.linspace(1, 0, 20000)
    with wave.open(out, 'wb') as o: o.setnchannels(1); o.setsampwidth(2); o.setframerate(48000); o.writeframes((np.clip(w * f, -1, 1) * 32767).astype('<i2').tobytes())

class Film:
    def __init__(s, it, P):
        s.it, s.P = it, P; sc = it['scenes']; pool = {n: Scene(n) for n in sc}; s.sc = [pool[n] for n in sc]; a, b, c = (it['hook'] + ['', ''])[:3]
        h = 45 if sc[0].startswith('arch') else 0; s.hook = text([(a, 'Bold', 104, CREAM, 1080 + h), (b, 'Bold', 176, GOLD, 1235 + h), (c, 'Medium', 52, CREAM, 1380 + h)]); s.cap = []; h = 95 if sc[3].startswith('arch') else 0; top = 200 if sc[1] == 'scale' else 1000 + 95 * sc[1].startswith('arch')
        for x in it['intro']:
            L = [(x['big'], 'Bold', 100, GOLD, top + 6), (x.get('small', ''), 'Medium', 64, CREAM, top + 108)] if not x.get('swap') else [(x.get('small', ''), 'Medium', 66, CREAM, top), (x['big'], 'Bold', 104, GOLD, top + 104)]
            if x.get('saw'): L.append(('ﷺ', 'ar', 96, GOLD, top + 198))
            s.cap.append(text(L))
        s.src = pill(it['source'], 1790 if sc[1].startswith('arch') else 1690); s.inv = text([('Mere saath parhiye', 'Bold', 84, GOLD, 1050)]); s.now = pill('Ab aap parhiye', 1700, 44)
        s.num = [text([('%d/%d' % (i + 1, it.get('times', 3)), 'Bold', 92, GOLD, 1580)]) for i in range(it.get('times', 3))]; s.seg = []
        n = len(it['recite'])
        for i, x in enumerate(it['recite']):
            alone = n == 1 or (n % 2 and i == n - 1); y = 1120 if alone else (980, 1290)[i % 2]; z = 138 if alone else 128
            s.seg.append((text([(x['ar'], 'ar', z, DIM, y)], g=0), text([(x['ar'], 'ar', z, ARG, y)], g=1.), text([(x['tr'], 'Medium', 54, CREAM, y + 146)], g=0)))
        s.mean = [text([(it['recite'][x['ar']]['ar'] if x.get('ar') is not None else '', 'ar', 88, ARG, 985 + h), (x['big'], 'Bold', 86, GOLD, 1125 + h), (x.get('small', ''), 'Medium', 64, CREAM, 1222 + h)]) for x in it['meaning']]
        e = it['end']; s.end = text([(e['a'], 'Bold', 92, CREAM, 975 + h), (e['b'], 'Medium', 60, CREAM, 1078 + h), (e['c'], 'Bold', 116, GOLD, 1190 + h)])
        g = np.random.default_rng(3); s.dust = [(g.uniform(0, W), g.uniform(0, H), g.uniform(1.5, 4.5), g.uniform(10, 34), g.uniform(0, 6.3)) for _ in range(46)]
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); s.vig = (1 - .42 * np.clip(((xx / W - .5) ** 2 * 1.5 + (yy / H - .5) ** 2 * 1.1) * 1.8, 0, 1))[..., None]
        s.tilt = P['intro'][min(it.get('tilt', len(it['intro']) - 1), len(P['intro']) - 1)][0]
    def bg(s, k, t): return s.sc[k].at(t, ([0] + s.P['cut'])[k], s.P['moves'], s.tilt) * s.vig
    def frame(s, t):
        P = s.P; cut = P['cut']; k = sum(t >= c for c in cut); fr = s.bg(k, t)
        if k and t - cut[k - 1] < .4: x = sm((t - cut[k - 1]) / .4); fr = s.bg(k - 1, t) * (1 - x) + fr * x
        fr = fr.astype(np.float32).copy()
        for x, y, r, v, p in s.dust: yp = (y - v * t) % H; xp = (x + 16 * math.sin(t * .7 + p)) % W; cv2.circle(fr, (int(xp * 8), int(yp * 8)), int(r * 8), tuple(float(c) for c in fr[int(yp) % H, int(xp) % W] + np.array([1, .72, .36]) * (.20 + .16 * math.sin(t * 1.7 + p))), -1, cv2.LINE_AA, 3)
        if t < P['hook'][1]: put(fr, s.hook, vis(t, *P['hook']))
        for (a, b), L in zip(P['intro'], s.cap): put(fr, L, vis(t, a, b, .3, .22), 18 * (1 - sm((t - a) / .35)))
        put(fr, s.src, vis(t, P['intro'][0][0] + .5, cut[1])); put(fr, s.inv, vis(t, *P['inv']))
        o = vis(t, *P['rec'])
        if o > 0:
            now = [q for q in P['seg'] if t >= q[2] - .12]; r, i = (now[-1][0], now[-1][1]) if now else (0, 0); n = len(s.seg); pg = i // 2; many = n > 2
            pin = 1.
            if many and now: st = next(q[2] for q in P['seg'] if q[0] == r and q[1] // 2 == pg); pin = sm((t - st + .12) / .3)
            for j in range(pg * 2, min(n, pg * 2 + 2)):
                L = s.seg[j]; put(fr, L[0], o * pin); put(fr, L[2], o * pin); q = next((q for q in P['seg'] if q[0] == r and q[1] == j), None)
                if q and now: hold = q[3] + (.5 if s.it.get('times', 3) > 1 and j < n - 1 else .3); hold = max(hold, P['seg'][[x[:2] for x in P['seg']].index((r, min(n - 1, pg * 2 + 1)))][3] + .3) if s.it.get('times', 3) > 1 else hold; put(fr, L[1], o * pin * sm((t - q[2] + .05) / .2) * sm((hold + .3 - t) / .35))
            if now and s.it.get('times', 3) > 1: u = t - P['round'][r]; put(fr, s.num[r], o * sm(u / .2), -14 * math.sin(max(0, min(1, u / .3)) * math.pi))
            for a, b in P['wait']: put(fr, s.now, o * vis(t, a, b + .15, .2, .2))
        for (a, b), L, x in zip(P['mean'], s.mean, s.it['meaning']):
            o = vis(t, a, b, .3, .25)
            if o > 0 and x.get('ar') is not None and s.it['scenes'][3].startswith('arch'): fr[960:1200] *= 1 - .88 * o * np.minimum(1, np.minimum(np.arange(240), np.arange(240)[::-1]) / 45.)[:, None, None].astype(np.float32)          # 31 Dec: the lit windows of the city stood behind the vowel marks (film 008)
            put(fr, L, o)
        put(fr, s.end, vis(t, P['end'], 999), 16 * (1 - sm((t - P['end']) / .35)))
        return (np.clip(fr * (.25 + .75 * sm((P['T'] - t) / .35)), 0, 1) ** .94 * 255).astype(np.uint8)

def film(it, wav, out, stills=None):
    P = plan(it, wav); print('length', P['T'], 's')
    if P['T'] > 80: raise RuntimeError('too long: %.1f s' % P['T'])
    F = Film(it, P)
    if stills is not None:
        ts = stills or [.9] + [(a + b) / 2 for a, b in P['intro']] + [P['seg'][0][2] + .5, P['seg'][-1][3] - .2, P['wait'][0][0] + .5] + [(a + b) / 2 for a, b in P['mean']] + [P['T'] - 1]; s = Image.new('RGB', (270 * len(ts), 480))
        for i, t in enumerate(ts): s.paste(Image.fromarray(F.frame(t)).resize((270, 480)), (i * 270, 0))
        s.save(out, quality=90); return P
    sound(P, wav, 'mix.wav'); r = subprocess.run(['ffmpeg', '-hide_banner', '-i', 'mix.wav', '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr; I = float(re.findall(r'I:\s+(-[\d.]+) LUFS', r)[-1])
    p = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', '30', '-i', '-', '-i', 'mix.wav', '-af', 'volume=%.2fdB,alimiter=limit=0.82:level=0' % (-13.6 - I), '-ar', '48000', '-c:v', 'libx264', '-crf', '19', '-preset', 'medium', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', '-t', str(P['T']), out], stdin=subprocess.PIPE)
    for i in range(int(P['T'] * FPS)): p.stdin.write(F.frame(i / FPS).tobytes())
    p.stdin.close()
    if p.wait(): raise RuntimeError('ffmpeg failed')
    return P

if __name__ == '__main__':
    it = items()[sys.argv[1]]; V = os.environ.get('ZIKR_VOICE', 'voice'); K = [k[:2] for k in lines(it)]
    if it.get('precut'): wav = {k: rd(os.path.join(V, f), a, b) for k, (f, a, b) in zip(K, it['precut'])}
    else: wav = {k: rd(os.path.join(V, 'l%d.wav' % i)) for i, k in enumerate(K)}
    film(it, wav, sys.argv[2], [float(x) for x in sys.argv[4:]] if len(sys.argv) > 3 else None)
