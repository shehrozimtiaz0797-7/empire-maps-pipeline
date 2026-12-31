"""Checks the items before they may be used: every Arabic line must stand letter by letter in the source it names (hadith-api / quran-api texts), plus lengths and form. python zikr/check.py"""
import json, os, re, sys, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
CDN = 'https://raw.githubusercontent.com/fawazahmed0/'; C = {}
SC = {'arch', 'arch-dawn', 'sea', 'palm', 'desert', 'lamps', 'mihrab', 'scale'}; BE = {'beads', 'beads-green', 'beads-pearl', 'beads-black', 'beads-blue'}

def get(u):
    if u not in C: C[u] = json.load(urllib.request.urlopen(CDN + u, timeout=120))
    return C[u]
def source(b, n):
    if b == 'quran':
        c, v = map(int, n.split(':')); return next(x['text'] for x in get('quran-api/1/editions/ara-quransimple.min.json')['quran'] if x['chapter'] == c and x['verse'] == v)
    return ' '.join(x['text'] for x in get('hadith-api/1/editions/ara-%s.min.json' % b)['hadiths'] if str(x['hadithnumber']) == n)       # Muslim: the running number of this collection, not the printed one
def bare(t):
    t = re.sub('[\u0610-\u061a\u064b-\u065f\u0670\u06d6-\u06ed\u0640]', '', t)
    for a, b in (('أإآٱ', 'ا'), ('ىی', 'ي'), ('ؤ', 'و'), ('ئ', 'ي'), ('کك', 'ك')):
        for c in a: t = t.replace(c, b)
    return re.sub('[^\u0621-\u064a]', '', t.replace('ء', ''))
def check(it):
    E = []; src = [bare(source(*v)) for v in it['verify']]
    if not src: E.append('no source')
    for x in it['recite']:
        if not any(bare(x['ar']) in s for s in src): E.append('Arabic not in the source: ' + x['ar'])
        if len(bare(x['ar'])) > 36: E.append('Arabic line too long (%d letters)' % len(bare(x['ar'])))
        if len(re.findall('[\u064b-\u0652\u0670]', x['ar'])) < .5 * len(bare(x['ar'])): E.append('vowel marks missing: ' + x['ar'])
    if len(it['title']) > 92: E.append('title too long')
    if len(it['hook']) != 3 or not 2 <= len(it['intro']) <= 5 or not 1 <= len(it['meaning']) <= 5: E.append('number of lines')
    s = it['scenes']
    if len(s) != 4 or s[2] not in BE or any(x not in SC for x in (s[0], s[1], s[3])) or 'scale' in (s[0], s[3]): E.append('scenes')
    if it.get('times', 3) not in (1, 2, 3) or it.get('times', 3) > 1 and len(it['recite']) > 2: E.append('times: more than 2 Arabic lines are said once')
    scr = it['hook'] + [it.get('source', '')] + [x[k] for x in it['intro'] + it['meaning'] for k in ('big', 'small')] + [x['tr'] for x in it['recite']] + [it['end'][k] for k in 'abc']
    for x in scr:
        if re.search('[^ -~…–’ﷺ]', x): E.append('a sign on the screen that the font does not have: ' + x)
    for k in ('hook_ur', 'source', 'about', 'hawala', 'tags', 'end'):
        if not it.get(k): E.append(k + ' missing')
    return E
if __name__ == '__main__':
    bad = 0; T = {}
    import make
    for f, it in make.items().items():
        e = check(it); t = it['title']; e += ['same title as ' + T[t]] if t in T else []; T[t] = f; print(f, 'OK' if not e else e); bad += bool(e)
    sys.exit(bad > 0)
