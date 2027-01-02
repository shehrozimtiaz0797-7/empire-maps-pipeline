"""Prints the queue file of the ENGRAVING Short due in this run, or nothing.
Due = force, or the 08:50 and 22:50 MY runs (public 11 AM and 12 AM; owner 2 Jan 2027: only the top 3 styles), and a queued spec that is not in history.json yet."""
import datetime as dt, glob, json, os, sys
force = len(sys.argv) > 1 and sys.argv[1] == 'force'
now = dt.datetime.now(dt.timezone(dt.timedelta(hours=8))) - dt.timedelta(minutes=20)
if not force and (os.environ.get('ENGRAVING_ON') == '0' or now.hour not in (8, 22)): sys.exit(0)   # 30 Dec (owner OK): the 22:50 run (public 12 AM), in turns with collage/queue; ENGRAVING_ON=0 switches it off
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
try: done = {h.get('topic') for h in json.load(open(os.path.join(root, 'history.json')))}
except Exception: done = set()
for p in sorted(glob.glob(os.path.join(root, 'engraving', 'queue', '*.json'))):
    if json.load(open(p)).get('id') not in done: print(os.path.relpath(p, root)); break
