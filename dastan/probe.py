"""Dastan-e-Saltanat probe: which Gemini models can this key use for Urdu voice and images?"""
import json, os, base64, urllib.request, wave
KEY = os.environ["GEMINI_API_KEY"]; KEY2 = os.environ.get("GEMINI_API_KEY_2", "")
B = "https://generativelanguage.googleapis.com/v1beta"
os.makedirs("out", exist_ok=True)
def req(url, body=None, key=KEY):
    r = urllib.request.Request(url, data=json.dumps(body).encode() if body else None,
        headers={"Content-Type": "application/json", "x-goog-api-key": key})
    try:
        with urllib.request.urlopen(r, timeout=180) as f: return 200, json.load(f)
    except urllib.error.HTTPError as e: return e.code, e.read().decode()[:400]
rep = {}
for k, key in (("key1", KEY), ("key2", KEY2)):
    if not key: continue
    c, d = req(B + "/models?pageSize=200", key=key)
    names = [m["name"] for m in d.get("models", [])] if c == 200 else []
    rep[k + "_models"] = [n for n in names if any(w in n for w in ("image", "imagen", "tts", "veo"))]
print(json.dumps(rep, indent=1))
txt = "یہ کہانی ہے ایک چھوٹے سے قبیلے کی، جس نے چھ سو سال تک دنیا پر حکومت کی۔"
for model in ("gemini-3.8-flash-tts", "gemini-3.5-flash-tts", "gemini-2.5-flash-preview-tts"):
    c, d = req(f"{B}/models/{model}:generateContent", {"contents": [{"parts": [{"text": "Read in a deep, warm Urdu storyteller voice: " + txt}]}],
        "generationConfig": {"responseModalities": ["AUDIO"], "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": "Charon"}}}}})
    print("TTS", model, c, "" if c == 200 else d[:200])
    if c == 200:
        pcm = base64.b64decode(d["candidates"][0]["content"]["parts"][0]["inlineData"]["data"])
        w = wave.open("out/urdu.wav", "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000); w.writeframes(pcm); w.close()
        rep["tts"] = model; break
prompt = ("Cinematic realistic portrait of a 13th-century Turkic tribal chief (Ertugrul era), middle-aged, dark beard, fur-lined "
          "kaftan and simple felt cap, standing in a steppe camp at golden hour, painterly historical film still, vertical 9:16, no text")
cands = [m.split("/")[-1] for m in rep.get("key1_models", []) if "image" in m and "imagen" not in m] + ["gemini-3.5-flash-image", "gemini-2.5-flash-image"]
for model in dict.fromkeys(cands):
    for key in (KEY, KEY2):
        if not key: continue
        c, d = req(f"{B}/models/{model}:generateContent", {"contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"responseModalities": ["IMAGE"], "imageConfig": {"aspectRatio": "9:16"}}}, key=key)
        print("IMG", model, "key2" if key == KEY2 else "key1", c, "" if c == 200 else d[:250])
        if c == 200:
            for p in d["candidates"][0]["content"]["parts"]:
                if "inlineData" in p:
                    open("out/portrait.png", "wb").write(base64.b64decode(p["inlineData"]["data"])); rep["image"] = model
            break
    if rep.get("image"): break
for model in [m.split("/")[-1] for m in rep.get("key1_models", []) if "imagen" in m][:2]:
    c, d = req(f"{B}/models/{model}:predict", {"instances": [{"prompt": prompt}], "parameters": {"sampleCount": 1, "aspectRatio": "9:16"}})
    print("IMAGEN", model, c, "" if c == 200 else d[:250])
    if c == 200 and not rep.get("image"):
        open("out/portrait.png", "wb").write(base64.b64decode(d["predictions"][0]["bytesBase64Encoded"])); rep["image"] = model
json.dump(rep, open("out/probe.json", "w"), indent=1)
