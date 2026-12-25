"""Empire Comedy: map scenes (historical-basemaps) + stickman skits in front of the map -> one vertical Short.

  python comedy/make.py comedy/queue/<id>.json output/comedy/final.mp4 [--still SEG T out.png]

Spec (see comedy/README.md): map {year, bbox, empires[]}, cities {name: [lon, lat]}, segments [roads | march | skit].
Owner approved the test on 17 Dec 2026 ("hn ok"): 3 a week in the 22:50 MY slot (public 05:00 MY).
"""
import json, math, os, subprocess, sys, urllib.request, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'engine'))
import draw, sfx  # noqa: E402
import render  # noqa: E402
import voice  # noqa: E402

W, H, FPS, RATE = 1080, 1920, 30, 44100
FONT = render.FONT
SEA, LAND, INK = (24, 52, 82), (226, 214, 178), (20, 16, 14)


def F(s):
    return ImageFont.truetype(FONT, int(s))


def hexc(c):
    c = c.lstrip('#')
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


def ease(x):
    x = min(1, max(0, x))
    return 1 - (1 - x) ** 3


# ------------------------------------------------------------------ map
class Map:
    def __init__(self, spec, cities, w=2400, h=1500):
        self.s, self.cities = spec, cities
        self.lon0, self.lon1, self.lat0, self.lat1 = spec['bbox']
        self.w, self.h = w, h
        self.base = self.labels(self.render())

    def proj(self, lon, lat, w=None, h=None):
        w, h = w or self.w, h or self.h
        m = lambda la: math.log(math.tan(math.pi / 4 + math.radians(max(-85, min(85, la))) / 2))
        y0, y1 = m(self.lat0), m(self.lat1)
        return (lon - self.lon0) / (self.lon1 - self.lon0) * w, (y1 - m(lat)) / (y1 - y0) * h

    def geo(self):
        y = self.s['year']
        path = os.path.join(HERE, '..', 'data', f'hb_world_{y}.geojson')
        if not os.path.exists(path):
            os.makedirs(os.path.dirname(path), exist_ok=True)
            url = f'https://raw.githubusercontent.com/aourednik/historical-basemaps/master/geojson/world_{y}.geojson'
            for k in range(6):   # 26 Dec: retry + second source (a 503 cost a Short in a test)
                try:
                    raw = urllib.request.urlopen(url if k % 2 == 0 else url.replace('raw.githubusercontent.com/aourednik/historical-basemaps/master', 'cdn.jsdelivr.net/gh/aourednik/historical-basemaps@master'), timeout=60).read()
                    json.loads(raw); break
                except Exception:
                    if k == 5: raise
                    __import__('time').sleep(3 * (k + 1))
            with open(path, 'wb') as f: f.write(raw)
        return json.load(open(path))['features']

    def render(self):
        S, w, h = 2, self.w, self.h
        cols = {e['name']: hexc(e['color']) for e in self.s['empires']}
        im = Image.new('RGB', (w * S, h * S), SEA)
        d = ImageDraw.Draw(im)
        names = set()
        for f in self.geo():
            name = f['properties'].get('NAME')
            names.add(name)
            g = f['geometry']
            polys = [g['coordinates']] if g['type'] == 'Polygon' else g['coordinates'] if g['type'] == 'MultiPolygon' else []
            for p in polys:
                pts = [self.proj(x, y, w * S, h * S) for x, y in p[0]]
                if len(pts) > 2:
                    d.polygon(pts, fill=cols.get(name, LAND), outline=(40, 34, 28), width=3)
        miss = [n for n in cols if n not in names]
        if miss:
            raise SystemExit(f'Not in historical-basemaps world_{self.s["year"]}: {miss}')
        im = im.resize((w, h), Image.LANCZOS)
        v = Image.new('L', (w, h), 0)
        ImageDraw.Draw(v).rectangle((0, 0, w, h), outline=255, width=int(w * 0.03))
        v = v.filter(ImageFilter.GaussianBlur(w * 0.03))
        return Image.composite(Image.new('RGB', (w, h), (10, 20, 34)), im, v.point(lambda a: a * 0.55))

    def labels(self, im):
        d = ImageDraw.Draw(im)
        for e in self.s['empires']:
            if not e.get('label'):
                continue
            x, y = self.proj(*e['at'])
            d.text((x, y), e['label'], font=F(58), fill=(255, 245, 235), anchor='mm', stroke_width=6, stroke_fill=INK)
            if e.get('sub'):
                d.text((x, y + 52), e['sub'], font=F(30), fill=(255, 245, 235), anchor='mm', stroke_width=3, stroke_fill=INK)
        return im

    def dot(self, d, name, r, col=(255, 255, 255), fs=34):
        x, y = self.proj(*self.cities[name])
        d.ellipse((x - r, y - r, x + r, y + r), fill=col, outline=INK, width=max(2, r // 3))
        d.text((x, y - r * 2.1), name.upper(), font=F(fs), fill=(255, 255, 255), anchor='mb', stroke_width=4, stroke_fill=INK)


def backdrop():
    fr = Image.new('RGB', (W, H))
    g = ImageDraw.Draw(fr)
    for i in range(H // 8):
        g.rectangle((0, i * 8, W, i * 8 + 8), fill=draw.mix('#16263d', '#0a111d', i / (H / 8)))
    return fr


def band(M, img, focus, z):
    cw, ch = M.w / z, M.h / z
    cx = min(max(focus[0], cw / 2), M.w - cw / 2)
    cy = min(max(focus[1], ch / 2), M.h - ch / 2)
    return img.resize((W, int(W * M.h / M.w)), Image.BILINEAR, box=(cx - cw / 2, cy - ch / 2, cx + cw / 2, cy + ch / 2))


def headline(fd, seg, t, handle):
    a = ease(t / 0.35)
    if seg.get('top'):
        fd.text((W / 2, 255), seg['top'], font=F(60), fill=(255, 214, 120), anchor='mm', stroke_width=6, stroke_fill=(10, 10, 14))
    parts = seg['title'] if isinstance(seg['title'], list) else [[seg['title'], seg.get('title_color', '#eb463c')]]
    sizes = [112 if len(p[0].strip()) > 3 or p[0].strip().isupper() else 64 for p in parts]
    total = sum(fd.textlength(p[0], font=F(s)) for p, s in zip(parts, sizes))
    k = min(1.0, 980 / max(1, total))
    x, y = (W - total * k) / 2, 395 - 30 * (1 - a)
    for (txt, col), s in zip(parts, sizes):
        fo = F(s * k)
        fd.text((x, y), txt, font=fo, fill=hexc(col), anchor='lm', stroke_width=9, stroke_fill=(10, 10, 14))
        x += fd.textlength(txt, font=fo)
    if handle:
        fd.text((44, H * 0.115), handle, font=F(32), fill=(255, 255, 255), anchor='lm', stroke_width=3, stroke_fill=(0, 0, 0))


def stamp(fd, lines, t, t0):
    if t < t0:
        return
    s = ease((t - t0) / 0.18)
    a, b = lines
    k = min(1.0, 980 / max(fd.textlength(a, font=F(110)), fd.textlength(b, font=F(110))))
    sz = 110 * k * (1.6 - 0.6 * s)
    fd.text((W / 2, 1420), a, font=F(sz), fill=(255, 255, 255), anchor='mm', stroke_width=10, stroke_fill=(10, 10, 14))
    fd.text((W / 2, 1420 + sz * 1.08), b, font=F(sz), fill=(255, 214, 120), anchor='mm', stroke_width=10, stroke_fill=(10, 10, 14))


def bez(a, b, k=0.18, n=40):
    c = ((a[0] + b[0]) / 2 - (b[1] - a[1]) * k, (a[1] + b[1]) / 2 + (b[0] - a[0]) * k)
    return [((1 - t) ** 2 * a[0] + 2 * (1 - t) * t * c[0] + t * t * b[0], (1 - t) ** 2 * a[1] + 2 * (1 - t) * t * c[1] + t * t * b[1])
            for t in np.linspace(0, 1, n)]


class Roads:
    """Lines from many cities to one city, then a stamp."""
    def __init__(self, M, seg, handle):
        self.M, self.seg, self.handle = M, seg, handle
        self.dur = seg.get('dur', 3.8)
        to = M.proj(*M.cities[seg['to']])
        self.to = to
        self.paths, self.t0 = {}, {}
        for i, c in enumerate(seg['from']):
            self.paths[c] = (bez(M.proj(*M.cities[c]), to), (255, 196, 60))
            self.t0[c] = 0.45 + i * 1.6 / max(1, len(seg['from']))
        if seg.get('extra'):
            c = seg['extra']['city']
            self.paths[c] = (bez(M.proj(*M.cities[c]), to), hexc(seg['extra'].get('color', '#78beff')))
            self.t0[c] = 2.25
        self.ts = seg.get('stamp_at', 2.95)
        f = seg.get('focus') or [(to[0] + M.w / 2) / 2, (to[1] + M.h / 2) / 2]
        self.focus = M.proj(*f) if seg.get('focus') else f

    def frame(self, t):
        M = self.M
        m = M.base.copy()
        d = ImageDraw.Draw(m)
        for c, (pts, col) in self.paths.items():
            p = ease((t - self.t0[c]) / 0.45)
            if p > 0:
                seg = pts[:max(2, int(len(pts) * p))]
                d.line(seg, fill=INK, width=15, joint='curve')
                d.line(seg, fill=col, width=9, joint='curve')
                M.dot(d, c, 12, fs=30)
        M.dot(d, self.seg['to'], 20 + int(6 * math.sin(t * 9)), col=(255, 196, 60), fs=40)
        z = 1.0 + 0.12 * ease(t / self.dur)
        fx = M.w / 2 + (self.focus[0] - M.w / 2) * ease(t / self.dur)
        fy = M.h / 2 + (self.focus[1] - M.h / 2) * ease(t / self.dur)
        fr = backdrop()
        fr.paste(band(M, m, (fx, fy), z), (0, 560))
        fd = ImageDraw.Draw(fr)
        headline(fd, self.seg, t, self.handle)
        stamp(fd, self.seg['stamp'], t, self.ts)
        return fr

    def audio(self):
        a = Track(self.dur)
        a.put('whoosh', 0, 0.5)
        for c in self.paths:
            a.put('tick', self.t0[c] + 0.4, 0.45)
        a.put('boom', self.ts, 0.8)
        return a.mix


class March:
    """One arrow along a path of [lon, lat] points, then a stamp."""
    def __init__(self, M, seg, handle):
        self.M, self.seg, self.handle = M, seg, handle
        self.dur = seg.get('dur', 4.4)
        pts = [M.proj(lo, la) for lo, la in seg['path']]
        self.fine = []
        for a, b in zip(pts, pts[1:]):
            for k in np.linspace(0, 1, 12, endpoint=False):
                self.fine.append((a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k))
        self.fine.append(pts[-1])
        self.col = hexc(seg.get('color', '#eb3c32'))
        self.ts = seg.get('stamp_at', 2.45)
        self.focus = M.proj(*seg['focus'])

    def frame(self, t):
        M = self.M
        m = M.base.copy()
        d = ImageDraw.Draw(m)
        p = ease((t - 0.5) / 1.8)
        if p > 0:
            seg = self.fine[:max(2, int(len(self.fine) * p))]
            d.line(seg, fill=INK, width=26, joint='curve')
            d.line(seg, fill=self.col, width=16, joint='curve')
            (x0, y0), (x1, y1) = seg[-2], seg[-1]
            ang = math.atan2(y1 - y0, x1 - x0)
            L = 46
            d.polygon([(x1 + math.cos(ang) * 10, y1 + math.sin(ang) * 10),
                       (x1 - L * math.cos(ang - 0.5), y1 - L * math.sin(ang - 0.5)),
                       (x1 - L * math.cos(ang + 0.5), y1 - L * math.sin(ang + 0.5))], fill=self.col, outline=INK, width=5)
        if self.seg.get('from_city'):
            M.dot(d, self.seg['from_city'], 14, fs=36)
        hit = t > self.ts - 0.15
        M.dot(d, self.seg['to_city'], 18 + (int(8 * abs(math.sin(t * 8))) if hit else 0),
              col=(255, 214, 120) if hit else (255, 255, 255), fs=40)
        z = self.seg.get('zoom', 2.0) + 0.35 * ease(t / self.dur)
        fr = backdrop()
        fr.paste(band(M, m, self.focus, z), (0, 560))
        fd = ImageDraw.Draw(fr)
        headline(fd, self.seg, t, self.handle)
        stamp(fd, self.seg['stamp'], t, self.ts)
        return fr

    def audio(self):
        a = Track(self.dur)
        a.put('whoosh', 0, 0.5)
        for k in range(6):
            a.put('tick', 0.6 + k * 0.3, 0.5)
        a.put('boom', self.ts, 0.85)
        return a.mix


class Track:
    def __init__(self, dur):
        self.n = int(dur * RATE)
        self.mix = np.zeros(self.n, np.float32)

    def put(self, name, t, v):
        sig = sfx.get(name)
        i = int(t * RATE)
        j = min(self.n, i + len(sig))
        if j > i:
            self.mix[i:j] += sig[:j - i] * v


def encode(out, frame_fn, pcm, dur):
    wav = out + '.wav'
    with wave.open(wav, 'wb') as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(RATE)
        wf.writeframes((np.clip(pcm, -1, 1) * 32767).astype(np.int16).tobytes())
    ff = subprocess.Popen([voice.ffmpeg_bin(), '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}',
                           '-r', str(FPS), '-i', '-', '-i', wav, '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20',
                           '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '160k', '-ar', '44100', '-ac', '1', '-shortest', out],
                          stdin=subprocess.PIPE)
    for i in range(int(dur * FPS)):
        ff.stdin.write(frame_fn(i / FPS).tobytes())
    ff.stdin.close()
    if ff.wait():
        raise SystemExit('ffmpeg failed')
    os.remove(wav)


# ------------------------------------------------------------------ skit scene: the map on a war-room wall
WALL = {}


def bg_warroom(pen, props):
    for i in range(14):
        pen.rect(-600, -400 + i * 110, W + 600, -290 + i * 110, draw.mix('#1d2c44', '#0e1726', i / 13))
    m = WALL['img']
    x0, y0, x1 = 30, 210, 1050
    y1 = y0 + (x1 - x0) * m.height / m.width
    pen.rect(x0 - 26, y0 - 26, x1 + 26, y1 + 26, '#6b4a2b', draw.INK, 8)
    (sx0, sy0), (sx1, sy1) = pen.p(x0, y0), pen.p(x1, y1)
    if sx1 - sx0 > 0 and sy1 - sy0 > 0:
        pen.img.paste(m.resize((int(sx1 - sx0), int(sy1 - sy0)), Image.BILINEAR), (int(sx0), int(sy0)))
    pen.rect(x0, y0, x1, y1, None, draw.INK, 6)
    pen.rect(-600, draw.FLOOR - 400, W + 600, H + 800, '#5a3d27')
    for k in range(8):
        pen.line([(-600, draw.FLOOR - 400 + k * 120), (W + 600, draw.FLOOR - 400 + k * 120)], 4, '#4a3120')
    pen.rect(-600, draw.FLOOR - 410, W + 600, draw.FLOOR - 392, '#2a1c12')


draw.SCENES['warroom'] = bg_warroom


def skit_clip(sk_spec, out, workdir, last, handle):
    sk_spec = dict(sk_spec)
    sk_spec.setdefault('scene', 'warroom')
    sk_spec['voice'] = sk_spec.get('voice', 'free')
    if handle:
        sk_spec['handle'] = handle
    sk_spec['endcard'] = bool(last)
    if not last:
        sk_spec.setdefault('tail', 0.5)
    p = os.path.join(workdir, os.path.basename(out) + '.json')
    json.dump(sk_spec, open(p, 'w'))
    argv = sys.argv
    sys.argv = ['render.py', p, '--out', out]
    try:
        render.main()
    finally:
        sys.argv = argv


def build(spec_path, out, still=None):
    spec = json.load(open(spec_path))
    M = Map(spec['map'], spec['cities'])
    WALL['img'] = M.base
    handle = spec.get('handle') or None   # owner 17 Dec: no @handle watermark or handle end card
    work = os.path.join(os.path.dirname(os.path.abspath(out)), 'parts')
    os.makedirs(work, exist_ok=True)
    segs = spec['segments']
    last_skit = max(i for i, s in enumerate(segs) if s['type'] == 'skit')
    clips = []
    for i, seg in enumerate(segs):
        c = os.path.join(work, f'{i:02d}.mp4')
        if seg['type'] in ('roads', 'march'):
            obj = (Roads if seg['type'] == 'roads' else March)(M, seg, handle)
            if still and still[0] == i:
                obj.frame(still[1]).save(still[2]); return
            if not still:
                encode(c, obj.frame, obj.audio(), obj.dur)
        elif seg['type'] == 'skit':
            if still and still[0] == i:
                sk = dict(seg['skit'], scene='warroom', handle=handle, voice='none')
                p = os.path.join(work, 'still.json'); json.dump(sk, open(p, 'w'))
                sys.argv = ['render.py', p, '--still', str(still[1]), '--out', still[2]]; render.main(); return
            if not still:
                skit_clip(seg['skit'], c, work, i == last_skit, handle)
        clips.append(c)
    if still:
        return
    ins, fl = [], []
    for k, c in enumerate(clips):
        ins += ['-i', c]
        fl.append(f'[{k}:a]aresample=44100,aformat=channel_layouts=mono[a{k}]')
    cat = ''.join(f'[{k}:v][a{k}]' for k in range(len(clips)))
    fl = ';'.join(fl) + f';{cat}concat=n={len(clips)}:v=1:a=1[v][a]'
    subprocess.run([voice.ffmpeg_bin(), '-v', 'error', '-y', *ins, '-filter_complex', fl, '-map', '[v]', '-map', '[a]',
                    '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '160k',
                    '-movflags', '+faststart', out], check=True)
    print('Done:', out)


if __name__ == '__main__':
    a = sys.argv[1:]
    if len(a) >= 2 and a[1] == '--still':
        build(a[0], '/tmp/x.mp4', (int(a[2]), float(a[3]), a[4]))
    else:
        build(a[0], a[1])
