"""Voice test for a new family safety story (sample, no upload). One Gemini request per person (only the spoken words are sent), cut at the pauses, then heard again."""
import base64, json, os, shutil, subprocess, sys, time
sys.path.insert(0, 'src'); sys.path.insert(0, 'zikr'); import gvoice, voice
L = json.load(open('pov/lines.json')); os.makedirs('pv', exist_ok=True); json.dump(L, open('pv/lines.json', 'w'), ensure_ascii=False)
E = {'man': 'ur-IN-SalmanNeural', 'hamza': 'ur-PK-AsadNeural', 'ammi': 'ur-PK-UzmaNeural'}
def edge(i, l):
    subprocess.run(['edge-tts', '--voice', E[l['s']], '--rate', '+6%', '--text', l['ur'], '--write-media', 'pv/t.mp3'], check=True)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', 'pv/t.mp3', '-af', 'silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse', '-ar', '48000', '-ac', '1', 'pv/l%02d.wav' % i], check=True)
for who in ('ammi', 'man', 'hamza'):
    N = [i for i, l in enumerate(L) if l['s'] == who]; todo = N
    for k in range(3):
        if not todo: break
        try:
            d = 'tmp_%s_%d' % (who, k); os.makedirs(d, exist_ok=True); gvoice.speak([L[i]['ur'] for i in todo], d, L[todo[0]]['voice'], 1.04)
            f = [d + '/l%d.wav' % j for j in range(len(todo))]; h = voice.hear(f) or []; left = []
            for j, i in enumerate(todo):
                s = voice.like(L[i]['ur'], h[j]['text']) if h else 0; print('RESULT', who, i, 'try', k, round(s, 2), h[j]['text'] if h else 'nobody listened', flush=True); shutil.copy(f[j], 'pv/l%02d.wav' % i)
                if h and s < .85: left.append(i)
            todo = left
        except Exception as e: print('RESULT', who, 'try', k, str(e)[:200], flush=True)
        time.sleep(30)
    for i in todo: edge(i, L[i]); print('RESULT', who, i, 'edge voice', flush=True)
