#!/bin/bash
# Empire Maps LIVE on a small Linux server (Ubuntu/Debian, 1 GB RAM). Run once as root:
#   curl -fsSL https://raw.githubusercontent.com/shehrozimtiaz0797-7/empire-maps-pipeline/main/live/server.sh | bash
# Then type:  empire-key     (asks the YouTube stream key; it is hidden and stays on this server only)
# Live every day 20:00-07:45 Malaysia time. Other commands: empire-start  empire-stop  empire-status
set -e
D=/opt/empirelive; mkdir -p $D/clips
export DEBIAN_FRONTEND=noninteractive
command -v ffmpeg >/dev/null && command -v unzip >/dev/null && command -v python3 >/dev/null || { apt-get update -q </dev/null; apt-get install -y -q ffmpeg unzip python3 curl </dev/null; }
cat > $D/play.py <<'P'
import glob, os, random, subprocess, sys, time
D = os.path.dirname(os.path.abspath(__file__)); os.chdir(D)
REL = 'https://github.com/shehrozimtiaz0797-7/empire-maps-pipeline/releases/download/live-v1'
HOURS = float(os.environ.get('HOURS', 11.75)); SERVER = os.environ.get('SERVER', 'rtmps://a.rtmps.youtube.com/live2'); LEN = 51.2
def get(u, o): return subprocess.run(['curl', '-fsSL', '--retry', '6', '--retry-delay', '5', '-C', '-', '-o', o, u]).returncode == 0
def packs():
    if get(REL + '/packs.txt', 'packs.new'): os.replace('packs.new', 'packs.txt')
    if not os.path.exists('packs.txt'): return
    for p in open('packs.txt').read().split():
        if os.path.exists('clips/%s.done' % p): continue
        if get(REL + '/' + p, p) and subprocess.run(['unzip', '-oq', p, '-d', 'clips']).returncode == 0: open('clips/%s.done' % p, 'w').write('ok')
        if os.path.exists(p): os.remove(p)
def order(clips, n, last=()):
    out, last = [], list(last)
    while len(out) < n:                                    # every question once in a new order, then again in another order
        r = random.sample(clips, len(clips)); r = [c for c in r if c not in last] + [c for c in r if c in last]
        out += r; last = r[-min(40, len(clips) // 3):]
    return out[:n]
if sys.argv[1:] == ['packs']: packs(); print(len(glob.glob('clips/*.ts')), 'videos ready'); sys.exit()
key = open('key').read().strip() if os.path.exists('key') else ''
if len(key) < 10: sys.exit('No stream key yet: type empire-key')
end = time.time() + HOURS * 3600; packs(); clips = [c for c in sorted(glob.glob('clips/*.ts')) if 'q125' not in c]   # q125: border file is wrong for that year
if len(clips) < 10: sys.exit('no clips')
print('live until', time.ctime(end), len(clips), 'clips', flush=True)
while time.time() < end - 20:
    n = max(1, int((end - time.time()) / LEN)); open('list.txt', 'w').write('ffconcat version 1.0\n' + ''.join("file '%s'\nduration %s\n" % (c, LEN) for c in order(clips, n)))
    p = subprocess.run(['ffmpeg', '-hide_banner', '-nostdin', '-loglevel', 'error', '-re', '-f', 'concat', '-safe', '0', '-i', 'list.txt', '-c', 'copy', '-bsf:a', 'aac_adtstoasc', '-flvflags', 'no_duration_filesize', '-f', 'flv', SERVER + '/' + key], stderr=subprocess.PIPE, text=True)
    if p.stderr: print(p.stderr.replace(key, '***')[-600:], flush=True)
    if time.time() < end - 20: print('reconnecting', flush=True); time.sleep(10)
print('done for today', flush=True)
P
cat > /usr/local/bin/empire-key <<'K'
#!/bin/bash
read -r -s -p "Paste the YouTube stream key and press Enter (it stays hidden): " k </dev/tty; echo
[ ${#k} -ge 10 ] || { echo "That does not look like a key. Try again."; exit 1; }
umask 077; printf %s "$k" > /opt/empirelive/key; echo "Saved. Live starts every day at 8 PM Malaysia time. To start now: empire-start"
K
printf '#!/bin/bash\nsystemctl restart --no-block empirelive; echo "Starting. Look at YouTube Studio in one minute."\n' > /usr/local/bin/empire-start
printf '#!/bin/bash\nsystemctl stop empirelive; echo "Stopped."\n' > /usr/local/bin/empire-stop
printf '#!/bin/bash\nsystemctl is-active empirelive; journalctl -u empirelive -n 8 --no-pager; systemctl list-timers empirelive.timer --no-pager | head -2; ls /opt/empirelive/clips/*.ts 2>/dev/null | wc -l\n' > /usr/local/bin/empire-status
chmod +x /usr/local/bin/empire-*
cat > /etc/systemd/system/empirelive.service <<S
[Unit]
Description=Empire Maps live
After=network-online.target
[Service]
WorkingDirectory=$D
ExecStart=/usr/bin/python3 $D/play.py
S
cat > /etc/systemd/system/empirelive.timer <<S
[Unit]
Description=Empire Maps live every day
[Timer]
OnCalendar=*-*-* 12:00:00 UTC
[Install]
WantedBy=timers.target
S
if command -v systemctl >/dev/null && [ -d /run/systemd/system ]; then systemctl daemon-reload; systemctl enable --now empirelive.timer; fi
python3 $D/play.py packs || true
echo; echo "READY. Now type:  empire-key"
