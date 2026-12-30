"""Zikr Minute: the voice of one film. Gemini voice (Charon) in one request, every line cut out, then Gemini listens to every line: the Arabic must have every letter, the Urdu must be the right line.
Not good after 3 tries: Edge voices (Arabic Hamed, Urdu Asad), checked the same way. No checked Arabic, no film: RuntimeError."""
import base64, difflib, json, os, re, subprocess, sys, time, urllib.error, urllib.request
sys.path.insert(0, 'src'); import gvoice
import numpy as np
PAD = 'شکریہ، اللہ حافظ۔'          # spoken last and thrown away: it protects the end of the real last line

def bare(t):
    """letters only: no vowel marks, Urdu and Arabic forms of a letter alike"""
    t = re.sub('[\u0610-\u061a\u064b-\u065f\u0670\u06d6-\u06ed\u0640]', '', t.replace('ﷺ', 'صلی اللہ علیہ وسلم').replace('ﷲ', 'الله').replace('اٰ', 'ا'))
    for a, b in (('أإآٱٲٳ', 'ا'), ('یىئ', 'ي'), ('کڪ', 'ك'), ('ہھۃةۀه', 'ه'), ('ؤ', 'و'), ('ے', 'ي'), ('ں', 'ن')):
        for c in a: t = t.replace(c, b)
    return re.sub('[^\u0621-\u06ff]', '', re.sub('[۔،؟؛ء]', '', t))
like = lambda a, b: difflib.SequenceMatcher(None, bare(a), bare(b), autojunk=False).ratio()

def hear(files):
    """-> list of {text, ok, note} or None when no listener answers"""
    parts = [{'text': 'You get %d short audio clips, in order. For each clip write exactly what is spoken: Arabic in Arabic script as really pronounced (do not correct mistakes, do not complete a known prayer), Urdu in Urdu script. For Arabic clips also judge strictly like a tajweed teacher whether a letter or vowel is wrong in a way that changes a word (fatha/kasra/damma, missing or extra letter, wrong letter such as z for ظ); a light accent is fine. Ignore Arabic pronunciation inside Urdu sentences. Also say whether a clip has a cut word or a stray sound at its start or end. Answer only JSON: [{"n": 1, "text": "...", "ok": true, "note": ""}]' % len(files)}]
    for i, f in enumerate(files): parts += [{'text': 'Clip %d:' % (i + 1)}, {'inlineData': {'mimeType': 'audio/wav', 'data': base64.b64encode(open(f, 'rb').read()).decode()}}]
    body = json.dumps({'contents': [{'parts': parts}], 'generationConfig': {'responseMimeType': 'application/json', 'temperature': 0}}).encode()
    for n in range(4):
        for key in [k for k in (os.environ.get('GEMINI_API_KEY'), os.environ.get('GEMINI_API_KEY_2')) if k]:
            for m in ('gemini-3.8-flash', 'gemini-3.5-flash'):
                try:
                    d = json.load(urllib.request.urlopen(urllib.request.Request('https://generativelanguage.googleapis.com/v1beta/models/%s:generateContent' % m, body, {'Content-Type': 'application/json', 'x-goog-api-key': key}), timeout=120))
                    r = json.loads(re.search(r'\[.*\]', ''.join(p.get('text', '') for p in d['candidates'][0]['content']['parts']), re.S).group(0))
                    if len(r) == len(files): print('listener', m, flush=True); return r
                    print('listener', m, 'gave', len(r), 'of', len(files))
                except Exception as e: print('listener', m, type(e).__name__, getattr(e, 'code', ''), flush=True)
        time.sleep(25 * (n + 1))
    return None

def cut(x, texts, arabic):
    keep = [bare(t) + (' ' * int(len(bare(t)) * .8) if a else '') for t, a in zip(texts, arabic)]; return gvoice.cut(x, keep)[0]

def save(x, a, b, p):
    y = x[int(max(0, a - .04) * gvoice.SR):int((b + .10) * gvoice.SR)].copy(); f = min(len(y) // 4, 240); y[:f] *= np.linspace(0, 1, f); y[-f:] *= np.linspace(1, 0, f)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(gvoice.SR), '-ac', '1', '-i', '-', '-af', 'highpass=f=70,equalizer=f=120:t=q:w=1:g=2,equalizer=f=3000:t=q:w=1.2:g=2', '-ar', '48000', p], input=y.astype('<f4').tobytes(), check=True)

def edge(t, ar, p):
    subprocess.run(['edge-tts', '--voice', 'ar-SA-HamedNeural' if ar else 'ur-PK-AsadNeural', '--rate', '-22%' if ar else '-10%', '--pitch', '-6Hz', '--text', t, '--write-media', p + '.mp3'], check=True, timeout=90)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', p + '.mp3', '-af', 'silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse,apad=pad_dur=0.1', '-ar', '48000', '-ac', '1', p], check=True)

def judge(L, files):
    """-> (bad line numbers, heard) ; None = nobody listened"""
    r = hear(files)
    if r is None: return None, None
    bad = []
    for i, ((k, _, t), h) in enumerate(zip(L, r)):
        q = like(t, h.get('text', '')); good = q >= .93 and h.get('ok') is not False if k == 'ar' else q >= .72 and abs(len(bare(t)) - len(bare(h.get('text', '')))) <= max(5, .3 * len(bare(t)))
        print('HEARD', i, k, 'good' if good else 'BAD', round(q, 2), h.get('text', ''), '|', h.get('note', ''), flush=True)
        if not good: bad.append(i)
    return bad, r

def speak(L, out, voice='Charon', urgent=False):
    """L = make.lines(item) -> writes out/l0.wav ... and returns the name of the voice"""
    os.makedirs(out, exist_ok=True); T = [t if t[-1] in '.!?۔؟' else t + '۔' for _, _, t in L]; A = [k == 'ar' for k, _, _ in L]; P = [os.path.join(out, 'l%d.wav' % i) for i in range(len(L))]; have = {}
    for n in range(3):
        todo = [i for i in range(len(L)) if i not in have]; tx = [T[i] for i in todo] + [PAD]
        try:
            x = gvoice._ask('\n\n...\n\n'.join(tx), voice); seg = cut(x, tx, [A[i] for i in todo] + [False])
        except RuntimeError as e:
            print('voice try', n + 1, e, flush=True)
            if 'HTTP 4' in str(e): break
            continue
        for i, (a, b) in zip(todo, seg): save(x, a, b, P[i])
        bad, r = judge([L[i] for i in todo], [P[i] for i in todo])
        if bad is None: raise RuntimeError('nobody could listen to the voice')
        for j, i in enumerate(todo):
            if j not in bad: have[i] = 1
        if len(have) == len(L): print('voice Gemini', voice, 'ok', flush=True); return 'Gemini'
        # one or two wrong lines: only those are spoken again
    print('voice: Edge for the whole film', flush=True)
    for t, a, p in zip(T, A, P): edge(t, a, p)
    bad, r = judge(L, P)
    if bad is None and not urgent: raise RuntimeError('nobody could listen to the voice')
    if bad and any(A[i] for i in bad): raise RuntimeError('the Arabic is not right in any voice')
    return 'Edge'
