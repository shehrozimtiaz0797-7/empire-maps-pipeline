"""Duskville: gives every upload time of the next hours a finished film (YouTube: private + publish time) and starts the making of missing films.
python daily.py [upload|next]. state.json: {"start": first publish time, "ok": [stories that a person or Claude has LOOKED AT], "slots": {time: {item, id, title, hook, url}}}"""
import datetime as dt, glob, json, os, subprocess, sys
H = [23, 1, 3, 13]     # UTC = 7, 9, 11 AM and 9 PM in Malaysia (owner, 2 Jan 2027)
REL = 'duskville-films'; UTC = dt.timezone.utc; R = os.environ.get('GITHUB_REPOSITORY', '')
sh = lambda *a, **k: subprocess.run(a, check=True, capture_output=True, text=True, **k).stdout.strip()
def films(): return {x['name'][:-4] for x in json.loads(sh('gh', 'release', 'view', REL, '--json', 'assets'))['assets'] if x['name'].endswith('.mp4')}
def stories(): return [os.path.basename(f)[:-5] for f in sorted(glob.glob('stories/*.json'))]
def load(): return json.load(open('state.json'))
def save(s, msg):
    json.dump(s, open('state.json', 'w'), indent=1, ensure_ascii=False); sh('git', 'add', 'state.json'); sh('git', 'commit', '-qm', msg)
    for n in range(5):
        if subprocess.run(['git', 'push', '-q', 'origin', 'HEAD:main']).returncode == 0: return
        sh('git', 'pull', '-q', '--rebase', 'origin', 'main')
    sys.exit('state.json not saved')
def share(name, path):
    'the film under a fixed address for Facebook, Instagram and TikTok'
    p = 'pub/' + name; os.makedirs(p, exist_ok=True); sh('cp', path, p + '/film.mp4'); g = lambda *a: sh('git', '-C', p, *a); g('init', '-q', '-b', 'f'); g('config', 'user.name', 'bot'); g('config', 'user.email', 'bot@users.noreply.github.com'); g('add', 'film.mp4'); g('commit', '-qm', name)
    g('push', '-qf', 'https://x-access-token:%s@github.com/%s.git' % (os.environ['GH_TOKEN'], R), 'f:refs/heads/dusk-v/' + name); return 'https://raw.githubusercontent.com/%s/%s/film.mp4' % (R, g('rev-parse', 'HEAD'))
def upload():
    import up
    s = load(); now = dt.datetime.now(UTC); start = dt.datetime.fromisoformat(s['start'].replace('Z', '+00:00')) if s.get('start') else None
    if not start: print('RESULT not started yet: state.json has no "start"'); return
    F = films(); used = {r['item'] for r in s['slots'].values()}; ready = [x for x in stories() if x in s['ok'] and x in F and x not in used]; tok = up.login(); have = {v['title'] for v in up.mine(tok)}; T = []
    for d in range(3):
        for h in H:
            t = (now + dt.timedelta(days=d)).replace(hour=h, minute=0, second=0, microsecond=0); k = t.strftime('%Y-%m-%dT%H:%M:%SZ')
            if t >= start and dt.timedelta(minutes=50) < t - now < dt.timedelta(hours=34) and k not in s['slots']: T.append(k)
    for k in s.get('extra', []):          # one-time extra publish times (owner, 2 Jan 2027: one now and one at 2 PM, only that day)
        if k not in s['slots'] and dt.timedelta(minutes=4) < dt.datetime.fromisoformat(k.replace('Z', '+00:00')) - now < dt.timedelta(hours=34): T.append(k)
    for k in sorted(T):
        if not ready: print('RESULT NO FILM READY for', k); continue
        n = ready.pop(0); st = json.load(open('stories/%s.json' % n)); title = st['title']
        if title in have: print('RESULT title already on the channel, left out:', title); continue
        sh('gh', 'release', 'download', REL, '-p', n + '.mp4', '-D', 'f', '--clobber'); url = share(n, 'f/%s.mp4' % n)
        text = st['hook'] + '\n\nEvery town has secrets. Duskville has rules. Would you follow them?\nNew stories every day.\n\nOriginal animated fiction, made with 3D animation and AI voices.\n\n#shorts #animatedstory #mystery #scarystories #duskville'
        v = up.upload(tok, 'f/%s.mp4' % n, title, text, ['duskville', 'welcome to duskville'] + st.get('tags', []), k)
        s = load(); s['slots'][k] = dict(item=n, id=v, title=title, hook=st['hook'], url=url); save(s, 'Duskville: %s for %s' % (n, k)); print('RESULT planned', k, n, v)
    print('RESULT stock: %d films looked at and not used yet' % len(ready))
def nxt(skip=''):
    F = films(); L = [x for x in stories() if x not in F and x != skip]; print('RESULT stories without a film:', L)
    if L: sh('gh', 'workflow', 'run', 'dusk-make.yml', '-f', 'story=' + L[0], '-f', 'lanes=9', '-R', R); print('RESULT started', L[0])
if __name__ == '__main__': upload() if (sys.argv + ['upload'])[1] == 'upload' else nxt(*sys.argv[2:3])
