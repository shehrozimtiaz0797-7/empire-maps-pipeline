"""Voice for style samples: Edge voice with the time of every word -> branch sample-voice (NAME/s0.mp3 ..., NAME/words.json)."""
import asyncio, json, os, time, edge_tts
SETS = {
 'nobody': (['en-US-AndrewNeural', 'en-US-ChristopherNeural', 'en-GB-RyanNeural'], '-2%', '-10Hz', [
  "This building has three cameras. Tonight, my screen shows four.", "Camera one. The hallway. Watch the doors.", "Camera two. The old nursery. That chair was facing the wall.",
  "Camera three. The stairs. Nobody is allowed on the stairs.", "He only moves when the picture breaks.", "And camera four?", "Camera four... is behind me."]),
 'blocky': (['en-US-BrianMultilingualNeural', 'en-US-BrianNeural', 'en-US-GuyNeural'], '+18%', '+4Hz', [
  "Dad and his brothers came home tonight. One of them is not human.", "Number one is smiling.", "Number two is waving.", "Number three is crying.", "Look at the floor. One of them has no shadow.",
  "Did you find him?", "It's number two. And now, he knows that you know."]),
}
async def go(name, voice, rate, pitch, L):
    out = []; os.makedirs('sv/' + name, exist_ok=True)
    for i, t in enumerate(L):
        w = []
        with open('sv/%s/s%d.mp3' % (name, i), 'wb') as f:
            async for c in edge_tts.Communicate(t, voice, rate=rate, pitch=pitch, boundary='WordBoundary').stream():
                if c['type'] == 'audio': f.write(c['data'])
                elif c['type'] == 'WordBoundary': w.append([c['text'], c['offset'] / 1e7, c['duration'] / 1e7])
        assert w; out.append({'text': t, 'words': w})
    json.dump(out, open('sv/%s/words.json' % name, 'w'))
for n, (V, r, p, L) in SETS.items():
    for v in V * 3:
        try: asyncio.run(go(n, v, r, p, L)); print(n, 'voice', v); break
        except Exception as e: print(v, type(e).__name__); time.sleep(8)
    else: raise SystemExit('no voice')
