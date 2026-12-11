"""Add the last 7 days of Empire Maps Shorts to their format playlists, without Claude.

Backup of the Claude scheduled task "Empire Maps playlist sync" (11 Dec 2026). The pipeline's own YouTube
token cannot add to playlists (HTTP 403), so this uses the Composio YouTube connection through the REST API.
Secrets: COMPOSIO_API_KEY, COMPOSIO_YT_ACCOUNT (connected account id of the Empire Maps YouTube
connection, starts with "ca_"), optional COMPOSIO_USER_ID.
Only adds videos to playlists. Never deletes, never changes privacy, titles or other settings.
"""
import datetime
import json
import os
import sys
import urllib.error
import urllib.request

API = "https://backend.composio.dev/api/v3/tools/execute/"
KEY = os.environ.get("COMPOSIO_API_KEY", "").strip()
ACC = os.environ.get("COMPOSIO_YT_ACCOUNT", "").strip()
USER = os.environ.get("COMPOSIO_USER_ID", "").strip()
FORMAT = {"rise": "rise", "full": "rise", "biggest": "biggest", "versus": "versus", "brands": "brands", "fall": "fall"}


def run(slug, args):
    body = {"connected_account_id": ACC, "arguments": args}
    if USER:
        body["user_id"] = USER
    req = urllib.request.Request(API + slug, data=json.dumps(body).encode(), method="POST",
                                 headers={"x-api-key": KEY, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        return {"successful": False, "error": f"HTTP {e.code}: {e.read().decode()[:300]}"}


def items(d):
    d = d.get("data", d) if isinstance(d, dict) else {}
    return d.get("items") or (d.get("response_data") or {}).get("items") or []


def main():
    if not (KEY and ACC):
        sys.exit("Missing secrets COMPOSIO_API_KEY / COMPOSIO_YT_ACCOUNT")
    playlists = json.load(open("playlists.json"))
    history = json.load(open("history.json"))
    since = datetime.datetime.utcnow() - datetime.timedelta(days=7)
    want = {}
    for h in history:
        fmt = FORMAT.get(h.get("angle"))
        try:
            when = datetime.datetime.fromisoformat(h.get("date", "").replace("Z", ""))
        except ValueError:
            continue
        if fmt and h.get("videoId") and fmt in playlists and when >= since:
            want.setdefault(fmt, []).append(h["videoId"])
    added = 0
    for fmt, vids in want.items():
        pid = playlists[fmt]
        have, token = set(), None
        while True:
            args = {"playlistId": pid, "part": "contentDetails", "maxResults": 50}
            if token:
                args["pageToken"] = token
            out = run("YOUTUBE_LIST_PLAYLIST_ITEMS", args)
            if not out.get("successful"):
                err = str(out.get("error"))
                if "quota" in err.lower():
                    print("YouTube quota used up; the next run will catch up.")
                    return
                sys.exit(f"list {fmt} failed: {err[:300]}")
            for it in items(out):
                have.add((it.get("contentDetails") or {}).get("videoId"))
            data = out.get("data", {})
            token = data.get("nextPageToken") or (data.get("response_data") or {}).get("nextPageToken")
            if not token:
                break
        for v in vids:
            if v in have:
                continue
            res = run("YOUTUBE_ADD_VIDEO_TO_PLAYLIST", {"playlistId": pid, "videoId": v})
            err = str(res.get("error"))
            if res.get("successful"):
                added += 1
                print("added", v, "->", fmt)
            elif "videoNotFound" in err:
                print("skip (not found)", v)
            elif "quota" in err.lower():
                print("YouTube quota used up; the next run will catch up.")
                return
            else:
                print("add failed", v, err[:200])
    print("done, added", added)


if __name__ == "__main__":
    main()
