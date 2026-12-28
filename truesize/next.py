"""Prints the queue file of the TRUE SIZE Short due in this run, or nothing.
Due = force, or the 12 MY slot (04:50 UTC run) every day, and a queued spec not yet in history.json."""
import datetime as dt, glob, json, os, sys
force = len(sys.argv) > 1 and sys.argv[1] == 'force'
now = dt.datetime.now(dt.timezone(dt.timedelta(hours=8))) - dt.timedelta(minutes=20)
if not force and (os.environ.get('TRUESIZE_ON') != '1' or now.hour != int(os.environ.get('TRUESIZE_HOUR', '12'))):   # 28 Dec: paused, see CHANGES.md
    sys.exit(0)
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
try:
    done = {h.get('topic') for h in json.load(open(os.path.join(root, 'history.json')))}
except Exception:
    done = set()
for p in sorted(glob.glob(os.path.join(root, 'truesize', 'queue', '*.json'))):
    if json.load(open(p)).get('id') not in done:
        print(os.path.relpath(p, root))
        break
