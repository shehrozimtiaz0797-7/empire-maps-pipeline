"""Prints the name of the COUNTRY CARTOON due in this run (folder cartoon/0NN-name, oldest first, not in history.json), or nothing.
2 Jan 2027, owner: "jo top 1-3 styles chal rahy hai jiske views high hai wohi use karo daily cherro videos par": versus 7 AM, engraving 11 AM and 12 AM, country cartoon 7 PM (12:50 run).
The film is ready in the release cartoon-films (cartoon.yml, upload=false). Empty stock = two empires side by side (versus). CARTOON=off switches it off. Test: next.py force"""
import datetime as dt, glob, json, os, sys
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
try: done = {h.get('topic') for h in json.load(open(os.path.join(root, 'history.json')))}
except Exception: done = set()
now = dt.datetime.now(dt.timezone(dt.timedelta(hours=8))) - dt.timedelta(minutes=20)
if 'force' in sys.argv or (os.environ.get('CARTOON') != 'off' and now.hour == 12):
    for p in sorted(glob.glob(os.path.join(root, 'cartoon', '[0-9]*', 'meta.json'))):
        m = json.load(open(p))
        if 'cartoon-' + m['id'] not in done: print(m['id']); break
