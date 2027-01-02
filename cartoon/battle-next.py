"""Prints the name of the BATTLE film due in this run (folder cartoon/b*, oldest first, not in history.json), or nothing.
2 Jan 2027, owner: only four styles on Empire Maps, one a day each: map story 7 AM, guessing game 11 AM, paper question 7 PM, battle 12 AM (22:50 run).
The film itself is ready in the release cartoon-films (cartoon.yml, upload=false). Empty stock = a normal map story, so the slot is not lost. BATTLE=off switches it off. Test: battle-next.py force"""
import datetime as dt, glob, json, os, sys
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
try: done = {h.get('topic') for h in json.load(open(os.path.join(root, 'history.json')))}
except Exception: done = set()
now = dt.datetime.now(dt.timezone(dt.timedelta(hours=8))) - dt.timedelta(minutes=20)
if 'force' in sys.argv or (os.environ.get('BATTLE') != 'off' and now.hour == 22):
    for p in sorted(glob.glob(os.path.join(root, 'cartoon', 'b[0-9]*', 'meta.json'))):
        m = json.load(open(p))
        if 'cartoon-' + m['id'] not in done: print(m['id']); break
