"""Prints the file of the COLLAGE Short due in this run, or nothing. A story counts as used when its id is in history.json.
30 Dec 2026 (owner OK: four different kinds of Shorts a day): 12:50 MY run (public 7 PM) = a question about today's world (world/);
22:50 run (public 12 AM) = one event: queue/ here and engraving/queue in turns (engraving/next.py takes its turn when this prints nothing).
COLLAGE_ON=0 switches it off. Test: next.py force [world]"""
import datetime as dt, glob, json, os, sys
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
try: H = json.load(open(os.path.join(root, 'history.json')))
except Exception: H = []
done = {h.get('topic') for h in H}
def left(d): return [os.path.relpath(p, root) for p in sorted(glob.glob(os.path.join(root, *d.split('/'), '*.json'))) if json.load(open(p)).get('id') not in done]
now = dt.datetime.now(dt.timezone(dt.timedelta(hours=8))) - dt.timedelta(minutes=20)
Q, world, event, engr = [], left('collage/world'), left('collage/queue'), left('engraving/queue')
if len(sys.argv) > 1 and sys.argv[1] == 'force': Q = world if 'world' in sys.argv else event
elif os.environ.get('COLLAGE_ON') != '0':
    if now.hour == 12: Q = world
    elif now.hour == 22 and os.environ.get('EVENTS_ON') == '1':   # 2 Jan 2027, owner: 12 AM is for battles now (cartoon/battle-next.py)
        prev = [h['angle'] for h in H if h.get('angle') == 'engraving' or (h.get('angle') == 'collage' and not str(h.get('topic')).startswith('world_'))][-1:]
        Q = [] if engr and prev == ['collage'] else event
if Q: print(Q[0])
