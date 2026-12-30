"""Zikr Minute: YouTube upload as private with a publish time (YouTube itself makes it public then). Needs ZIKR_CLIENT_ID, ZIKR_CLIENT_SECRET, ZIKR_YT_REFRESH_TOKEN."""
import json, os, time, urllib.error, urllib.parse, urllib.request
CH = 'UC-IBtw-YbeG_u8P9tfw_Uhg'; API = 'https://www.googleapis.com/youtube/v3/'

def go(url, body=None, head=None, method=None, raw=False):
    r = urllib.request.urlopen(urllib.request.Request(url, body, head or {}, method=method), timeout=600)
    return r if raw else json.load(r)

def login():
    e = os.environ
    for n in range(4):
        try: return go('https://oauth2.googleapis.com/token', urllib.parse.urlencode(dict(client_id=e['ZIKR_CLIENT_ID'], client_secret=e['ZIKR_CLIENT_SECRET'], refresh_token=e['ZIKR_YT_REFRESH_TOKEN'].strip(), grant_type='refresh_token')).encode())['access_token']
        except urllib.error.HTTPError as x:
            if x.code < 500: raise RuntimeError('YouTube login refused (HTTP %d)' % x.code)
        except OSError: pass
        time.sleep(10 * (n + 1))
    raise RuntimeError('YouTube login not reachable')

def mine(tok, n=50):
    """the newest videos of the channel: [{id, title, privacy, publishAt}]"""
    h = {'Authorization': 'Bearer ' + tok}
    c = go(API + 'channels?part=id&mine=true', None, h)['items'][0]['id']
    if c != CH: raise RuntimeError('this login is not Zikr Minute')
    try: ids = [x['contentDetails']['videoId'] for x in go(API + 'playlistItems?part=contentDetails&maxResults=%d&playlistId=%s' % (n, 'UU' + CH[2:]), None, h).get('items', [])]
    except urllib.error.HTTPError as x:
        if x.code == 404: return []          # no video yet
        raise
    if not ids: return []
    return [dict(id=v['id'], title=v['snippet']['title'], privacy=v['status']['privacyStatus'], publishAt=v['status'].get('publishAt'), upload=v['status'].get('uploadStatus'), reason=v['status'].get('rejectionReason'), views=v['statistics'].get('viewCount')) for v in go(API + 'videos?part=snippet,status,statistics&id=' + ','.join(ids), None, h)['items']]

def upload(tok, path, title, description, tags, publish_at):
    h = {'Authorization': 'Bearer ' + tok}
    if go(API + 'channels?part=id&mine=true', None, h)['items'][0]['id'] != CH: raise RuntimeError('this login is not Zikr Minute')
    assert len(title) <= 100 and '<' not in title + description
    meta = {'snippet': {'title': title, 'description': description, 'tags': tags, 'categoryId': '27', 'defaultLanguage': 'ur', 'defaultAudioLanguage': 'ur'},
            'status': {'privacyStatus': 'private', 'publishAt': publish_at, 'selfDeclaredMadeForKids': False, 'containsSyntheticMedia': True, 'embeddable': True, 'license': 'youtube'}}
    data = open(path, 'rb').read()
    r = go('https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status&notifySubscribers=true', json.dumps(meta).encode(), dict(h, **{'Content-Type': 'application/json; charset=UTF-8', 'X-Upload-Content-Type': 'video/mp4', 'X-Upload-Content-Length': str(len(data))}), raw=True)
    v = go(r.headers['Location'], data, dict(h, **{'Content-Type': 'video/mp4'}), 'PUT')          # one try only: a second one could make a double
    return v['id']
