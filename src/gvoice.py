"""Gemini voice for the Python formats (game, collage, engraving). 30 Dec 2026, owner OK: the same kind of voice as the map Shorts instead of the free Edge voice.
One request for all lines of a film (the free limit counts requests); the lines are cut apart at the pauses. Errors are raised: the caller then uses the old voice, so no slot is lost."""
import base64, json, os, subprocess, time, urllib.error, urllib.request
import numpy as np
SR = 24000; STEP = 240          # 10 ms

def _ask(text, voice):
    model = os.environ.get('GEMINI_TTS_MODEL', 'gemini-3.8-flash-tts'); last = None
    body = json.dumps({'contents': [{'role': 'user', 'parts': [{'text': text}]}], 'generationConfig': {'responseModalities': ['AUDIO'], 'speechConfig': {'voiceConfig': {'prebuiltVoiceConfig': {'voiceName': voice}}}}}).encode()
    for key in [k for k in (os.environ.get('GEMINI_API_KEY'), os.environ.get('GEMINI_API_KEY_2')) if k]:
        for n in range(3):
            try:
                q = urllib.request.Request('https://generativelanguage.googleapis.com/v1beta/models/%s:generateContent' % model, body, {'Content-Type': 'application/json', 'x-goog-api-key': key})
                d = json.load(urllib.request.urlopen(q, timeout=180))
                for p in d['candidates'][0]['content']['parts']:
                    if p.get('inlineData', {}).get('data'): return np.frombuffer(base64.b64decode(p['inlineData']['data']), '<i2').astype(np.float32) / 32768
                raise RuntimeError('no audio')
            except urllib.error.HTTPError as e:
                last = 'HTTP %d' % e.code
                if e.code in (400, 403, 404, 429): break
            except Exception as e: last = type(e).__name__
            time.sleep(12 * (n + 1))
    raise RuntimeError('Gemini voice: %s' % last)

def cut(x, texts):
    """-> [(start, end)] in seconds for every line, and the loudness map"""
    n = len(x) // STEP; e = np.sqrt((x[:n * STEP].reshape(n, STEP) ** 2).mean(1)); on = e > max(.004, .06 * np.percentile(e, 95)); ix = np.where(on)[0]; a0, a1 = ix[0], ix[-1] + 1
    gaps = []; i = a0
    while i < a1:
        if on[i]: i += 1; continue
        j = i
        while j < a1 and not on[j]: j += 1
        if j - i >= 14: gaps.append((i, j))
        i = j
    N = len(texts)
    if N == 1: return [(a0 / 100, a1 / 100)], on
    if len(gaps) < N - 1: raise RuntimeError('only %d pauses for %d lines' % (len(gaps), N))
    act = np.cumsum(on); tot = act[a1 - 1]; ch = np.array([len(t) + 3 for t in texts], float); want = np.cumsum(ch)[:-1] / ch.sum()
    # the best N-1 pauses in order: long ones, near the place where the length of the lines expects them
    G = len(gaps); S = np.array([[2.2 * min((b - a) / 100, 1.) - 1.1 * N * abs(act[a] / tot - w) for (a, b) in gaps] for w in want]); D = np.full((N - 1, G), -1e9); B = np.zeros((N - 1, G), int); D[0] = S[0]
    for k in range(1, N - 1):
        best = -1e9; bi = 0
        for g in range(k, G):
            if D[k - 1][g - 1] > best: best = D[k - 1][g - 1]; bi = g - 1
            D[k][g] = best + S[k][g]; B[k][g] = bi
    g = int(D[-1].argmax()); pick = [g]
    for k in range(N - 2, 0, -1): g = B[k][g]; pick.append(g)
    pick = [gaps[g] for g in pick[::-1]]; seg = list(zip([a0] + [b for a, b in pick], [a for a, b in pick] + [a1]))
    r = np.array([c / max(1, on[a:b].sum()) for c, (a, b) in zip(ch, seg)]); m = np.median(r)
    if (r > 2.3 * m).any() or (r < m / 2.6).any(): raise RuntimeError('lines not found at the pauses: %s' % (r / m).round(2).tolist())
    return [(a / 100, b / 100) for a, b in seg], on

def speak(texts, out, voice='Charon', pace=1.05):
    """-> [{text, words: [[word, start, length]], mp3: file}] like engraving/common.speak"""
    said = '\n\n...\n\n'.join(t if t[-1] in '.!?' else t + '.' for t in texts); err = None
    for k in range(2):
        try: x = _ask(said, voice); seg, on = cut(x, texts); break
        except RuntimeError as e:
            err = e; print('gemini voice', k + 1, e, flush=True)
            if 'HTTP' in str(e): raise
    else: raise err
    res = []
    for i, (t, (a, b)) in enumerate(zip(texts, seg)):
        a = max(0, a - .04); b = min(len(x) / SR, b + .10); y = x[int(a * SR):int(b * SR)].copy(); f = min(len(y) // 4, 240); y[:f] *= np.linspace(0, 1, f); y[-f:] *= np.linspace(1, 0, f)
        p = os.path.join(out, 'l%d.wav' % i)
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-af', 'atempo=%.3f,highpass=f=70,equalizer=f=120:t=q:w=1:g=2,equalizer=f=3000:t=q:w=1.2:g=2' % pace, '-ar', '48000', p], input=y.astype('<f4').tobytes(), check=True)
        # words: shared out over the time in which something is spoken
        o = on[int(a * 100):int(b * 100) + 1]; c = np.r_[0, np.cumsum(o)]; W = t.split(); w = np.array([len(z.strip('.,?!:;')) + 1.6 for z in W], float); q = np.r_[0, np.cumsum(w)] / w.sum() * c[-1]
        at = lambda v, side: float(np.searchsorted(c, v, side)) / 100
        ws = []
        for z, u, v in zip(W, q[:-1], q[1:]): s0 = max(0., at(u, 'right') - .01); s1 = max(s0 + .05, at(v, 'left')); ws.append([z.strip('.,?!:;'), s0 / pace, (s1 - s0) / pace])
        res.append(dict(text=t, words=ws, mp3=p))
    print('gemini voice', voice, 'ok:', len(res), 'lines,', round(sum((b - a) for a, b in seg) / pace, 1), 's', flush=True)
    return res
