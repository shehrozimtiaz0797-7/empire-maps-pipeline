"""Dastan-e-Saltanat: makes one Urdu history episode (5-6 min, 1080x1920) from an episode JSON.

Per scene: Urdu narration (Gemini TTS), a picture (Gemini image model, or a fallback card when images are not
available on the key), or a real historical map (historical-basemaps, same data as Empire Maps).
Then a slow camera move per scene, the labels in gold, generated music under the voice.
Usage: python dastan/make.py dastan/episodes/ep01.json out/
"""
import base64, json, math, os, random, subprocess, sys, time, urllib.request, wave
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from geo import load_year, polygons  # noqa: E402

EP = json.load(open(sys.argv[1], encoding="utf-8"))
OUT = sys.argv[2]
WORK = os.path.join(OUT, "work")
os.makedirs(WORK, exist_ok=True)
ROOT = os.path.join(os.path.dirname(__file__), "..")
W, H, FPS = 1080, 1920, 30
# Own key (DASTAN_GEMINI_KEY, billing on) so Empire Maps' free voice quota is never used up by these long episodes;
# the Empire keys are only a stop-gap until it exists.
KEYS = [os.environ["DASTAN_GEMINI_KEY"]] if os.environ.get("DASTAN_GEMINI_KEY") else \
    [k for k in (os.environ.get("GEMINI_API_KEY_2", ""), os.environ.get("GEMINI_API_KEY", "")) if k]
B = "https://generativelanguage.googleapis.com/v1beta/models"
GOLD = (232, 184, 92)
F_SERIF = os.path.join(ROOT, "fonts", "Lora-Variable.ttf")
F_BOLD = os.path.join(ROOT, "fonts", "Poppins-Bold.ttf")
F_MED = os.path.join(ROOT, "fonts", "Poppins-Medium.ttf")
LOG = []


def log(*a):
    s = " ".join(str(x) for x in a)
    print(s, flush=True)
    LOG.append(s)


def font(path, size, var=None):
    f = ImageFont.truetype(path, size)
    if var:
        f.set_variation_by_name(var)
    return f


def gemini(model, body, key):
    r = urllib.request.Request(f"{B}/{model}:generateContent", data=json.dumps(body).encode(),
                               headers={"Content-Type": "application/json", "x-goog-api-key": key})
    try:
        with urllib.request.urlopen(r, timeout=300) as f:
            return 200, json.load(f)
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()[:300]
    except Exception as e:  # timeouts
        return 0, str(e)[:300]


# ---------- voice ----------
def voice(i, text):
    wav = os.path.join(WORK, f"v{i:02d}.wav")
    if os.path.exists(wav):
        return wav
    if os.environ.get("DASTAN_FAKE_VOICE"):  # local layout tests only
        n = int(48000 * max(3, len(text.split()) / 2.6))
        w = wave.open(wav, "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(48000); w.writeframes(b"\0\0" * n); w.close()
        return wav
    voice_name = EP.get("voice", "Charon")
    for attempt in range(6):
        for model in ("gemini-3.8-flash-tts", "gemini-2.5-flash-preview-tts"):
            for key in KEYS:
                c, d = gemini(model, {"contents": [{"parts": [{"text": text}]}], "generationConfig": {
                    "responseModalities": ["AUDIO"],
                    "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice_name}}}}}, key)
                if c == 200:
                    try:
                        pcm = base64.b64decode(d["candidates"][0]["content"]["parts"][0]["inlineData"]["data"])
                    except Exception:
                        continue
                    raw = os.path.join(WORK, f"v{i:02d}.raw.wav")
                    w = wave.open(raw, "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000); w.writeframes(pcm); w.close()
                    # trim silence at both ends, warm EQ, gentle compression, loudness
                    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", raw, "-af",
                                    "silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse,"
                                    "highpass=f=70,equalizer=f=140:t=q:w=1:g=2,acompressor=threshold=0.15:ratio=2.5:attack=5:release=100,"
                                    "aecho=0.8:0.4:30:0.06,loudnorm=I=-16:TP=-1.5", "-ar", "48000", "-ac", "1", wav], check=True)
                    log(f"voice {i}: {model} ok, {dur(wav):.1f}s")
                    return wav
                log(f"voice {i}: {model} HTTP {c} {str(d)[:120]}")
        time.sleep(20 * (attempt + 1))
    raise SystemExit(f"voice {i} failed")


def dur(p):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p]).decode())


# ---------- pictures ----------
STYLE = ("Cinematic, realistic historical film still, rich warm colours, dramatic light, highly detailed, "
         "vertical 9:16 composition, no text, no letters, no watermark. ")
IMG_MODELS = ["gemini-2.5-flash-image", "gemini-3.1-flash-image", "gemini-3-pro-image"]
IMG_OK = {"on": os.environ.get("DASTAN_IMAGES", "1") == "1"}


def picture(i, sc):
    path = os.path.join(WORK, f"p{i:02d}.png")
    if os.path.exists(path):
        return Image.open(path).convert("RGB")
    if IMG_OK["on"]:
        for model in IMG_MODELS:
            for key in KEYS:
                c, d = gemini(model, {"contents": [{"parts": [{"text": STYLE + sc["prompt"]}]}],
                                      "generationConfig": {"responseModalities": ["IMAGE"], "imageConfig": {"aspectRatio": "9:16"}}}, key)
                if c == 200:
                    for p in d.get("candidates", [{}])[0].get("content", {}).get("parts", []):
                        if "inlineData" in p:
                            open(path, "wb").write(base64.b64decode(p["inlineData"]["data"]))
                            log(f"image {i}: {model}")
                            return Image.open(path).convert("RGB")
                log(f"image {i}: {model} HTTP {c} {str(d)[:100]}")
                if c == 429 and "limit: 0" in str(d):
                    break  # this key has no image quota at all
        log("images not available on this key -> fallback cards")
        IMG_OK["on"] = False
    return None


def fallback_card(sc):
    """Dark parchment-and-gold card when no AI picture is available."""
    rnd = random.Random(sc["label"])
    img = Image.new("RGB", (W, H), (16, 12, 10))
    g = Image.new("L", (W, H), 0)
    ImageDraw.Draw(g).ellipse((-300, 300, W + 300, H - 200), fill=150)
    img = Image.composite(Image.new("RGB", (W, H), (88, 58, 28)), img, g.filter(ImageFilter.GaussianBlur(220)))
    d = ImageDraw.Draw(img)
    # ornamental frame
    for m, wdt in ((60, 6), (84, 2)):
        d.rounded_rectangle((m, 380 + m // 3, W - m, 1450 - m // 3), 40, outline=GOLD, width=wdt)
    # emblem: dome + minarets + crescent
    cx, base = W / 2, 900
    for sx in (-200, 200):
        d.rectangle((cx + sx - 16, base - 210, cx + sx + 16, base), fill=GOLD)
        d.polygon([(cx + sx - 22, base - 210), (cx + sx + 22, base - 210), (cx + sx, base - 280)], fill=GOLD)
    d.rectangle((cx - 150, base - 95, cx + 150, base), fill=GOLD)
    d.pieslice((cx - 138, base - 250, cx + 138, base + 20), 180, 360, fill=GOLD)
    d.rectangle((cx - 5, base - 300, cx + 5, base - 245), fill=GOLD)
    d.ellipse((cx - 30, base - 365, cx + 30, base - 305), fill=GOLD)
    bgc = img.getpixel((int(cx + 40), int(base - 380)))
    d.ellipse((cx - 14, base - 370, cx + 42, base - 314), fill=bgc)
    d.rectangle((cx - 260, base, cx + 260, base + 8), fill=GOLD)
    # grain
    for _ in range(9000):
        x, y = rnd.randrange(W), rnd.randrange(H)
        v = rnd.randrange(-18, 18)
        p = img.getpixel((x, y))
        img.putpixel((x, y), tuple(max(0, min(255, c + v)) for c in p))
    return img


def cover(img, w, h):
    s = max(w / img.width, h / img.height)
    img = img.resize((math.ceil(img.width * s), math.ceil(img.height * s)), Image.LANCZOS)
    x, y = (img.width - w) // 2, (img.height - h) // 2
    return img.crop((x, y, x + w, y + h))


# ---------- maps ----------
def map_frame(sc):
    data = load_year(sc["year"], os.path.join(ROOT, "data"))  # downloads the year on first use
    zoom = sc.get("zoom", 1.0)
    clon, clat = sc.get("center") or ((sc["marker"][0], sc["marker"][1]) if sc.get("marker") else (33.0, 39.5))
    span = 17.0 / zoom  # degrees of longitude across the screen
    sw, sh = int(W * 1.15), int(H * 1.15)
    ppd = sw / span
    lon0, lat0 = clon - span / 2, clat + (sh / (ppd * 1.25)) * 0.44  # the subject sits a bit above the middle (labels below)
    P = lambda lo, la: ((lo - lon0) * ppd, (lat0 - la) * ppd * 1.25)  # mild vertical stretch, like the reference maps
    img = Image.new("RGB", (sw, sh), (18, 34, 52))
    d = ImageDraw.Draw(img, "RGBA")
    regions = sc.get("regions", {})
    cent = {}
    for f in data:
        name = (f.get("properties") or {}).get("NAME") or ""
        col = regions.get(name, [None])[0]
        fill = tuple(int(col[k:k + 2], 16) for k in (1, 3, 5)) + (235,) if col else (196, 178, 140, 255)
        for poly in polygons(f.get("geometry")):
            ring = [P(x, y) for x, y in poly[0]]
            if len(ring) < 3:
                continue
            d.polygon(ring, fill=fill, outline=(60, 45, 30, 160))
            for hole in poly[1:]:
                if len(hole) > 2:
                    d.polygon([P(x, y) for x, y in hole], fill=(18, 34, 52))
            if col:
                xs = [p[0] for p in ring]; ys = [p[1] for p in ring]
                a = (max(xs) - min(xs)) * (max(ys) - min(ys))
                if a > cent.get(name, (0, 0, 0))[2]:
                    cent[name] = ((max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2, a)
    img = img.filter(ImageFilter.GaussianBlur(0.6))
    d = ImageDraw.Draw(img, "RGBA")
    fl = font(F_BOLD, 40)
    placed = []
    for name, (cx, cy, _) in cent.items():
        cx = min(max(cx, 260), sw - 260); cy = min(max(cy, 520), sh - 700)
        while any(abs(cy - py) < 64 and abs(cx - px) < 420 for px, py in placed):
            cy += 70  # keep labels apart
        placed.append((cx, cy))
        t = regions[name][1]
        d.text((cx, cy), t, font=fl, fill=(255, 250, 235), anchor="mm", stroke_width=5, stroke_fill=(20, 14, 8))
    if sc.get("marker"):
        mx, my = P(sc["marker"][0], sc["marker"][1])
        for r, a in ((70, 60), (46, 110)):
            d.ellipse((mx - r, my - r, mx + r, my + r), fill=GOLD + (a,))
        d.ellipse((mx - 20, my - 20, mx + 20, my + 20), fill=GOLD, outline=(40, 24, 8), width=5)
        d.text((mx, my - 80), sc["marker"][2], font=font(F_BOLD, 54), fill=GOLD, anchor="mm", stroke_width=6, stroke_fill=(20, 12, 4))
    return img


# ---------- overlays ----------
def overlay(sc, first=False):
    """Transparent layer: dark shading top/bottom + gold labels. It sits on top of the moving picture."""
    shade = Image.new("L", (W, H), 0)
    sd = ImageDraw.Draw(shade)
    for y in range(H):
        a = 0
        if y > H * 0.58:
            a = int(225 * min(1, (y - H * 0.58) / (H * 0.30)))
        if y < 300:
            a = max(a, int(150 * (1 - y / 300)))
        sd.line((0, y, W, y), fill=a)
    img = Image.new("RGBA", (W, H), (6, 4, 2, 0))
    img.putalpha(shade)
    d = ImageDraw.Draw(img)
    d.text((W / 2, 120), "D A S T A N - E - S A L T A N A T", font=font(F_MED, 30), fill=GOLD + (255,), anchor="mm")
    d.line((W / 2 - 230, 152, W / 2 + 230, 152), fill=GOLD + (160,), width=2)
    lab = sc["label"]
    for sz in (118, 100, 86, 74, 64):
        fb = font(F_SERIF, sz, "Bold")
        if fb.getlength(lab) < 980:
            break
    y0 = 1520 if not first else 1440
    d.text((W / 2 + 4, y0 + 6), lab, font=fb, fill=(0, 0, 0, 255), anchor="mm")
    d.text((W / 2, y0), lab, font=fb, fill=GOLD + (255,), anchor="mm", stroke_width=3, stroke_fill=(40, 22, 6, 255))
    if sc.get("sub"):
        d.text((W / 2, y0 + 92), sc["sub"], font=font(F_BOLD, 40), fill=(250, 238, 210, 255), anchor="mm", stroke_width=4, stroke_fill=(0, 0, 0, 255))
    return img


# ---------- build ----------
scenes = EP["scenes"][: int(os.environ.get("DASTAN_ONLY", "999"))]
clips, starts, t = [], [], 0.0
GAP = 1.0
for i, sc in enumerate(scenes):
    v = voice(i, sc["text"])
    vd = dur(v)
    D = vd + GAP + (1.0 if i == 0 else 0)
    if sc["kind"] == "map":
        base = map_frame(sc)
        big = base
    else:
        pic = picture(i, sc)
        big = cover(pic, int(W * 1.15), int(H * 1.15)) if pic else cover(fallback_card(sc), int(W * 1.15), int(H * 1.15))
    bgp = os.path.join(WORK, f"bg{i:02d}.png"); big.save(bgp)
    layer = overlay(sc, first=(i == 0))
    tp = os.path.join(WORK, f"text{i:02d}.png"); layer.save(tp)
    still = cover(big, W, H).convert("RGBA"); still.alpha_composite(layer)
    still.convert("RGB").save(os.path.join(WORK, f"still{i:02d}.png"))
    clip = os.path.join(WORK, f"c{i:02d}.mp4")
    dx, dy = big.width - W, big.height - H
    direction = i % 4
    xs = {0: f"{dx}*t/{D:.2f}", 1: f"{dx}*(1-t/{D:.2f})", 2: f"{dx}/2", 3: f"{dx}/2"}[direction]
    ys = {0: f"{dy}/2", 1: f"{dy}/2", 2: f"{dy}*t/{D:.2f}", 3: f"{dy}*(1-t/{D:.2f})"}[direction]
    vf = (f"[0:v]crop={W}:{H}:'{xs}':'{ys}',format=rgba[bg];[bg][1:v]overlay=0:0,"
          f"fade=in:st=0:d=0.45,fade=out:st={D - 0.45:.2f}:d=0.45,fps={FPS},format=yuv420p[v]")
    lead = 1.0 if i == 0 else 0.25
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-loop", "1", "-t", f"{D:.2f}", "-i", bgp, "-loop", "1", "-t", f"{D:.2f}", "-i", tp,
                    "-i", v, "-filter_complex", vf + f";[2:a]adelay={int(lead * 1000)}|{int(lead * 1000)},apad[a]",
                    "-map", "[v]", "-map", "[a]", "-t", f"{D:.2f}", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                    "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-ac", "2", clip], check=True)
    clips.append(clip); starts.append(t + lead); t += D
    log(f"scene {i} ({sc['kind']}) {D:.1f}s")

TOTAL = t
lst = os.path.join(WORK, "list.txt")
open(lst, "w").write("".join(f"file '{os.path.abspath(c)}'\n" for c in clips))
joined = os.path.join(WORK, "joined.mp4")
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", joined], check=True)

# music under the voice (same generator as Empire Maps, quieter)
mspec = os.path.join(WORK, "music.json")
json.dump({"total": TOTAL + 1, "line_starts": starts, "voice_end": TOTAL - 1, "seed": EP.get("episode", 1)}, open(mspec, "w"))
mwav = os.path.join(WORK, "music.wav")
subprocess.run([sys.executable, os.path.join(ROOT, "src", "music.py"), mspec, mwav], check=True)
final = os.path.join(OUT, "final.mp4")
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", joined, "-i", mwav, "-filter_complex",
                "[1:a]volume=0.16,afade=t=out:st=" + f"{TOTAL - 3:.1f}" + ":d=3[m];[0:a][m]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-14:TP=-1.5[a]",
                "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", final], check=True)
# thumbnail: first scene still
Image.open(os.path.join(WORK, "still00.png")).convert("RGB").save(os.path.join(OUT, "thumb.jpg"), quality=90)
json.dump({"total": TOTAL, "scenes": len(scenes), "images": IMG_OK["on"], "log": LOG}, open(os.path.join(OUT, "report.json"), "w"), indent=1)
log(f"done: {TOTAL:.1f}s -> {final}")
