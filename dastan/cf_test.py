"""Test: Cloudflare Workers AI (free 10,000 neurons/day) image generation for Dastan-e-Saltanat."""
import base64, json, os, sys, urllib.request
ACC, TOK = os.environ["CF_ACCOUNT_ID"], os.environ["CF_API_TOKEN"]
os.makedirs("out", exist_ok=True)
JOBS = {
 "portrait_suleman": "Cinematic realistic historical portrait, head and shoulders, of a 16th-century Ottoman sultan in his forties, trimmed dark beard, very large white turban with a jewelled plume, white and gold kaftan, majestic expression, plain dark background, painterly film still, no text",
 "yurt_camp": "Top-down aerial view of a small 13th-century Turkic nomad camp of round white felt yurts on green grass, a large golden royal tent in the middle, trees, game art style like a strategy game, isometric, highly detailed, no text",
 "throne_room": "Top-down view of a grand Ottoman throne room, red carpet, marble floor with patterns, golden throne at the top, columns and candles, cinematic strategy game style, no people, no text",
}
rep = {}
for name, prompt in JOBS.items():
    for model, body in (("@cf/black-forest-labs/flux-1-schnell", {"prompt": prompt, "steps": 6}),):
        req = urllib.request.Request(f"https://api.cloudflare.com/client/v4/accounts/{ACC}/ai/run/{model}", data=json.dumps(body).encode(),
                                     headers={"Authorization": f"Bearer {TOK}", "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=120) as f:
                d = json.load(f)
            img = d["result"]["image"]
            open(f"out/{name}.jpg", "wb").write(base64.b64decode(img))
            rep[name] = model + " ok"
        except urllib.error.HTTPError as e:
            rep[name] = f"{model} HTTP {e.code} {e.read().decode()[:300]}"
        except Exception as e:
            rep[name] = f"{model} {str(e)[:300]}"
        print(name, rep[name], flush=True)
json.dump(rep, open("out/cf.json", "w"), indent=1)
