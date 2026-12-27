"""Prints the file of the COLLAGE Short due in this run, or nothing. A story counts as used when its id is in history.json.
Since 26 Dec evening (owner: 2 old-style and 2 new-style Shorts a day): only the 08 MY slot (public 11 AM), world/ and queue/ in turns.
28 Dec: PAUSED (owner wants the old style that got 863 views in 5 hours); COLLAGE_ON=1 in the workflow switches it on again.
Test: next.py force [world]"""
import datetime as dt, glob, json, os, sys
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
try: done = {h.get('topic') for h in json.load(open(os.path.join(root, 'history.json')))}
except Exception: done = set()
def left(d): return [os.path.relpath(p, root) for p in sorted(glob.glob(os.path.join(root, 'collage', d, '*.json'))) if json.load(open(p)).get('id') not in done]
now = dt.datetime.now(dt.timezone(dt.timedelta(hours=8))) - dt.timedelta(minutes=20)
Q, w = [], (left('world'), left('queue'))
if len(sys.argv) > 1 and sys.argv[1] == 'force': Q = w[0] if 'world' in sys.argv else w[1]
elif os.environ.get('COLLAGE_ON') == '1' and now.hour == 8:   # world questions and stories take turns
    try: prev = [h['topic'] for h in json.load(open(os.path.join(root, 'history.json'))) if h.get('angle') == 'collage'][-1]
    except Exception: prev = ''
    Q = (w[1] or w[0]) if prev.startswith('world_') else (w[0] or w[1])
if Q: print(Q[0])
