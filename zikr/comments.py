"""Zikr Minute: comments on YouTube. python zikr/comments.py list | reply COMMENT_ID (text in env TEXT). No names are printed: the log is public."""
import json, os, sys, urllib.parse
sys.path.insert(0, 'zikr'); import up
def call(tok, path, body=None, **q):
    return up.go(up.API + path + '?' + urllib.parse.urlencode(q), json.dumps(body).encode() if body else None, {'Authorization': 'Bearer ' + tok, 'Content-Type': 'application/json'})
if __name__ == '__main__':
    tok = up.login(); me = call(tok, 'channels', part='id', mine='true')['items'][0]['id']
    if me != up.CH: sys.exit('wrong channel')
    if sys.argv[1] == 'reply':
        t = os.environ['TEXT'].strip()
        if not t or len(t) > 500: sys.exit('text missing or too long')
        print('RESULT replied', call(tok, 'comments', {'snippet': {'parentId': sys.argv[2], 'textOriginal': t}}, part='snippet')['id']); sys.exit()
    n = 0; page = {}; own = lambda y: (y['snippet'].get('authorChannelId') or {}).get('value') == me
    for _ in range(5):
        d = call(tok, 'commentThreads', part='snippet,replies', allThreadsRelatedToChannelId=me, maxResults=100, order='time', textFormat='plainText', **page)
        for x in d.get('items', []):
            s = x['snippet']; c = s['topLevelComment']; R = (x.get('replies') or {}).get('comments', []); n += 1
            print('RESULT comment', json.dumps(dict(id=c['id'], video=s.get('videoId'), at=c['snippet']['publishedAt'], own=own(c), answered=any(own(y) for y in R), text=c['snippet']['textOriginal'][:600], replies=[('we: ' if own(y) else 'viewer: ') + y['snippet']['textOriginal'][:300] for y in R]), ensure_ascii=False), flush=True)
        if not d.get('nextPageToken'): break
        page = {'pageToken': d['nextPageToken']}
    print('RESULT comments', n)
