"""Next Empire War lives. Run in the Composio workbench (needs run_composio_tool). Safe to run again: it makes only what is missing.
Every live is 710 minutes, the next one starts 12 hours after the last start (10 minutes break). Keys take turns a, b, c.
The stream IDs below are not stream keys. Never ask YouTube for the part "cdn" of a stream."""
import json, time, base64, calendar
YT = 'empire-maps'; GH = 'main'; OWNER = 'shehrozimtiaz0797-7'; REPO = 'empire-maps-pipeline'; PLAN = 'live/plan.json'
P = 'VdXw8lLp-Ap4OQR_S2LmRA'
SID = {'a': P + '1798368370301735', 'b': P + '1798392378225598', 'c': P + '1798393277379622'}
AFTER = {'a': 'b', 'b': 'c', 'c': 'a'}
TITLE = 'EMPIRE WAR LIVE \u2694\ufe0f 12 Empires, Only One Survives!'
THUMB = 'https://raw.githubusercontent.com/shehrozimtiaz0797-7/empire-maps-pipeline/main/live/thumb.jpg'
ts = lambda s: calendar.timegm(time.strptime(s[:19], '%Y-%m-%dT%H:%M:%S'))
iso = lambda t: time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(t))

def call(slug, args, acc):
    r, e = run_composio_tool(slug, args, account=acc)
    if e or not isinstance(r, dict) or r.get('error'): raise RuntimeError('%s: %s' % (slug, str(e or r)[:400]))
    return r['data']

def read_plan():
    d = call('GITHUB_GET_REPOSITORY_CONTENT', {'owner': OWNER, 'repo': REPO, 'path': PLAN, 'ref': 'main'}, GH)
    d = d.get('content') if isinstance(d.get('content'), dict) else d
    return json.loads(base64.b64decode(d['content'])), d['sha']

def lives(dry=False):
    plan, sha = read_plan(); now = time.time(); made = []
    if plan.get('stop'): return print('STOPPED: "stop" is true in the plan, nothing made')
    bl = call('YOUTUBE_LIST_LIVE_BROADCASTS', {'part': 'id,snippet,contentDetails,status', 'mine': True, 'maxResults': 25}, YT)['items']
    active = {s['id'] for s in call('YOUTUBE_LIST_LIVE_STREAMS', {'part': 'id,snippet,status', 'mine': True, 'maxResults': 10}, YT)['items'] if s['status']['streamStatus'] == 'active'}
    planned = {s['video'] for s in plan['slots']}
    # an old live that was never used and still hangs on one of the keys would start together with ours: take it off the key (not deleted)
    for b in bl:
        sid = b['contentDetails'].get('boundStreamId')
        if sid and b['id'] not in planned and b['status']['lifeCycleStatus'] in ('ready', 'created') and b['snippet']['title'] != TITLE and sid not in active:
            print('off the key:', b['id'], b['snippet']['title'])
            if not dry: call('YOUTUBE_BIND_LIVE_BROADCAST', {'id': b['id'], 'part': 'id,status'}, YT)
    last = max(plan['slots'], key=lambda s: ts(s['start']))
    t, k = ts(last['start']), last['key']
    while t < now + 14 * 3600:   # at 16:08 this makes two lives, at 21:08 none if the first run worked
        t += 12 * 3600; k = AFTER[k]
        if t < now + 600: continue
        if SID[k] in active: print('PROBLEM: key', k, 'is active now, run again later'); break
        have = [b for b in bl if b['snippet']['title'] == TITLE and b['status']['lifeCycleStatus'] in ('ready', 'created') and ts(b['snippet'].get('scheduledStartTime') or '1970-01-01T00:00:00Z') == t]
        if dry: print('would make', iso(t), k); continue
        src = [b for b in bl if b['snippet']['title'] == TITLE][0]['snippet']
        vid = have[0]['id'] if have else call('YOUTUBE_CREATE_LIVE_BROADCAST', {'title': TITLE, 'description': src['description'], 'categoryId': '22', 'scheduledStartTime': iso(t), 'privacyStatus': 'public',
            'enableAutoStart': True, 'enableAutoStop': True, 'enableDvr': True, 'enableEmbed': True, 'recordFromStart': True, 'enableMonitorStream': True, 'selfDeclaredMadeForKids': False}, YT)['id']
        call('YOUTUBE_BIND_LIVE_BROADCAST', {'id': vid, 'part': 'id,status', 'streamId': SID[k]}, YT)
        try: call('YOUTUBE_UPDATE_THUMBNAIL', {'videoId': vid, 'thumbnailUrl': THUMB}, YT)
        except Exception as e: print('thumbnail not set', vid, e)
        made.append({'start': iso(t), 'minutes': 710, 'key': k, 'video': vid, **({'style': plan['style']} if plan.get('style') else {})}); print('made', made[-1])
    if made:
        plan, sha = read_plan(); had = {s['start'] for s in plan['slots']}
        plan['slots'] = [s for s in plan['slots'] + [m for m in made if m['start'] not in had] if ts(s['start']) > now - 36 * 3600]
        call('GITHUB_CREATE_OR_UPDATE_FILE_CONTENTS', {'owner': OWNER, 'repo': REPO, 'path': PLAN, 'branch': 'main', 'sha': sha, 'message': 'live: next lives\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>',
            'content': json.dumps(plan, indent=1) + '\n'}, GH)
    plan, _ = read_plan()
    print('NOW', iso(now), 'PLAN', json.dumps(plan))
    print('OK' if max(ts(s['start']) for s in plan['slots']) >= now + 8 * 3600 else 'PROBLEM: no live planned far enough ahead')
