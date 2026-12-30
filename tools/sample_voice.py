"""Voice for style samples: Edge voice with the time of every word -> branch sample-voice (s0.mp3 ..., words.json)."""
import asyncio, json, os, edge_tts
L = ["Your car is sinking. You have about sixty seconds.", "One. Open the door.", "Two. Open the window.", "Three. Call for help.", "Choose. Now.", "The door? The water is pushing it shut.",
     "Calling first? That costs the seconds you need.", "Seat belt off. Window down. Get out. Before the water reaches the glass.", "Did you pick number two?"]
async def go(voice):
    out = []; os.makedirs('sv', exist_ok=True)
    for i, t in enumerate(L):
        w = []
        with open('sv/s%d.mp3' % i, 'wb') as f:
            async for c in edge_tts.Communicate(t, voice, rate='+10%', boundary='WordBoundary').stream():
                if c['type'] == 'audio': f.write(c['data'])
                elif c['type'] == 'WordBoundary': w.append([c['text'], c['offset'] / 1e7, c['duration'] / 1e7])
        out.append({'text': t, 'words': w}); print(i, len(w))
    json.dump(out, open('sv/words.json', 'w'))
import time
for v in ('en-US-ChristopherNeural', 'en-US-EricNeural', 'en-US-BrianNeural', 'en-US-GuyNeural') * 3:
    try: asyncio.run(go(v)); print('voice', v); break
    except Exception as e: print(v, type(e).__name__); time.sleep(8)
else: raise SystemExit('no voice')
