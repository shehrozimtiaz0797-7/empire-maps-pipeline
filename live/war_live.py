"""Empire War LIVE, runs on the owner's small server (server2.sh). Reads live/plan.json: sends a slot to YouTube with its stream key, and nothing outside a slot.
Downloads new wars (release live-v3) in the background and mixes them in while the live runs. Never prints a stream key."""
import datetime, glob, json, os, random, subprocess, threading, time, urllib.request
D = os.path.dirname(os.path.abspath(__file__)); os.chdir(D)
R = 'shehrozimtiaz0797-7/empire-maps-pipeline'; SERVER = os.environ.get('SERVER', 'rtmps://a.rtmps.youtube.com/live2')
PLAN = os.environ.get('PLAN', 'https://raw.githubusercontent.com/%s/main/live/plan.json' % R)
LIST = os.environ.get('LIST', 'https://api.github.com/repos/%s/releases/tags/live-v3' % R)
MIN = int(os.environ.get('MIN', 4))


PROG = None; RUN = []


def log(*a): print(*a, flush=True)


def fetch(u):
    q = urllib.request.Request(u + ('&' if '?' in u else '?') + 't=%d' % time.time(), headers={'User-Agent': 'empire-live', 'Cache-Control': 'no-cache'})
    with urllib.request.urlopen(q, timeout=25) as r: return json.loads(r.read().decode())


def plan():
    try:
        p = fetch(PLAN); assert isinstance(p.get('slots'), list)
        with open('plan.tmp', 'w') as f: f.write(json.dumps(p))
        os.replace('plan.tmp', 'plan.json'); return p
    except Exception as e:
        log('plan not readable:', type(e).__name__)
        try: return json.load(open('plan.json'))
        except Exception: return {'slots': []}


def again(p):
    # another "program" number in the plan: end, the service starts again with the newest program (a break of about half a minute)
    global PROG
    v = p.get('program', 0)
    if PROG is None: PROG = v
    elif v != PROG:
        log('new program'); [q.terminate() for q in RUN]; time.sleep(2); os._exit(0)


def now_slot(p):
    if p.get('stop'): return None
    t = time.time()
    for s in p['slots']:
        a = datetime.datetime.fromisoformat(s['start'].replace('Z', '+00:00')).timestamp()
        b = a + 60 * min(715, float(s.get('minutes', 710)))      # never 12 hours: a longer live may not be saved
        if a <= t < b - 30: return s['start'], str(s.get('key', 'a')), b


def wars(): return sorted(glob.glob('wars/war-*.ts'))


def getter():
    while True:
        try:
            have = {os.path.basename(w) for w in wars()}
            for a in fetch(LIST).get('assets', []):
                if not (a['name'].startswith('war-') and a['name'].endswith('.ts') and a.get('state') == 'uploaded') or a['name'] in have: continue
                st = os.statvfs('.')
                if st.f_bavail * st.f_frsize < a['size'] + 2e9: log('disk nearly full, no more wars'); break
                f = 'wars/' + a['name'] + '.part'
                ok = subprocess.run(['curl', '-fsSL', '--limit-rate', '20M', '-o', f, a['browser_download_url']]).returncode == 0
                if ok and os.path.getsize(f) == a['size']: os.replace(f, 'wars/' + a['name']); log('new war', a['name'])
        except Exception as e: log('list not readable:', type(e).__name__)
        time.sleep(300)


def send(slot, last):
    start, k, end = slot; kf = 'keys/' + k
    key = open(kf).read().strip() if k in ('a', 'b', 'c') and os.path.exists(kf) else ''
    if len(key) < 10: log('no stream key', k); time.sleep(30); return
    os.makedirs('q', exist_ok=True)

    def choose():                                    # a war that was not on for a while
        r = wars(); m = max(1, len(r) * 2 // 3); w = random.choice([w for w in r if w not in last[-m:]] or r); last.append(w); del last[:-200]; return os.path.abspath(w)

    def link(i, w): os.symlink(w, 'q/next'); os.replace('q/next', 'q/%04d.ts' % i)
    # q/0000.ts, 0001.ts ... are links: ffmpeg opens them one by one, so a later link can still get a newly downloaded war
    n = int((end - time.time()) / 120) + 3
    if os.path.islink('q/next'): os.unlink('q/next')
    for i in range(n): link(i, choose())
    with open('q/list.txt', 'w') as f: f.write('ffconcat version 1.0\n' + ''.join("file '%04d.ts'\n" % i for i in range(n)))
    log('LIVE slot', start, 'key', k, 'until', time.strftime('%H:%M UTC', time.gmtime(end)), len(wars()), 'wars')
    p = subprocess.Popen(['ffmpeg', '-hide_banner', '-nostdin', '-loglevel', 'error', '-re', '-f', 'concat', '-safe', '0', '-i', 'q/list.txt', '-map', '0:v:0', '-map', '0:a:0', '-c:v', 'copy',
                          # the sound is made new as ONE even stream: copied sound came 1 ms after its neighbour where two wars meet, and YouTube then crackled until the end of the live
                          '-af', 'aresample=async=1:min_hard_comp=0.008:first_pts=0', '-c:a', 'aac', '-aac_coder', 'twoloop', '-b:a', '320k', '-ar', '48000', '-ac', '2',
                          '-t', '%d' % (end - time.time()), '-flvflags', 'no_duration_filesize', '-f', 'flv', SERVER + '/' + key], stderr=subprocess.PIPE, text=True)
    err = []; RUN[:] = [p]

    def reader():
        for l in p.stderr: err.append(l.replace(key, '***').strip()[:200]); del err[:-20]
    threading.Thread(target=reader, daemon=True).start(); known = set(wars()); t0 = time.time(); bad = 0
    while p.poll() is None:
        time.sleep(45); new = [w for w in wars() if w not in known]
        if new:                                      # new wars take places that are surely not open yet (a war is longer than 2.5 minutes)
            known.update(new); i0 = int((time.time() - t0) / 150) + 3
            for i in range(i0, n): link(i, choose())
            log('mixed in', len(new), 'new wars, now', len(known))
        pl = plan(); again(pl); s = now_slot(pl); bad = bad + 1 if s is None or s[:2] != (start, k) else 0
        if bad >= 2: log('plan says stop'); p.terminate(); break
    p.wait(); log('sender ended', ' | '.join(err[-3:]))


if __name__ == '__main__':
    os.makedirs('wars', exist_ok=True); os.makedirs('keys', exist_ok=True)
    threading.Thread(target=getter, daemon=True).start(); last = []; idle = 0; log('ready, keys:', ' '.join(sorted(os.listdir('keys'))))
    while True:
        pl = plan(); again(pl); s = now_slot(pl)
        if s and len(wars()) >= MIN: send(s, last); idle = 0; time.sleep(6)
        else:
            idle += 1
            if idle % 30 == 1: log('waiting', 'for wars, have %d' % len(wars()) if s else 'for the next slot')
            if idle > 90 and not s: break            # a restart now and then takes the newest program from the repository
            time.sleep(20)
