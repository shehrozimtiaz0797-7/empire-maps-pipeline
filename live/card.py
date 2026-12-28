"""The board between two wars of the Empire War live (28 Dec 2026, owner: "jesa tumay sai lagta hai karo mujh watching and view sy mtlb hai").
Shows who won the last war and the viewers who typed an empire in the chat, with their own names. Only real chat names, never invented ones.
Runs on the server (Pillow + ffmpeg only). The picture settings must stay exactly those of war-boards.yml: the live copies the picture, it does not make it new. build(card folder, out.ts, winner key or None, {empire key: [names]}, number)."""
import glob, os, subprocess, sys
from PIL import Image, ImageDraw, ImageFont
W, H, SEC = 1920, 1080, 12
E = [('rome', 'ROME', (206, 48, 48)), ('ottoman', 'OTTOMANS', (20, 150, 92)), ('mongol', 'MONGOLS', (234, 98, 26)), ('egypt', 'EGYPT', (226, 186, 70)), ('persia', 'PERSIA', (24, 160, 190)), ('viking', 'VIKINGS', (120, 170, 205)),
     ('byzantine', 'BYZANTIUM', (196, 60, 150)), ('frank', 'FRANKS', (56, 104, 226)), ('carthage', 'CARTHAGE', (150, 88, 214)), ('caliphate', 'CALIPHATE', (120, 140, 60)), ('poland', 'POLAND', (244, 120, 130)), ('russia', 'RUSSIA', (86, 120, 150))]


def picture(d, winner, teams):
    F = lambda s, w=800: ImageFont.truetype('%s/Barlow-%d.ttf' % (d, w), s)
    teams = dict(teams); hello = teams.pop('_hello', [])
    im = Image.open(d + '/base.png').convert('RGB'); g = ImageDraw.Draw(im, 'RGBA')

    def fit(t, w, s, wt=700):
        f = F(s, wt)
        while g.textlength(t, font=f) > w and s > 20: s -= 2; f = F(s, wt)
        return f
    lab = {k: n for k, n, c in E}
    if winner in lab:
        t = lab[winner] + ' WON THE WAR!'; f = fit(t, 1300, 128, 800); w = g.textlength(t, font=f); x = (W - w - 170) / 2
        s = Image.open('%s/big_%s.png' % (d, winner)).convert('RGBA'); im.paste(s, (int(x), 26), s); g.text((x + 180, 112), t, font=f, fill=(255, 222, 70), anchor='lm', stroke_width=9, stroke_fill=(8, 8, 18))
    else: g.text((W / 2, 112), 'PICK YOUR EMPIRE!', font=F(128), fill=(255, 222, 70), anchor='mm', stroke_width=9, stroke_fill=(8, 8, 18))
    n = sum(len(v) for v in teams.values())
    g.text((W / 2, 222), 'HELLO %s! PICK AN EMPIRE' % hello[0] if hello else 'FIGHTERS FROM THE CHAT' if n else 'TYPE ONE WORD IN THE CHAT AND YOUR NAME APPEARS HERE', font=F(50, 700), fill=(255, 255, 255), anchor='mm', stroke_width=5, stroke_fill=(8, 8, 18))
    tw, th, gap = 440, 206, 22; x0 = (W - 4 * tw - 3 * gap) // 2; y0 = 272
    for i, (k, name, c) in enumerate(E):
        x, y = x0 + i % 4 * (tw + gap), y0 + i // 4 * (th + gap); v = teams.get(k, []); on = bool(v) or not n
        g.rounded_rectangle((x, y, x + tw, y + th), 20, fill=(tuple(int(q * .42) for q in c) if on else (22, 26, 42)) + (235,), outline=(255, 222, 70) if k == winner else tuple(c), width=7 if k == winner else 3)
        s = Image.open('%s/s_%s.png' % (d, k)).convert('RGBA'); im.paste(s, (x + 14, y + 12), s); g = ImageDraw.Draw(im, 'RGBA')
        g.text((x + 106, y + 52), name, font=fit(name, tw - 125, 52, 800), fill='white', anchor='lm', stroke_width=3, stroke_fill=(8, 8, 18))
        if v:
            for q, t in enumerate(v[:2]): g.text((x + 22, y + 122 + q * 48), t, font=fit(t, tw - (130 if q == 1 and len(v) > 2 else 40), 44), fill=(255, 236, 170), anchor='lm')
            if len(v) > 2: g.text((x + tw - 18, y + 170), '+%d' % (len(v) - 2), font=F(44), fill='white', anchor='rm')
        else: g.text((x + 22, y + 146), 'type  ' + name.lower(), font=F(42, 600), fill=(225, 230, 245, 255 if on else 150), anchor='lm')
    t = 'TYPE YOUR EMPIRE IN THE CHAT NOW'; g.rounded_rectangle((360, 966, 1560, 1046), 24, fill=(255, 214, 40)); g.text((W / 2, 1006), t, font=F(62), fill=(16, 16, 28), anchor='mm')
    return im


def build(d, out, winner, teams, num=0):
    picture(d, winner, teams).save(out + '.png', compress_level=1); snd = sorted(glob.glob(d + '/sound*.flac')); tmp = out + '.tmp'
    vf = "[0:v]fps=30,format=rgb24[a];[a][1:v]overlay=x='-W+W*t/%d':y=1066:format=rgb,fade=t=in:d=0.3,fade=t=out:st=%.2f:d=0.3,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv[v]" % (SEC, SEC - .3)
    subprocess.run(['nice', '-n', '12', 'ffmpeg', '-v', 'error', '-y', '-loop', '1', '-framerate', '30', '-t', str(SEC), '-i', out + '.png', '-f', 'lavfi', '-t', str(SEC), '-i', 'color=c=0xFFD628:s=1920x14:r=30', '-i', snd[num % len(snd)],
                    '-filter_complex', vf, '-map', '[v]', '-map', '2:a', '-frames:v', str(SEC * 30), '-t', str(SEC), '-c:v', 'libx264', '-preset', 'veryfast', '-threads', '2', '-profile:v', 'high', '-level', '4.1', '-crf', '22', '-maxrate', '3300k', '-bufsize', '6600k',
                    '-g', '60', '-keyint_min', '60', '-sc_threshold', '0', '-bf', '2', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:a', 'aac', '-aac_coder', 'twoloop', '-b:a', '320k', '-ar', '48000', '-ac', '2', '-f', 'mpegts', tmp], check=True, timeout=100)
    os.replace(tmp, out)


if __name__ == '__main__': build(sys.argv[1], sys.argv[2], sys.argv[3] or None, dict(x.split('=') and (x.split('=')[0], x.split('=')[1].split(',')) for x in sys.argv[4:]))
