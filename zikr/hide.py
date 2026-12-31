"""Zikr Minute: makes a video private because a mistake in it is PROVEN (owner, 31 Dec 2026: "private kar dyna jis ma galti hoi"). python zikr/hide.py ITEM; the reason stands in env TEXT.
Only films that stand in zikr/state.json. A planned video loses its publish time. Nothing is ever deleted here."""
import json, os, sys, urllib.parse
sys.path.insert(0, 'zikr'); import up
if __name__ == '__main__':
    name, why = sys.argv[1], os.environ.get('TEXT', '').strip()
    if len(why) < 20: sys.exit('write the proven mistake and its source into text')
    ids = [r['id'] for r in json.load(open('zikr/state.json'))['slots'].values() if r['item'] == name]
    if not ids: sys.exit('no video of ' + name)
    tok = up.login(); h = {'Authorization': 'Bearer ' + tok, 'Content-Type': 'application/json'}; have = {v['id']: v for v in up.mine(tok)}
    for i in ids:
        if i not in have: print('RESULT', i, 'is not on the channel'); continue
        s = up.go(up.API + 'videos?part=status&id=' + i, None, h)['items'][0]['status']; new = {k: s[k] for k in ('license', 'embeddable', 'publicStatsViewable', 'selfDeclaredMadeForKids', 'containsSyntheticMedia') if k in s}; new['privacyStatus'] = 'private'
        up.go(up.API + 'videos?part=status', json.dumps({'id': i, 'status': new}).encode(), h, 'PUT'); s = up.go(up.API + 'videos?part=status&id=' + i, None, h)['items'][0]['status']
        print('RESULT', name, i, 'now', s['privacyStatus'], 'publishAt', s.get('publishAt'), '| reason:', why)
