"""Voice-over for each line.

Providers:
  free        Microsoft Edge neural voices via the `edge-tts` package. No key, no cost.
  elevenlabs  ElevenLabs API, best quality. Needs ELEVENLABS_API_KEY.
  openrouter  ElevenLabs voices through OpenRouter. Needs OPENROUTER_API_KEY.
  files       Your own recordings: voices/line01.mp3, line02.mp3 ... next to the skit file.
  none        No voice: captions + sound effects only (talk animation is faked).

Keys are read only from environment variables and are never written to disk.
Every generated line is cached in .voice-cache/, so re-rendering never pays twice.
"""
import hashlib
import json
import os
import shutil
import subprocess
import urllib.request

RATE = 44100

DEFAULTS = {  # a different default voice for each cast slot
    'free': ['en-US-GuyNeural', 'en-US-ChristopherNeural', 'en-US-AnaNeural', 'en-US-JennyNeural'],
    'elevenlabs': ['pNInz6obpgDQGcFmaJgB', 'JBFqnCBsd6RMkjVDRZzb', 'IKne3meq5aSn9XLyUdCD', 'EXAVITQu4vr4xnSDxMaL'],
    'openrouter': ['george', 'callum', 'charlie', 'george'],
}


def ffmpeg_bin():
    exe = shutil.which('ffmpeg')
    if exe:
        return exe
    try:  # ChatGPT / notebook sandboxes often ship ffmpeg inside imageio-ffmpeg
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        raise SystemExit('ffmpeg not found. Install it (https://ffmpeg.org/download.html) or `pip install imageio-ffmpeg`.')


def _post(url, headers, body):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers=headers, method='POST')
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        msg = e.read()[:300].decode('utf8', 'replace')
        raise SystemExit(f'Voice API error {e.code}: {msg}')


def _free(text, v, out):
    if os.environ.get('SSL_CERT_FILE'):  # corporate / sandbox proxies (must run before edge_tts loads)
        try:
            import certifi
            certifi.where = lambda: os.environ['SSL_CERT_FILE']
        except ImportError:
            pass
    try:
        import edge_tts
    except ImportError:
        raise SystemExit('Free voice needs: pip install edge-tts')
    import asyncio
    kw = {k: v[k] for k in ('rate', 'pitch') if v.get(k)}
    asyncio.run(edge_tts.Communicate(text, v['id'], **kw).save(out))


def _elevenlabs(text, v, out):
    key = os.environ.get('ELEVENLABS_API_KEY')
    if not key:
        raise SystemExit('Set ELEVENLABS_API_KEY first (ElevenLabs -> Profile -> API keys).')
    body = {'text': text, 'model_id': v.get('model') or 'eleven_multilingual_v2',
            'voice_settings': {'stability': 0.35, 'similarity_boost': 0.8, 'style': 0.45}}
    data = _post(f"https://api.elevenlabs.io/v1/text-to-speech/{v['id']}?output_format=mp3_44100_128",
                 {'xi-api-key': key, 'Content-Type': 'application/json'}, body)
    open(out, 'wb').write(data)


def _openrouter(text, v, out):
    key = os.environ.get('OPENROUTER_API_KEY')
    if not key:
        raise SystemExit('Set OPENROUTER_API_KEY first (openrouter.ai -> Keys).')
    data = _post('https://openrouter.ai/api/v1/audio/speech',
                 {'Authorization': 'Bearer ' + key, 'Content-Type': 'application/json'},
                 {'model': v.get('model') or 'elevenlabs/eleven-v3', 'voice': v['id'], 'input': text,
                  'response_format': 'mp3'})
    open(out, 'wb').write(data)


PROVIDERS = {'free': _free, 'elevenlabs': _elevenlabs, 'openrouter': _openrouter}


def voice_for(provider, member, slot):
    """member = cast entry. Its "voice" may hold one setting per provider."""
    cfg = dict(member.get('voice', {}))
    pool = DEFAULTS.get(provider, [''])
    vid = cfg.get(provider) or pool[slot % len(pool)]
    return {'id': vid, 'rate': cfg.get('rate'), 'pitch': cfg.get('pitch') if provider == 'free' else None,
            'model': cfg.get('model'), 'cartoon': float(cfg.get('cartoon', 1.0)), 'speed': float(cfg.get('speed', 1.0))}


def make_line(provider, text, v, cache_dir, src_file=None):
    """Returns path to a clean mono 44.1 kHz WAV (silence trimmed, cartoon pitch + speed applied)."""
    os.makedirs(cache_dir, exist_ok=True)
    tag = hashlib.sha1(json.dumps([provider, text, v], sort_keys=True).encode()).hexdigest()[:16]
    raw, wav = os.path.join(cache_dir, tag + '.mp3'), os.path.join(cache_dir, tag + '.wav')
    if os.path.exists(wav):
        return wav
    if provider == 'files':
        raw = src_file
    elif not os.path.exists(raw):
        tmp = raw + '.part'
        PROVIDERS[provider](text, v, tmp)
        if not os.path.exists(tmp) or os.path.getsize(tmp) < 500:
            raise SystemExit('Voice service returned no audio. Check your internet / key and try again.')
        os.replace(tmp, raw)
    p, sp = v['cartoon'], v['speed']
    af = ['silenceremove=start_periods=1:start_threshold=-45dB',
          'areverse', 'silenceremove=start_periods=1:start_threshold=-45dB', 'areverse']
    if abs(p - 1) > 0.01:   # higher = squeakier cartoon voice
        af += [f'asetrate={int(RATE * p)}', f'aresample={RATE}', f'atempo={1 / p:.4f}']
    if abs(sp - 1) > 0.01:
        af += [f'atempo={sp:.4f}']
    subprocess.run([ffmpeg_bin(), '-y', '-v', 'error', '-i', raw, '-af', ','.join(af), '-ac', '1', '-ar', str(RATE), wav],
                   check=True)
    return wav
