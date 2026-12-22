"""Empire Maps long compilation (owner 23 Dec 2026: "old shorts ko mila kar videos bana lo, thumbnails b laga dyna").
Joins re-rendered map Shorts into one 16:9 video (1920x1080), makes a thumbnail and the YouTube text.

python tools/compile_long.py <group_id> <work_dir> <out_dir>
work_dir holds 01/, 02/ ... each with final.mp4 + script.json (from make-video.js --no-upload).
Writes out_dir/long.mp4, thumb.jpg, meta.json.
"""
import json, os, subprocess, sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont

GROUPS = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "compilations.json")))
gid, work, out = sys.argv[1], sys.argv[2], sys.argv[3]
G = next(g for g in GROUPS if g["id"] == gid)
os.makedirs(out, exist_ok=True)
FONT = "fonts/Poppins-ExtraBold.ttf"
F = lambda z: ImageFont.truetype(FONT, z)


def sh(*a):
    subprocess.run(a, check=True)


def dur(f):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f],
                                capture_output=True, text=True).stdout.strip())


def frame(f, t, png):
    sh("ffmpeg", "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", f, "-frames:v", "1", png)


clips = []
for d in sorted(os.listdir(work)):
    p = os.path.join(work, d)
    if os.path.isfile(os.path.join(p, "final.mp4")):
        s = json.load(open(os.path.join(p, "script.json")))
        clips.append({"file": os.path.join(p, "final.mp4"), "title": s.get("title", "").replace("#shorts", "").strip(),
                      "name": (s.get("topic") or {}).get("label") or (s.get("topic") or {}).get("name", "")})
if len(clips) < 4:
    sys.exit(f"only {len(clips)} clips rendered")


def card(text1, text2, bg_png, png):
    bg = Image.open(bg_png).convert("RGB").resize((1920, 1080)).filter(ImageFilter.GaussianBlur(18))
    bg = Image.blend(bg, Image.new("RGB", bg.size, (8, 8, 14)), 0.55)
    d = ImageDraw.Draw(bg)
    for y, t, f, c in ((390, text1, F(96), (255, 255, 255)), (530, text2, F(56), (255, 205, 60))):
        while d.textlength(t, font=f) > 1700:
            f = F(f.size - 4)
        d.text((960, y), t, font=f, fill=c, anchor="mm", stroke_width=6, stroke_fill=(0, 0, 0))
    bg.save(png)


# ---- each Short -> 16:9 (blurred copy behind, sharp Short in the middle)
parts, chapters, t = [], [], 0.0
frame(clips[0]["file"], dur(clips[0]["file"]) * 0.45, f"{out}/f0.png")
card(G["title"].split(":")[0].upper(), G["tagline"], f"{out}/f0.png", f"{out}/intro.png")
sh("ffmpeg", "-v", "error", "-y", "-loop", "1", "-t", "4", "-i", f"{out}/intro.png", "-f", "lavfi", "-t", "4", "-i",
   "anullsrc=r=48000:cl=stereo", "-vf", "fade=t=in:d=0.5,fade=t=out:st=3.5:d=0.5,format=yuv420p", "-r", "30",
   "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-c:a", "aac", "-b:a", "160k", "-shortest", f"{out}/p00.mp4")
parts.append(f"{out}/p00.mp4"); chapters.append((0.0, "Intro")); t += dur(f"{out}/p00.mp4")
for i, c in enumerate(clips, 1):
    o = f"{out}/p{i:02d}.mp4"
    sh("ffmpeg", "-v", "error", "-y", "-i", c["file"], "-filter_complex",
       "[0:v]scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,boxblur=30:3,eq=brightness=-0.18[bg];"
       "[0:v]scale=-2:1080[fg];[bg][fg]overlay=(W-w)/2:0,fps=30,format=yuv420p[v];"
       "[0:a]aformat=sample_rates=48000:channel_layouts=stereo[a]",
       "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-c:a", "aac", "-b:a", "160k", o)
    chapters.append((t, c["title"] or c["name"])); parts.append(o); t += dur(o)
frame(clips[-1]["file"], dur(clips[-1]["file"]) * 0.5, f"{out}/fz.png")
card("SUBSCRIBE FOR MORE", "New empire maps every day", f"{out}/fz.png", f"{out}/outro.png")
sh("ffmpeg", "-v", "error", "-y", "-loop", "1", "-t", "5", "-i", f"{out}/outro.png", "-f", "lavfi", "-t", "5", "-i",
   "anullsrc=r=48000:cl=stereo", "-vf", "fade=t=in:d=0.5,format=yuv420p", "-r", "30", "-c:v", "libx264", "-preset", "veryfast",
   "-crf", "20", "-c:a", "aac", "-b:a", "160k", "-shortest", f"{out}/p99.mp4")
parts.append(f"{out}/p99.mp4")
open(f"{out}/parts.txt", "w").write("".join(f"file '{os.path.abspath(p)}'\n" for p in parts))
sh("ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", f"{out}/parts.txt", "-c", "copy", "-movflags", "+faststart",
   f"{out}/long.mp4")
total = dur(f"{out}/long.mp4")

# ---- thumbnail 1280x720: three map frames side by side + big title
th = Image.new("RGB", (1280, 720), (10, 10, 16))
picks = [clips[k] for k in (0, len(clips) // 2, len(clips) - 1)]
for k, c in enumerate(picks):
    frame(c["file"], dur(c["file"]) * 0.62, f"{out}/t{k}.png")
    im = Image.open(f"{out}/t{k}.png").convert("RGB")
    w = 1280 // 3
    big = int(w * 1.3)  # zoom in a little so the Short's own title band at the top is cut off
    im = im.resize((big, int(im.height * big / im.width)))
    y0 = min(int(im.height * 0.2), im.height - 720)
    th.paste(im.crop(((big - w) // 2, y0, (big - w) // 2 + w, y0 + 720)), (k * w, 0))
shade = Image.new("RGBA", (1280, 720), (0, 0, 0, 0)); sd = ImageDraw.Draw(shade)
for y in range(720):
    a = int(200 * max(0, 1 - y / 330)) if y < 330 else int(150 * max(0, (y - 520) / 200))
    sd.line([(0, y), (1280, y)], fill=(0, 0, 0, a))
th = Image.alpha_composite(th.convert("RGBA"), shade).convert("RGB")
d = ImageDraw.Draw(th)
lines = G["thumb"]
for k, (txt, col) in enumerate(zip(lines, [(255, 255, 255), (255, 205, 60)])):
    f = F(104 if k == 0 else 92)
    while d.textlength(txt, font=f) > 1220:
        f = F(f.size - 4)
    d.text((640, 95 + k * 115), txt, font=f, fill=col, anchor="mm", stroke_width=8, stroke_fill=(0, 0, 0))
th.save(f"{out}/thumb.jpg", quality=90)


def ts(x):
    x = int(x)
    return f"{x // 60}:{x % 60:02d}"


desc = (f"{G['desc']}\n\n" + "\n".join(f"{ts(a)} {n}" for a, n in chapters) +
        "\n\n🔔 Subscribe to Empire Maps for a new history map every day.\n"
        "Map borders: historical-basemaps by André Ourednik (GPL-3.0). Narration made with AI.\n\n"
        "#history #maps #empires #historymaps #animatedmap")
json.dump({"title": G["title"][:100], "description": desc, "tags": G["tags"], "duration": round(total, 1),
           "chapters": chapters}, open(f"{out}/meta.json", "w"), indent=1, ensure_ascii=False)
print("long video", round(total, 1), "s,", len(clips), "maps")
if total < 300:
    print("WARNING: shorter than 5 minutes")
