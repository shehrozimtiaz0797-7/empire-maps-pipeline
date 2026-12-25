"""python make.py <spec.json> <out.mp4> [--stills t1,t2 dir]   Makes one ENGRAVING Short (see README.md)."""
import json, os, re, shutil, subprocess, sys
import common
HERE = os.path.dirname(os.path.abspath(__file__))

def timeline(spec, voice):
    t = .1; L = []
    for i, (b, v) in enumerate(zip(spec['beats'], voice)):
        w0 = v['words'][0][1]; off = t - w0 + .03
        l = dict(t=round(t, 3), off=round(off, 3), text=v['text'], words=[[w, round(a + off, 3), round(d, 3)] for w, a, d in v['words']])
        l['toks'] = common.tokens(l); l['slips'] = common.slips(l['toks']); L.append(l)
        t = l['words'][-1][1] + l['words'][-1][2] + b.get('gap', .3)
    return dict(lines=L, DUR=round(t + 1.5, 2))

def when(line, w, default=None):
    """time of a spoken word (first one that contains w)"""
    if w:
        for k in line['toks']:
            if re.sub(r'\W', '', w).lower() in re.sub(r'\W', '', k['s']).lower(): return k['t']
        raise ValueError(f'word "{w}" is not in: {line["text"]}')
    return default

def plan(spec, tl):
    """absolute times of every action + the sound events"""
    ev = []; A = []; cur = None; B = spec['beats']; L = tl['lines']
    for i, (b, l) in enumerate(zip(B, L)):
        end = L[i + 1]['t'] if i + 1 < len(L) else tl['DUR']; a = dict(t=l['t'], end=end)
        if b.get('year'): a['year'] = str(b['year']); a['sub'] = b.get('sub', ''); a['yt'] = l['t'] if not b.get('year_word') else when(l, b['year_word'])
        if b.get('spin'): a['spin'] = b['spin']; ev.append(('spin', l['t'] + .2, max(.6, end - l['t'] - .4)))
        m = b.get('map')
        if m is not None:
            if cur is None or m != cur:
                hit = when(l, b.get('hit'), l['t'] + min(1.4, (end - l['t']) * .45)) if cur is not None else l['t'] - .2
                a['map'] = m; a['hit'] = hit; a['from'] = cur
                if cur is None: ev += [('cut', max(0, hit), 1.2), ('hit', hit + .1, .5)]
                else: ev += [('cut', hit - .75, .72), ('hit', hit, 1.0)]
            cur = m
        if b.get('erase'): a['erase'] = when(l, b['erase']) - .05; ev.append(('erase', a['erase'], 1.35))
        if b.get('strike'): a['strike'] = when(l, b['strike']); ev += [('cut', a['strike'], .35), ('cut', a['strike'] + .3, .35)]
        if b.get('sheet'): a['sheet'] = dict(b['sheet'], a=l['t'] + .15, o=end - .3); ev += [('sheet', l['t'] + .12, 1), ('paper', end - .3, 1)]
        for n in b.get('notes') or []: n['t'] = when(l, n['word']) - .1; ev.append(('note', n['t'], 1))
        for j, c in enumerate(b.get('cities') or []): c['t'] = when(l, c['word']) - .1 if c.get('word') else l['t'] + .7 + j * .25; ev.append(('label', c['t'], 1))
        if b.get('hot'): a['hot'] = [[k, when(l, w)] for k, w in b['hot'].items()]
        if b.get('mood'): ev.append((b['mood'], a.get('hit', l['t']), end - l['t']))
        a['cities'] = b.get('cities') or []; a['notes'] = b.get('notes') or []; A.append(a)
    tl['music'] = L[1]['t'] - .25 if len(L) > 1 else 0
    return A, sorted(ev, key=lambda e: e[1])

def main():
    sp, out = sys.argv[1:3]; spec = json.load(open(sp)); work = os.path.join(os.path.dirname(os.path.abspath(out)), 'work'); shutil.rmtree(work, ignore_errors=True); os.makedirs(work)
    if spec.get('page'):      # a hand-made film with its own page, voice and timeline
        src = os.path.join(HERE, spec['page']); shutil.copytree(src, os.path.join(work, 'film')); film = os.path.join(work, 'film'); tl = json.load(open(os.path.join(film, 'tl.json')))
        import base64; voice = []
        for i, l in enumerate(json.load(open(os.path.join(film, 'v.json')))): p = os.path.join(work, f'l{i}.mp3'); open(p, 'wb').write(base64.b64decode(l['mp3'])); voice.append(dict(mp3=p))
        ev = json.load(open(os.path.join(film, 'sound.json'))); tl['music'] = tl['lines'][1]['t'] - .25
        h = open(os.path.join(film, 'index.html')).read().replace('../../fonts/', 'fonts/'); open(os.path.join(film, 'index.html'), 'w').write(h)
    else:
        import geo
        film = os.path.join(work, 'film'); os.makedirs(film); g = geo.build(spec); voice = common.speak([b['say'] for b in spec['beats']], work, spec.get('voice'), spec.get('rate', '+6%'))
        tl = timeline(spec, voice); acts, ev = plan(spec, tl)
        json.dump(dict(hero=spec['hero'], hook=spec.get('hook', 'erase'), hook_map=spec.get('hook_map'), note=spec.get('note', ''), zoom_max=spec.get('zoom_max'), acts=acts, lines=[dict(t=l['t'], slips=l['slips']) for l in tl['lines']], DUR=tl['DUR'], geo=g), open(os.path.join(film, 'film.json'), 'w'), ensure_ascii=False)
        print('width', g['width_km'], 'km; seconds', tl['DUR'])
        if not 15 <= tl['DUR'] <= 58: raise SystemExit(f'length {tl["DUR"]} s is outside 15-58 s')
        for l in tl['lines']: print(l['t'], ' | '.join(' / '.join(' '.join(w['s'] for w in r) for r in s['rows']) for s in l['slips']))
    if '--stills' in sys.argv: k = sys.argv.index('--stills'); subprocess.run(['node', os.path.join(HERE, 'render.mjs'), film, 'x', '30', '--stills', sys.argv[k + 1], sys.argv[k + 2]], check=True); return
    wav, vid = os.path.join(work, 'mix.wav'), os.path.join(work, 'video.mp4')
    common.soundtrack(tl, voice, ev, wav); subprocess.run(['node', os.path.join(HERE, 'render.mjs'), film, vid, '30'], check=True)
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', vid, '-i', wav, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11', '-ar', '48000', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out], check=True)
    d = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', out], capture_output=True, text=True, check=True).stdout)
    if abs(d - tl['DUR']) > .5: raise SystemExit(f'bad length {d} (wanted {tl["DUR"]})')
    json.dump({k: spec[k] for k in ('id', 'title', 'description', 'tags')}, open(os.path.join(os.path.dirname(os.path.abspath(out)), 'script.json'), 'w'), ensure_ascii=False, indent=1)
    print('done', out, round(d, 2), 's', os.path.getsize(out) // 1048576, 'MB')
if __name__ == '__main__': main()
