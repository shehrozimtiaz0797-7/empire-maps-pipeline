"""Zikr Minute: the second, strict listening. The finished film is heard again against the Arabic it should contain: every letter and every vowel mark.
A trap is hidden among the texts (a line that is NOT in the film as written). An examiner that does not notice the trap is not believed.
python zikr/examine.py [items]    -> films of state.json (RESULT lines); exit 1 when a film has a mistake
In daily.py: arabic(film, item) before every upload. No clear yes, no upload."""
import base64, json, os, re, subprocess, sys, time, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
MODELS = ('gemini-3.8-flash', 'gemini-3.5-flash')
ASK = """You are a strict examiner of Arabic recitation. This is religious content: a missed mistake is far worse than a false alarm. The audio is a short Urdu film; a speaker recites the Arabic lines below (some of them several times) between Urdu sentences.
For every numbered Arabic text decide whether it is recited in the audio EXACTLY as written: every word, every letter, every vowel (fatha, kasra, damma, shadda, long vowels), nothing missing, nothing added.
Allowed: stopping without the last vowel at the end of a line, a normal accent, normal assimilation, a small pause.
Not allowed: a wrong, missing or extra word, letter or vowel in any of the repetitions, a cut word.
One or more of the texts may differ on purpose from what is really recited; say so when it is the case. Do not complete or correct from memory: write down what you really hear.
Texts:
%s
Answer only JSON: [{"n": 1, "heard": "what is really recited, with all vowel marks", "exact": true, "problem": ""}]"""

def trap(lines):
    """the longest line with one word taken out, or one word added when it is short"""
    t = max(lines, key=len); w = t.split()
    return ' '.join(w[:-2] + w[-1:]) if len(w) > 2 else t + ' الْكَرِيمُ'

def sound(film):
    return subprocess.run(['ffmpeg', '-v', 'error', '-i', film, '-vn', '-ac', '1', '-ar', '24000', '-b:a', '96k', '-f', 'mp3', '-'], capture_output=True, check=True).stdout

def ask(model, key, mp3, texts):
    body = json.dumps({'contents': [{'parts': [{'text': ASK % '\n'.join('%d. %s' % (i + 1, t) for i, t in enumerate(texts))}, {'inlineData': {'mimeType': 'audio/mp3', 'data': base64.b64encode(mp3).decode()}}]}], 'generationConfig': {'responseMimeType': 'application/json', 'temperature': 0}}).encode()
    d = json.load(urllib.request.urlopen(urllib.request.Request('https://generativelanguage.googleapis.com/v1beta/models/%s:generateContent' % model, body, {'Content-Type': 'application/json', 'x-goog-api-key': key}), timeout=150))
    r = json.loads(re.search(r'\[.*\]', ''.join(p.get('text', '') for p in d['candidates'][0]['content']['parts']), re.S).group(0))
    if len(r) != len(texts): raise ValueError('%d answers for %d texts' % (len(r), len(texts)))
    return r

def arabic(film, it, rounds=4):
    """-> (True, votes) good, (False, votes) a mistake was heard, (None, votes) nobody reliable could listen"""
    L = [x['ar'] for x in it['recite']]; T = L + [trap(L)]; mp3 = sound(film); votes = []; keys = [k for k in (os.environ.get('GEMINI_API_KEY'), os.environ.get('GEMINI_API_KEY_2')) if k]
    for n in range(rounds):
        for m in MODELS:
            for key in keys:
                try: r = ask(m, key, mp3, T)
                except Exception as e: print('examiner', m, type(e).__name__, getattr(e, 'code', ''), flush=True); continue
                if r[-1].get('exact') is not False: print('examiner', m, 'did not notice the trap: not counted', flush=True); break
                bad = [(i + 1, x.get('heard'), x.get('problem')) for i, x in enumerate(r[:-1]) if x.get('exact') is not True]
                votes.append((m, not bad, bad)); print('EXAM', m, 'exact' if not bad else bad, flush=True); break
            ok = sum(v[1] for v in votes); no = len(votes) - ok
            if ok >= 2 and ok > no: return True, votes
            if no >= 2 and no >= ok: return False, votes
        time.sleep(30 * (n + 1))
    if not votes: return None, votes
    return (True if no == 0 else False), votes

if __name__ == '__main__':
    import make
    S = json.load(open('zikr/state.json'))['slots']; D = make.items(); wrong = 0; only = sys.argv[1:]
    for slot, r in sorted(S.items()):
        if only and r['item'] not in only or not r.get('url'): continue
        try:
            open('film.mp4', 'wb').write(urllib.request.urlopen(r['url'], timeout=120).read()); g, v = arabic('film.mp4', D[r['item']])
            print('RESULT', slot, r['item'], r['id'], r['voice'], {True: 'GOOD', False: 'MISTAKE?', None: 'nobody listened'}[g], [x[2] for x in v if not x[1]], '(%d listened)' % len(v), flush=True); wrong += g is False
        except Exception as e: print('RESULT', slot, r['item'], 'not checked', type(e).__name__, e, flush=True)
    sys.exit(1 if wrong else 0)
