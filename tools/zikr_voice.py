"""Voice test for a new zikr channel (30 Dec 2026): one Gemini request, lines cut apart, then Gemini listens and writes down what it hears (to check the Arabic)."""
import base64, json, os, sys, urllib.request
sys.path.insert(0, 'src'); import gvoice
L = ["آپ نے پڑھا؟", "کمنٹ میں سبحان اللہ لکھیے۔", "شکریہ، اللہ حافظ۔"]  # the last line only protects the end of the one before it
S = 'https://raw.githubusercontent.com/%s/3a7a8286fedd62cbd430ac59dd9151b335e12e52/l%d.wav'
os.makedirs('zv', exist_ok=True); r = gvoice.speak(L, 'zv', os.environ.get('V', 'Charon'), 1.0)
json.dump([dict(text=x['text'], words=x['words']) for x in r], open('zv/v.json', 'w'), ensure_ascii=False)
for i in (100, 101, 0, 2, 6, 7):
    a = base64.b64encode(open('zv/l%d.wav' % (i - 100), 'rb').read() if i > 99 else urllib.request.urlopen(S % (os.environ['GITHUB_REPOSITORY'], i), timeout=40).read()).decode()
    body = json.dumps({'contents': [{'parts': [{'text': 'Listen carefully. Write exactly what is spoken, Arabic with all vowel marks as actually pronounced (do not correct mistakes), Urdu in Urdu script. Then, on a new line in English: is every Arabic letter and vowel pronounced correctly (yes/no, what is wrong), and does it sound natural?'}, {'inlineData': {'mimeType': 'audio/wav', 'data': a}}]}]}).encode()
    for m in ('gemini-3.8-flash', 'gemini-3.5-flash'):
        try:
            d = json.load(urllib.request.urlopen(urllib.request.Request('https://generativelanguage.googleapis.com/v1beta/models/%s:generateContent' % m, body, {'Content-Type': 'application/json', 'x-goog-api-key': os.environ['GEMINI_API_KEY']}), timeout=90))
            print('HEARD', i, m, ' '.join(p.get('text', '') for p in d['candidates'][0]['content']['parts']).replace('\n', ' | ')); break
        except Exception as e: print('listen', i, m, type(e).__name__, getattr(e, 'code', ''))
