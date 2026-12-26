"""Paper things for the COLLAGE Shorts: pictures drawn in grey, printed as halftone dots and cut out with scissors, letter tiles, torn cards.
All pictures are drawn here by our own code (no photos, no stock, nobody's logo). New picture: write a function that returns s from grey(w, h)
(F(c, v) = flat grey 0-1, G(c, dark, light, x0, y0, x1, y1) = gradient) and add it to PICS."""
import math
import numpy as np, cv2, cairocffi as C
rng = np.random.default_rng(5)
def grey(w,h): s=C.ImageSurface(C.FORMAT_ARGB32,w,h); return s,C.Context(s)
def G(c,a,b,x0,y0,x1,y1): g=C.LinearGradient(x0,y0,x1,y1); g.add_color_stop_rgb(0,a,a,a); g.add_color_stop_rgb(1,b,b,b); c.set_source(g)
def F(c,v): c.set_source_rgb(v,v,v)
def hat():
    s,c=grey(900,560); G(c,.42,.05,0,40,0,470); c.move_to(20,430); c.curve_to(60,330,150,300,220,220); c.curve_to(300,60,600,60,680,220); c.curve_to(750,300,840,330,880,430); c.curve_to(700,360,560,470,450,470); c.curve_to(340,470,200,360,20,430); c.fill()
    G(c,.75,.45,0,60,0,470); c.set_line_width(12); c.move_to(34,424); c.curve_to(70,336,158,306,228,226); c.curve_to(306,72,594,72,672,226); c.curve_to(742,306,830,336,866,424); c.stroke()
    for r,v in ((62,.95),(44,.35),(25,.8)): F(c,v); c.arc(600,240,r,0,7); c.fill()
    F(c,.85); c.set_line_width(10); c.move_to(600,250); c.line_to(560,400); c.stroke(); c.set_line_width(5)
    for k in range(9): F(c,.30); c.move_to(230+k*24,250-k*14); c.curve_to(240+k*22,330,300+k*14,390,380+k*8,430); c.stroke()
    return s
def ship():
    s,c=grey(900,820); G(c,.38,.10,0,600,0,780); c.move_to(70,590); c.line_to(840,570); c.curve_to(800,700,760,760,700,770); c.line_to(210,770); c.curve_to(140,740,100,680,70,590); c.fill(); F(c,.85); c.rectangle(110,628,690,26); c.fill()
    for k in range(9): F(c,.08); c.rectangle(150+k*72,630,24,22); c.fill()
    F(c,.2); c.set_line_width(13)
    for x,h in ((250,150),(450,60),(640,170)): c.move_to(x,600); c.line_to(x,h); c.stroke()
    c.set_line_width(9); c.move_to(830,575); c.line_to(895,500); c.stroke()
    for x,w0,ys in ((250,95,((180,130),(330,150),(490,85))),(450,120,((95,140),(250,170),(435,130))),(640,92,((195,120),(335,140),(490,80)))):
        for j,(y,h) in enumerate(ys):
            q=w0*(.62+.2*j); G(c,.97,.62,x-q,0,x+q,0); c.move_to(x-q,y); c.line_to(x+q,y); c.curve_to(x+q*1.35,y+h*.5,x+q*1.25,y+h*.8,x+q*1.12,y+h); c.line_to(x-q*1.0,y+h); c.curve_to(x-q*.75,y+h*.6,x-q*.8,y+h*.3,x-q,y); c.fill_preserve(); F(c,.3); c.set_line_width(4); c.stroke()
    F(c,.55); c.move_to(450,60); c.line_to(540,34); c.line_to(530,72); c.line_to(450,88); c.fill(); return s
def fly():
    s,c=grey(900,760); F(c,.12); c.set_line_width(9)
    for a in ((380,330,250,480,120,700),(410,340,330,520,300,740),(470,345,560,500,640,720),(440,330,600,420,800,690),(360,320,200,360,40,560)): c.move_to(a[0],a[1]); c.line_to(a[2],a[3]); c.line_to(a[4],a[5]); c.stroke()
    for k,(rot,v) in enumerate(((-.62,.86),(-.30,.72))):
        c.save(); c.translate(440,280); c.rotate(rot); G(c,v,.45,0,0,420,0); c.move_to(0,0); c.curve_to(120,-90,360,-80,430,0); c.curve_to(330,50,120,40,0,0); c.fill_preserve(); F(c,.25); c.set_line_width(4); c.stroke(); [ (c.move_to(10,0),c.line_to(400,-50+j*26),c.stroke()) for j in range(4)]; c.restore()
    c.save(); c.translate(560,345); c.rotate(.22); c.scale(1,.24); G(c,.5,.08,0,-190,0,190); c.arc(0,0,200,0,7); c.fill(); c.restore()
    for k in range(6): F(c,.8); c.set_line_width(9); c.move_to(450+k*48,318+k*9); c.line_to(440+k*48,358+k*11); c.stroke()
    G(c,.45,.08,0,230,0,360); c.arc(395,300,68,0,7); c.fill(); F(c,.10); c.arc(300,318,44,0,7); c.fill(); F(c,.9); c.arc(288,306,12,0,7); c.fill(); F(c,.08); c.set_line_width(10); c.move_to(272,344); c.line_to(150,560); c.stroke(); c.set_line_width(5)
    for q in (0,26): c.move_to(280,285); c.curve_to(230,220+q,190,220+q,150,250+q); c.stroke()
    return s
def bank():
    s,c=grey(900,760); G(c,.95,.70,0,60,0,250); c.move_to(450,40); c.line_to(870,230); c.line_to(30,230); c.close_path(); c.fill_preserve(); F(c,.2); c.set_line_width(6); c.stroke(); F(c,.85); c.rectangle(50,230,800,60); c.fill_preserve(); F(c,.2); c.stroke()
    F(c,.22); c.rectangle(80,290,740,350); c.fill()
    for k in range(6): x=92+k*131; G(c,.98,.50,x,0,x+64,0); c.rectangle(x,300,62,330); c.fill(); F(c,.92); c.rectangle(x-12,290,86,24); c.fill(); c.rectangle(x-12,618,86,24); c.fill(); [ (F(c,.62),c.rectangle(x+12+j*18,318,4,296),c.fill()) for j in range(3)]
    for k in range(3): G(c,.92,.6,0,640+k*36,0,680+k*36); c.rectangle(50-k*22,642+k*36,800+k*44,34); c.fill()
    F(c,.15); c.select_font_face('Alfa Slab One'); c.set_font_size(50); e=c.text_extents(BANK[0])[4]; c.move_to(450-e/2,278); c.show_text(BANK[0]); return s
def treaty():
    s,c=grey(760,940); G(c,.98,.80,0,0,760,940); c.rectangle(10,10,740,920); c.fill(); F(c,.15); c.select_font_face('IM FELL English'); c.set_font_size(92)
    for tx,y in ((TREATY[0],130),): e=c.text_extents(tx)[4]; c.move_to(380-e/2,y); c.show_text(tx)
    c.set_font_size(46); e=c.text_extents(TREATY[1])[4]; c.move_to(380-e/2,196); c.show_text(TREATY[1]); c.set_line_width(5)
    for k in range(9):
        F(c,.35); c.move_to(70,260+k*44)
        for x in range(70,690 if k%4!=3 else 420,14): c.line_to(x,260+k*44+7*math.sin(x*.21+k*2)+4*math.sin(x*.53))
        c.stroke()
    F(c,.3); c.set_line_width(4); c.move_to(70,800); c.line_to(480,800); c.stroke(); G(c,.45,.2,560,740,680,860); c.arc(620,800,72,0,7); c.fill(); F(c,.7); c.arc(620,800,50,0,7); c.stroke(); return s
def coins():
    s,c=grey(760,560)
    for x,n in ((170,4),(380,8),(590,6)):
        for k in range(n): y=480-k*50; G(c,.95,.45,x-110,0,x+110,0); c.save(); c.translate(x+(k%2)*8,y); c.scale(1,.34); c.arc(0,60,112,0,7); c.restore(); c.fill(); c.rectangle(x-112+(k%2)*8,y-16,224,36); c.fill(); G(c,1,.72,x-110,0,x+110,0); c.save(); c.translate(x+(k%2)*8,y-16); c.scale(1,.34); c.arc(0,0,112,0,7); c.restore(); c.fill_preserve(); F(c,.3); c.set_line_width(4); c.stroke()
        F(c,.35); c.select_font_face('Abril Fatface'); c.set_font_size(60); c.save(); c.translate(x-18+(n-1)%2*8,480-(n-1)*50-2); c.scale(1,.5); c.show_text(COIN[0]); c.new_path(); c.restore()
    return s
def crown():
    s,c=grey(900,620); G(c,.95,.45,100,0,800,0); c.move_to(110,500); c.line_to(60,170); c.line_to(250,330); c.line_to(330,90); c.line_to(450,300); c.line_to(570,90); c.line_to(650,330); c.line_to(840,170); c.line_to(790,500); c.close_path(); c.fill_preserve(); F(c,.2); c.set_line_width(7); c.stroke()
    for x,y in ((60,160),(330,80),(570,80),(840,160)): G(c,1,.5,x-34,y-34,x+34,y+34); c.arc(x,y,34,0,7); c.fill_preserve(); F(c,.25); c.set_line_width(5); c.stroke()
    G(c,.7,.25,100,0,800,0); c.rectangle(108,470,684,90); c.fill()
    for k in range(6): F(c,.95 if k%2 else .15); c.new_path(); c.arc(170+k*112,515,24,0,7); c.fill()
    return s
def swords():
    s,c=grey(900,900)
    for m in (1,-1):
        c.save(); c.translate(450,450); c.scale(m,1); c.rotate(.75); G(c,.98,.45,-22,0,22,0); c.move_to(-20,170); c.line_to(-20,-330); c.line_to(0,-400); c.line_to(20,-330); c.line_to(20,170); c.fill(); F(c,.4); c.rectangle(-3,-330,6,480); c.fill()
        G(c,.55,.12,-110,0,110,0); c.rectangle(-105,165,210,34); c.fill(); F(c,.15); c.rectangle(-17,199,34,120); c.fill(); G(c,.8,.2,-34,320,34,380); c.new_path(); c.arc(0,345,34,0,7); c.fill(); c.restore()
    return s
def cannon():
    s,c=grey(960,620); c.save(); c.translate(430,300); c.rotate(-.16); G(c,.55,.05,0,-95,0,95); c.move_to(-300,-80); c.line_to(430,-52); c.line_to(430,52); c.line_to(-300,80); c.curve_to(-370,50,-370,-50,-300,-80); c.fill(); F(c,.10); c.rectangle(420,-68,42,136); c.fill(); [ (F(c,.75),c.rectangle(x,-84+abs(x+300)*.03,14,168-abs(x+300)*.06),c.fill()) for x in (-240,-40,170)]; F(c,.12); c.new_path(); c.arc(-375,0,34,0,7); c.fill(); c.restore()
    G(c,.62,.25,0,330,0,560); c.move_to(300,330); c.line_to(560,360); c.line_to(120,580); c.line_to(40,580); c.close_path(); c.fill()
    for r,v in ((170,.14),(140,.72),(128,.20)): F(c,v); c.new_path(); c.arc(420,430,r,0,7); c.fill()
    c.set_line_width(20)
    for k in range(8): F(c,.78); c.move_to(420,430); c.line_to(420+140*math.cos(k*.785),430+140*math.sin(k*.785)); c.stroke()
    F(c,.85); c.arc(420,430,36,0,7); c.fill(); return s
def castle():
    s,c=grey(900,820)
    def tower(x,w,y,h): 
        G(c,.95,.48,x,0,x+w,0); c.rectangle(x,y,w,h); c.fill(); n=5; q=w/(2*n-1)
        for k in range(n): c.rectangle(x-8+k*2*q*1.02,y-46,q+4,50); c.fill()
        F(c,.35); c.set_line_width(4)
        for r in range(int(h//52)): c.move_to(x,y+40+r*52); c.line_to(x+w,y+40+r*52); c.stroke()
        F(c,.10); c.rectangle(x+w/2-11,y+70,22,70); c.fill()
    tower(180,540,380,400); tower(60,190,240,540); tower(650,190,240,540); tower(350,200,130,380); F(c,.08); c.move_to(370,780); c.line_to(370,610); c.arc(450,610,80,math.pi,0); c.line_to(530,780); c.fill(); F(c,.6); c.set_line_width(7)
    for k in range(4): c.move_to(395+k*37,540); c.line_to(395+k*37,780); c.stroke()
    F(c,.3); c.set_line_width(9); c.move_to(450,130); c.line_to(450,14); c.stroke(); F(c,.6); c.move_to(450,14); c.line_to(570,44); c.line_to(450,78); c.fill(); return s
def helmet():
    s,c=grey(820,860); c.save(); c.translate(0,48); G(c,.45,.12,60,0,760,0); c.move_to(80,330); c.curve_to(120,20,640,-10,760,300); c.curve_to(700,190,560,140,420,140); c.curve_to(270,140,160,210,80,330); c.fill()
    for k in range(16): a=k/15; F(c,.75); c.set_line_width(5); x=120+a*600; c.move_to(x,250-150*math.sin(a*3.14)); c.line_to(x-6,150-140*math.sin(a*3.14)+30); c.stroke()
    c.restore(); G(c,.98,.42,160,0,660,0); c.move_to(170,430); c.curve_to(170,120,640,120,650,430); c.line_to(670,560); c.line_to(560,560); c.line_to(560,440); c.line_to(300,440); c.line_to(300,560); c.line_to(150,560); c.close_path(); c.fill_preserve(); F(c,.2); c.set_line_width(7); c.stroke()
    G(c,.8,.3,150,0,320,0); c.move_to(160,540); c.line_to(305,540); c.curve_to(330,640,320,740,270,800); c.curve_to(200,740,160,650,160,540); c.fill_preserve(); F(c,.2); c.stroke(); G(c,.75,.28,560,0,680,0); c.move_to(560,540); c.line_to(668,540); c.curve_to(670,650,640,740,590,800); c.curve_to(545,740,545,640,560,540); c.fill_preserve(); F(c,.2); c.stroke()
    F(c,.35); c.rectangle(165,420,490,26); c.fill(); return s
def snow():
    s,c=grey(760,760); F(c,.55); c.set_line_cap(C.LINE_CAP_ROUND)
    for k in range(6):
        c.save(); c.translate(380,380); c.rotate(k*math.pi/3); c.set_line_width(34); c.move_to(0,0); c.line_to(0,-320); c.stroke(); c.set_line_width(24)
        for y,l in ((-130,70),(-215,95)): c.move_to(0,y); c.line_to(l,y-l*.8); c.move_to(0,y); c.line_to(-l,y-l*.8); c.stroke()
        c.restore()
    return s
def train():
    s,c=grey(960,640); G(c,.5,.08,0,180,0,430); c.rectangle(110,220,470,190); c.fill(); c.new_path(); c.arc(580,315,95,-1.57,1.57); c.fill(); G(c,.45,.12,0,90,0,430); c.rectangle(640,110,250,320); c.fill(); F(c,.9); c.rectangle(690,160,150,110); c.fill(); F(c,.12); c.rectangle(610,80,310,40); c.fill()
    G(c,.6,.1,170,0,250,0); c.move_to(180,220); c.line_to(150,80); c.line_to(270,80); c.line_to(240,220); c.fill(); G(c,.85,.4,380,0,450,0); c.new_path(); c.arc(415,215,46,math.pi,0); c.fill(); F(c,.2); c.rectangle(60,410,850,44); c.fill(); c.move_to(60,410); c.line_to(0,560); c.line_to(110,560); c.line_to(120,454); c.fill()
    for x,r in ((210,72),(380,72),(550,72),(770,100)):
        y=560-r+20
        for q,v in ((r,.10),(r-16,.80),(r-26,.22)): F(c,v); c.new_path(); c.arc(x,y,q,0,7); c.fill()
        c.set_line_width(9)
        for k in range(8): F(c,.8); c.move_to(x,y); c.line_to(x+(r-20)*math.cos(k*.785),y+(r-20)*math.sin(k*.785)); c.stroke()
    F(c,.7); c.rectangle(210,500,340,16); c.fill()
    for x,y,r in ((215,40,30),(290,20,24)): F(c,.85); c.new_path(); c.arc(x,y,r,0,7); c.fill()
    return s
def gold():
    s,c=grey(860,560)
    for x,y in ((60,360),(310,360),(560,360),(185,220),(435,220),(310,80)):
        G(c,1,.6,0,y,0,y+140); c.move_to(x+34,y); c.line_to(x+206,y); c.line_to(x+240,y+134); c.line_to(x,y+134); c.close_path(); c.fill_preserve(); F(c,.2); c.set_line_width(6); c.stroke(); F(c,.45); c.move_to(x+58,y+38); c.line_to(x+182,y+38); c.line_to(x+196,y+98); c.line_to(x+44,y+98); c.close_path(); c.set_line_width(5); c.stroke()
    return s
def nutmeg():
    s,c=grey(760,640)
    for x,y,r,a in ((250,330,170,-.3),(520,400,150,.5),(400,180,140,.1)):
        c.save(); c.translate(x,y); c.rotate(a); c.save(); c.scale(1,1.22); g=C.RadialGradient(-r*.35,-r*.35,r*.1,0,0,r); g.add_color_stop_rgb(0,.85,.85,.85); g.add_color_stop_rgb(1,.18,.18,.18); c.set_source(g); c.new_path(); c.arc(0,0,r,0,7); c.fill(); c.restore(); F(c,.18); c.set_line_width(6)
        for k in range(-3,4): c.move_to(k*r*.27,-r*1.1*math.sqrt(max(0,1-(k*.27)**2))); c.curve_to(k*r*.34+14,-r*.3,k*r*.2-14,r*.3,k*r*.27,r*1.1*math.sqrt(max(0,1-(k*.27)**2))); c.stroke()
        c.restore()
    return s
def palace():
    s,c=grey(960,680); G(c,.98,.66,0,180,0,620)
    c.rectangle(60,250,840,370); c.fill_preserve(); F(c,.2); c.set_line_width(6); c.stroke()
    for r in range(2):
        for k in range(9): F(c,.14); x=92+k*90; y=300+r*160; c.move_to(x,y+110); c.line_to(x,y+34); c.new_sub_path(); c.arc(x+28,y+34,28,math.pi,0); c.line_to(x+56,y+110); c.line_to(x,y+110); c.fill()
    F(c,.7); c.rectangle(40,226,880,34); c.fill(); G(c,.9,.5,400,0,560,0); c.rectangle(405,70,150,170); c.fill_preserve(); F(c,.2); c.stroke(); F(c,.15); c.new_path(); c.arc(480,140,42,0,7); c.fill(); F(c,.95); c.arc(480,140,32,0,7); c.fill(); F(c,.1); c.set_line_width(7); c.move_to(480,140); c.line_to(480,116); c.move_to(480,140); c.line_to(498,146); c.stroke(); F(c,.3); c.move_to(395,70); c.line_to(480,10); c.line_to(565,70); c.fill(); return s
def watch():
    s,c=grey(760,900); G(c,.9,.35,200,0,560,0); c.rectangle(340,90,80,70); c.fill(); c.set_line_width(20); c.new_path(); c.arc(380,60,46,0,7); c.stroke()
    g=C.RadialGradient(280,400,40,380,520,360); g.add_color_stop_rgb(0,1,1,1); g.add_color_stop_rgb(1,.25,.25,.25); c.set_source(g); c.arc(380,520,350,0,7); c.fill(); F(c,.97); c.arc(380,520,290,0,7); c.fill(); F(c,.1)
    for k in range(60): c.set_line_width(12 if k%5==0 else 4); a=k*math.pi/30; r=236 if k%5==0 else 258; c.move_to(380+r*math.sin(a),520-r*math.cos(a)); c.line_to(380+274*math.sin(a),520-274*math.cos(a)); c.stroke()
    c.set_line_cap(C.LINE_CAP_ROUND); c.set_line_width(20); c.move_to(380,520); c.line_to(250,440); c.stroke(); c.set_line_width(13); c.move_to(380,520); c.line_to(530,360); c.stroke(); c.arc(380,520,20,0,7); c.fill(); return s
def island():
    s,c=grey(960,560); G(c,.98,.6,0,330,0,520); c.move_to(40,430); c.curve_to(120,330,300,350,420,330); c.curve_to(600,300,820,340,920,420); c.curve_to(860,520,200,540,40,430); c.fill(); G(c,.6,.22,0,150,0,400); c.move_to(150,390); c.curve_to(220,250,330,200,440,250); c.curve_to(540,150,700,220,810,390); c.curve_to(600,430,300,430,150,390); c.fill()
    for x,y,h,l in ((250,390,210,-.18),(620,370,250,.12),(720,400,170,.3),(400,380,160,.05)):
        F(c,.18); c.set_line_width(13); tx,ty=x+h*l,y-h; c.move_to(x,y); c.curve_to(x,y-h*.5,tx,y-h*.6,tx,ty); c.stroke()
        for k in range(7): a=-3.6+k*.68; c.move_to(tx,ty); c.curve_to(tx+50*math.cos(a),ty+50*math.sin(a)-26,tx+84*math.cos(a),ty+84*math.sin(a)-10,tx+100*math.cos(a),ty+100*math.sin(a)+26); c.curve_to(tx+74*math.cos(a),ty+74*math.sin(a)+12,tx+40*math.cos(a),ty+40*math.sin(a)+8,tx,ty); F(c,.08+.05*(k%3)); c.fill()
    return s
def skyline():
    s,c=grey(960,860); B=[(20,110,470),(120,90,330),(200,120,400),(310,80,210),(380,150,300),(520,100,120),(610,110,360),(710,90,250),(790,140,420)]
    for i,(x,w,y) in enumerate(B):
        G(c,(.55,.8,.42)[i%3],(.15,.35,.10)[i%3],x,0,x+w,0); c.rectangle(x,y,w,800-y); c.fill()
        for r in range(int((780-y)//30)):
            for q in range(int(w//24)-0): F(c,.96 if (r*7+q*5+i)%4 else .3); c.rectangle(x+9+q*24,y+16+r*30,11,16); c.fill()
    F(c,.3); c.move_to(540,120); c.line_to(570,20); c.line_to(600,120); c.fill(); F(c,.2); c.rectangle(0,796,960,26); c.fill(); return s
def tap():
    s,c=grey(760,820); G(c,.95,.4,0,150,0,330); c.move_to(40,190); c.line_to(470,190); c.curve_to(640,190,690,270,690,400); c.line_to(690,470); c.line_to(560,470); c.line_to(560,410); c.curve_to(560,340,530,320,460,320); c.line_to(40,320); c.close_path(); c.fill_preserve(); F(c,.15); c.set_line_width(7); c.stroke()
    G(c,.9,.35,300,0,380,0); c.rectangle(300,90,70,105); c.fill_preserve(); F(c,.15); c.stroke(); G(c,.95,.4,180,0,490,0); c.new_path(); c.save(); c.translate(335,72); c.scale(1,.24); c.arc(0,0,170,0,7); c.restore(); c.fill_preserve(); F(c,.15); c.stroke(); G(c,.7,.25,0,150,0,360); c.rectangle(20,160,46,190); c.fill(); c.rectangle(545,462,160,34); c.fill()
    G(c,1,.35,570,540,700,790); c.move_to(625,530); c.curve_to(650,610,705,650,705,710); c.curve_to(705,760,670,795,625,795); c.curve_to(580,795,545,760,545,710); c.curve_to(545,650,600,610,625,530); c.fill_preserve(); F(c,.15); c.set_line_width(6); c.stroke(); F(c,1); c.set_line_width(12); c.new_path(); c.arc(620,712,48,1.7,2.9); c.stroke(); return s
def burger():
    s,c=grey(900,700); G(c,.92,.45,0,60,0,320); c.move_to(70,320); c.curve_to(70,110,280,50,450,50); c.curve_to(620,50,830,110,830,320); c.close_path(); c.fill_preserve(); F(c,.15); c.set_line_width(7); c.stroke()
    for x,y,a in ((250,170,.4),(360,110,-.3),(480,150,.2),(590,110,-.5),(670,190,.5),(330,220,.1),(540,230,-.2)): c.save(); c.translate(x,y); c.rotate(a); c.scale(1,.55); c.new_path(); c.arc(0,0,22,0,7); c.restore(); F(c,.99); c.fill()
    F(c,.62); c.move_to(50,335); [c.curve_to(50+k*100+25,400,50+k*100+75,400,50+k*100+100,340) for k in range(8)]; c.line_to(850,318); c.line_to(50,318); c.close_path(); c.fill_preserve(); F(c,.2); c.set_line_width(5); c.stroke()
    G(c,.38,.10,0,390,0,500); c.move_to(90,390); c.line_to(810,390); c.curve_to(860,400,860,490,810,500); c.line_to(90,500); c.curve_to(40,490,40,400,90,390); c.fill(); F(c,.95); c.move_to(80,392); c.line_to(820,392); c.line_to(700,392); c.line_to(610,455); c.line_to(520,392); c.line_to(300,392); c.line_to(230,440); c.line_to(160,392); c.close_path(); c.fill()
    G(c,.85,.4,0,505,0,640); c.move_to(70,512); c.line_to(830,512); c.curve_to(840,620,780,640,720,640); c.line_to(180,640); c.curve_to(120,640,60,620,70,512); c.fill_preserve(); F(c,.15); c.set_line_width(7); c.stroke(); return s
def car():
    s,c=grey(960,520); G(c,.9,.35,0,120,0,400); c.move_to(40,390); c.line_to(40,290); c.curve_to(60,240,150,235,230,225); c.curve_to(300,120,380,90,500,90); c.curve_to(620,90,690,130,760,225); c.curve_to(860,240,920,260,920,320); c.line_to(920,390); c.close_path(); c.fill_preserve(); F(c,.12); c.set_line_width(8); c.stroke()
    for a in (((290,222),(350,145),(480,128),(480,222)),((510,222),(510,128),(620,135),(690,222))): F(c,.16); c.move_to(*a[0]); [c.line_to(*q) for q in a[1:]]; c.close_path(); c.fill()
    F(c,.98); c.new_path(); c.arc(880,300,24,0,7); c.fill(); F(c,.3); c.set_line_width(5); c.move_to(495,235); c.line_to(495,380); c.stroke(); F(c,.2); c.rectangle(530,262,50,10); c.fill()
    for x in (230,720):
        for r,v in ((88,.08),(52,.75),(18,.2)): F(c,v); c.new_path(); c.arc(x,395,r,0,7); c.fill()
    return s
def pig():
    s,c=grey(900,620); G(c,.95,.55,0,120,0,520); c.save(); c.translate(430,330); c.scale(1,.62); c.arc(0,0,300,0,7); c.restore(); c.fill_preserve(); F(c,.15); c.set_line_width(7); c.stroke()
    G(c,.97,.6,560,140,820,420); c.new_path(); c.arc(690,280,135,0,7); c.fill_preserve(); F(c,.15); c.stroke()
    for x0,x1 in ((610,650),(720,760)): G(c,.9,.5,x0,60,x1,200); c.move_to(x0-20,180); c.line_to(x0+5,70); c.line_to(x1,165); c.close_path(); c.fill_preserve(); F(c,.15); c.set_line_width(5); c.stroke()
    G(c,.85,.45,760,280,880,380); c.save(); c.translate(810,320); c.scale(1,.72); c.new_path(); c.arc(0,0,62,0,7); c.restore(); c.fill_preserve(); F(c,.15); c.set_line_width(5); c.stroke()
    F(c,.2); [ (c.new_path(), c.arc(x,322,11,0,7), c.fill()) for x in (792,830)]; [ (c.new_path(), c.arc(x,236,13,0,7), c.fill()) for x in (650,738)]
    for x in (230,330,500,590): G(c,.8,.35,x,0,x+60,0); c.rectangle(x,470,58,110); c.fill_preserve(); F(c,.15); c.set_line_width(5); c.stroke(); F(c,.25); c.rectangle(x,560,58,22); c.fill()
    F(c,.15); c.set_line_width(7); c.new_path(); c.move_to(135,300); c.curve_to(80,260,60,330,100,340); c.curve_to(140,350,120,280,80,300); c.stroke(); return s
def cut(s,edge=15,cell=7.,tone=None):
    w,h=s.get_width(),s.get_height(); a=np.frombuffer(s.get_data(),np.uint8).reshape(h,w,4).copy(); p=60; a=cv2.copyMakeBorder(a,p,p,p,p,cv2.BORDER_CONSTANT,value=(0,0,0,0)); g=a[...,0].astype(np.float32)/255; m=a[...,3]
    Y,X=np.mgrid[:g.shape[0],:g.shape[1]].astype(np.float32); u,v=(X+Y)*.7071,(X-Y)*.7071; scr=(np.cos(u*2*np.pi/cell)*np.cos(v*2*np.pi/cell)+1)/2; dots=np.clip((g*1.08-scr*.92)*5+.5,0,1); im=.62*dots+.38*g; im=.10+.86*im
    big=cv2.dilate(m,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(edge*2+1,)*2)); cn,_=cv2.findContours((big>90).astype(np.uint8),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE); pm=np.zeros_like(m); cv2.fillPoly(pm,[cv2.approxPolyDP(q,3.5,True) for q in cn],255,cv2.LINE_AA)
    ma=(m/255.)[...,None]; col=np.float32(tone or (1,1,1)); rgb=(im[...,None]*col)*ma+np.float32([.93,.965,.975])*(1-ma); return pack(rgb,pm)
def pack(rgb,pm):   # -> cairo surface with a soft shadow under it
    sh=cv2.GaussianBlur(np.roll(np.roll(pm,16,0),10,1),(0,0),11)/255.*.50; al=(pm/255.); A=al+sh*(1-al); o=np.zeros((*pm.shape,4),np.float32); o[...,:3]=rgb*al[...,None]; o[...,3]=A; return C.ImageSurface.create_for_data(bytearray((np.clip(o,0,1)*255).astype(np.uint8).tobytes()),C.FORMAT_ARGB32,pm.shape[1],pm.shape[0])
PAL=[((.96,.965,.97),(.12,.10,.10)),((.13,.11,.11),(.95,.96,.96)),((.17,.71,.94),(.12,.10,.10)),((.86,.92,.95),(.18,.22,.80))]; FN=['Alfa Slab One','Abril Fatface','Anton','Rye','Special Elite','Alfa Slab One','Anton']
def tile(ch,k,size=170,pal=None,f=None):
    s=C.ImageSurface(C.FORMAT_A8,10,10); c=C.Context(s); c.select_font_face(f or FN[k%7]); c.set_font_size(size); x,y,w,h,ad,_=c.text_extents(ch); tw,th=int(max(w,size*.24)+size*.30),int(size*1.12); P=50
    s=C.ImageSurface(C.FORMAT_A8,tw+2*P,th+2*P); c=C.Context(s); c.select_font_face(f or FN[k%7]); c.set_font_size(size); yy=P+th/2-(y+h/2) if ch not in ',.' else P+th*.80; c.move_to(P+tw/2-(x+w/2),yy); c.set_source_rgba(1,1,1,1); c.show_text(ch); g=np.frombuffer(s.get_data(),np.uint8).reshape(th+2*P,-1)[:,:tw+2*P]/255.
    r=np.random.default_rng(k*7+ord(ch[0])); j=lambda:r.uniform(-7,7); pm=np.zeros((th+2*P,tw+2*P),np.uint8); cv2.fillPoly(pm,[np.int32([[P+j(),P+j()],[P+tw+j(),P+j()],[P+tw+j(),P+th+j()],[P+j(),P+th+j()]])],255,cv2.LINE_AA)
    bg,ink=PAL[k%4 if pal is None else pal]; n=r.normal(size=pm.shape)[...,None]*.022; return pack(np.float32(bg)*(1-g[...,None])+np.float32(ink)*g[...,None]+n,pm),tw
def word(tx,size,seed=0,pal=None,f=None,gap=5):
    L=[]; x=0
    for i,ch in enumerate(tx):
        if ch==' ': x+=size*.35; continue
        r=np.random.default_rng(seed*31+i); s,w=tile(ch,seed+i*3+(i//4),size*(.72 if ch in ',.' else r.uniform(.94,1.07)),pal,f); L.append([s,x+w/2,r.uniform(-6,6)+(size*.16 if ch in ',.' else 0),r.uniform(-.07,.07)]); x+=w+gap
    for q in L: q[1]-=(x-gap)/2
    return L
def card(tx,size,face='IM FELL English',bg=(.93,.965,.975),ink=(.12,.10,.10),pad=30):
    s=C.ImageSurface(C.FORMAT_A8,10,10); c=C.Context(s); c.select_font_face(face); c.set_font_size(size); ls=tx.split('\n'); w=max(c.text_extents(l)[4] for l in ls); lh=size*1.12; tw,th=int(w+2*pad),int(lh*len(ls)+pad*1.1); P=50; s=C.ImageSurface(C.FORMAT_A8,tw+2*P,th+2*P); c=C.Context(s); c.select_font_face(face); c.set_font_size(size); c.set_source_rgba(1,1,1,1)
    for i,l in enumerate(ls): c.move_to(P+tw/2-c.text_extents(l)[4]/2,P+pad*.55+lh*(i+.78)); c.show_text(l)
    g=np.frombuffer(s.get_data(),np.uint8).reshape(th+2*P,-1)[:,:tw+2*P]/255.; r=np.random.default_rng(len(tx)*13+int(size)); top=[[P+x,P+r.uniform(-3,3)] for x in np.linspace(0,tw,12)]; bot=[[P+x,P+th+r.uniform(-9,9)] for x in np.linspace(tw,0,max(14,tw//16))]; pm=np.zeros((th+2*P,tw+2*P),np.uint8); cv2.fillPoly(pm,[np.int32(top+bot)],255,cv2.LINE_AA); return pack(np.float32(bg)*(1-g[...,None])+np.float32(ink)*g[...,None]+r.normal(size=pm.shape)[...,None]*.016,pm)

TREATY, BANK, COIN = ['Treaty', ''], ['BANK'], ['$']   # words printed on the paper, the bank and the coins (a story can change them)
PICS = dict(pig=pig,tap=tap,burger=burger,car=car,hat=hat, ship=ship, fly=fly, bank=bank, treaty=treaty, coins=coins, crown=crown, swords=swords, cannon=cannon, castle=castle, helmet=helmet, snow=snow, train=train, gold=gold, nutmeg=nutmeg, palace=palace, watch=watch, island=island, skyline=skyline)
