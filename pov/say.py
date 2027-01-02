"""Voice test for a new family safety story (sample, no upload). One Gemini request per line; a second look by ear."""
import base64, json, os, re, subprocess, sys, time, urllib.request
sys.path.insert(0, 'src'); sys.path.insert(0, 'zikr'); import gvoice, numpy as np
L = json.load(open('pov/lines.json')); os.makedirs('pv', exist_ok=True); R = []
for i, l in enumerate(L):
    x = None
    for k in range(3):
        try: x = gvoice._ask('Perform this line like an actor in a tense family drama, in natural everyday Pakistani Urdu. %s Say only the line:\n%s' % (l['how'], l['ur']), l['voice']); break
        except Exception as e: print('RESULT', i, 'try', k, e, flush=True); time.sleep(22)
    p = 'pv/l%02d.wav' % i
    if x is None:
        v = {'man': 'ur-IN-SalmanNeural', 'hamza': 'ur-PK-AsadNeural', 'ammi': 'ur-PK-UzmaNeural'}[l['s']]; subprocess.run(['edge-tts', '--voice', v, '--text', l['ur'], '--write-media', 'pv/t.mp3'], check=True); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', 'pv/t.mp3', '-ar', '48000', '-ac', '1', p], check=True); R.append('edge')
    else:
        a = np.where(np.abs(x) > .02)[0]; x = x[max(0, a[0] - 900):a[-1] + 2400]; subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', '24000', '-ac', '1', '-i', '-', '-ar', '48000', p], input=x.astype('<f4').tobytes(), check=True); R.append('gemini')
    d = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', p], capture_output=True, text=True).stdout); print('RESULT line', i, l['s'], R[-1], round(d, 2), flush=True); time.sleep(8)
try:
    import voice; h = voice.hear(['pv/l%02d.wav' % i for i in range(len(L))]); json.dump(h, open('pv/heard.json', 'w'), ensure_ascii=False)
    for l, q in zip(L, h or []): print('RESULT heard', round(voice.like(l['ur'], q.get('text', '')), 2), q.get('text'), '|', q.get('note'))
except Exception as e: print('RESULT not heard', e)
