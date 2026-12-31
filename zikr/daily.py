"""Zikr Minute: fills the upload times of the next 38 hours (Pakistan 7 AM, 1 PM, 6 PM, 10 PM) with new films. Films go up private with a publish time, so a late or failed run breaks nothing: the next run fills the gap.
Used items and slots are kept in zikr/state.json. python zikr/daily.py [most films] [first item]"""
import datetime as dt, json, os, subprocess, sys, traceback
sys.path.insert(0, 'zikr'); import check, examine, make, up, voice
UTC = dt.timezone.utc; HOURS = (2, 8, 13, 17); S = 'zikr/state.json'; BASE = ['zikr', 'zikr minute', 'azkar', 'dhikr', 'dua', 'hadith in urdu', 'islamic shorts', 'zikr in urdu']
sh = lambda *a, **k: subprocess.run(a, **k)
iso = lambda t: t.strftime('%Y-%m-%dT%H:%M:%SZ')
load = lambda: json.load(open(S)) if os.path.exists(S) else {'slots': {}}

def keep(slot, row):
    for n in range(5):
        sh('git', 'fetch', '-q', 'origin', 'main', check=True); sh('git', 'checkout', '-q', 'FETCH_HEAD', '--', '.', check=True); sh('git', 'reset', '-q', '--soft', 'FETCH_HEAD', check=True)
        d = load(); d['slots'][slot] = row; json.dump(d, open(S, 'w'), indent=1, ensure_ascii=False); sh('git', 'add', S, check=True); sh('git', 'commit', '-qm', 'Zikr Minute: %s for %s' % (row['item'], slot), check=True)
        if sh('git', 'push', '-q', 'origin', 'HEAD:main').returncode == 0: return
    raise RuntimeError('state not saved: %s %s' % (slot, row))

def film_url(name, path):
    """the full film on its own branch, for Facebook, Instagram and TikTok; None = those three are left out"""
    try:
        p = 'pub/' + name; os.makedirs(p, exist_ok=True); sh('cp', path, p + '/film.mp4', check=True); g = lambda *a: sh('git', '-C', p, *a, check=True, capture_output=True, text=True).stdout.strip(); r = os.environ['GITHUB_REPOSITORY']
        g('init', '-q', '-b', 'zikr-v/' + name); g('add', 'film.mp4'); g('-c', 'user.name=bot', '-c', 'user.email=bot@users.noreply.github.com', 'commit', '-qm', name)
        g('push', '-qf', 'https://x-access-token:%s@github.com/%s.git' % (os.environ['PUSH'], r), 'zikr-v/' + name); return 'https://raw.githubusercontent.com/%s/%s/film.mp4' % (r, g('rev-parse', 'HEAD'))
    except Exception as e: print('film branch not saved:', type(e).__name__, flush=True)

def words(it):
    a = '\n'.join(x['ar'] + '\n' + x['tr'] for x in it['recite']); m = '\n'.join((x['big'] + ' ' + x.get('small', '')).strip() for x in it['meaning'])
    return '%s\n\n%s\n\nMatlab:\n%s\n\nHawala: %s\n\nMere saath parhiye, aur comment mein "%s" likhiye.\nRoz naye zikr ke liye Zikr Minute ko subscribe karein.\n\nAwaz aur manzar AI ki madad se banaye gaye hain. Ghalti nazar aaye to comment mein batayein.\n\n#zikr #dua #shorts' % (it['about'], a, m, it['hawala'], it['end']['c'])

def main(most=4, first=None, dry=False):
    now = dt.datetime.now(UTC); d = load(); tok = None if dry else up.login(); online = [] if dry else up.mine(tok); taken = {v['publishAt'] for v in online if v['publishAt']}; titles = {v['title'] for v in online}
    slots = [t for t in (now.replace(hour=h, minute=0, second=0, microsecond=0) + dt.timedelta(days=k) for k in range(3) for h in HOURS) if now + dt.timedelta(minutes=15) < t < now + dt.timedelta(hours=38)]
    free = [t for t in slots if iso(t) not in d['slots'] and iso(t) not in taken][:most]; used = {r['item'] for r in d['slots'].values()} | set(d.get('skip', []))
    all_ = make.items(); stock = [f for f in all_ if f not in used]
    if first: stock.sort(key=lambda f: first not in f)
    print('RESULT open times', [iso(t) for t in free], '| items left', len(stock), flush=True); bad = 0; miss = False
    for t in free:
        done = False
        while stock and not done and bad < 4:
            name = stock.pop(0)
            try:
                it = all_[name]; e = check.check(it)
                if e: raise RuntimeError('item: %s' % e)
                if it['title'] in titles: print('RESULT', name, 'is already on the channel'); continue
                L = make.lines(it); vd = 'voice-' + name
                if it.get('precut'):
                    wav = {k[:2]: make.rd(os.path.join('voice', q), a, b) for k, (q, a, b) in zip(L, it['precut'])}; who = 'Gemini (30 Dec)'
                else: who = voice.speak(L, vd, urgent=t - now < dt.timedelta(hours=5)); wav = {k[:2]: make.rd(os.path.join(vd, 'l%d.wav' % i)) for i, k in enumerate(L)}
                out = 'out/%s.mp4' % name; os.makedirs('out', exist_ok=True); P = make.film(it, wav, out); make.film(it, wav, out[:-4] + '.jpg', [])
                i = float(sh('ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', out, capture_output=True, text=True).stdout)
                if abs(i - P['T']) > .3 or not 18 < i < 81: raise RuntimeError('film length %.1f' % i)
                g, votes = examine.arabic(out, it)          # 31 Dec: second, strict listening of the finished film; no clear yes, no upload
                if g is not True: raise RuntimeError('second listening: %s' % ('a mistake in the Arabic %s' % [v[2] for v in votes if not v[1]] if g is False else 'nobody could listen'))
                vid = 'dry' if dry else up.upload(tok, out, it['title'], words(it), list(dict.fromkeys(it['tags'] + BASE)), iso(t))
                print('RESULT', iso(t), name, vid, '%.1f s' % i, 'voice', who, flush=True); titles.add(it['title']); done = True
                if not dry: keep(iso(t), dict(item=name, id=vid, voice=who, seconds=round(i, 1), title=it['title'], about=it['about'], hawala=it['hawala'], url=film_url(name, out)))
            except Exception as x: bad += 1; print('RESULT', name, 'left out:', type(x).__name__, x, flush=True); traceback.print_exc()
        if not done: miss |= t - now < dt.timedelta(hours=6); print('RESULT no film for', iso(t), flush=True)
    print('RESULT items left', len(stock)); sys.exit(1 if miss else 0)          # red only when an upload time of the next 6 hours is still empty

if __name__ == '__main__': main(int((sys.argv + ['4'])[1] or 4), (sys.argv + ['', ''])[2] or None, os.environ.get('DRY') == 'yes')
