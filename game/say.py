"""GAME_SPEC=game/queue/x.json python game/say.py -> game/v/*.mp3 (free Edge voice). A voice that is off is replaced for the WHOLE game, so voices never mix."""
import asyncio, json, os, sys
import edge_tts
D = os.path.dirname(os.path.abspath(__file__)); SP = json.load(open(os.environ['GAME_SPEC'])); V = os.path.join(D, 'v'); os.makedirs(V, exist_ok=True)
T = {'hook': SP['say'], 'l2': 'Number two.', 'l3': 'Getting harder.', 'l4': 'Expert level.', 'l5': 'Last one!', 'end': SP['end']}
for i, q in enumerate(SP['rounds']): T['r%d' % (i + 1)] = q['options'][q['answer']].title().replace("'S", "'s") + '!'

async def one(k, t, voice):
    for n in range(3):
        try:
            await asyncio.wait_for(edge_tts.Communicate(t, voice, rate='+18%').save(f'{V}/{k}.mp3'), 40)
            if os.path.getsize(f'{V}/{k}.mp3') > 1000: return True
        except Exception as e: print('retry', voice, k, type(e).__name__)
        await asyncio.sleep(3 * (n + 1))
    return False

async def main():
    for voice in dict.fromkeys([SP.get('voice'), 'en-US-ChristopherNeural', 'en-US-AndrewNeural', 'en-US-BrianNeural', 'en-US-GuyNeural']):
        if not voice: continue
        for k, t in T.items():
            if not await one(k, t, voice): break
        else: print('voice', voice); return
    sys.exit('no voice')
asyncio.run(main())
