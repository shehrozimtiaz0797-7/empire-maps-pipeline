"""Zikr Minute: films that are public on YouTube also go to the Facebook page and Instagram. Run INSIDE the Composio workbench:
g = {'run_composio_tool': run_composio_tool, 'proxy_execute': proxy_execute}; exec(src, g); g['one']()   # one film per call (up to 3 minutes); again until it prints NOTHING DUE
Ledger: zikr/social.json {item: {at, tt, fb, ig, fails}}; "tt" is written by zikr-tiktok.yml in blocky-nightmares."""
import base64, datetime as dt, json, urllib.request
R = '/repos/shehrozimtiaz0797-7/empire-maps-pipeline'; PAGE, IG = '1491444164062401', '29570111635981217'; FB_ACC, IG_ACC = 'zikr-fb', 'zikr-ig'
TAGS = '#zikr #dua #islamicreminder #subhanallah #hadith #azkar #reels'

def gh(m, p, **k):
    r = proxy_execute(m, R + p, 'github', **k); return r if isinstance(r, tuple) else (r, None)
def read(p):
    r, e = gh('GET', '/contents/' + p, query_params={'ref': 'main'})
    return (json.loads(base64.b64decode(r['content']).decode()), r['sha']) if not e and isinstance(r, dict) and r.get('content') else ({}, None)
def note(item, **kv):
    for n in range(4):
        d, sha = read('zikr/social.json'); d.setdefault(item, {}).update(kv); b = {'message': 'Zikr Minute social: %s %s\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>' % (item, ' '.join(kv)), 'content': base64.b64encode(json.dumps(d, indent=1, ensure_ascii=False).encode()).decode(), 'branch': 'main'}
        if sha: b['sha'] = sha
        if not gh('PUT', '/contents/zikr/social.json', body=b)[1]: return
    raise RuntimeError('ledger not saved: %s %s' % (item, kv))
def find(d, *ks):
    if isinstance(d, dict):
        for k in ks:
            if d.get(k): return d[k]
        d = list(d.values())
    if isinstance(d, list):
        for v in d:
            h = find(v, *ks)
            if h: return h
def public(v):
    try: return urllib.request.urlopen('https://www.youtube.com/oembed?format=json&url=https://www.youtube.com/watch?v=' + v, timeout=20).status == 200
    except Exception: return False
def due(hours=72):
    s, _ = read('zikr/state.json'); led, _ = read('zikr/social.json'); now = dt.datetime.now(dt.timezone.utc); out = []
    for at, r in sorted(s.get('slots', {}).items()):
        t = dt.datetime.fromisoformat(at.replace('Z', '+00:00')); v = led.get(r['item'], {})
        if r.get('url') and dt.timedelta(0) < now - t < dt.timedelta(hours=hours) and not (v.get('fb') and v.get('ig')) and v.get('fails', 0) < 3: out.append((at, r, v))
    return out
def one():
    for at, r, v in due():
        if not public(r['id']): print('not public on YouTube:', r['item'], r['id']); continue
        item, cap = r['item'], r['title'].split(' | ')[0] + '\n\n' + r['about'] + '\n\nHawala: ' + r['hawala'] + '\n\nMere saath parhiye, aur apne pyaron ko bhejiye.\n(Awaz aur manzar AI ki madad se banaye gaye hain.)\n\n' + TAGS; bad = False
        if not v.get('fb'):
            d, e = run_composio_tool('FACEBOOK_PUBLISH_PAGE_REEL', {'page_id': PAGE, 'file_url': r['url'], 'title': r['title'][:250], 'description': cap, 'video_state': 'PUBLISHED', 'is_ai_generated': True}, account=FB_ACC); i = None if e else find(d, 'video_id', 'id')
            if i: note(item, fb=str(i), at=at)
            else: bad = True
            print('Facebook', item, i or str(e)[:300])
        if not v.get('ig'):
            d, e = run_composio_tool('INSTAGRAM_POST_IG_USER_MEDIA', {'ig_user_id': IG, 'video_url': r['url'], 'caption': cap, 'media_type': 'REELS', 'share_to_feed': True}, account=IG_ACC); c = None if e else find(d, 'creation_id', 'id'); i = None
            if c: d, e = run_composio_tool('INSTAGRAM_POST_IG_USER_MEDIA_PUBLISH', {'ig_user_id': IG, 'creation_id': c, 'max_wait_seconds': 110}, account=IG_ACC); i = None if e else find(d, 'id', 'media_id')
            if i: note(item, ig=str(i), at=at)
            else: bad = True
            print('Instagram', item, i or str(e)[:300])
        if bad: note(item, fails=v.get('fails', 0) + 1, at=at)
        return
    print('NOTHING DUE')
