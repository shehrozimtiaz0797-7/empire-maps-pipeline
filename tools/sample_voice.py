"""Voice for style samples: Edge voice with the time of every word -> branch sample-voice (s0.mp3 ..., words.json)."""
import asyncio, json, os, edge_tts
L = ["The five biggest empires ever. Ranked.", "Number five. The Spanish Empire. Almost fourteen million square kilometers.", "Four. Qing China. Nearly fifteen million.",
     "Three. The Russian Empire. Almost twenty three million.", "Two. The Mongols. Twenty four million. The largest connected land empire in history.",
     "And number one? The British Empire. Thirty five and a half million. About a quarter of all land on Earth.", "Did you guess it?"]
async def go():
    out = []; os.makedirs('sv', exist_ok=True)
    for i, t in enumerate(L):
        w = []
        with open('sv/s%d.mp3' % i, 'wb') as f:
            async for c in edge_tts.Communicate(t, 'en-US-AndrewMultilingualNeural', rate='+14%', boundary='WordBoundary').stream():
                if c['type'] == 'audio': f.write(c['data'])
                elif c['type'] == 'WordBoundary': w.append([c['text'], c['offset'] / 1e7, c['duration'] / 1e7])
        out.append({'text': t, 'words': w}); print(i, len(w))
    json.dump(out, open('sv/words.json', 'w'))
asyncio.run(go())
