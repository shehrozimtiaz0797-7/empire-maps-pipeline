"""Empire Maps "TRUE SIZE" Shorts: drag a country across the Mercator map and show its real size.
usage: python truesize/make.py spec.json out.mp4 [--still ITEM T out.png]
Spec: see truesize/README.md. Areas in the narration are official figures written in the spec; the map only shows shapes.
Map borders: historical-basemaps world_2010 by Andre Ourednik (GPL-3.0)."""
import asyncio, json, math, os, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
W, H, FPS = 1080, 1920, 30
FONT = os.path.join(ROOT, "fonts", "Poppins-Bold.ttf")
MAP_Y0, MAP_Y1 = 380, 1420           # map viewport (screen y)
OCEAN = (12, 24, 42); LAND = (48, 66, 90); BORDER = (78, 100, 132)
A_COL = (255, 201, 60); B_COL = (63, 167, 255)
AFRICA = ["Algeria", "Angola", "Benin", "Botswana", "Burkina Faso", "Burundi", "Cameroon", "Central African Republic", "Chad",
          "Congo", "Djibouti", "Egypt", "Equatorial Guinea", "Eritrea", "Ethiopia", "Gabon", "Gambia, The", "Ghana", "Guinea",
          "Guinea-Bissau", "Ivory Coast", "Kenya", "Lesotho", "Liberia", "Libya", "Madagascar", "Malawi", "Mali", "Mauritania",
          "Morocco", "Mozambique", "Namibia", "Niger", "Nigeria", "Rwanda", "Senegal", "Sierra Leone", "Somalia", "South Africa",
          "Sudan", "Swaziland", "Tanzania, United Republic of", "Togo", "Tunisia", "Uganda", "Western Sahara", "Zaire", "Zambia", "Zimbabwe"]
GROUPS = {"@africa": AFRICA}

def font(s): return ImageFont.truetype(FONT, s)

# ---------------- geometry ----------------
G = json.load(open(os.path.join(ROOT, "data", "hb_world_2010.geojson")))
SHAPES = {}
for f in G["features"]:
    n = f["properties"].get("NAME"); g = f["geometry"]
    if not n or not g: continue
    polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
    for p in polys:
        ring = np.array(p[0], dtype=np.float64)[:, :2]
        if len(ring) > 400: ring = ring[:: max(1, len(ring) // 400)]
        SHAPES.setdefault(n, []).append(ring)

def names_of(x): return GROUPS.get(x, [x]) if isinstance(x, str) else x

def rings(name):
    out = []
    for n in names_of(name): out += [r.copy() for r in SHAPES.get(n, [])]
    if not out: raise SystemExit(f"not in world_2010: {name}")
    lons = np.concatenate([r[:, 0] for r in out])
    if lons.max() - lons.min() > 180:            # crosses the date line (Russia): keep it in one piece
        for r in out: r[:, 0] = np.where(r[:, 0] < 0, r[:, 0] + 360, r[:, 0])
    return out

def centroid(rs):
    allp = np.concatenate(rs); return float(allp[:, 0].mean()), float(allp[:, 1].mean())

def merc(lat): return np.log(np.tan(np.pi / 4 + np.radians(np.clip(lat, -85, 85)) / 2))

class Cam:
    def __init__(self, lon, lat, zoom): self.lon, self.lat, self.z = lon, lat, zoom
    def proj(self, pts):
        pts = np.asarray(pts, dtype=np.float64).copy(); m = pts[:, 0].mean()
        pts[:, 0] += 360 * np.round((self.lon - m) / 360)      # draw each shape on the copy of the world nearest the view
        s = W / (2 * np.pi) * self.z
        x = W / 2 + np.radians(pts[:, 0] - self.lon) * s
        y = (MAP_Y0 + MAP_Y1) / 2 - (merc(pts[:, 1]) - merc(self.lat)) * s
        return np.stack([x, y], 1)

def base_map(cam, b_names=None):
    im = Image.new("RGB", (W, H), OCEAN); d = ImageDraw.Draw(im)
    # ocean gradient + grid
    for y in range(MAP_Y0, MAP_Y1, 4):
        k = (y - MAP_Y0) / (MAP_Y1 - MAP_Y0); d.line([(0, y), (W, y)], fill=tuple(int(c * (1.15 - 0.3 * k)) for c in OCEAN), width=4)
    for lat in range(-60, 90, 30):
        y = cam.proj(np.array([[cam.lon, lat]]))[0, 1]; d.line([(0, y), (W, y)], fill=(22, 38, 62), width=2)
    for lon in range(-180, 180, 30):
        x = cam.proj(np.array([[cam.lon + ((lon - cam.lon + 180) % 360) - 180, 0]]))[0, 0]; d.line([(x, MAP_Y0), (x, MAP_Y1)], fill=(22, 38, 62), width=2)
    bset = set(names_of(b_names)) if b_names else set()
    for n, rs in SHAPES.items():
        for r in rs:
            p = cam.proj(r)
            if p[:, 0].max() < -50 or p[:, 0].min() > W + 50: continue
            d.polygon([tuple(q) for q in p], fill=LAND, outline=BORDER)
    if bset:
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
        for n in bset:
            for r in SHAPES.get(n, []):
                p = cam.proj(r); od.polygon([tuple(q) for q in p], fill=B_COL + (150,))
        im = Image.alpha_composite(im.convert("RGBA"), ov).convert("RGB")
    # mask outside the viewport
    d = ImageDraw.Draw(im); d.rectangle([0, 0, W, MAP_Y0], fill=(8, 14, 26)); d.rectangle([0, MAP_Y1, W, H], fill=(8, 14, 26))
    d.line([(0, MAP_Y0), (W, MAP_Y0)], fill=(60, 80, 110), width=3); d.line([(0, MAP_Y1), (W, MAP_Y1)], fill=(60, 80, 110), width=3)
    return im

def place(r, c, tgt):
    """move a ring from centre c to centre tgt keeping its real size (east-west km preserved at the new latitude)."""
    lat = r[:, 1] - c[1] + tgt[1]
    lat = np.clip(lat, -84, 84)
    dx_km = (r[:, 0] - c[0]) * np.cos(np.radians(r[:, 1]))
    lon = tgt[0] + dx_km / np.maximum(0.05, np.cos(np.radians(lat)))
    return np.stack([lon, lat], 1)

def draw_moving(im, rs, cam, c, tgt, alpha=210):
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
    gl = Image.new("L", (W, H), 0); gd = ImageDraw.Draw(gl)
    for r in rs:
        p = [tuple(q) for q in cam.proj(place(r, c, tgt))]
        od.polygon(p, fill=A_COL + (alpha,), outline=(255, 255, 255, 255)); gd.polygon(p, fill=255)
    glow = gl.resize((W // 4, H // 4)).filter(ImageFilter.GaussianBlur(6)).resize((W, H))
    g = Image.new("RGBA", (W, H), A_COL + (0,)); g.putalpha(glow.point(lambda v: int(v * 0.55)))
    im = Image.alpha_composite(im.convert("RGBA"), g); im = Image.alpha_composite(im, ov)
    m = Image.new("RGBA", (W, H), (0, 0, 0, 0)); md = ImageDraw.Draw(m)
    md.rectangle([0, 0, W, MAP_Y0 - 2], fill=(8, 14, 26, 255)); md.rectangle([0, MAP_Y1 + 2, W, H], fill=(8, 14, 26, 255))
    return Image.alpha_composite(im, m).convert("RGB")

def text(d, xy, s, size, fill=(240, 240, 245), anchor="mm", stroke=4):
    d.text(xy, s, font=font(size), fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=(0, 0, 0))

# ---------------- voice ----------------
def voice_all(lines, wd, voice):
    if os.environ.get("FAKE_TTS"):
        return [np.zeros(int(44100 * 0.36 * len(l.split()))) for l in lines]
    import edge_tts
    async def go():
        for i, s in enumerate(lines):
            p = f"{wd}/l{i}.mp3"
            if os.path.exists(p): continue
            for k in range(4):
                try: await edge_tts.Communicate(s, voice, rate="+4%").save(p); break
                except Exception as e: print("tts retry", e); await asyncio.sleep(4 * (k + 1))
    asyncio.run(go())
    outs = []
    for i in range(len(lines)):
        raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", f"{wd}/l{i}.mp3", "-f", "s16le", "-ac", "1", "-ar", "44100", "-"],
                             capture_output=True, check=True).stdout
        outs.append(np.frombuffer(raw, np.int16).astype(np.float32) / 32768)
    return outs

def ease(x): x = min(1, max(0, x)); return x * x * (3 - 2 * x)

# ---------------- build ----------------
def build(spec_path, out, still=None):
    S = json.load(open(spec_path)); wd = out + ".work"; os.makedirs(wd, exist_ok=True)
    items = S["items"]
    lines = [S["intro"]] + [l for it in items for l in it["lines"]] + [S["outro"]]
    vo = voice_all(lines, wd, S.get("voice", "en-US-ChristopherNeural"))
    pad = 0.30
    dur = [len(v) / 44100 + pad for v in vo]
    # timeline: intro, then 3 lines per item (show, move, result; result gets +0.8 s to read), outro
    plan, t, li = [], 0.0, 0
    plan.append(("intro", None, t, dur[0])); t += dur[0]; li = 1
    for k, it in enumerate(items):
        for j, kind in enumerate(("show", "move", "result")):
            d = dur[li] + (0.8 if kind == "result" else 0) + (0.4 if kind == "move" else 0)
            plan.append((kind, k, t, d)); t += d; li += 1
    plan.append(("outro", None, t, dur[li] + 1.2)); t += dur[li] + 1.2
    total = t
    starts = [p[2] for p in plan]
    # per item: camera, rings, base map
    prep = []
    for it in items:
        rs = rings(it["a"]); c0 = centroid(rs)
        tgt = it["to"]
        cam = Cam(*it.get("view", [0, 20, 1.0]))
        prep.append({"rs": rs, "c": c0, "tgt": tgt, "cam": cam, "base": base_map(cam, it.get("b")), "base0": base_map(cam)})
    world = base_map(Cam(10, 20, 1.0))
    hook = S.get("hook", "THE TRUE SIZE OF COUNTRIES")

    def frame(tg):
        i = max(0, int(np.searchsorted(starts, tg, side="right")) - 1); kind, k, t0, d = plan[i]; t = tg - t0
        if kind in ("intro", "outro"):
            im = world.copy(); dd = ImageDraw.Draw(im)
            if kind == "intro":
                # every highlighted country pulses once on the world map
                pass
            text(dd, (W / 2, 1600), "MAPS LIE." if kind == "intro" else "WHICH ONE SURPRISED YOU?", 74, A_COL if kind == "intro" else (240, 240, 245))
            if kind == "outro": text(dd, (W / 2, 1710), "COMMENT BELOW 👇".replace(" 👇", ""), 50, (200, 210, 230))
        else:
            it, P = items[k], prep[k]
            moved = kind != "show"
            pr = ease((t - 0.2) / max(0.6, d - 0.5)) if kind == "move" else (1.0 if kind == "result" else 0.0)
            im = P["base"] if (kind == "result" or (kind == "move" and pr > 0.6)) else P["base0"]
            cur = (P["c"][0] + (P["tgt"][0] - P["c"][0]) * pr, P["c"][1] + (P["tgt"][1] - P["c"][1]) * pr)
            im = draw_moving(im, P["rs"], P["cam"], P["c"], cur)
            dd = ImageDraw.Draw(im)
            text(dd, (W / 2, 1520), f"{it['a_label']}  vs  {it['b_label']}", 62)
            text(dd, (W / 3, 1620), it["a_area"], 46, A_COL); text(dd, (2 * W / 3, 1620), it["b_area"], 46, B_COL)
            if kind == "result":
                s = 1 + 0.25 * max(0, 1 - t / 0.25)
                text(dd, (W / 2, 1750), it["result"], int(84 * s), (255, 255, 255), stroke=6)
        dd = ImageDraw.Draw(im)
        text(dd, (W / 2, 190), hook, 60, (255, 255, 255)); text(dd, (W / 2, 275), S.get("part_label", ""), 44, A_COL)
        if tg < 0.4: im = Image.eval(im, lambda v: int(v * tg / 0.4))
        return im

    if still:
        k, j, path = still
        segs = [p for p in plan if p[1] == k] if k >= 0 else [plan[0]]
        sg = segs[min(len(segs) - 1, j)]; frame(sg[2] + sg[3] * 0.85).save(path); return
    tmp = out + ".v.mp4"
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p", tmp], stdin=subprocess.PIPE)
    for fi in range(int(total * FPS)):
        p.stdin.write(frame(fi / FPS).tobytes())
    p.stdin.close(); p.wait()
    # audio: voice + soft music bed + whoosh on every move + pop on every result
    sys.path.insert(0, HERE); import epic
    n = int((total + 1) * 44100); voice = np.zeros(n); fx = np.zeros(n)
    li = 0
    for kind, k, t0, d in plan:
        v = vo[li]; a = int((t0 + 0.08) * 44100); voice[a:a + len(v)] += v[: n - a]; li += 1
        if kind == "move":
            m = epic.riser(min(1.4, d), 0.18)[::-1]; a = int((t0 + 0.2) * 44100); fx[a:a + len(m)] += m[: n - a]
        if kind == "result":
            pop = epic.piano(880, 0.8, 0.25) + epic.piano(1318.5, 0.8, 0.15); a = int(t0 * 44100); fx[a:a + len(pop)] += pop[: n - a]
    bed = epic.make_piano(total=total + 1, brk=(total, total + 1), drop=total + 0.5, end=total + 0.6, semis=3, bpm=84, seed=7, build_from=4.0)
    try:   # 26 Dec (owner): a different tune in every video, music/tunes.py; the piano above is only the fallback
        sys.path.insert(0, os.path.join(HERE, "..", "music")); import tunes
        tunes.make(total, out + ".m.wav"); m_ = np.frombuffer(wave.open(out + ".m.wav").readframes(10 ** 9), np.int16).reshape(-1, 2).mean(1) / 32768.0; os.remove(out + ".m.wav")
        m_ = np.interp(np.arange(int(total * 44100)) / 44100, np.arange(len(m_)) / 48000, m_); r_ = np.sqrt((bed[:n] ** 2).mean()) + 1e-9; bed = np.r_[m_ / (np.sqrt((m_ ** 2).mean()) + 1e-9) * r_, np.zeros(max(0, n - len(m_)))]
    except Exception as e: print("old music:", str(e)[:200])
    sys.path.insert(0, os.path.join(HERE, "..", "music")); import voicefirst as VF   # 26 Dec (owner): the voice clearly over music and effects
    mix = voice + VF.under(voice, fx, 44100, *VF.FX, win=.15) + VF.under(voice, bed[:n] * 0.35, 44100, *VF.MUSIC)
    mix = mix[: int(total * 44100)]; mix = mix / max(1e-6, np.abs(mix).max()) * 0.89
    with wave.open(out + ".wav", "wb") as w_:
        w_.setnchannels(1); w_.setsampwidth(2); w_.setframerate(44100); w_.writeframes((mix * 32767).astype(np.int16).tobytes())
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", tmp, "-i", out + ".wav", "-c:v", "copy", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", "48000", "-c:a", "aac", "-b:a", "192k", "-shortest", out], check=True)
    os.remove(tmp); os.remove(out + ".wav"); print("done", out, round(total, 1))

if __name__ == "__main__":
    a = sys.argv
    if "--still" in a:
        i = a.index("--still"); build(a[1], a[2], (int(a[i + 1]), int(a[i + 2]), a[i + 3]))
    else:
        build(a[1], a[2])
