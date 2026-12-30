"""Channel voice for sample.py: Gemini in one request -> sv/s0.mp3 ... and words.json; then Gemini writes down what it hears."""
import json, os, shutil, sys
R = os.environ['GITHUB_WORKSPACE']; sys.path[:0] = [R + '/src', R + '/zikr']; os.makedirs('sv', exist_ok=True); os.makedirs('raw', exist_ok=True); W = os.getcwd(); os.chdir(R); import gvoice, voice; os.chdir(W)
L = ["The five biggest empires ever. Ranked.", "Number five. The Spanish Empire. Almost fourteen million square kilometers.", "Four. Qing China. Nearly fifteen million.", "Three. The Russian Empire. Almost twenty three million.",
     "Two. The Mongols. Twenty four million. The largest connected land empire in history.", "And number one? The British Empire. Thirty five and a half million. About a quarter of all land on Earth.", "Did you guess it?"]
import difflib, re
low = lambda t: re.sub('[^a-z0-9 ]', '', t.lower())
for k in range(3):
    r = gvoice.speak(L + ['See you in the next one.'], 'raw', os.environ.get('GV', 'Puck'), 1.10)[:7]; h = voice.hear([x['mp3'] for x in r]); bad = []
    for x, y in zip(r, h or []): q = difflib.SequenceMatcher(None, low(x['text']), low(y.get('text', ''))).ratio(); print('HEARD', round(q, 2), y.get('text')); bad += [x['text']] if q < .5 else []
    if not bad: break
else: raise SystemExit('the lines are not cut at the right places')
for i, x in enumerate(r): shutil.copy(x['mp3'], 'sv/s%d.mp3' % i)
json.dump([dict(text=x['text'], words=x['words']) for x in r], open('sv/words.json', 'w'))
