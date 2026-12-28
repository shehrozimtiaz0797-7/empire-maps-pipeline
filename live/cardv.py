"""The standing board (1080x1920) between two wars of the Empire War live, for the Shorts feed (28 Dec 2026). Same job, same files (card.zip) and same rules as card.py:
only real chat names. The lower third stays empty of important things, because the YouTube app shows the chat there. Picture settings exactly those of war-vert.yml."""
import glob, subprocess, os, sys
from PIL import Image, ImageDraw, ImageFont
W, H, SEC = 1080, 1920, 12
E = [('rome', 'ROME', (206, 48, 48)), ('ottoman', 'OTTOMANS', (20, 150, 92)), ('mongol', 'MONGOLS', (234, 98, 26)), ('egypt', 'EGYPT', (226, 186, 70)), ('persia', 'PERSIA', (24, 160, 190)), ('viking', 'VIKINGS', (120, 170, 205)),
     ('byzantine', 'BYZANTIUM', (196, 60, 150)), ('frank', 'FRANKS', (56, 104, 226)), ('carthage', 'CARTHAGE', (150, 88, 214)), ('caliphate', 'CALIPHATE', (120, 140, 60)), ('poland', 'POLAND', (244, 120, 130)), ('russia', 'RUSSIA', (86, 120, 150))]
Y, D = (255, 222, 70), (8, 8, 18)


def picture(d, winner, teams):
    F = lambda s, w=800: ImageFont.truetype('%s/Barlow-%d.ttf' % (d, w), s)
    teams = dict(teams); hello = teams.pop('_hello', [])
    im = Image.open(d + '/base.png').convert('RGB').crop((656, 0, 1264, 1080)).resize((W, H), Image.BICUBIC); g = ImageDraw.Draw(im, 'RGBA')

    def fit(t, w, s, wt=700):
        f = F(s, wt)
        while g.textlength(t, font=f) > w and s > 20: s -= 2; f = F(s, wt)
        return f
    lab = {k: n for k, n, c in E}; n = sum(len(v) for v in teams.values())
    if winner in lab:
        t = lab[winner]; f = fit(t, 760, 150, 800); w = g.textlength(t, font=f); x = (W - w - 180) / 2
        s = Image.open('%s/big_%s.png' % (d, winner)).convert('RGBA'); im.paste(s, (int(x), 180), s); g.text((x + 190, 262), t, font=f, fill=Y, anchor='lm', stroke_width=9, stroke_fill=D)
        g.text((W / 2, 392), 'WON THE WAR!', font=F(96), fill='white', anchor='mm', stroke_width=7, stroke_fill=D)
    else:
        g.text((W / 2, 250), 'PICK YOUR', font=F(140), fill=Y, anchor='mm', stroke_width=9, stroke_fill=D); g.text((W / 2, 385), 'EMPIRE!', font=F(140), fill=Y, anchor='mm', stroke_width=9, stroke_fill=D)
    t = 'HELLO %s! PICK AN EMPIRE' % hello[0] if hello else 'FIGHTERS FROM THE CHAT' if n else 'TYPE ONE WORD, YOUR NAME APPEARS HERE'
    g.text((W / 2, 492), t, font=fit(t, W - 90, 52), fill=(255, 236, 170) if hello else 'white', anchor='mm', stroke_width=5, stroke_fill=D)
    tw, th, gap = 330, 172, 18; x0 = (W - 3 * tw - 2 * gap) // 2; y0 = 546
    for i, (k, name, c) in enumerate(E):
        x, y = x0 + i % 3 * (tw + gap), y0 + i // 3 * (th + gap); v = teams.get(k, []); on = bool(v) or not n
        g.rounded_rectangle((x, y, x + tw, y + th), 20, fill=(tuple(int(q * .42) for q in c) if on else (22, 26, 42)) + (235,), outline=Y if k == winner else tuple(c), width=7 if k == winner else 3)
        s = Image.open('%s/s_%s.png' % (d, k)).convert('RGBA'); im.paste(s, (x + 12, y + 10), s); g = ImageDraw.Draw(im, 'RGBA')
        g.text((x + 98, y + 50), name, font=fit(name, tw - 112, 50, 800), fill='white', anchor='lm', stroke_width=3, stroke_fill=D)
        if v:
            t = v[0]; g.text((x + 18, y + 126), t, font=fit(t, tw - (96 if len(v) > 1 else 34), 44), fill=(255, 236, 170), anchor='lm')
            if len(v) > 1: g.text((x + tw - 14, y + 126), '+%d' % (len(v) - 1), font=F(42), fill='white', anchor='rm')
        else: g.text((x + 18, y + 126), 'type ' + name.lower(), font=F(40, 600), fill=(225, 230, 245, 255 if on else 150), anchor='lm')
    g.rounded_rectangle((60, 1330, W - 60, 1434), 26, fill=(255, 214, 40)); t = 'TYPE YOUR EMPIRE IN THE CHAT'; g.text((W / 2, 1382), t, font=fit(t, W - 190, 76, 800), fill=(16, 16, 28), anchor='mm')
    return im


def build(d, out, winner, teams, num=0):
    picture(d, winner, teams).save(out + '.png', compress_level=1); snd = sorted(glob.glob(d + '/sound*.flac')); tmp = out + '.tmp'
    vf = "[0:v]fps=30,format=rgb24[a];[a][1:v]overlay=x='-W+W*t/%d':y=1470:format=rgb,fade=t=in:d=0.3,fade=t=out:st=%.2f:d=0.3,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv[v]" % (SEC, SEC - .3)
    subprocess.run(['nice', '-n', '12', 'ffmpeg', '-v', 'error', '-y', '-loop', '1', '-framerate', '30', '-t', str(SEC), '-i', out + '.png', '-f', 'lavfi', '-t', str(SEC), '-i', 'color=c=0xFFD628:s=1080x14:r=30', '-i', snd[num % len(snd)],
                    '-filter_complex', vf, '-map', '[v]', '-map', '2:a', '-frames:v', str(SEC * 30), '-t', str(SEC), '-c:v', 'libx264', '-preset', 'veryfast', '-threads', '2', '-profile:v', 'high', '-level', '4.1', '-crf', '22', '-maxrate', '3300k', '-bufsize', '6600k',
                    '-g', '60', '-keyint_min', '60', '-sc_threshold', '0', '-bf', '2', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:a', 'aac', '-aac_coder', 'twoloop', '-b:a', '320k', '-ar', '48000', '-ac', '2', '-f', 'mpegts', tmp], check=True, timeout=100)
    os.replace(tmp, out)


if __name__ == '__main__': build(sys.argv[1], sys.argv[2], sys.argv[3] or None, dict(x.split('=') and (x.split('=')[0], x.split('=')[1].split(',')) for x in sys.argv[4:]))
