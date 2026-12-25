"""Eight original tunes for Empire Maps, one per video in turn. Owner, 26 Dec 2026: "har video ma different music use karo jitny b abi tak bhjy 1 sy 8".
1 cinematic, 2 groove, 3 caper, 4 march, 5 wardrums, 6 eastern, 7 strategy, 8 choir. Composed for this channel; instruments: FluidR3 sound library (MIT licence)
plus drum hits made here. No outside music, so no copyright claims.

    make(total, out, drop=.., quiet=[(a, b)], hit=.., pick=None)   -> name; writes a stereo 48 kHz wav (music only)
drop = the big moment (music gets loud), quiet = sad or serious parts (music almost stops), hit = the last strong word (final chord).
pick = 1-8, or None: number of videos in history.json decides, so two videos in a row never get the same tune.
Needs: apt fluidsynth + fluid-soundfont-gm, pip mido numpy. Callers must fall back to their old music if this raises."""
import json, os, subprocess, sys, tempfile, wave
import numpy as np
import mido
SR = 48000
HERE = os.path.dirname(os.path.abspath(__file__))
ORDER = [5, 7, 2, 8, 4, 3, 1, 6]   # neighbours sound clearly different
rng = np.random.default_rng(11)


def sf2():
    for p in (os.environ.get('SF2'), '/usr/share/sounds/sf2/FluidR3_GM.sf2', '/usr/share/sounds/sf2/default-GM.sf2'):
        if p and os.path.exists(p): return p
    raise RuntimeError('no sound library')


class Times:
    def __init__(s, total, drop, quiet, hit, start2): s.T, s.drop, s.quiet, s.hit, s.start2 = total, drop, quiet or [], hit, start2


class Song:
    def __init__(s, X, bpm, beats=4):
        s.X = X; s.b = 60 / bpm; s.bar = s.b * beats; s.o = X.drop - int(np.ceil(X.drop / s.bar)) * s.bar; s.ev = []; s.dr = []
    def bars(s): return [(k, s.o + k * s.bar) for k in range(0, int((s.X.T - s.o) / s.bar) + 1)]
    def part(s, t):
        if any(a <= t + .2 < b for a, b in s.X.quiet): return 'quiet'
        return 'intro' if t < s.X.start2 - .3 else 'build' if t < s.X.drop - .1 else 'full'
    def note(s, p, n, t, d, v, h=.006):
        if t < 0:
            if d < .5 or t + d < .4: return
            d += t; t = 0
        if t > s.X.hit - .05: return
        if p in (71, 73, 60, 11, 111) and v > 40 and s.part(t) == 'quiet': return
        s.ev.append((p, n, max(0, t + rng.normal() * h * (t > 0)), min(d, max(.05, s.X.hit - t)), int(min(127, max(1, v + rng.normal() * 4)))))
    def hit(s, k, t, v):
        if 0 <= t + .01 and t < s.X.hit - .05: s.dr.append((k, max(0, t + rng.normal() * .004), v))
    def end(s, L):
        for p, n, v, d in L: s.ev.append((p, n, s.X.hit, d, v))
    def render(s, f, gain=.6):
        m = mido.MidiFile(ticks_per_beat=1000); tr = mido.MidiTrack(); m.tracks.append(tr); tr.append(mido.MetaMessage('set_tempo', tempo=1000000))
        pr = sorted({e[0] for e in s.ev if e[0] >= 0}); ch = {p: (i if i < 9 else i + 1) for i, p in enumerate(pr)}; ch[-1] = 9; q = []
        for i, p in enumerate(pr):
            q += [(0, 0, mido.Message('program_change', channel=ch[p], program=p)), (0, 0, mido.Message('control_change', channel=ch[p], control=10, value=64 + [0, -26, 26, -14, 14, -36, 36, 0, 20][i % 9])), (0, 0, mido.Message('control_change', channel=ch[p], control=91, value=60))]
        for p, n, t, d, v in s.ev: q += [(t, 2, mido.Message('note_on', channel=ch[p], note=n, velocity=v)), (t + d, 1, mido.Message('note_off', channel=ch[p], note=n))]
        q.sort(key=lambda x: (x[0], x[1])); last = 0
        for t, _, msg in q: k = round(t * 1000); tr.append(msg.copy(time=k - last)); last = k
        m.save(f + '.mid'); subprocess.run(['fluidsynth', '-ni', '-F', f + '.raw.wav', '-r', str(SR), '-g', str(gain), sf2(), f + '.mid'], check=True, capture_output=True, timeout=300)


def boom(f0=74, f1=38, d=1.5, n=.25, dec=3.6):
    x = np.arange(int(d * SR)) / SR; f = f1 + (f0 - f1) * np.exp(-x * 22)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-x * dec) + n * np.convolve(rng.normal(size=len(x)), np.ones(14) / 14, 'same') * np.exp(-x * 30) * 2.2


def tom(f=120): return boom(f * 1.5, f, .6, .35, 8)


def drums(s):
    L = {'B': boom(), 'b': boom(96, 52, .9, .3, 6), 't': tom(120), 'u': tom(165), 'k': boom(420, 240, .12, .9, 45)}; n = int((s.X.T + 3) * SR); o = np.zeros(n)
    for k, t, v in s.dr: q = L[k] * v * rng.uniform(.92, 1.05); i = int(t * SR); q = q[:n - i]; o[i:i + len(q)] += q
    for t, g in ((s.X.hit, 1.25), (s.X.drop, 1.0)): q = boom(80, 32, 2.8, .4, 1.6) * g; i = int(t * SR); o[i:i + len(q)] += q[:n - i]
    r = int(1.5 * SR); ir = np.stack([rng.normal(size=r) * np.exp(-np.arange(r) / SR * 4.2) for _ in (0, 1)], 1); ir /= np.sqrt((ir ** 2).sum(0)); F = 2 ** int(np.ceil(np.log2(n + r))); Z = np.fft.rfft(o, F)
    wet = np.stack([np.fft.irfft(Z * np.fft.rfft(ir[:, c], F), F)[:n] for c in (0, 1)], 1); return np.tanh((o[:, None] * .85 + wet * .30) * 1.1)


def rise(s,p,ns,v0=30,v1=100):   # swell into the drop
    for i in range(16): t=s.X.drop-4*s.b+i*s.b/4; [s.note(p,n,t,.16,v0+(v1-v0)*i/16) for n in ns]; s.hit('t',t,.15+.5*i/16)


def cinematic(X):
    s=Song(X, 92); C=[(38,[50,57,62,65]),(34,[50,58,62,65]),(41,[53,57,60,65]),(36,[52,55,60,64])]
    for k,t in s.bars():
        b,c=C[k%4]; P=s.part(t); up=[c[0]+12,c[2]+12,c[3]+12,c[2]+12]
        if P=='quiet': [s.note(48,n,t,s.bar*1.1,40) for n in c[1:]]; s.note(0,c[3]+12,t,3,48); s.note(0,c[2]+12,t+2*s.b,2,40); continue
        for i in range(8): s.note(0,up[i%4]+(12 if i==6 and P=='full' else 0),t+i*s.b/2,s.b*.9,58 if i%4 else 72)
        s.note(0,b+12,t,s.bar,62)
        if P!='intro': [s.note(48,n,t,s.bar*1.05,52 if P=='build' else 66) for n in c]; s.note(42,b+12,t,s.bar,66)
        if P=='build' and t>X.drop-4*s.bar: [s.note(45,c[1+i%3],t+i*s.b/2,.2,62) for i in range(8)]
        if P=='full':
            s.note(43,b,t,s.bar,80); [s.note(48,c[i%4]+12,t+i*s.b/2,.16,60+14*(i%4==0)) for i in range(8)]
            for x,v in ((0,104),(1.5,76),(2,92),(3.5,70)): s.note(116,45 if x in(0,2) else 50,t+x*s.b,.6,v)
            [s.note(-1,70,t+i*s.b/2,.1,34) for i in range(8)]
        elif P=='build': s.note(116,43,t,.8,74)
    s.note(-1,49,X.drop,2,78); s.note(47,38,X.drop,1.5,100); s.end([(48,n,84,1.4) for n in (50,57,62,65)]+[(116,43,112,1),(47,38,104,1.4),(0,38,96,1.5)]); return s
def groove(X):
    s=Song(X, 90); C=[(33,[55,60,64,67]),(38,[53,57,60,64]),(41,[52,57,60,64]),(40,[50,56,59,64])]; mel=[(76,0,1),(74,1.5,.5),(72,2,1),(69,3,1),(72,4,1.5),(74,6,1),(69,8,2),(67,10,1),(69,11,1),(71,12,1.5),(68,14,2)]
    for k,t in s.bars():
        b,c=C[k%4]; P=s.part(t); sw=s.b*.08
        if P=='quiet': [s.note(4,n,t,s.bar,46) for n in c]; continue
        for x,d,v in ((0,1.4,60),(1.75,.5,46),(2.5,1.2,54)): [s.note(4,n,t+x*s.b,d*s.b,v) for n in c]
        if P!='intro':
            for x,n,v in ((0,b,92),(1.5,b+7,70),(2,b+12,76),(3,b+7,74),(3.5,b+10,64)): s.note(32,n,t+x*s.b+(sw if x%1 else 0),s.b*.6,v)
            for x in (0,2.5) : s.note(-1,36,t+x*s.b,.1,88)
            for x in (1,3): s.note(-1,38,t+x*s.b+.012,.1,76)
            for i in range(8): s.note(-1,42,t+i*s.b/2+(sw if i%2 else 0),.1,50 if i%2 else 62)
        if P=='full':
            s.note(-1,46,t+3.5*s.b+sw,.2,54); [s.note(28,c[2]+12,t+x*s.b,.12,62) for x in (.5,1.5,2.75)]
            if k%4==0: [s.note(11,n,t+x*s.b,d*s.b,70) for n,x,d in mel]
    s.note(-1,49,X.drop,2,70); s.end([(4,n,80,1.6) for n in (45,55,60,64,71)]+[(32,33,96,1.4),(-1,36,96,.3),(-1,49,66,1.5)]); return s
def caper(X):
    s=Song(X, 112); C=[(43,[55,58,62]),(43,[55,58,62]),(36,[55,60,63]),(38,[54,57,62])]; mel=[(74,0,.5),(75,.5,.5),(74,1,.5),(70,2,.5),(67,3,1),(74,4,.5),(77,4.5,.5),(74,5,.5),(70,6,1),(72,8,.5),(74,8.5,.5),(75,9,1),(72,10,.5),(67,11,1),(69,12,.5),(70,12.5,.5),(69,13,.5),(66,14,1.5)]
    for k,t in s.bars():
        b,c=C[k%4]; P=s.part(t)
        if P=='quiet': [s.note(45,n,t,.4,44) for n in c]; s.note(48,c[2]+12,t,s.bar,36); continue
        for x in (0,2): s.note(45,b+(7 if x else 0)-(12 if b>40 else 0)+12,t+x*s.b,.3,84); s.note(70,b+(7 if x else 0),t+x*s.b,.22,72 if P!='intro' else 50)
        for x in (1,3,3.5 if k%2 else 1): [s.note(45,n+12,t+x*s.b,.25,66) for n in c]
        if P!='intro': [s.note(-1,39 if x==3 else 37,t+x*s.b,.1,50) for x in (1,3)]; [s.note(-1,70,t+i*s.b/2,.1,30+14*(i%2)) for i in range(8)]
        if k%4==0 and P!='intro': [s.note(71 if P=='build' else 73,n+(0 if P=='build' else 12),t+x*s.b,d*s.b*.75,74) for n,x,d in mel]
        if P=='full': [s.note(45,c[i%3]+24,t+i*s.b/2,.18,58) for i in range(8)]; s.note(-1,36,t,.1,80); s.note(-1,36,t+2*s.b,.1,70); s.note(-1,81,t+3*s.b,.4,40)
    s.end([(45,n,100,.6) for n in (43,55,62,67,70,79)]+[(70,31,96,.5),(-1,36,100,.2),(47,43,96,.8)]); return s
def march(X):
    s=Song(X, 100); C=[(36,[48,55,60,63]),(32,[48,56,60,63]),(39,[51,55,58,63]),(43,[50,55,59,62])]; mel=[(60,0,1.5),(67,1.5,.5),(67,2,1.5),(65,3.5,.5),(63,4,1.5),(65,5.5,.5),(60,6,2),(63,8,1.5),(67,9.5,.5),(70,10,1.5),(68,11.5,.5),(67,12,2),(62,14,1),(59,15,1)]
    for k,t in s.bars():
        b,c=C[k%4]; P=s.part(t)
        if P=='quiet': [s.note(48,n,t,s.bar*1.1,38) for n in c]; s.note(60,c[2],t,s.bar,34); continue
        sn=[(0,86),(.75,48),(1,66),(1.5,50),(1.75,50),(2,80),(2.75,48),(3,64),(3.25,46),(3.5,56),(3.75,56)]
        for x,v in sn: s.note(-1,38,t+x*s.b,.08,v*(.55 if P=='intro' else .72 if P=='build' else .95),.003)
        s.note(47,b if b>35 else b+12,t,.8,88 if P!='intro' else 66); s.note(47,(b if b>35 else b+12)+7 if b<40 else 38,t+2*s.b,.5,70)
        if P!='intro': [s.note(48,c[(i*2)%4]+12,t+i*s.b/2,.15,62+12*(i%4==0)) for i in range(8)]; s.note(43,b,t,s.bar*.95,74)
        if P=='full':
            [s.note(57,n,t+x*s.b,.4,72) for n in c[:3] for x in (0,2)]
            if k%4==0: [s.note(60,n+d2,t+x*s.b,d*s.b*.95,86) for n,x,d in mel for d2 in (0,)]; s.note(-1,49,t,2,72)
        elif P=='build' and k%4==0: [s.note(60,n,t+x*s.b,d*s.b*.95,56) for n,x,d in mel]
    s.end([(48,n,96,1.4) for n in (48,55,60,63,72)]+[(57,n,90,1.2) for n in (48,55,60)]+[(47,36,112,1.3),(-1,49,92,2),(-1,38,100,.2)]); return s
def wardrums(X):   # 5: big drums, low brass, short strings
    s=Song(X, 88); C=[(38,[50,57,62]),(38,[50,57,62]),(34,[46,53,58]),(36,[48,55,60])]
    for k,t in s.bars():
        b,c=C[k%4]; P=s.part(t)
        if P=='quiet': s.hit('B',t,.45); s.hit('B',t+.32,.28); [s.note(44,n+12,t,s.bar,40) for n in c[:2]]; continue
        g={'intro':.75,'build':.72,'full':1}[P]
        for x,d,v in ((0,'B',1),(.75,'b',.55),(1,'b',.7),(1.5,'t',.45),(2,'B',.85),(2.5,'b',.55),(3,'t',.6),(3.25,'t',.45),(3.5,'u',.55),(3.75,'t',.5)): s.hit(d,t+x*s.b,v*g)
        for x in (.5,1.25,2.25,2.75): s.hit('k',t+x*s.b,.22*g)
        s.note(58,b,t,s.b*1.7,96*g); s.note(57,c[0],t,s.b*1.6,90*g); s.note(43,b,t,s.bar,86*g)
        if P!='intro': [s.note(48,c[(0,0,1,0,2,0,1,2)[i]],t+i*s.b/2,.15,84 if i%4==0 else 66) for i in range(8)]
        if P=='full':
            [s.note(48,c[(0,0,1,0,2,0,1,2)[i]]+12,t+i*s.b/2,.15,74) for i in range(8)]
            for n,x,d in (((62,0,1.5),(65,1.5,.5),(64,2,2)),((62,0,3),(60,3,1)),((58,0,1.5),(62,1.5,.5),(65,2,2)),((64,0,2),(60,2,2)))[k%4]: s.note(60,n,t+x*s.b,d*s.b*.95,100); s.note(61,n-12,t+x*s.b,d*s.b*.95,78)
    rise(s,44,(50,57,62)); s.note(-1,49,X.drop,3,96); s.end([(57,n,112,1.4) for n in (38,50,57,62)]+[(48,n,100,1.4) for n in (50,62,69,74)]+[(-1,49,104,3)]); return s
def eastern(X):   # 6: marching empire of the east: frame drums, shawm-like reed, plucked strings
    s=Song(X, 104); H=[62,63,66,67,69,70,73,74]; mel=[(74,0,1),(73,1,.5),(70,1.5,.5),(69,2,1.5),(70,3.5,.5),(69,4,.5),(67,4.5,.5),(66,5,1),(67,6,.5),(69,6.5,.5),(66,7,1),(69,8,1),(70,9,.5),(69,9.5,.5),(67,10,1),(66,11,1),(63,12,1),(66,13,.5),(63,13.5,.5),(62,14,2)]
    for k,t in s.bars():
        P=s.part(t); b=38 if k%4<2 else (43 if k%4==2 else 39)
        if P=='quiet': s.hit('B',t,.4); s.note(48,50,t,s.bar*1.1,46); s.note(48,57,t,s.bar*1.1,40); continue
        g={'intro':.75,'build':.75,'full':1}[P]
        for x,d,v in ((0,'B',.95),(.5,'k',.30),(1,'k',.42),(1.5,'b',.55),(2,'B',.75),(2.5,'k',.34),(3,'b',.55),(3.25,'k',.25),(3.5,'k',.36),(3.75,'k',.28)): s.hit(d,t+x*s.b,v*g)
        [s.note(-1,54,t+i*s.b/2,.1,38+22*(i%2)) for i in range(8)]; s.note(43,b,t,s.b*1.8,84*g); s.note(43,b,t+2*s.b,s.b*1.8,74*g); [s.note(48,n,t,s.bar,52*g) for n in (50,57)]
        [s.note(15,(50,57,62,57,63,62,57,54)[i]+12,t+i*s.b/2,.4,(72 if i%4==0 else 56)*g) for i in range(8)]
        if k%4==0 and P!='intro':
            for n,x,d in mel: s.note(111 if P=='full' else 15,n,t+x*s.b,d*s.b*.92,84 if P=='full' else 88); s.note(48,n-12,t+x*s.b,d*s.b*.92,70); 
        if P=='full': s.note(57,b+12,t,.5,88); s.note(57,b+12,t+1.5*s.b,.4,74); s.note(57,b+12,t+3*s.b,.4,76)
    rise(s,48,(50,57,62,63)); s.note(-1,49,X.drop,3,92); s.end([(48,n,104,1.4) for n in (50,57,62,69,74)]+[(57,38,108,1.3),(57,50,104,1.3),(-1,49,100,3)]); return s
def strategy(X):   # 7: war-room tension: ticking clock, pulsing low strings
    s=Song(X, 120); C=[(36,[48,55,60,63]),(36,[48,55,60,63]),(32,[48,56,60,63]),(35,[47,55,59,62])]
    for k,t in s.bars():
        b,c=C[(k//2)%4]; P=s.part(t); [s.note(-1,76 if i%2==0 else 77,t+i*s.b,.05,50 if P!='quiet' else 64,.001) for i in range(4)]
        if P=='quiet': s.hit('B',t,.38); s.note(44,c[0],t,s.bar,42); continue
        g={'intro':.8,'build':.85,'full':1}[P]
        for i in range(16):
            if P=='intro' and i%2: continue
            s.note(48,b+12 if i%8 not in(6,7) else b+(15 if i%8==6 else 14),t+i*s.b/4,.09,(84 if i%4==0 else 58)*g,.002)
        s.note(43,b,t,s.bar,80*g); s.hit('B',t,.72*g); s.hit('b',t+2.5*s.b,.42*g)
        if P!='intro': s.hit('k',t+s.b,.25); s.hit('k',t+3*s.b,.32); [s.note(44,n,t,s.bar,50*g) for n in c[1:]]
        if P=='full':
            [s.note(48,c[i%4]+12,t+i*s.b/2,.14,78) for i in range(8)]; s.hit('t',t+3.25*s.b,.4); s.hit('u',t+3.5*s.b,.45); s.hit('t',t+3.75*s.b,.45)
            if k%2==0: s.note(60,c[2],t,s.bar*.95,90); s.note(60,c[3],t+s.bar,s.bar*.95,96); s.note(57,c[0],t,s.bar*1.9,76)
    rise(s,44,(48,55,60,63)); s.note(-1,49,X.drop,3,90); s.end([(48,n,104,1.4) for n in (36,48,55,60,63)]+[(57,36,110,1.4),(57,48,104,1.4),(-1,49,92,3)]); return s
def choir(X):   # 8: rise of an empire: choir, horns, full orchestra
    s=Song(X, 80); C=[(33,[57,60,64]),(29,[53,57,60]),(36,[55,60,64]),(31,[55,59,62])]; mel=[(69,0,2),(72,2,1),(71,3,1),(69,4,3),(67,7,1),(67,8,2),(72,10,1),(76,11,1),(74,12,4)]
    for k,t in s.bars():
        b,c=C[k%4]; P=s.part(t)
        if P=='quiet': [s.note(52,n,t,s.bar*1.1,56) for n in c]; s.hit('B',t,.3); continue
        g={'intro':.72,'build':.78,'full':1}[P]; [s.note(52,n,t,s.bar*1.04,86*g) for n in c]; [s.note(52,n+12,t,s.bar*1.04,70*g) for n in c[-2:]]; s.note(43,b,t,s.bar,88*g); s.note(48,b+12,t,s.bar,70*g)
        s.hit('B',t,.85*g); s.hit('B',t+2*s.b,.6*g); s.hit('b',t+3.5*s.b,.5*g)
        if P!='intro': [s.note(48,c[(0,1,2,1)[i%4]]+(12 if P=='full' else 0),t+i*s.b/4,.13,(78 if i%4==0 else 58)*g) for i in range(16)]
        if P=='full':
            [s.note(57,n-12,t,s.b*1.9,86) for n in c]; [s.hit('t',t+x*s.b,.4) for x in (1,1.5,3,3.25)]
            if k%4==0:
                for n,x,d in mel: s.note(60,n-12,t+x*s.b,d*s.b*.97,104); s.note(48,n+12,t+x*s.b,d*s.b*.97,84); s.note(52,n,t+x*s.b,d*s.b*.97,84)
    rise(s,48,(57,60,64)); s.note(-1,49,X.drop,3,100); s.end([(52,n,110,1.5) for n in (57,64,69,72,76)]+[(57,n,108,1.4) for n in (33,45,52,57)]+[(48,n,100,1.4) for n in (69,76,81)]+[(-1,49,104,3)]); return s


TUNES = {1: cinematic, 2: groove, 3: caper, 4: march, 5: wardrums, 6: eastern, 7: strategy, 8: choir}


def choose():
    """one more video in history.json = the next tune; pick is also free to be forced with MUSIC_PICK"""
    if os.environ.get('MUSIC_PICK', '').isdigit() and int(os.environ['MUSIC_PICK']) in TUNES: return int(os.environ['MUSIC_PICK'])
    try: n = len(json.load(open(os.path.join(HERE, '..', 'history.json'))))
    except Exception: n = 0
    return ORDER[n % len(ORDER)]


def make(total, out, drop=None, quiet=None, hit=None, pick=None, start2=None):
    total = float(total); hit = min(total - .6, hit if hit else total - 2.0); drop = drop if drop and 4 < drop < hit - 4 else total * .52
    X = Times(total, drop, quiet, hit, start2 if start2 else min(5.5, total * .12)); i = pick or choose(); s = TUNES[i](X)
    with tempfile.TemporaryDirectory() as tmp:
        f = os.path.join(tmp, 'm'); s.render(f); n = int(total * SR)
        a = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', f + '.raw.wav', '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'], capture_output=True, check=True).stdout, np.float32).reshape(-1, 2)
        fit = lambda x: np.r_[x, np.zeros((max(0, n - len(x)), 2), np.float32)][:n]; a = fit(a); w0, w1 = int(drop * SR), int(min(hit, drop + 8) * SR); R = lambda x: np.sqrt((x[w0:w1] ** 2).mean()) + 1e-9
        if R(a) < 1e-4: raise RuntimeError('silent tune')
        x = a / R(a) * .10
        if s.dr: x = x + fit(drums(s).astype(np.float32)) / R(fit(drums(s).astype(np.float32))) * (.095 if i in (5, 6) else .065)
        x.astype(np.float32).tofile(f + '.f32')
        r = subprocess.run(['ffmpeg', '-v', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', f + '.f32', '-af', 'highpass=f=32,equalizer=f=2600:t=q:w=1.1:g=-4,acompressor=threshold=-18dB:ratio=2:attack=20:release=200,loudnorm=I=-18:TP=-2:LRA=12', '-ar', str(SR), '-ac', '2', '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    y = fit(np.frombuffer(r, np.float32).reshape(-1, 2).copy()); k = int(.5 * SR); y[-k:] *= np.linspace(1, 0, k)[:, None]
    with wave.open(out, 'wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(y, -1, 1) * 32767).astype('<i2').tobytes())
    print(f'music {i} {TUNES[i].__name__}: total {total:.1f} drop {drop:.1f} hit {hit:.1f}', flush=True); return TUNES[i].__name__


if __name__ == '__main__':   # python music/tunes.py out.wav total [drop] [hit] [pick]
    v = [float(x) for x in sys.argv[2:]] + [0] * 4; make(v[0], sys.argv[1], v[1] or None, None, v[2] or None, int(v[3]) or None)
