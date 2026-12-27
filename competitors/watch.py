"""Competitor watcher (owner, 26 Dec 2026: "competitor watcher b skill add karo nazar rakha karo").
Reads the public YouTube feeds (no key, no quota) of the channels in competitors/channels.json and keeps the views of their last 15 videos.
A hit = a video with at least 2x the usual views of ITS OWN channel, or one that is growing much faster than the others.
Writes data.json (numbers of the last 30 days) and report.md. Usage: python competitors/watch.py <folder>"""
import datetime as dt, html, json, os, re, statistics, sys, time, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = sys.argv[1]; now = dt.datetime.now(dt.timezone.utc); NOW = now.strftime('%Y-%m-%dT%H:%M')
C = json.load(open(os.path.join(HERE, 'channels.json')))
try: D = json.load(open(os.path.join(OUT, 'data.json')))
except Exception: D = {}
V = D.setdefault('videos', {}); fail = []


def feed(cid, tries=2):
    for k in range(tries):
        try: x = urllib.request.urlopen(urllib.request.Request('https://www.youtube.com/feeds/videos.xml?channel_id=' + cid, headers={'User-Agent': 'Mozilla/5.0'}), timeout=30).read().decode('utf8', 'ignore'); break
        except Exception as e:
            print('feed', cid, repr(e)[:80], file=sys.stderr)
            if k == tries - 1: return None
            time.sleep(2)
    L = []
    for e in x.split('<entry>')[1:]:
        g = lambda p: (re.search(p, e, re.S) or ['', ''])[1]
        L.append(dict(id=g(r'<yt:videoId>(.*?)<'), title=html.unescape(g(r'<title>(.*?)<')), pub=g(r'<published>(.*?)<')[:16], views=int(g(r'views="(\d+)"') or 0), short='/shorts/' in g(r'<link rel="alternate" href="(.*?)"')))
    return L


age = lambda p: (now - dt.datetime.fromisoformat(p).replace(tzinfo=dt.timezone.utc)).total_seconds() / 86400
med = lambda L: statistics.median(L) if L else 0
own, rows = {}, []
ALL = [(k, i, [k], True) for k, i in C['own'].items() if i] + [(w['name'], w['id'], w['for'], False) for w in C['watch']]
F = {}
for wait in (0, 45, 75, 105):   # YouTube sometimes refuses most feeds for a few minutes (26 Dec 2026, 07:27): go round again for the missing ones only
    miss = [a[1] for a in ALL if not F.get(a[1])]
    if not miss: break
    time.sleep(wait)
    for cid in miss: F[cid] = feed(cid); time.sleep(.5)
for name, cid, f, mine in ALL:
    L = F.get(cid)
    if not L:   # refused in every round: use the numbers of the last good look instead of losing the whole run (27 Dec 2026)
        fail.append(name)
        if mine:
            if name in D.get('own', {}): own[name] = D['own'][name]
            continue
        for i, r in V.items():
            if r.get('channel') == name and r.get('seen'):
                v = r['seen'][-1][1]; rows.append(dict(channel=name, f=f, id=i, title=r['title'], views=v, short=r['short'], age=age(r['pub']), usual=r['usual'], x=v / r['usual'] if r['usual'] else 0, day=0))
        continue
    old = [q['views'] for q in L if age(q['pub']) >= 2] or [q['views'] for q in L]; m = med(old)
    if mine: own[name] = m; continue
    kind = {s: [q['views'] for q in L if q['short'] == s and age(q['pub']) >= 2] for s in (True, False)}   # Shorts and long videos have their own usual views
    um = {s: med(kind[s]) if len(kind[s]) >= 3 else None for s in kind}
    for q in L:
        m = um[q['short']]
        if not m: continue
        a = age(q['pub']); r = V.setdefault(q['id'], dict(seen=[])); prev = [s for s in r['seen'] if s[0] < NOW]
        r.update(channel=name, title=q['title'], pub=q['pub'], short=q['short'], usual=m); r['for'] = f; r['seen'] = (prev + [[NOW, q['views']]])[-20:]
        day = [s for s in prev if age(s[0]) >= .4]; g = (q['views'] - day[-1][1]) / max(.4, age(day[-1][0])) if day else 0   # new views a day since the last look
        rows.append(dict(channel=name, f=f, **{k: q[k] for k in ('id', 'title', 'views', 'short')}, age=a, usual=m, x=q['views'] / m if m else 0, day=g))
for k in [k for k, r in V.items() if age(r['seen'][-1][0]) > 30]: V.pop(k)
D.update(updated=NOW, own=own, failed=fail); json.dump(D, open(os.path.join(OUT, 'data.json'), 'w'), ensure_ascii=False, indent=0)
n = lambda v: f'{v/1e6:.1f}M' if v >= 1e6 else f'{v/1e3:.0f}K' if v >= 1e4 else str(int(v))
R = [f'# Competitor report {NOW} UTC', '', 'x = views against the usual views of that same channel. Learn the TOPIC, the QUESTION and the LENGTH only. Never copy words, pictures, music or a whole idea one to one.', '']
for k, t in (('empire', 'Empire Maps'), ('nobody', 'Nobody Leaves'), ('wys', 'Would You Survive?'), ('blocky', 'Blocky Nightmares'), ('stick', 'Stick Happens')):
    A = [r for r in rows if k in r['f'] and r['age'] <= 21]; hits = sorted([r for r in A if r['x'] >= 2 and r['age'] >= .5], key=lambda r: -r['x'])[:8]; hot = sorted([r for r in A if r['day'] > 0 and r['age'] <= 7 and r not in hits], key=lambda r: -r['day'] / max(r['usual'], 1))[:5]
    R += [f'## {t}' + (f' (our usual: {n(own[k])} views)' if k in own else ''), '']
    R += [f"- **{r['x']:.1f}x** {n(r['views'])} views, {r['age']:.0f} days, {'Short' if r['short'] else 'long'}: \"{r['title'][:110]}\" ({r['channel']}, https://youtu.be/{r['id']})" for r in hits] or ['- no hit above 2x in the last 3 weeks']
    if hot: R += ['', 'Growing fast now:'] + [f"- +{n(r['day'])} a day, {n(r['views'])} views: \"{r['title'][:110]}\" ({r['channel']}, https://youtu.be/{r['id']})" for r in hot]
    R += ['']
if fail: R += ['Could not read today (numbers from the last good look): ' + ', '.join(fail)]
open(os.path.join(OUT, 'report.md'), 'w').write('\n'.join(R)); print('\n'.join(R)); sys.exit(1 if len(fail) == len(ALL) else 0)   # red only when nothing at all could be read
