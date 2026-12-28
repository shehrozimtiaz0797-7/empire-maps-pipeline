"""Makes card.zip for the board between two wars (card.py): background, shields, fonts, three sounds, and winners.json (who wins each finished war).
python card_assets.py <voice folder with card1-3.mp3> <background.png frame of a war> <out folder> <war numbers, comma separated>   Same needs as war.py."""
import json, os, shutil, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageFilter
import importlib.util as _iu   # war.so stands beside war.py, so a plain import would take the wrong file
_sp = _iu.spec_from_file_location('war_py', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'war.py')); W = _iu.module_from_spec(_sp); _sp.loader.exec_module(W)
vd, fr, out, nums = sys.argv[1:5]; os.makedirs(out, exist_ok=True); SR = W.SR
b = Image.open(fr).convert('RGB').crop((60, 60, 1500, 870)).resize((1920, 1080)).filter(ImageFilter.GaussianBlur(9)); a = np.asarray(b).astype(np.float32) * .34 + np.array([6, 8, 18]); Image.fromarray(a.clip(0, 255).astype(np.uint8)).save(out + '/base.png')
for i, e in enumerate(W.E):
    for n, s in (('s_', 80), ('big_', 160)): q = W.shield(i, s); al = np.maximum(q[..., 3:], 1) / 255; Image.fromarray(np.dstack([(q[..., :3] / al).clip(0, 255), q[..., 3:]]).astype(np.uint8), 'RGBA').save(f'{out}/{n}{e[0]}.png')
for w in (600, 700, 800): shutil.copy(f'{W.HERE}/Barlow-{w}.ttf', out)
sys.path.insert(0, os.path.join(W.HERE, '..', 'music')); import tunes; from voicefirst import under
n0 = tunes.Song.note; tunes.Song.note = lambda o, p, *a, **k: None if p in (-1, 116) else n0(o, p, *a, **k); tunes.Song.hit = lambda o, *a: None; tunes.drums = lambda o: np.zeros((int((o.X.T + 3) * SR), 2))
for q in (1, 2, 3):
    n = 12 * SR; tunes.make(30, out + '/m.wav', drop=9, hit=27, pick=(5, 8, 7)[q - 1], start2=8); m = W.rd(out + '/m.wav', 2, 'highpass=f=130,highpass=f=130,lowpass=f=4500')[5 * SR:5 * SR + n]; v = np.zeros(n); x = W.rd(f'{vd}/card{q}.mp3'); y = np.where(abs(x) > .01)[0]; x = x[y[0]:y[-1] + 2400][:n - int(.8 * SR)]; v[int(.5 * SR):int(.5 * SR) + len(x)] = x
    v *= .16 / np.sqrt((v[abs(v) > .01] ** 2).mean()); z = under(v, m, SR, -23, -14) + v[:, None]; k = int(.3 * SR); z[:k] *= np.linspace(0, 1, k)[:, None]; z[-k:] *= np.linspace(1, 0, k)[:, None]; z *= min(1, .8 / abs(z).max())
    with wave.open(out + '/r.wav', 'wb') as f: f.setnchannels(2); f.setsampwidth(2); f.setframerate(SR); f.writeframes((z * 32000).astype('<i2').tobytes())
    print('sound', q, 'voice %.1f s' % (len(x) / SR)); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', out + '/r.wav', '-af', f'loudnorm=I=-15.5:TP=-2,aresample={SR}', '-ar', str(SR), f'{out}/sound{q}.flac'], check=True)
for f in ('m.wav', 'r.wav'): os.remove(f'{out}/{f}')
win = {}
for s in filter(None, nums.split(',')):   # the same choice of seed as war.make()
    num = int(s)
    if num > 100: win['%03d' % num] = W.E[[0, 9, 4, 2, 8, 11, 7, 5, 1, 6, 3, 10][num % 12]][0]; continue   # as in war.new_sim()
    fr_ = int(np.random.default_rng(num).integers(5400, 6700)); best = None
    for q in range(9):
        r = W.trial(num * 100 + q, fr_)
        if r[0]: best = r; break
        if best is None and r[1] < fr_ * 1.49 and r[2]: best = r
    win['%03d' % num] = best[4]; print(num, best[4], flush=True)
json.dump(win, open(out + '/winners.json', 'w'))
