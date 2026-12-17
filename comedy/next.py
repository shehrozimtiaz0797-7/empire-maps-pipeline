"""Prints the queue file of the Empire Comedy Short due in this run, or nothing.
Due = force, or the 22 MY slot on COMEDY_DAYS (default Tue,Thu,Sat), and a queued spec not yet in history.json."""
import datetime as dt, glob, json, os, sys
force = len(sys.argv) > 1 and sys.argv[1] == 'force'
now = dt.datetime.now(dt.timezone(dt.timedelta(hours=8))) - dt.timedelta(minutes=20)
days = [d.strip()[:3].lower() for d in os.environ.get('COMEDY_DAYS', 'Tue,Thu,Sat').split(',') if d.strip()]
if not force and not (now.hour == 22 and now.strftime('%a').lower() in days):
    sys.exit(0)
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
try:
    done = {h.get('topic') for h in json.load(open(os.path.join(root, 'history.json')))}
except Exception:
    done = set()
for p in sorted(glob.glob(os.path.join(root, 'comedy', 'queue', '*.json'))):
    if json.load(open(p)).get('id') not in done:
        print(os.path.relpath(p, root))
        break
