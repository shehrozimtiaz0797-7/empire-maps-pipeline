"""Voice (free Edge voice), timeline, caption breaks and soundtrack for the ENGRAVING Shorts. No keys needed."""
import asyncio, json, os, re, subprocess
import numpy as np
SR = 48000
VOICE = os.environ.get('ENGRAVE_VOICE', 'en-US-ChristopherNeural')

async def _tts(text, voice, rate):
    import edge_tts
    c = edge_tts.Communicate(text, voice, rate=rate, boundary='WordBoundary'); a = b''; w = []
    async for ch in c.stream():
        if ch['type'] == 'audio': a += ch['data']
        elif ch['type'] == 'WordBoundary': w.append([ch['text'], ch['offset'] / 1e7, ch['duration'] / 1e7])
    if not a or not w: raise RuntimeError('empty voice')
    return a, w

def fake(text):
    w = []; t = .1
    for x in text.split(): d = .12 + .045 * len(x); w.append([x.strip('.,?!:;'), t, d]); t += d + .03 + (.3 if x[-1] in '.,:?' else 0)
    p = '/tmp/fake.mp3'; subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', 'anullsrc=r=24000:cl=mono', '-t', str(t), p], check=True)
    return open(p, 'rb').read(), w

def speak(lines, out, voice=None, rate='+6%'):
    """-> [{text, words, mp3 path}]"""
    r = []
    if os.environ.get('GEMINI_API_KEY') and not os.environ.get('FAKE_TTS') and os.environ.get('GVOICE') != 'off':   # 30 Dec 2026 (owner OK): Gemini voice, Edge only if it fails
        try:
            import sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src')); import gvoice
            return gvoice.speak(lines, out, os.environ.get('GVOICE_NAME') or 'Charon', 1.06)
        except Exception as e: print('Gemini voice not used:', str(e)[:200])
    for i, t in enumerate(lines):
        for k in range(4):
            try: a, w = fake(t) if os.environ.get('FAKE_TTS') else asyncio.run(_tts(t, voice or VOICE, rate)); break
            except Exception as e:
                print('voice retry', k, e)
                if k == 3: raise
                import time; time.sleep(4 * (k + 1))
        p = os.path.join(out, f'l{i}.mp3'); open(p, 'wb').write(a); r.append(dict(text=t, words=w, mp3=p))
    return r

def tokens(line):
    """caption words with the spoken times (Edge sometimes joins or splits words)"""
    norm = lambda s: re.sub(r'[^\w]', '', s, flags=re.U).lower()
    ws = line['words']; stream = [(norm(w), t, d) for w, t, d in ws]
    chars = ''.join(s[0] for s in stream); pos = []
    for s, t, d in stream:
        for k in range(len(s)): pos.append((t + d * k / len(s), t + d * (k + 1) / len(s)))
    out = []; i = 0
    for tok in line['text'].split():
        n = len(norm(tok)); a = pos[min(i, len(pos) - 1)][0]; b = pos[min(max(i + n - 1, i), len(pos) - 1)][1]; i += n
        out.append(dict(s=tok, t=a, e=b + .06))
    return out

def slips(toks, mx=27):
    """short caption slips: break at punctuation first, then into even pieces"""
    groups = [[]]
    for t in toks:
        groups[-1].append(t)
        if re.search(r'[.,:;?!]$', t['s']) and not re.match(r'^\d+,$', t['s']): groups.append([])
    groups = [g for g in groups if g]; ln = lambda g: len(' '.join(x['s'] for x in g)); out = []
    for g in groups:
        if out and len(out[-1]) <= 2 and ln(out[-1] + g) <= mx and not out[-1][-1]['s'].endswith('.'): out[-1] += g; continue
        n = max(1, -(-ln(g) // 34))
        k = 0
        for j in range(n):
            tgt = ln(g) * (j + 1) / n; e = k + 1
            while e < len(g) and (j == n - 1 or ln(g[:e]) < tgt - 2): e += 1
            if g[k:e]: out.append(g[k:e])
            k = e
    res = []
    for c in out:
        rows = [c]
        if ln(c) > 21 and len(c) > 1:
            i = min(range(1, len(c)), key=lambda i: abs(ln(c[:i]) - ln(c[i:]))); rows = [c[:i], c[i:]]
        res.append(dict(t=c[0]['t'], rows=rows))
    return res

def soundtrack(tl, voice, ev, path):
    from scipy.signal import butter, sosfilt, lfilter, fftconvolve
    D = tl['DUR']; N = int(D * SR); rng = np.random.default_rng(5)
    def bp(x, a, b): return sosfilt(butter(2, [a, b], 'band', fs=SR, output='sos'), x)
    def lp(x, f): return sosfilt(butter(2, f, fs=SR, output='sos'), x)
    def add(buf, s, t, g=1, pan=0):
        i = int(t * SR)
        if i < 0: s = s[-i:]; i = 0
        n = min(len(s), N - i)
        if n > 0: buf[i:i+n, 0] += s[:n] * g * np.sqrt((1 - pan) / 2) * 1.414; buf[i:i+n, 1] += s[:n] * g * np.sqrt((1 + pan) / 2) * 1.414
    ex = lambda n, t: np.exp(-np.arange(n) / SR / t); noise = lambda n: rng.normal(size=n)
    def pluck(m, d, br=.5):
        f = 440 * 2 ** ((m - 69) / 12); p = int(SR / f); n = int(d * SR); e = np.zeros(n); b = rng.uniform(-1, 1, p); e[:p] = np.convolve(b, np.ones(3) / 3, 'same') * (1 - br) + b * br
        a = np.zeros(p + 2); a[0] = 1; a[p] = a[p+1] = -.4985; return lfilter([1], a, e) * np.minimum(1, np.arange(n)[::-1] / (.05 * SR)) * .5
    def cello(m, d):
        f = 440 * 2 ** ((m - 69) / 12); n = int(d * SR); t = np.arange(n) / SR; ph = 2 * np.pi * np.cumsum(f * (1 + .004 * np.sin(2 * np.pi * 5.1 * t) * np.minimum(1, t / .6))) / SR
        return sum(np.sin(k * ph + k) * a for k, a in ((1, 1), (2, .55), (3, .4), (4, .22), (5, .13), (6, .08), (7, .05))) * np.minimum(1, t / .25) * np.minimum(1, t[::-1] / .35) * .16
    mus = np.zeros((N, 2)); fx = np.zeros((N, 2))
    def boom(t, g=1): n = int(1.6 * SR); x = np.arange(n) / SR; add(fx, np.sin(2 * np.pi * (46 * x + 3 * (1 - np.exp(-x * 18)))) * ex(n, .33) + lp(noise(n), 180) * ex(n, .09) * 1.6, t, .75 * g)
    def scratch(t, d, g=1): n = int(d * SR); x = np.arange(n) / SR; add(fx, bp(noise(n), 2600, 7500) * (.55 + .45 * np.sign(np.sin(2 * np.pi * (31 * x + 2 * np.sin(9 * x))))) * np.minimum(1, x / .03) * np.minimum(1, x[::-1] / .04), t, .24 * g, -.15)
    def swish(t, d=.9, g=1): n = int(d * SR); x = np.arange(n) / n; add(fx, bp(noise(n), 300, 1700) * np.sin(np.pi * x) ** 1.5 * (.7 + .3 * np.sin(40 * x)), t, .3 * g, .2)
    def tick(t, g=1): n = int(.04 * SR); add(fx, bp(noise(n), 1800, 5200) * ex(n, .006), t, .5 * g, rng.uniform(-.3, .3))
    def paper(t, d=.5): n = int(d * SR); x = np.arange(n) / n; add(fx, bp(noise(n) * (rng.random(n) > .6), 900, 6500) * np.sin(np.pi * x ** .6), t, .4)
    def bell(t, m, g=1): n = int(3 * SR); x = np.arange(n) / SR; f = 440 * 2 ** ((m - 69) / 12); add(fx, sum(np.sin(2 * np.pi * f * r * x) * a * np.exp(-x / dd) for r, a, dd in ((.5, .4, 1.6), (1, 1, 1.2), (1.2, .4, .8), (2, .5, .6), (2.76, .3, .4), (5.4, .12, .15))), t, .16 * g)
    quiet = []; tense = 1e9; major = 1e9
    for k, t, d in ev:
        if k == 'erase':
            for i in range(11): m = int(d / 11 * SR); x = np.arange(m) / m; add(fx, bp(noise(m), 500, 2400) * np.sin(np.pi * x) ** .7, t + i * d / 11, .42, .4 if i % 2 else -.4)
            boom(t, .7)
        elif k == 'cut': scratch(t, d, 1.25)
        elif k == 'hit': boom(t, d); swish(t + .05); scratch(t + .15, .6, .6)
        elif k == 'sheet':
            paper(t); [tick(t + .95 + i * .06, .45) for i in range(22)]; boom(t + 2.4, .65)
        elif k == 'paper': paper(t, .55)
        elif k == 'label': [tick(t + i * .08, .8) for i in range(6)]
        elif k == 'spin': [tick(t + d * i / (10 * d), .16 + .025 * i / d) for i in range(int(10 * d))]
        elif k == 'note': scratch(t, .5, .5)
        elif k == 'quiet': quiet.append((t, t + d))
        elif k == 'tense': tense = t
        elif k == 'major': major = t; [bell(t + i * .02, m, 1.2) for i, m in enumerate((62, 69, 74))]; bell(t + 1.9, 74, .8)
    b = 60 / 96 / 2; t = tl.get('music', 0); i = 0
    mn = [(50, 57, 62, 65), (46, 53, 58, 62), (48, 55, 60, 64), (45, 52, 57, 61)]; mj = [(50, 57, 62, 66), (55, 59, 62, 67), (57, 61, 64, 69), (50, 57, 62, 66)]
    while t < D - 1.6:
        if any(a <= t < z for a, z in quiet):
            if i % 5 == 0: add(mus, cello([62, 65, 69, 67, 66][(i // 5) % 5], 1.7), t, .45)
            t += b; i += 1; continue
        c = (mj if t >= major - .05 else mn)[(i // 8) % 4]; p = [0, 2, 1, 3, 2, 3, 1, 2][i % 8]
        add(mus, pluck(c[p] + 12, 1.1), t, .38 * (1.15 if i % 8 == 0 else 1), -.3 if i % 2 else .3)
        if i % 8 == 0: add(mus, pluck(c[0], 2.2, .3), t, .5); add(mus, cello(c[0], 8 * b + .2), t, .5 if t > 9 else .3)
        if t >= tense and t < major:
            if i % 2 == 0: m = int(.12 * SR); add(mus, lp(noise(m), 260) * ex(m, .03), t, .7)
            if i % 8 == 4: add(mus, cello(c[3], 4 * b + .1), t, .28, .3)
        t += b; i += 1
    for q in (50, 57, 62, 66 if major < 1e8 else 65, 74): add(mus, pluck(q, 1.9), D - 1.55, .45)
    try:   # 26 Dec (owner): a different tune in every video, music/tunes.py; the plucked strings above are only the fallback
        import sys, tempfile, wave as _w; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'music')); import tunes
        big = [t for k, t, d in ev if k == 'hit' and d >= 1 and .35 * D < t < .75 * D]; f = os.path.join(tempfile.mkdtemp(), 'm.wav'); tunes.make(D, f, drop=tense if .3 * D < tense < .75 * D else (big[0] if big else None), quiet=quiet, hit=D - 1.55, start2=tl.get('music') or None)
        x = np.frombuffer(_w.open(f).readframes(10 ** 9), np.int16).reshape(-1, 2)[:N] / 32768.; mus = np.r_[x, np.zeros((N - len(x), 2))]
    except Exception as e: print('old music:', str(e)[:200])
    ir = bp(noise(int(.9 * SR)) * ex(int(.9 * SR), .22), 250, 5000)
    for x, g in ((mus, .05), (fx, .03)):
        for c in (0, 1): x[:, c] += fftconvolve(x[:, c], ir)[:N] * g
    vo = np.zeros(N)
    for l, v in zip(tl['lines'], voice):
        y = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', v['mp3'], '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout, np.float32)
        k = int(l['off'] * SR); y = y[max(0, -k):]; k = max(0, k); m = min(len(y), N - k); vo[k:k+m] += y[:m]
    rms = lambda x: np.sqrt((x ** 2).mean()) + 1e-9
    vo = sosfilt(butter(2, 85, 'high', fs=SR, output='sos'), vo); env = np.maximum(lp(np.abs(vo), 18), 1e-4); vo *= np.where(env > .07, (env / .07) ** -.45, 1); vo /= np.abs(vo).max() + 1e-9
    act = np.clip(lp(np.abs(vo), 5) / .05, 0, 1); loud = vo[np.abs(vo) > .01]; vo *= .14 / rms(loud) if len(loud) else 1
    import sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'music')); import voicefirst as VF   # 26 Dec (owner): the voice clearly over music and effects
    mix = vo[:, None] + VF.under(vo, mus * .062 / rms(mus), SR, *VF.MUSIC) + VF.under(vo, fx * .05 / rms(fx), SR, *VF.FX, win=.15)
    f = int(.25 * SR); mix[-f:] *= np.linspace(1, 0, f)[:, None]; mix = np.tanh(mix * 1.1); mix = mix / np.abs(mix).max() * .89
    import wave
    with wave.open(path, 'wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix * 32767).astype('<i2').tobytes())
