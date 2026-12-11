"""Tiny client for the Composio MCP endpoint (the same one Claude uses), for GitHub Actions.

The owner's Composio key starts with "ck_" (a Connect consumer key). It is sent as the
x-consumer-api-key header to https://connect.composio.dev/mcp, and tools are run through
COMPOSIO_MULTI_EXECUTE_TOOL (the default connection of each app, or the account id/alias given).

run(slug, account, args) -> {"successful": bool, "data": ..., "error": ...}
"""
import json
import os
import time
import urllib.error
import urllib.request

URL = os.environ.get("COMPOSIO_MCP_URL", "https://connect.composio.dev/mcp")
KEY = os.environ.get("COMPOSIO_API_KEY", "").strip()
_session = {"id": None, "n": 0}


def _post(payload, timeout=300):
    headers = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream",
               "x-consumer-api-key": KEY}
    if _session["id"]:
        headers["Mcp-Session-Id"] = _session["id"]
    req = urllib.request.Request(URL, data=json.dumps(payload).encode(), headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as r:
        sid = r.headers.get("Mcp-Session-Id") or r.headers.get("mcp-session-id")
        if sid:
            _session["id"] = sid
        body = r.read().decode("utf-8", "replace")
    if not body.strip():
        return None
    if body.lstrip().startswith("{"):
        return json.loads(body)
    msg = None  # server-sent events: keep the last JSON "data:" line that answers our request
    for line in body.splitlines():
        if line.startswith("data:"):
            try:
                d = json.loads(line[5:].strip())
            except ValueError:
                continue
            if isinstance(d, dict) and ("result" in d or "error" in d):
                msg = d
    return msg


def _rpc(method, params=None, notify=False):
    _session["n"] += 1
    p = {"jsonrpc": "2.0", "method": method}
    if params is not None:
        p["params"] = params
    if not notify:
        p["id"] = _session["n"]
    return _post(p)


def _connect():
    if _session["id"]:
        return
    _rpc("initialize", {"protocolVersion": "2025-03-26", "capabilities": {},
                        "clientInfo": {"name": "empire-maps-github", "version": "1.0"}})
    try:
        _rpc("notifications/initialized", notify=True)
    except urllib.error.HTTPError:
        pass


_ready = set()
# A fresh MCP session only "sees" a toolkit after COMPOSIO_SEARCH_TOOLS has looked it up once.
_USE_CASE = {"YOUTUBE": "add a video to a YouTube playlist",
             "FACEBOOK": "publish a reel video on a Facebook page",
             "INSTAGRAM": "publish a reel video on Instagram"}


def _prepare(slug):
    kit = slug.split("_", 1)[0]
    if kit in _ready:
        return
    msg = _rpc("tools/call", {"name": "COMPOSIO_SEARCH_TOOLS", "arguments": {
        "queries": [{"use_case": _USE_CASE.get(kit, slug.lower().replace("_", " "))}]}})
    try:
        txt = "".join(c.get("text", "") for c in msg["result"]["content"])
        st = json.loads(txt).get("data", {}).get("toolkit_connection_statuses", [])
        for s in st:
            print("  composio:", s.get("toolkit"), "active" if s.get("has_active_connection") else "NOT connected",
                  [a.get("id") for a in s.get("accounts", [])])
        if not any(s.get("has_active_connection") for s in st if s.get("toolkit", "").upper() == kit):
            msg2 = _rpc("tools/call", {"name": "COMPOSIO_MANAGE_CONNECTIONS", "arguments": {"toolkits": [kit.lower()]}})
            txt2 = "".join(c.get("text", "") for c in msg2["result"]["content"])
            print("  composio connections:", txt2[:600])
    except Exception as e:
        print("  composio lookup note:", repr(e)[:200])
    _ready.add(kit)


def _first_result(obj):
    """Dig the single tool's {successful, data, error} out of the multi-execute answer."""
    if isinstance(obj, dict):
        if "tool_slug" in obj and "error" in obj and "successful" not in obj:
            return {"successful": False, "data": obj.get("response") or obj.get("data"), "error": obj["error"]}
        if "tool_slug" in obj and "response" in obj:
            return _first_result(obj["response"]) or obj["response"]
        if "successful" in obj and ("data" in obj or "error" in obj) and "results" not in obj:
            inner = obj.get("data")
            if isinstance(inner, dict) and "results" in inner:
                return _first_result(inner)
            return obj
        for k in ("results", "data", "response"):
            if k in obj:
                hit = _first_result(obj[k])
                if hit:
                    return hit
    if isinstance(obj, list):
        for v in obj:
            hit = _first_result(v)
            if hit:
                return hit
    return None


def run(slug, account, args, tries=3):
    out = {"successful": False, "error": "not run"}
    for a in range(tries):
        try:
            _connect()
            _prepare(slug)
            msg = _rpc("tools/call", {"name": "COMPOSIO_MULTI_EXECUTE_TOOL", "arguments": {
                "tools": [dict({"tool_slug": slug, "arguments": args}, **({"account": account} if account else {}))],
                "sync_response_to_workbench": False, "memory": {},
                "thought": "Scheduled Empire Maps automation from GitHub Actions."}})
            if not msg:
                out = {"successful": False, "error": "empty answer"}
            elif "error" in msg:
                out = {"successful": False, "error": json.dumps(msg["error"])[:500]}
            else:
                texts = [c.get("text", "") for c in msg.get("result", {}).get("content", []) if c.get("type") == "text"]
                parsed = None
                for t in texts:
                    try:
                        parsed = json.loads(t)
                        break
                    except ValueError:
                        continue
                hit = _first_result(parsed) if parsed is not None else None
                if hit is None:
                    out = {"successful": False, "error": ("unreadable answer: " + " ".join(texts))[:500]}
                else:
                    out = {"successful": bool(hit.get("successful")), "data": hit.get("data"),
                           "error": hit.get("error")}
        except urllib.error.HTTPError as e:
            out = {"successful": False, "error": f"HTTP {e.code}: {e.read().decode()[:400]}"}
            if e.code in (401, 403):
                return out
            _session["id"] = None
            _ready.clear()
        except Exception as e:  # network hiccup
            out = {"successful": False, "error": repr(e)}
            _session["id"] = None
            _ready.clear()
        if out["successful"]:
            return out
        err = str(out.get("error"))
        if "quota" in err.lower():
            return out
        print(f"  {slug} try {a + 1} failed: {err[:300]}")
        time.sleep(15 * (a + 1))
    return out


def connect_links(toolkits):
    """Ask Composio for sign-in links for apps that are not connected under this key (valid ~10 minutes)."""
    _connect()
    msg = _rpc("tools/call", {"name": "COMPOSIO_MANAGE_CONNECTIONS", "arguments": {"toolkits": toolkits}})
    txt = "".join(c.get("text", "") for c in msg["result"]["content"])
    res = json.loads(txt).get("data", {}).get("results", {})
    out = {}
    for kit, r in res.items():
        active = [a for a in r.get("accounts", []) if str(a.get("status", "")).upper() == "ACTIVE"]
        out[kit] = {"active": [a.get("id") for a in active], "link": r.get("redirect_url")}
    return out
