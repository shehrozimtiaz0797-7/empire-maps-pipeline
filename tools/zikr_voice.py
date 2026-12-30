"""Voice test for a new zikr channel (30 Dec 2026): one Gemini request, lines cut apart, then Gemini listens and writes down what it hears (to check the Arabic)."""
import base64, json, os, sys, urllib.request
sys.path.insert(0, 'src'); import gvoice
L = ["صرف تیس سیکنڈ کے لیے رک جائیے۔",
     "نبی کریم صلی اللہ علیہ وسلم نے فرمایا، دو کلمے زبان پر بہت ہلکے ہیں، مگر ترازو میں بہت بھاری، اور رحمٰن کو بہت پیارے ہیں۔",
     "میرے ساتھ پڑھیے۔",
     "سُبْحَانَ اللّٰهِ وَبِحَمْدِهِ، سُبْحَانَ اللّٰهِ الْعَظِيْمْ۔", "سُبْحَانَ اللّٰهِ وَبِحَمْدِهِ، سُبْحَانَ اللّٰهِ الْعَظِيْمْ۔", "سُبْحَانَ اللّٰهِ وَبِحَمْدِهِ، سُبْحَانَ اللّٰهِ الْعَظِيْمْ۔",
     "اللہ پاک ہے، اپنی تعریف کے ساتھ۔ اللہ پاک ہے، بڑی عظمت والا۔",
     "آپ نے پڑھا؟ کمنٹ میں سبحان اللہ لکھیے۔"]
os.makedirs('zv', exist_ok=True); r = gvoice.speak(L, 'zv', os.environ.get('V', 'Charon'), 1.0)
json.dump([dict(text=x['text'], words=x['words']) for x in r], open('zv/v.json', 'w'), ensure_ascii=False)
for i in range(8):
    if i not in (1, 3, 4, 5, 6): continue
    a = base64.b64encode(open('zv/l%d.wav' % i, 'rb').read()).decode()
    body = json.dumps({'contents': [{'parts': [{'text': 'Listen carefully. Write exactly what is spoken, Arabic with all vowel marks as actually pronounced (do not correct mistakes), Urdu in Urdu script. Then, on a new line in English: is every Arabic letter and vowel pronounced correctly (yes/no, what is wrong), and does it sound natural?'}, {'inlineData': {'mimeType': 'audio/wav', 'data': a}}]}]}).encode()
    for m in ('gemini-3.8-flash', 'gemini-3.5-flash'):
        try:
            d = json.load(urllib.request.urlopen(urllib.request.Request('https://generativelanguage.googleapis.com/v1beta/models/%s:generateContent' % m, body, {'Content-Type': 'application/json', 'x-goog-api-key': os.environ['GEMINI_API_KEY']}), timeout=90))
            print('HEARD', i, m, ' '.join(p.get('text', '') for p in d['candidates'][0]['content']['parts']).replace('\n', ' | ')); break
        except Exception as e: print('listen', i, m, type(e).__name__, getattr(e, 'code', ''))
