import sys;sys.path.insert(0,'../../cartoon')
from engine import *
B=skia.BlendMode;RED,RD,BLU,BD,AF,GOLD=0xd33f2f,0x8e2018,0x2f86b8,0x1a5680,0x1f4f8f,0xffc53d
def lin(x0,y0,x1,y1,cols,pos=None):return skia.GradientShader.MakeLinear([skia.Point(x0,y0),skia.Point(x1,y1)],[(0xFF000000|k) if k<=0xFFFFFF else k for k in cols],pos)
def fill(c,sh,r=None):c.drawRect(r or skia.Rect.MakeLTRB(-4000,-4000,6000,6000),skia.Paint(AntiAlias=True,Shader=sh))
def glow(c,x,y,r,col,a=1,mode=B.kPlus):
    k=int(255*min(1,max(0,a)));c.drawCircle(x,y,r,skia.Paint(AntiAlias=True,BlendMode=mode,Shader=skia.GradientShader.MakeRadial(skia.Point(x,y),r,[(k<<24)|col,(int(k*.35)<<24)|col,col],[0,.35,1])))
def P_(pts,close=True):
    p=skia.Path();p.moveTo(*pts[0])
    for q in pts[1:]:(p.lineTo if len(q)==2 else p.quadTo if len(q)==4 else p.cubicTo)(*q)
    if close:p.close()
    return p
def F(c,pts,col,a=255,lw=0):
    p=P_(pts);c.drawPath(p,pt(col,None,a))
    if lw:c.drawPath(p,pt(INK,lw,a))
def L(c,pts,col,w_,a=255):c.drawPath(P_(pts,False),pt(col,w_,a))
def vig(c,a=110,col=0x1a0d00):c.drawRect(skia.Rect.MakeWH(W,H),skia.Paint(Shader=skia.GradientShader.MakeRadial(skia.Point(540,880),1300,[col,col,(a<<24)|col],[0,.55,1])))
BLUR=lambda s:skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle,s)
def puffs(c,x,y,r,a,col=0xf3dfb4):c.drawCircle(x,y,r,skia.Paint(AntiAlias=True,Color=skia.Color((col>>16)&255,(col>>8)&255,col&255,int(a)),MaskFilter=BLUR(r*.35)))
# ------------------------------------------------ little men seen from above at a slant (drawn once, then stamped)
def spr(kind,leg,flip=False):
    s=skia.Surface(150,170);c=s.getCanvas();c.translate(75,150);c.scale(-1.5 if flip else 1.5,1.5);q=(-1,1)[leg]
    c.drawOval(skia.Rect.MakeLTRB(-24,-7,26,9),pt(0x2a1a06,None,80))
    if kind=='horse':
        for X in(-20,-12,14,22):c.drawLine(X,-22,X+q*7*(1 if X in(-20,14) else -1),0,pt(INK,7));c.drawLine(X,-22,X+q*7*(1 if X in(-20,14) else -1),0,pt(0x7a4a26,3.5))
        F(c,[(-30,-36),(-26,-50,0,-46),(18,-48,24,-58),(28,-74,40,-70),(50,-62,46,-56),(36,-56,32,-46),(30,-24,10,-24),(-28,-20,-30,-36)],0x9a6234,255,3.5);L(c,[(-30,-40),(-42,-34,-40,-20)],0x3a2412,5);L(c,[(22,-56),(28,-72,36,-72)],0x3a2412,5)
        F(c,[(-9,-44),(-10,-70,0,-72),(11,-70,10,-44)],BLU,255,3.5);c.drawCircle(1,-80,9,pt(0xd9a77c));c.drawCircle(1,-80,9,pt(INK,3.5));F(c,[(-9,-80),(-8,-94,1,-94),(11,-93,11,-80)],0x5cc0f5,255,3.5);c.drawLine(8,-62,50,-88,pt(INK,5));c.drawLine(8,-62,50,-88,pt(0xe8dcc0,2.5));c.drawCircle(-4,-58,10,pt(0xf2e6c8));c.drawCircle(-4,-58,10,pt(INK,3.5));return s.makeImageSnapshot()
    for X in(-6,6):c.drawLine(X,-16,X+q*4*(1 if X>0 else -1),0,pt(INK,8));c.drawLine(X,-16,X+q*4*(1 if X>0 else -1),0,pt(0xcf9a70,4))
    body={'rom':RED,'gal':0x4f9a8a,'afr':AF}[kind];F(c,[(-13,-14),(-15,-42,0,-44),(15,-42,13,-14)],body,255,3.5);c.drawCircle(0,-52,10.5,pt(0xe2b088 if kind!='afr' else 0xa9744c));c.drawCircle(0,-52,10.5,pt(INK,3.5))
    if kind=='rom':F(c,[(-12,-51),(-12,-68,0,-68),(12,-68,12,-51)],0xf0503a,255,3.5);F(c,[(-4,-67),(0,-84),(5,-67)],0xf4eee0,255,3);c.drawRoundRect(skia.Rect.MakeLTRB(-16,-40,7,-6),5,5,pt(RD));c.drawRoundRect(skia.Rect.MakeLTRB(-16,-40,7,-6),5,5,pt(INK,3.5));c.drawCircle(-4.500,-23,4.5,pt(0xf0c14b))
    elif kind=='gal':F(c,[(-12,-52),(-13,-68,0,-66),(13,-68,12,-50),(0,-60,-12,-52)],0x45c9b2,255,3);c.drawOval(skia.Rect.MakeLTRB(-16,-42,5,-4),pt(0xe9d7a2));c.drawOval(skia.Rect.MakeLTRB(-16,-42,5,-4),pt(INK,3.5));c.drawLine(-5.500,-40,-5.500,-6,pt(0x3c7f72,4))
    else:F(c,[(-12,-51),(-11,-66,0,-74),(11,-66,12,-51)],0x4d95f0,255,3.5);c.drawCircle(-6,-25,14,pt(0xf6f0de));c.drawCircle(-6,-25,14,pt(INK,3.5));c.drawCircle(-6,-25,5,pt(AF))
    c.drawLine(14,-6,14,-74,pt(0x6b4a28,2.6));F(c,[(11,-73),(14,-85),(17,-73)],0xf4f6f8,255,1.6);return s.makeImageSnapshot()
SP={(k,l,f):spr(k,l,f) for k in('rom','gal','afr','horse') for l in(0,1) for f in(False,True)}
SMP=skia.SamplingOptions(skia.FilterMode.kLinear,skia.MipmapMode.kLinear)
SP={k:v.withDefaultMipmaps() for k,v in SP.items()}
RN=random.Random(9);J=[(RN.uniform(-4,4),RN.uniform(-4,4),RN.random()) for _ in range(1400)]
def field(c,t,bend,adv,close,ride,z=1,cy=0,cx=0,dust=1,light=0,arrows=None,press=0):
    """world: x right, y towards us. bend +1 = bulging at Rome, -1 = bent back; adv 0..1 Rome walks up; close 0..1 the sides; ride 0..1 horsemen"""
    def pr(x,y):
        X,Y=(x-cx)*z,(y-cy)*z;d=max(.45,1+Y*.00018);return 540+X*d,850+Y*.60*d,d*z
    cols=([0xe8cd8c,0xd9b56c,0xb98e4a] if not light else [0xe9a86c,0xc98047,0x8a4f33]);fill(c,lin(0,0,0,H,cols));R=random.Random(3)
    for i in range(110):
        x,y=R.uniform(-1300,1300),R.uniform(-1500,1500);X,Y,d=pr(x,y);r=R.uniform(30,120)*d;c.drawOval(skia.Rect.MakeLTRB(X-r*1.6,Y-r*.5,X+r*1.6,Y+r*.5),pt((0xcfae62,0xe9d59c,0xb7a258)[i%3],None,34))
    # the river on the left
    q=[pr(x,y)[:2] for x,y in((-300,-3400),(-760,-2700),(-420,-2200),(-700,-1700),(-610,-1100),(-720,-600),(-620,-100),(-700,400),(-610,900),(-700,1600))];p=skia.Path();p.moveTo(*q[0])
    for a,b in zip(q[1:],q[2:]+[q[-1]]):p.quadTo(*a,(a[0]+b[0])/2,(a[1]+b[1])/2)
    for wd,cc,a in((150,0x8f9a52,150),(112,0xefe0ae,255),(92,0x3f9fb5,255),(46,0x7cc6cf,130)):c.drawPath(p,pt(cc,wd*z,a))
    for i in range(150):
        x,y=R.uniform(-1200,1200),R.uniform(-1500,1500)
        if abs(x)<560 and -620<y<760 or -830<x<-480:continue
        X,Y,d=pr(x,y);r=R.uniform(13,26)*d;c.drawOval(skia.Rect.MakeLTRB(X-r,Y-r*.2,X+r*1.5,Y+r*.6),pt(0x4a3410,None,70));c.drawCircle(X,Y-r*.6,r,pt((0x6f8040,0x83934a,0x5d7038)[i%3]));c.drawCircle(X-r*.3,Y-r*.9,r*.5,pt(0xa5b060,None,170))
    M=[];hw=330;yc=lambda x:-40+(150*bend if bend>0 else 330*bend)*(1-(x/hw)**2)
    # Hannibal's middle: four thin rows
    n=0
    for r in range(3):
        for i in range(20):
            x=-hw+i*2*hw/19;j=J[n];n+=1;M.append((x+j[0],yc(x)-r*34+j[1],'gal',False,j[2],abs(bend)<.98 and dust))
    # Rome: deep block that pours into the bowl
    front=250-adv*0
    for r in range(10):
        for i in range(18):
            x=(-298+i*35)*(1-.08*press);j=J[n%1400];n+=1;y0=330+r*38;f0=yc(x)+48;y1=f0+(max(f0+9*(38-5*max(0,-bend)),360)-f0)*r/9
            y=y0+(y1-y0)*ease(adv*1.15-.15*r/10);M.append((x+j[0]*(1+press),y+j[1],'rom',False,j[2],adv>0 and adv<1 or dust))
    bot=max(m[1] for m in M if m[2]=='rom')
    # the best men on both sides
    for s in(-1,1):
        for r in range(3):
            for i in range(11):
                j=J[n%1400];n+=1;x0=s*(372+r*36);y0=-150+i*34;x1=s*(346+r*35-26*press);y1=-40+i*(bot+40)/10.;k=ease(close*1.25-.25*i/11);M.append((x0+(x1-x0)*k+j[0],y0+(y1-y0)*k+j[1],'afr',s>0,j[2],0<close<1))
        # horsemen ride round
        for r in range(2):
            for i in range(8):
                j=J[n%1400];n+=1;u=min(1,max(0,ride*1.35-.35*(i+r*2)/10));x0,y0=s*(530+r*70),-230+i*56;tx,ty=s*(24+i*50),bot+76+r*60
                if u<=0:x,y=x0,y0
                else:
                    a,b=(x0,y0),(tx,ty);m1,m2=(s*690,y0+260),(s*640,bot+230);v=1-ease(u);e=1-v;x=v**3*a[0]+3*v*v*e*m1[0]+3*v*e*e*m2[0]+e**3*b[0];y=v**3*a[1]+3*v*v*e*m1[1]+3*v*e*e*m2[1]+e**3*b[1]
                M.append((x+j[0],y+j[1],'horse',(s>0) != (u<.35 and u>0) if u<1 else s>0,j[2],0<u<1))
    M.sort(key=lambda m:m[1])
    TC={'rom':0xd8301f,'gal':0x2fa795,'afr':0x1f58b0,'horse':0x1f8fd0}
    for x,y,k,f,ph,mv in M:X,Y,d=pr(x,y);r=(31 if k=='horse' else 24)*d;c.drawOval(skia.Rect.MakeLTRB(X-r*1.15,Y-r*.72,X+r*1.15,Y+r*.55),pt(TC[k],None,150))
    for x,y,k,f,ph,mv in M:
        X,Y,d=pr(x,y)
        if not(-60<X<1140 and -60<Y<2000):continue
        l=int((t*6+ph*2)%2) if mv else int(ph*2);hp=(abs(math.sin(t*12+ph*6))*5*d if mv else 0);s=.60*d*(1.2 if k=='horse' else 1);c.drawImageRect(SP[(k,l,f)],skia.Rect.MakeXYWH(X-75*s,Y-150*s-hp,150*s,170*s),SMP)
    if dust:
        R=random.Random(4)
        for i in range(26):
            x=R.uniform(-hw,hw);y=yc(x)+25;X,Y,d=pr(x,y);q=(t*.8+R.random())%1;puffs(c,X+20*math.sin(i),Y-34*q*d,(18+40*q)*d,110*(1-q))
        if 0<ride<1:
            for m in M:
                if m[2]=='horse' and m[4]>.55:X,Y,d=pr(m[0],m[1]);q=(t*1.6+m[4]*3)%1;puffs(c,X,Y-20*q*d,(16+40*q)*d,130*(1-q))
    if arrows:arrows(c,pr,bot)
def arrow(c,P,k,col=GOLD,w_=22):
    """P: points on the screen, k 0..1 drawn part"""
    if k<=.02:return
    n=max(2,int(len(P)*k));Q=P[:n];p=skia.Path();p.moveTo(*Q[0])
    for q in Q[1:]:p.lineTo(*q)
    (x0,y0),(x1,y1)=Q[max(0,n-5)],Q[-1];a=math.atan2(y1-y0,x1-x0);hd=P_([(x1+math.cos(a)*w_*2.1,y1+math.sin(a)*w_*2.1),(x1+math.cos(a+2.2)*w_*1.9,y1+math.sin(a+2.2)*w_*1.9),(x1+math.cos(a-2.2)*w_*1.9,y1+math.sin(a-2.2)*w_*1.9)])
    for cc,e in((INK,15),(col,0)):c.drawPath(p,pt(cc,w_+e))
    c.drawPath(hd,pt(INK,15));c.drawPath(hd,pt(col))
def bez(a,b,d,n=30):return [((1-u)**2*a[0]+2*u*(1-u)*b[0]+u*u*d[0],(1-u)**2*a[1]+2*u*(1-u)*b[1]+u*u*d[1]) for u in[i/n for i in range(n+1)]]
def label(c,s,x,y,sz,t0,t,col,bg=None):
    k=pop((t-t0)/.3)
    if k<=0:return
    f=skia.Font(TF,sz);Lw=f.measureText(s);c.save();c.translate(x,y);c.scale(k,k);R=skia.Rect.MakeLTRB(-Lw/2-34,-sz*.84,Lw/2+34,sz*.5);c.drawRoundRect(R.makeOffset(5,9),22,22,pt(0x1a0d00,None,90));c.drawRoundRect(R,22,22,pt(col));c.drawRoundRect(R,22,22,pt(INK,7));text(c,s,0,sz*.22,sz,0xffffff,8,INK);c.restore()
# ------------------------------------------------ Italy
LAND=[]
for f in json.load(open('../../data/hb_world_2010.geojson'))['features']:
    g=shape(f['geometry']).buffer(0)
    if g.intersects(box(-4,24,34,58)):LAND.append(g.intersection(box(-4,24,34,58)))
LU=unary_union([g.buffer(.02) for g in LAND]).simplify(.02);LU=LU.buffer(.06).buffer(-.12).buffer(.06);LPS=[p for p in(LU.geoms if hasattr(LU,'geoms') else [LU]) if p.geom_type=='Polygon' and p.area>.03];MK,ML,MB=92,13.6,41.4
def ip(lo,la):return (lo-ML)*.76*MK,-(la-MB)*MK
def ipath():
    p=skia.Path()
    for q in LPS:
        for ring in[q.exterior]+list(q.interiors):
            for i,(x,y) in enumerate(ring.coords):(p.moveTo if i==0 else p.lineTo)(*ip(x,y))
            p.close()
    p.setFillType(skia.PathFillType.kEvenOdd);return p
IP=ipath()
def italy(c,t,t0):
    u=t-t0;fill(c,lin(0,0,0,H,[0x5fb7c4,0x2f7f9c]));c.save();c.translate(540,820);z=.98+.10*u/5+.45*ease((u-2.7)/1.6);c.scale(z,z);k=ease((u-2.7)/1.6);X0,Y0=ip(13.2,42.2);X1,Y1=ip(15.2,41.35);c.translate(-(X0+(X1-X0)*k),-(Y0+(Y1-Y0)*k));R=random.Random(2)
    for i in range(140):X,Y=R.uniform(-1100,1100),R.uniform(-1100,1100);a=5*math.sin(t*1.5+i);L(c,[(X+a,Y),(X+a+11,Y-6,X+a+22,Y),(X+a+33,Y-6,X+a+44,Y)],0xd7f3f2,2.6,80)
    for wd,a in((52,40),(28,60)):c.drawPath(IP,pt(0xc9f0e8,wd,a))
    c.save();c.translate(7,13);c.drawPath(IP,pt(0x0d3a4a,None,120));c.restore();c.drawPath(IP,pt(0xe3cf95));c.save();c.clipPath(IP,skia.ClipOp.kIntersect,True);R=random.Random(7)
    for i in range(260):X,Y=R.uniform(-900,900),R.uniform(-800,900);r=R.uniform(7,18);c.drawCircle(X,Y,r,pt((0xc9b878,0xb9b56c,0xd8bd7c)[i%3],None,120))
    sp=[(7.6,44.3),(9.5,44.5),(11.3,44.1),(12.6,43.3),(13.4,42.5),(14.2,41.8),(15.2,40.9),(15.9,40.2),(16.3,39.2)]
    for i in range(44):
        a=i/44*(len(sp)-1);j=int(a);f=a-j;lo=sp[j][0]+(sp[min(j+1,8)][0]-sp[j][0])*f;la=sp[j][1]+(sp[min(j+1,8)][1]-sp[j][1])*f;X,Y=ip(lo,la);s=11+5*(i%3);F(c,[(X-s,Y+s*.7),(X,Y-s),(X+s,Y+s*.7)],0xa98f5a);F(c,[(X,Y-s),(X+s,Y+s*.7),(X+s*.1,Y+s*.7)],0x7f6a3f)
    c.restore();c.drawPath(IP,pt(0x4a3515,4.5))
    a,b=ip(12.5,41.9),ip(16.13,41.30);m=((a[0]+b[0])/2,a[1]-95);k2=ease((t-wt(1,'sends'))/1.5);arrow(c,bez((a[0]+18,a[1]-8),m,(b[0]-34,b[1]-20)),k2,RED,13)
    for (x,y),n_,cc,tt,dy in((a,'ROME',RED,t0+.25,58),(b,'CANNAE',BLU,wt(1,'stop')-.1,62)):
        q=pop((t-tt)/.3)
        if q>0:c.drawCircle(x,y,15*q,pt(0xffffff));c.drawCircle(x,y,15*q,pt(INK,6));c.drawCircle(x,y,7*q,pt(cc));text(c,n_,x,y+dy,40*q,0xffffff,9,INK)
    if k2>.05:
        q=min(1,k2);Q=bez(a,m,b);X,Y=Q[min(30,int(30*q*.72))]
        for i in range(9):s=.25;f=SP[('rom',int((t*6+i)%2),False)];c.drawImageRect(f,skia.Rect.MakeXYWH(X-60+(i%3)*22,Y-62+(i//3)*16,150*s,170*s),SMP)
    c.restore();tag(c,'216 BC',wt(1,'216')-.05,t,540,330);label(c,'86,000 MEN',540,1290,74,wt(1,'biggest'),t,RED);vig(c,90,0x06222c)
def hannibal(c,t,t0):
    u=t-t0;fill(c,lin(0,0,0,1250,[0x2b2350,0xb0476a,0xffa24f,0xffe08a],[0,.45,.8,1]));z=1+.09*u;c.save();c.translate(540,1000);c.scale(z,z);c.translate(-540,-1000);glow(c,540,1010,760,0xffc060,.75);c.drawCircle(540,1000,235,pt(0xfff0bd))
    for i in range(6):c.drawOval(skia.Rect.MakeXYWH(-150+i*260+u*14,420+70*(i%3),360,26),pt(0xffb489,None,110))
    F(c,[(-300,1190),(-100,1080,160,1130),(400,1180,620,1130),(900,1070,1400,1160),(1400,2200),(-300,2200)],0x6a2f4a);R=random.Random(5)
    for i in range(46):X=-40+i*26;Y=1180+10*math.sin(i*1.7);c.drawLine(X,Y,X+2,Y-92-R.uniform(0,26),pt(0x3a1730,5))
    F(c,[(-300,1300),(100,1190,540,1185),(980,1190,1400,1300),(1400,2300),(-300,2300)],0x1f0e22)
    c.save();c.translate(540,1190);c.scale(2.0,2.0);K0=0x190a1c;w_=math.sin(t*3)
    for X,d in((-64,-5),(-44,5),(44,-3),(62,6)):L(c,[(X*.8,-92),(X*.8+d,-46,X*.8+d*.4,0)],K0,13)
    c.save();c.translate(0,-26);c.scale(.62,.62);F(c,[(-136,-150),(-130,-206,-50,-196),(40,-192,76,-216),(104,-276,140,-312),(160,-326,190,-300),(222,-262,226,-244),(212,-226,190,-236),(166,-248,152,-226),(142,-130,90,-106),(-20,-84,-110,-104),(-142,-122,-136,-150)],K0);F(c,[(78,-222),(96,-290,138,-324),(150,-314),(118,-270,100,-214)],K0);F(c,[(140,-310),(146,-340),(160,-312)],K0);L(c,[(-130,-164),(-178,-150+8*w_,-170,-60)],K0,20);L(c,[(150,-322),(190,-298,222,-252)],0xffd28a,4);c.restore()
    F(c,[(-22,-126),(-28,-200,0,-214),(28,-208,24,-126)],K0);c.drawCircle(4,-232,17,pt(K0));F(c,[(-15,-232),(-14,-258,4,-258),(24,-256,23,-230),(4,-240,-15,-232)],K0);F(c,[(-6,-256),(4,-286,-30,-280+4*w_),(-44,-262,-26,-246)],0xb0302a);F(c,[(-14,-206),(-66,-190+8*w_,-104,-150+14*w_),(-120,-104,-70,-112),(-34,-130,-8,-150)],0x8c2233);L(c,[(-14,-206),(-66,-190+8*w_,-104,-150+14*w_)],0xffb060,3);L(c,[(18,-190),(52,-176,60,-160)],K0,12);c.drawLine(40,-70,70,-330,pt(K0,7));F(c,[(64,-328),(73,-362),(78,-328)],K0);L(c,[(22,-250),(25,-236,20,-220)],0xffd28a,3);L(c,[(100,-222),(118,-218,134,-196)],0xffd28a,3);c.restore();c.restore()
    k=pop((t-t0-.02)/.3);c.save();c.translate(540,400);c.scale(k,k);text(c,'HANNIBAL',0,0,160,0xffe0a0,24,0x2a1030);c.restore();vig(c,130,0x10061a)
def wallshot(c,t,t0,back=0):
    """on the ground: Rome's shields push, the thin line steps back"""
    u=t-t0;fill(c,lin(0,0,0,1100,[0x8fd0e6,0xf6ecc8]));c.drawCircle(830,330,84,pt(0xfff0a8));F(c,[(-200,1010),(150,900,420,930),(760,880,1300,980),(1300,1100),(-200,1100)],0xb9b070);fill(c,lin(0,980,0,1900,[0xdcbf7c,0xa87c3c]),skia.Rect.MakeLTRB(-100,985,1200,2100))
    pu=u*42;sh=4*math.sin(t*34)
    def man(x,y,s,kind,f):
        c.save();c.translate(x,y+abs(math.sin(t*7+x))*-7*s);c.scale(-s if f else s,s);b={'rom':RED,'gal':0x4f9a8a}[kind]
        q=math.sin(t*7+x)*16
        for X,d in((-16,q),(14,-q)):c.drawLine(X,-74,X+d,0,pt(INK,27));c.drawLine(X,-74,X+d,0,pt(0xcf9a70,16))
        F(c,[(-40,-62),(-46,-178,0,-184),(46,-178,40,-62)],b,255,8);c.drawCircle(8,-216,34,pt(0xe2b088));c.drawCircle(8,-216,34,pt(INK,7));c.drawCircle(22,-219,5,pt(INK));L(c,[(14,-234),(24,-238,33,-231)],INK,6);L(c,[(16,-198),(24,-202 if kind=='rom' else -194,34,-199)],INK,5)
        if kind=='rom':F(c,[(-28,-214),(-30,-266,8,-266),(46,-264,44,-224),(10,-236,-28,-214)],0xd9a441,255,7);F(c,[(-20,-262),(0,-304,34,-292),(44,-276,24,-264)],0xe9e2d0,255,6);c.drawRoundRect(skia.Rect.MakeLTRB(14,-176,66,-36),16,16,pt(RD));c.drawRoundRect(skia.Rect.MakeLTRB(14,-176,66,-36),16,16,pt(INK,8));c.drawCircle(42,-106,15,pt(0xf0c14b));c.drawCircle(42,-106,15,pt(INK,5));c.drawLine(42,-166,42,-46,pt(0xf0c14b,5))
        else:F(c,[(-28,-206),(-34,-262,8,-256),(48,-258,42,-226),(10,-242,-28,-206)],0xb8652a,255,6);c.drawOval(skia.Rect.MakeLTRB(12,-184,64,-34),pt(0xe9d7a2));c.drawOval(skia.Rect.MakeLTRB(12,-184,64,-34),pt(INK,8));c.drawLine(38,-176,38,-42,pt(0x3c7f72,12))
        c.restore()
    for r,(y,s,n) in enumerate(((1060,.72,9),(1170,.92,7),(1320,1.2,5))):
        for i in range(n):x=-90+i*104*s-r*30+pu*(.8+.2*r)+sh;(man(x,y,s,'rom',False) if x<560+pu*.9-r*6 else None)
        for i in range(4):x=650+pu*.95+i*118*s+r*8+sh;man(x,y+5,s,'gal',True)
        for i in range(5):
            q=(t*1.3+i*.2+r*.3)%1;puffs(c,560+pu+math.sin(i*5+r)*80,y-50*q,(20+56*q)*s,150*(1-q))
    for i in range(3):X=90+i*170+pu*.7;c.drawLine(X,1000,X,560-20*i,pt(INK,15));c.drawLine(X,1000,X,560-20*i,pt(0xb98a55,7));F(c,[(X,575-20*i),(X+92,585-20*i+9*math.sin(t*5+i),X+96,640-20*i),(X+50,655-20*i,X,650-20*i)],RED,255,7)
    vig(c,90)
def charge(c,t,t0):
    u=t-t0;fill(c,lin(0,0,0,1100,[0xffcf8a,0xfff0cc]));c.drawCircle(240,420,110,pt(0xfff6d0));v=u*900
    for X,wd,h,cc in((200,420,150,0xd9a86a),(760,520,190,0xcf9a5e)):F(c,[(X-wd,1010),(X,1010-h*2,X+wd,1010)],cc)
    fill(c,lin(0,990,0,1900,[0xd9b06a,0x9c6a34]),skia.Rect.MakeLTRB(-100,990,1200,2100));R=random.Random(3)
    for i in range(34):d=R.random();Y=1010+d*700;X=(R.uniform(0,1500)-v*(.5+d))%1500-200;c.drawLine(X,Y,X+50+110*d,Y,pt(0x7d5226,5+6*d,130))
    def rider(x,y,s,ph):
        a=t*13+ph;c.save();c.translate(x,y-abs(math.sin(a))*26*s);c.rotate(4*math.sin(a));c.scale(s,s)
        for X,o in((-96,0),(-70,1.2),(72,2.6),(98,3.6)):
            q=math.sin(a+o);kx=X+34*q;ky=-52+10*math.cos(a+o)
            for cc,wd in((INK,30),(0x7a4a26,18)):L(c,[(X,-112),(kx,ky),(kx+36*q-10,2-22*max(0,math.cos(a+o)))],cc,wd)
        for cc,wd in((INK,36),(0x3a2412,24)):L(c,[(-132,-160),(-190,-170+12*math.sin(a),-214,-110)],cc,wd)
        F(c,[(-136,-150),(-130,-206,-50,-196),(40,-192,76,-216),(104,-276,140,-312),(160,-326,190,-300),(222,-262,226,-244),(212,-226,190,-236),(166,-248,152,-226),(142,-130,90,-106),(-20,-84,-110,-104),(-142,-122,-136,-150)],0x9a6234,255,10);F(c,[(78,-222),(96,-290,138,-320),(150,-314),(118,-270,100,-214)],0x3a2412,255,6);c.drawCircle(178,-282,7,pt(INK));L(c,[(170,-250),(190,-264,206,-262)],0xe9d7a2,7)
        F(c,[(-46,-186),(-100,-250+10*math.sin(a),-150,-236+16*math.sin(a)),(-130,-190,-60,-160)],0x1f6a95,255,8)
        F(c,[(-34,-180),(-40,-286,0,-294),(40,-288,34,-180)],BLU,255,9);L(c,[(6,-190),(40,-160,34,-118)],INK,32);L(c,[(6,-190),(40,-160,34,-118)],0xcf9a70,20);c.drawCircle(8,-322,33,pt(0xc98d62));c.drawCircle(8,-322,33,pt(INK,8));c.drawCircle(22,-324,5.5,pt(INK));F(c,[(-26,-322),(-28,-368,8,-370),(44,-368,42,-330),(8,-344,-26,-322)],0xe3b04a,255,8);F(c,[(-4,-368),(-10,-402,-48,-396+6*math.sin(a)),(-46,-372,-14,-362)],0xd33f2f,255,6)
        c.drawLine(-60,-238,250,-292,pt(INK,16));c.drawLine(-60,-238,246,-291,pt(0xe8dcc0,8));F(c,[(246,-304),(296,-300),(250,-280)],0xe9edf2,255,6);c.drawCircle(-4,-236,44,pt(0xf2e6c8));c.drawCircle(-4,-236,44,pt(INK,9));c.drawCircle(-4,-236,16,pt(BLU));c.restore()
    X0=-260+620*ease(u/1.2)
    for i,(dx,y,s) in enumerate(((330,1075,.62),(40,1085,.62),(-250,1080,.62),(470,1180,.84),(70,1190,.84),(-330,1185,.84),(250,1350,1.15),(-280,1360,1.15))):
        x=X0+dx+18*math.sin(t*2+i)
        for k in range(4):q=(t*1.8+k/4+i*.13)%1;puffs(c,x-90*s-q*200*s,y-30*q*s,(26+60*q)*s,190*(1-q))
        rider(x,y,s,i*1.3)
    vig(c,100)
def scene(c,t):
    if t<S[1]-.08:
        u=t/S[1];field(c,t,-1,1,1,1,.84+.10*u,150,0,1,0,press=1);text(c,'?',540,900-10*math.sin(t*4),330*pop((t-.1)/.35)+1,GOLD,30,INK)
        label(c,'50,000',540,330,96,wt(0,'fifty')-.05,t,BLU);label(c,'86,000',540,1290,96,wt(0,'eighty')-.05,t,RED);vig(c)
    elif t<S[2]-.05:italy(c,t,S[1]-.08)
    elif t<S[3]-.12:hannibal(c,t,S[2]-.05)
    elif t<S[4]-.08:
        u=t-S[3];b=ease((t-wt(3,'middle')+.3)/1.0);z=1.02+.20*ease(u/1.6);field(c,t,b,0,0,0,z,40-40*ease(u/1.6),0,0);label(c,'WEAKER TROOPS',540,640,64,wt(3,'weaker')-.05,t,0x3c7f72);label(c,'ROME',540,1120,64,S[3]+.15,t,RED);label(c,'?!',840,420,90,wt(3,'purpose')-.05,t,0xb8652a);vig(c)
    elif t<S[5]-.08:
        u=t-S[4]
        if t<wt(4,'middle')-.12:wallshot(c,t,S[4]-.08)
        else:field(c,t,1-1.0*ease((t-wt(4,'middle')+.1)/1.5),1,0,0,1.18,110,0,1);vig(c)
    elif t<S[7]-.08:
        u=t-S[5];b=-1*ease(u/2.5);z=1.18-.10*ease(u/2.5);k=ease((t-S[6])/.9)
        def arr(c,pr,bot):
            if k>0:
                Q=[pr(x,-40-345*(1-(x/330)**2)-86)[:2] for x in range(-345,346,23)];Q=[pr(-372,210)[:2]]+Q+[pr(372,210)[:2]];n=max(2,int(len(Q)*k));p=skia.Path();p.moveTo(*Q[0])
                for q in Q[1:n]:p.lineTo(*q)
                c.drawPath(p,pt(INK,36));c.drawPath(p,pt(GOLD,20))
        field(c,t,b,1,0,0,z,110+20*ease(u/2.5),0,1,arrows=arr);label(c,'ROME IS WINNING?',540,1290,62,wt(5,'Rome')-.05,t,RED) if t<S[6]-.1 else None;label(c,'THE BOWL',540,400,84,wt(6,'bowl')-.05,t,0xb8862a);vig(c)
    elif t<S[8]-.08:
        u=t-S[7];cl=ease(u/1.6)
        def arr(c,pr,bot):
            for s in(-1,1):a,b_,d=pr(s*520,60)[:2],pr(s*560,330)[:2],pr(s*330,400)[:2];arrow(c,bez(a,b_,d),ease((u-.1)/.9),GOLD,26)
        field(c,t,-1,1,cl,0,1.06,140,0,1,arrows=arr);label(c,'HIS BEST MEN',540,330,70,wt(7,'best')-.05,t,AF);vig(c)
    elif t<S[9]-.08:
        u=t-S[8];cut=wt(8,'shut')-.1
        if t<cut:charge(c,t,S[8]-.08)
        else:
            r=.30+.70*ease((t-cut)/1.35);field(c,t,-1,1,1,r,.92,210,0,1);vig(c)
    elif t<S[10]-.08:
        u=t-S[9];field(c,t,-1,1,1,1,1.0+.5*ease(u/2.3),160,0,1,press=ease(u/1.8));vig(c,120)
    else:
        u=t-S[10];k=ease(u/2.6);field(c,t,-1,1,1,1,1.12-.34*k,160+20*k,0,1,1,press=1);label(c,'86,000',540,860,74,S[10]+.2,t,RED) if t<wt(10,'smaller') else None
        q=pop((t-wt(10,'smaller')+.05)/.4)
        if q>0:c.save();c.translate(540,850);c.scale(q,q);p=skia.Path();p.addOval(skia.Rect.MakeLTRB(-430,-300,430,262));c.drawPath(p,pt(INK,44));c.drawPath(p,pt(GOLD,25));c.restore();label(c,'50,000',540,330,96,wt(10,'smaller'),t,BLU)
        vig(c,150,0x1a0618)
ME=lambda a,b,k,g,dt:[[x,k,g] for x in np.arange(a,b,dt).tolist()]
cues=[[0,'boom',.14],[wt(0,'fifty'),'pop',.1],[wt(0,'eighty'),'pop',.1],[S[2]-.05,'boom',.22],[S[2]+.1,'bell',.07],[wt(3,'weaker'),'pop',.1],[wt(3,'purpose'),'boing',.05],[wt(5,'Rome'),'fanfare',.03],[wt(6,'bowl')-.9,'riser',.05],[wt(6,'bowl'),'boom',.18],[S[7]+.05,'whoosh',.07],[wt(8,'shut'),'clank',.16],[wt(8,'door'),'boom',.2],[wt(10,'smaller')-.9,'riser',.05],[wt(10,'smaller'),'boom',.2]]
cues+=[[S[i]-.28,'whoosh',.05] for i in(1,3,4,5,9,10)]+ME(wt(1,'sends'),S[2]-.2,'step',.07,.24)+ME(S[4],S[6],'step',.09,.17)+ME(S[4]+.1,S[7],'clack',.035,.37)+ME(S[7],S[8]-.1,'step',.1,.2)+ME(S[8]-.05,S[9]-.2,'step',.13,.11)+ME(S[9],S[10],'clack',.03,.29)
tunes=[[0,S[2]-.15,'epic'],[S[2]+.02,S[4]-.12,'epic'],[S[4]-.08,S[9]-.15,'epic2'],[S[9]-.08,TEND-.3,'epic']]
run(scene,cues,tunes,[1.9,S[1]+2.2,S[1]+4.3,S[2]+.5,S[3]+2.2,S[4]+.7,wt(4,'middle')+1.0,S[5]+2.2,S[6]+1.2,S[7]+1.3,S[8]+.6,wt(8,'shut')+.9,S[9]+1.6,wt(10,'smaller')+.5,TEND-.3])
