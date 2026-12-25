"""Prints the file of the COLLAGE Short due in this run, or nothing. A story counts as used when its id is in history.json.
02 MY slot (public 7 AM): world/ = questions about today's world. 08 MY slot (11 AM): queue/ = true map stories.
22 MY slot (12 AM) when there is no comedy: a story too, if at least 4 are left in that folder. Test: next.py force [world]"""
import datetime as dt, glob, json, os, sys
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
try: done = {h.get('topic') for h in json.load(open(os.path.join(root, 'history.json')))}
except Exception: done = set()
def left(d): return [os.path.relpath(p, root) for p in sorted(glob.glob(os.path.join(root, 'collage', d, '*.json'))) if json.load(open(p)).get('id') not in done]
now = dt.datetime.now(dt.timezone(dt.timedelta(hours=8))) - dt.timedelta(minutes=20)
Q, w = [], (left('world'), left('queue'))
if len(sys.argv) > 1 and sys.argv[1] == 'force': Q = w[0] if 'world' in sys.argv else w[1]
elif now.hour == 2: Q = w[0] or (w[1] if len(w[1]) >= 3 else [])
elif now.hour == 8: Q = w[1] or (w[0] if len(w[0]) >= 3 else [])
elif now.hour == 22 and now.strftime('%a').lower() not in [d.strip()[:3].lower() for d in os.environ.get('COMEDY_DAYS', 'Tue,Thu,Sat').split(',')]: Q = max(w, key=len) if max(map(len, w)) >= 4 else []
if Q: print(Q[0])
