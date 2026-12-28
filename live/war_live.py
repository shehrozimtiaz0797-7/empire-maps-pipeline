"""Empire War LIVE, runs on the owner's small server (server2.sh). Reads live/plan.json: sends a slot to YouTube with its stream key, and nothing outside a slot.
Downloads new wars (release live-v3) in the background and mixes them in while the live runs. Never prints a stream key."""
import datetime, glob, importlib, json, os, random, subprocess, threading, time, urllib.request
D = os.path.dirname(os.path.abspath(__file__)); os.chdir(D)
R = 'shehrozimtiaz0797-7/empire-maps-pipeline'; SERVER = os.environ.get('SERVER', 'rtmps://a.rtmps.youtube.com/live2')
PLAN = os.environ.get('PLAN', 'https://raw.githubusercontent.com/%s/main/live/plan.json' % R)
LIST = os.environ.get('LIST', 'https://api.github.com/repos/%s/releases/tags/live-v4' % R)
LISTV = os.environ.get('LISTV', 'https://api.github.com/repos/%s/releases/tags/live-v5' % R)   # standing pictures (1080x1920) for the Shorts feed, made by war-vert.yml; a slot with "style": "v" plays them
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
        if a <= t < b - 30: return s['start'], str(s.get('key', 'a')), b, 'v' if s.get('style') == 'v' and len(wars('v')) >= MIN else ''


def wars(v=''):
    if v: return sorted(glob.glob('warsv/war-*.ts'))
    # wars4: the same wars in the picture settings of this server's ffmpeg, so that the boards fit between them (war-boards.yml); wars: the first copies, only until wars4 is filled
    w = sorted(glob.glob('wars4/war-*.ts')); return w if len(w) >= MIN else sorted(glob.glob('wars/war-*.ts'))


# ---- the board between two wars: who won, and the viewers who typed an empire in the chat (card.py, card.zip on the release, chat.json on branch "now")
CHAT = os.environ.get('CHAT', 'https://api.github.com/repos/%s/contents/chat.json?ref=now' % R); CARDON = os.environ.get('CARDS', '1') == '1'


def head(f):
    # the settings block (SPS + PPS) of the picture: the board must have exactly the one of the wars, because the picture is copied, not made new
    b = subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-map', '0:v:0', '-c', 'copy', '-frames:v', '1', '-bsf:v', 'filter_units=pass_types=7-8', '-f', 'h264', '-'], capture_output=True, timeout=30).stdout
    return b[:200]


def cards_ok(v=''):
    try: import PIL  # noqa
    except ImportError: return False
    if v: return CARDON and os.path.exists('cardsv/empty.ts') and os.path.exists('cardv.py') and os.path.exists('cardsv/ok')
    return CARDON and len(glob.glob('wars4/war-*.ts')) >= MIN and os.path.exists('cards/empty.ts') and os.path.exists('card.py') and os.path.exists('cards/ok')


def cards_later():
    # in the background, so that the live never waits; when the boards become ready for the first time the program starts again once (about 20 seconds)
    before = cards_ok()
    while len(glob.glob('wars4/war-*.ts')) < max(MIN, min(12, int(os.environ.get('ENOUGH', 12)))): time.sleep(20)
    now = cards_ready()
    if now and not before:
        log('boards ready, one restart'); [q.terminate() for q in RUN]; time.sleep(2); os._exit(0)
    while len(wars('v')) < MIN: time.sleep(20)
    log('standing boards', 'ready' if cards_ready('v') else 'off')


def cards_ready(v=''):
    # first use on this server: Pillow and the board files; any problem = the live simply runs without boards
    if not CARDON: return False
    try:
        try: import PIL  # noqa
        except ImportError:
            subprocess.run('apt-get update -q; DEBIAN_FRONTEND=noninteractive apt-get install -y -q python3-pil', shell=True, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=400)
        a = [x for x in fetch(LIST).get('assets', []) if x['name'] == 'card.zip']; mark = str(a[0]['id']) if a else ''
        if a and not (os.path.exists('card/id') and open('card/id').read() == mark):
            if subprocess.run(['curl', '-fsSL', '-o', 'card.zip', a[0]['browser_download_url']]).returncode == 0:
                import zipfile
                os.makedirs('card', exist_ok=True); zipfile.ZipFile('card.zip').extractall('card'); open('card/id', 'w').write(mark)
        m = 'card' + v; c = 'cards' + v
        subprocess.run(['curl', '-fsSL', '--max-time', '30', '-o', m + '_new.py', os.environ.get('CARDPY', 'https://raw.githubusercontent.com/%s/main/live/' % R + 'card.py').replace('card.py', m + '.py')], check=True); os.replace(m + '_new.py', m + '.py')
        card = importlib.import_module(m)
        os.makedirs(c, exist_ok=True); card.build('card', os.path.abspath(c + '/new.ts'), None, {}, 0); w = wars(v)
        if not w or not head(c + '/new.ts') or head(c + '/new.ts') != head(w[0]):
            log('boards off: other picture settings than the wars'); os.path.exists(c + '/ok') and os.replace(c + '/ok', c + '/not_ok'); return False
        os.replace(c + '/new.ts', c + '/empty.ts'); open(c + '/ok', 'w').write('1'); return True
    except Exception as e: log('no boards:', type(e).__name__, str(e)[:120]); return False


def winner(w):
    # who wins this war: from number 101 the winners take turns (war.new_sim), before that winners.json knows
    n = os.path.basename(w)[4:7]
    if n.isdigit() and int(n) > 100: return ['rome', 'caliphate', 'persia', 'ottoman', 'viking', 'russia', 'frank', 'egypt', 'carthage', 'byzantine', 'mongol', 'poland'][int(n) % 12]
    try: return json.load(open('card/winners.json')).get(n)
    except Exception: return None


def teams():
    try:
        q = urllib.request.Request(CHAT, headers={'User-Agent': 'empire-live', 'Accept': 'application/vnd.github.raw+json'})
        with urllib.request.urlopen(q, timeout=20) as r: c = json.loads(r.read().decode())
        t = {}
        for p in c.get('people', []): t.setdefault(p['e'], []).append(p['n'])
        if c.get('hello'): t['_hello'] = [p['n'] for p in c['hello']]      # wrote something else in the chat: the board says hello
        return t
    except Exception as e: log('chat not readable:', type(e).__name__); return {}


def boards(p, seq, ends, v=''):
    # while the live runs: about 35 s before a war ends make the board that follows it. seq[i] = war file or None (board); ends[i] = second at which it ends
    card = importlib.import_module('card' + v)
    t0 = time.time(); i = 0
    while p.poll() is None and i < len(seq) - 1:
        if seq[i] is None: i += 1; continue
        wait = t0 + ends(i) - 35 - time.time()
        if wait > 0: time.sleep(min(wait, 5)); continue
        if wait > -30:
            try:
                win = winner(seq[i]); tm = teams(); f = os.path.abspath('cards%s/%d.ts' % (v, i % 6))
                card.build('card', f, win, tm, i // 2); link_to(i + 1, f); log('board', win, sum(map(len, tm.values())), 'names')
            except Exception as e: log('board failed:', type(e).__name__, str(e)[:120])
        i += 1


def link_to(i, f): os.symlink(f, 'q/nextb'); os.replace('q/nextb', 'q/%04d.ts' % i)


LEN = {}


def length(f):
    if f not in LEN:
        try: LEN[f] = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', f], capture_output=True, text=True, timeout=30).stdout)
        except Exception: LEN[f] = 260.
    return LEN[f]


def vert():
    try: return fetch(LISTV).get('assets', [])
    except Exception: return []


def getter():
    while True:
        try:
            for a, d in [(a, 'wars4') for a in fetch(LIST).get('assets', [])] + [(a, 'warsv') for a in vert()]:
                have = {os.path.basename(w) for w in glob.glob(d + '/war-*.ts')}
                if not (a['name'].startswith('war-') and a['name'].endswith('.ts') and a.get('state') == 'uploaded') or a['name'] in have: continue
                st = os.statvfs('.')
                if st.f_bavail * st.f_frsize < a['size'] + 2e9: log('disk nearly full, no more wars'); break
                f = d + '/' + a['name'] + '.part'
                ok = subprocess.run(['curl', '-fsSL', '--limit-rate', '20M', '-o', f, a['browser_download_url']]).returncode == 0
                if ok and os.path.getsize(f) == a['size']: os.replace(f, d + '/' + a['name']); log('new war', a['name'])
        except Exception as e: log('list not readable:', type(e).__name__)
        time.sleep(300)


def send(slot, last):
    start, k, end, v = slot; kf = 'keys/' + k
    key = open(kf).read().strip() if k in ('a', 'b', 'c') and os.path.exists(kf) else ''
    if len(key) < 10: log('no stream key', k); time.sleep(30); return
    os.makedirs('q', exist_ok=True)

    base = os.path.dirname(wars(v)[0])                # one live uses one folder only: the two folders have different picture settings

    def pool():                                      # the wars with comebacks (from 101) alone as soon as there are enough of them
        w = sorted(glob.glob(base + '/war-*.ts')); n = [x for x in w if x[-7:-3] > '-100']; return n if len(n) >= 24 else w

    def choose():                                    # a war that was not on for a while
        r = pool(); m = max(1, len(r) * 2 // 3); c = [w for w in r if w not in last[-m:]] or r
        win = lambda w: winner(w) or w; near = {win(w) for w in last[-3:]}      # not the same winner again within three wars
        w = random.choice([w for w in c if win(w) not in near] or [w for w in r if win(w) not in near and w not in last[-6:]] or c); last.append(w); del last[:-200]; return os.path.abspath(w)

    def link(i, w): os.symlink(w, 'q/next'); os.replace('q/next', 'q/%04d.ts' % i)
    # q/0000.ts, 0001.ts ... are links: ffmpeg opens them one by one, so a later link can still get a newly downloaded war
    has = cards_ok(v); step = 2 if has else 1; empty = os.path.abspath('cards%s/empty.ts' % v); short = 55 if v else 120
    n = (int((end - time.time()) / short) + 3) * step; seq = [None] * n
    for x in ('q/next', 'q/nextb'):
        if os.path.islink(x): os.unlink(x)

    def fill(i0):
        for i in range(i0, n):
            if step == 2 and i % 2: link_to(i, empty)
            else: seq[i] = choose(); link(i, seq[i])
    fill(0); ends = lambda i: sum(12. if seq[q] is None else length(seq[q]) for q in range(i + 1))
    with open('q/list.txt', 'w') as f: f.write('ffconcat version 1.0\n' + ''.join("file '%04d.ts'\n" % i for i in range(n)))
    log('LIVE slot', start, 'key', k, 'until', time.strftime('%H:%M UTC', time.gmtime(end)), len(wars(v)), 'wars', 'standing' if v else '')
    p = subprocess.Popen(['ffmpeg', '-hide_banner', '-nostdin', '-loglevel', 'error', '-re', '-f', 'concat', '-safe', '0', '-i', 'q/list.txt', '-map', '0:v:0', '-map', '0:a:0', '-c:v', 'copy',
                          # the sound is made new as ONE even stream: copied sound came 1 ms after its neighbour where two wars meet, and YouTube then crackled until the end of the live
                          '-af', 'aresample=async=1:min_hard_comp=0.008:first_pts=0', '-c:a', 'aac', '-aac_coder', 'twoloop', '-b:a', '320k', '-ar', '48000', '-ac', '2',
                          '-t', '%d' % (end - time.time()), '-flvflags', 'no_duration_filesize', '-f', 'flv', SERVER + '/' + key], stderr=subprocess.PIPE, text=True)
    err = []; RUN[:] = [p]

    def reader():
        for l in p.stderr: err.append(l.replace(key, '***').strip()[:200]); del err[:-20]
    threading.Thread(target=reader, daemon=True).start()
    if has: threading.Thread(target=boards, args=(p, seq, ends, v), daemon=True).start()
    known = set(pool()); t0 = time.time(); bad = 0
    while p.poll() is None:
        time.sleep(45); new = [w for w in pool() if w not in known]
        if new:                                      # new wars take places that are surely not open yet (a war is longer than 2.5 minutes)
            known.update(new); i0 = (int((time.time() - t0) / (short * 1.25)) + 3) * step
            fill(i0)
            log('mixed in', len(new), 'new wars, now', len(known))
        pl = plan(); again(pl); s = now_slot(pl); bad = bad + 1 if s is None or s[:2] != (start, k) else 0
        if bad >= 2: log('plan says stop'); p.terminate(); break
    p.wait(); log('sender ended', ' | '.join(err[-3:]))


if __name__ == '__main__':
    os.makedirs('wars', exist_ok=True); os.makedirs('wars4', exist_ok=True); os.makedirs('warsv', exist_ok=True); os.makedirs('keys', exist_ok=True)
    threading.Thread(target=getter, daemon=True).start(); last = []; idle = 0; threading.Thread(target=cards_later, daemon=True).start(); log('ready, keys:', ' '.join(sorted(os.listdir('keys'))))
    while True:
        pl = plan(); again(pl); s = now_slot(pl)
        if s and len(wars(s[3])) >= MIN: send(s, last); idle = 0; time.sleep(6)
        else:
            idle += 1
            if idle % 30 == 1: log('waiting', 'for wars, have %d' % len(wars()) if s else 'for the next slot')
            if idle > 90 and not s: break            # a restart now and then takes the newest program from the repository
            time.sleep(20)
