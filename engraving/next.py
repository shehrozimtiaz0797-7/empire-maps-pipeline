"""Prints the queue file of the ENGRAVING Short due in this run, or nothing.
Due = force, or the 12 MY slot (12:50 run, public 7 PM MY) every day, and a queued spec that is not in history.json yet."""
import datetime as dt, glob, json, os, sys
force = len(sys.argv) > 1 and sys.argv[1] == 'force'
now = dt.datetime.now(dt.timezone(dt.timedelta(hours=8))) - dt.timedelta(minutes=20)
if not force and (os.environ.get('ENGRAVING_ON') != '1' or now.hour not in [int(x) for x in os.environ.get('ENGRAVING_HOURS', '12').split(',')]): sys.exit(0)   # 28 Dec: PAUSED (owner: all four in the old map style); ENGRAVING_ON=1 switches it on again
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
try: done = {h.get('topic') for h in json.load(open(os.path.join(root, 'history.json')))}
except Exception: done = set()
for p in sorted(glob.glob(os.path.join(root, 'engraving', 'queue', '*.json'))):
    if json.load(open(p)).get('id') not in done: print(os.path.relpath(p, root)); break
