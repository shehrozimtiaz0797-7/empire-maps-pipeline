"""Prints the game due in this run (game/queue/*.json, first one that is not in history.json), or nothing.
30 Dec 2026, owner: "Roz ki 4 mein se 1 game video ho": the 08:50 MY run (public 11 AM). GAME=off switches it off. Test: next.py force"""
import datetime as dt, glob, json, os, sys
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
try: done = {h.get('topic') for h in json.load(open(os.path.join(root, 'history.json')))}
except Exception: done = set()
now = dt.datetime.now(dt.timezone(dt.timedelta(hours=8))) - dt.timedelta(minutes=20)
if 'force' in sys.argv or (os.environ.get('GAME') != 'off' and now.hour == 8):
    for p in sorted(glob.glob(os.path.join(root, 'game', 'queue', '*.json'))):
        if json.load(open(p))['id'] not in done: print(os.path.relpath(p, root)); break
