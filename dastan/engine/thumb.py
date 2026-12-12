"""YouTube thumbnail (1280x720) for a Dastan episode.
Background: a frame of the video; right: big round portrait with a gold ring; left: 2 lines of big text + EP badge.
story.json "thumb": {"lines": ["400 KHAIME", "SE SALTANAT TAK"], "portrait": "p_ertugrul", "badge": "EP 1", "frame_t": 3}
usage: python thumb.py story.json frame.jpg assets_dir out.jpg
"""
import json, os, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
FONT = os.path.join(ROOT, "fonts", "Poppins-Bold.ttf")
W, H = 1280, 720


def main(story, frame, assets, out):
    st = json.load(open(story))
    th = st.get("thumb", {})
    bg = Image.open(frame).convert("RGB")
    s = max(W / bg.width, H / bg.height) * 1.08
    bg = bg.resize((int(bg.width * s), int(bg.height * s)), Image.LANCZOS)
    bg = bg.crop(((bg.width - W) // 2, (bg.height - H) // 2, (bg.width - W) // 2 + W, (bg.height - H) // 2 + H))
    # punchier colours + left side darkened for the text
    a = np.asarray(bg).astype(np.float32)
    a = np.clip((a - 128) * 1.15 + 128, 0, 255)
    grad = np.linspace(0.25, 1.0, W)[None, :, None] ** 0.8
    a = a * grad
    yy, xx = np.mgrid[0:H, 0:W]
    vig = 1 - 0.45 * (((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2) / 2
    a = a * vig[..., None]
    img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(img)

    # portrait
    p = th.get("portrait")
    pp = os.path.join(assets, f"{p}.png") if p else None
    if pp and os.path.exists(pp):
        im = Image.open(pp).convert("RGB")
        S = int(min(im.size) * 0.8)
        im = im.crop(((im.width - S) // 2, int(im.height * 0.05), (im.width - S) // 2 + S, int(im.height * 0.05) + S))
        D = 470
        im = im.resize((D, D), Image.LANCZOS)
        cx, cy = W - 300, H // 2 + 10
        glow = Image.new("L", (W, H), 0)
        ImageDraw.Draw(glow).ellipse((cx - D // 2 - 40, cy - D // 2 - 40, cx + D // 2 + 40, cy + D // 2 + 40), fill=200)
        glow = glow.filter(ImageFilter.GaussianBlur(40))
        img = Image.composite(Image.new("RGB", (W, H), (255, 190, 60)), img, glow)
        d = ImageDraw.Draw(img)
        d.ellipse((cx - D // 2 - 14, cy - D // 2 - 14, cx + D // 2 + 14, cy + D // 2 + 14), fill=(255, 200, 70))
        d.ellipse((cx - D // 2 - 6, cy - D // 2 - 6, cx + D // 2 + 6, cy + D // 2 + 6), fill=(60, 25, 10))
        m = Image.new("L", (D, D), 0)
        ImageDraw.Draw(m).ellipse((0, 0, D - 1, D - 1), fill=255)
        img.paste(im, (cx - D // 2, cy - D // 2), m)
        d = ImageDraw.Draw(img)

    lines = th.get("lines", [st.get("title", "")[:20]])
    y = 190
    for i, t in enumerate(lines[:3]):
        size = 118 if i == 0 else 70
        f = ImageFont.truetype(FONT, size)
        while f.getlength(t) > 700 and size > 40:
            size -= 4
            f = ImageFont.truetype(FONT, size)
        col = (255, 214, 60) if i == 0 else (255, 255, 255)
        d.text((60, y), t, font=f, fill=col, stroke_width=max(6, size // 12), stroke_fill=(20, 8, 0))
        y += int(size * 1.15)
    if th.get("badge"):
        f = ImageFont.truetype(FONT, 44)
        tw = f.getlength(th["badge"])
        d.rounded_rectangle((50, 60, 50 + tw + 44, 60 + 70), radius=14, fill=(200, 25, 30))
        d.text((72, 66), th["badge"], font=f, fill=(255, 255, 255))
    f = ImageFont.truetype(FONT, 34)
    d.text((62, H - 80), th.get("footer", "DASTAN-E-SALTANAT"), font=f, fill=(255, 230, 170), stroke_width=4, stroke_fill=(20, 8, 0))
    img.save(out, "JPEG", quality=90)
    print("thumbnail:", out, os.path.getsize(out) // 1024, "KB")


if __name__ == "__main__":
    main(*sys.argv[1:5])
