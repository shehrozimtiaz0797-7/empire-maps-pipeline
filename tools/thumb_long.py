"""Thumbnail for an Empire Maps long compilation (1280x720): three map frames side by side + big two-line title.

Used by compile_long.py, and on its own to redo a thumbnail from a finished long.mp4:
  python tools/thumb_long.py <long.mp4> <meta.json> <group_id> <out.jpg>
"""
import json, os, subprocess, sys
from PIL import Image, ImageDraw

FONT = "fonts/Poppins-ExtraBold.ttf"


def font(z):
    from PIL import ImageFont
    return ImageFont.truetype(FONT, z)


def make_thumb(shorts, lines, out):
    """shorts: three 9:16 PIL images (frames of the Shorts). Shows the map part only: the Short's title band at the
    top and its caption at the bottom are cut off, so nothing collides with the big title."""
    th = Image.new("RGB", (1280, 720), (10, 10, 16))
    w = 1280 // 3 + 1
    for k, im in enumerate(shorts):
        im = im.convert("RGB")
        big = int(w * 1.6)
        im = im.resize((big, int(im.height * big / im.width)), Image.LANCZOS)
        y0 = max(0, min(int(im.height * 0.21), im.height - 720))
        x0 = (big - w) // 2
        th.paste(im.crop((x0, y0, x0 + w, y0 + 720)), (k * (1280 // 3), 0))
    shade = Image.new("RGBA", (1280, 720), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shade)
    for y in range(720):
        a = int(205 * max(0, 1 - y / 340)) if y < 340 else int(120 * max(0, (y - 560) / 160))
        sd.line([(0, y), (1280, y)], fill=(0, 0, 0, a))
    for x in (1280 // 3, 2 * 1280 // 3):  # thin dark seams between the three maps
        sd.rectangle([x - 2, 0, x + 2, 720], fill=(0, 0, 0, 170))
    th = Image.alpha_composite(th.convert("RGBA"), shade).convert("RGB")
    d = ImageDraw.Draw(th)
    for k, (txt, col) in enumerate(zip(lines, [(255, 255, 255), (255, 205, 60)])):
        f = font(104 if k == 0 else 92)
        while d.textlength(txt, font=f) > 1220:
            f = font(f.size - 4)
        d.text((640, 95 + k * 115), txt, font=f, fill=col, anchor="mm", stroke_width=8, stroke_fill=(0, 0, 0))
    th.save(out, quality=90)


def frame_at(video, t, png, crop=None):
    vf = ["-vf", crop] if crop else []
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", video, *vf, "-frames:v", "1", png], check=True)
    return Image.open(png)


if __name__ == "__main__":
    video, meta, gid, out = sys.argv[1:5]
    m = json.load(open(meta))
    groups = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "compilations.json")))
    G = next(g for g in groups if g["id"] == gid)
    ch = [c[0] for c in m["chapters"]][1:] + [m["duration"] - 5]  # map chapters (after the intro), end before outro
    n = len(ch) - 1
    picks = (0, n // 2, n - 1)
    ims = []
    for k, p in enumerate(picks):
        t = ch[p] + 0.62 * (ch[p + 1] - ch[p])
        # the sharp Short sits in the middle of the 1920x1080 frame at full height (608 px wide)
        ims.append(frame_at(video, t, f"/tmp/rt{k}.png", "crop=606:1080:657:0"))
    make_thumb(ims, G["thumb"], out)
    print("thumbnail", out)
