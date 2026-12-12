"""Makes the ruler portraits that a Dastan-e-Saltanat script asks for (markers with "img" + "prompt"),
with the channel's own Gemini key (DASTAN_GEMINI_KEY, billing on). Usage: python dastan/portraits.py script.json"""
import base64, json, os, sys, time, urllib.request

KEY = os.environ.get("DASTAN_GEMINI_KEY", "")
CF_ACC, CF_TOK = os.environ.get("CF_ACCOUNT_ID", ""), os.environ.get("CF_API_TOKEN", "")


def cloudflare(prompt, out):
    """Free: Cloudflare Workers AI, FLUX schnell (10,000 free neurons a day, about 150 pictures)."""
    if not (CF_ACC and CF_TOK):
        return False
    body = {"prompt": prompt, "steps": 8}
    r = urllib.request.Request(f"https://api.cloudflare.com/client/v4/accounts/{CF_ACC}/ai/run/@cf/black-forest-labs/flux-1-schnell",
                               data=json.dumps(body).encode(), headers={"Authorization": f"Bearer {CF_TOK}", "Content-Type": "application/json"})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(r, timeout=120) as f:
                open(out, "wb").write(base64.b64decode(json.load(f)["result"]["image"]))
            return True
        except Exception as e:
            print("cloudflare", str(e)[:200], flush=True)
            time.sleep(10)
    return False
B = "https://generativelanguage.googleapis.com/v1beta/models"
STYLE = ("Cinematic realistic historical portrait, head and shoulders, centred face, rich warm light, "
         "painterly film still, plain dark background, square composition, no text, no letters, no watermark. ")
MODELS = ["gemini-2.5-flash-image", "gemini-3.1-flash-image", "gemini-3-pro-image"]
j = json.load(open(sys.argv[1], encoding="utf-8"))
for sc in j["scenes"]:
    for m in sc.get("markers") or []:
        if not m.get("img") or os.path.exists(m["img"]):
            continue
        os.makedirs(os.path.dirname(m["img"]), exist_ok=True)
        done = cloudflare(STYLE + m["prompt"], m["img"])
        if done:
            print("portrait", m["name"], "cloudflare", flush=True)
        for attempt in range(3 if (KEY and not done) else 0):
            for model in MODELS:
                body = {"contents": [{"parts": [{"text": STYLE + m["prompt"]}]}],
                        "generationConfig": {"responseModalities": ["IMAGE"], "imageConfig": {"aspectRatio": "1:1"}}}
                r = urllib.request.Request(f"{B}/{model}:generateContent", data=json.dumps(body).encode(),
                                           headers={"Content-Type": "application/json", "x-goog-api-key": KEY})
                try:
                    with urllib.request.urlopen(r, timeout=240) as f:
                        d = json.load(f)
                    for p in d["candidates"][0]["content"]["parts"]:
                        if "inlineData" in p:
                            open(m["img"], "wb").write(base64.b64decode(p["inlineData"]["data"]))
                            print("portrait", m["name"], model, flush=True)
                            done = True
                            break
                except urllib.error.HTTPError as e:
                    print("portrait", m["name"], model, e.code, e.read().decode()[:200], flush=True)
                except Exception as e:
                    print("portrait", m["name"], model, str(e)[:200], flush=True)
                if done:
                    break
            if done:
                break
            time.sleep(15)
        if not done:
            print("no portrait for", m["name"], "-> plain marker")
            m.pop("img")
json.dump(j, open(sys.argv[1], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
