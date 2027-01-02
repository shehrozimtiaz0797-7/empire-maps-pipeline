import sys;sys.path.insert(0,'../../cartoon')
import engine as E
from engine import *
B=skia.BlendMode
def lin(c,x0,y0,x1,y1,cols,pos=None):return skia.GradientShader.MakeLinear([skia.Point(x0,y0),skia.Point(x1,y1)],[(0xFF000000|k) if k<=0xFFFFFF else k for k in cols],pos)
def fill(c,sh,r=None):
    p=skia.Paint(AntiAlias=True,Shader=sh);c.drawRect(r or skia.Rect.MakeLTRB(-3000,-3000,8000,5000),p)
def glow(c,x,y,r,col,a=1,mode=B.kPlus):
    k=int(255*min(1,max(0,a)));p=skia.Paint(AntiAlias=True,BlendMode=mode,Shader=skia.GradientShader.MakeRadial(skia.Point(x,y),r,[(k<<24)|col,(int(k*.35)<<24)|col,col],[0,.35,1]));c.drawCircle(x,y,r,p)
def P_(pts,close=True):
    p=skia.Path();p.moveTo(*pts[0])
    for q in pts[1:]:(p.lineTo if len(q)==2 else p.quadTo if len(q)==4 else p.cubicTo)(*q)
    if close:p.close()
    return p
def F(c,pts,col,a=255):c.drawPath(P_(pts),pt(col,None,a))
def L(c,pts,col,w_,a=255):c.drawPath(P_(pts,False),pt(col,w_,a))
NIGHT=(0x060b1f,0x10264a,0x2b5476);AMB=0xffa53a
def moon(c,x,y,r):
    glow(c,x,y,r*4.2,0x5f8fc4,.55);glow(c,x,y,r*1.7,0xbfd8ee,.5);c.drawCircle(x,y,r,pt(0xf3efdc));R=random.Random(3)
    for i in range(9):c.drawCircle(x+R.uniform(-.6,.6)*r,y+R.uniform(-.6,.6)*r,r*R.uniform(.06,.2),pt(0xd9d6c4,None,120))
def stars(c,n,ymax,t,seed=1):
    R=random.Random(seed)
    for i in range(n):c.drawCircle(R.uniform(-100,1200),R.uniform(0,ymax),R.uniform(1,3.2),pt(0xe8f0ff,None,int(120+90*math.sin(t*2+i))))
def water(c,y,t,c0,c1,mx=None,mc=0xdfe9f2,bot=2200,n=90,seed=2,x0=-300,x1=1400):
    fill(c,lin(c,0,y,0,bot,[c0,c1]),skia.Rect.MakeLTRB(x0-400,y,x1+400,bot+600));R=random.Random(seed)
    for i in range(n):
        d=R.random()**1.6;Y=y+6+d*(bot-y);X=R.uniform(x0,x1)+18*math.sin(t*.8+i);ll=18+120*d;c.drawLine(X,Y,X+ll,Y,pt(0xaad0e6,1.5+4*d,int(30+50*d)))
    if mx is not None:
        for i in range(46):
            d=(i/46)**1.5;Y=y+5+d*(bot-y)*.8;ww=(26+150*d)*(.6+.4*math.sin(t*3+i*1.9));X=mx+22*math.sin(i*2.3+t);c.drawLine(X-ww,Y,X+ww,Y,pt(mc,2+6*d,int(165*(1-d*.75))))
def torch(c,x,y,s,t,i=0,pole=90):
    f=.85+.15*math.sin(t*13+i*2.1)*math.sin(t*7.3+i);c.drawLine(x,y,x,y-pole*s,pt(0x1a120e,7*s));glow(c,x,y-pole*s-14*s,210*s*f,0xff8a25,.55*f);glow(c,x,y-pole*s-16*s,60*s,0xffd27a,.9)
    h=34*s*f;F(c,[(x-11*s,y-pole*s),(x-15*s,y-pole*s-h*.7,x+4*s*math.sin(t*9+i),y-pole*s-h*1.5),(x+15*s,y-pole*s-h*.7,x+11*s,y-pole*s)],0xffc24d);F(c,[(x-5*s,y-pole*s),(x-7*s,y-pole*s-h*.4,x,y-pole*s-h*.9),(x+7*s,y-pole*s-h*.4,x+5*s,y-pole*s)],0xfff3c4)
def galley(c,x,y,s,t,sail=1,rot=0,oars=True,lamp=True,seed=0,hull=0x6b3f22,sc=(0xd8422f,0xf2e3c2),flip=False,lit=1,cradle=False):
    """x,y = waterline middle. faces right"""
    c.save();c.translate(x,y);c.rotate(rot);c.scale(-s if flip else s,s)
    if oars:
        for i in range(8):
            a=math.sin(t*2.2+.15*i+seed);X=-150+i*40;c.drawLine(X,-34,X-34+26*a,34+6*math.cos(t*2.2+seed),pt(0x2a1a10,7));c.drawLine(X,-34,X-34+26*a,34+6*math.cos(t*2.2+seed),pt(0xb98a55,3.5))
    # mast + sail
    c.drawLine(10,-60,10,-400,pt(0x1c110a,17));c.drawLine(10,-60,10,-400,pt(0x8a5a34,8))
    if sail>0.02:
        bl=14*math.sin(t*2+seed);h=300*sail
        sp=P_([(-165,-385+0),(10,-425,175,-392),(150+bl,-392+h*.5,190+bl,-392+h),(20+bl,-392+h+48,-140+bl*.6,-392+h-6),(-176+bl*.4,-392+h*.5,-165,-385)])
        c.save();c.drawPath(sp,pt(sc[1]));c.clipPath(sp,skia.ClipOp.kIntersect,True)
        for k in range(-3,4):F(c,[(k*64-18,-440),(k*64+14,-440),(k*64+14+bl,-40),(k*64-18+bl,-40)],sc[0])
        fill(c,skia.GradientShader.MakeLinear([skia.Point(-170,0),skia.Point(190,0)],[0x66000000,0x00000000,0x55000020],[0,.5,1]),skia.Rect.MakeLTRB(-260,-460,260,0));c.restore();c.drawPath(sp,pt(0x1c110a,7))
    else:
        F(c,[(-170,-398),(10,-426,176,-398),(10,-384,-170,-398)],sc[1]);c.drawPath(P_([(-170,-398),(10,-426,176,-398),(10,-384,-170,-398)]),pt(0x1c110a,6))
    c.drawLine(-180,-390,190,-396,pt(0x1c110a,13));c.drawLine(-178,-391,188,-397,pt(0x8a5a34,6))
    for X in(-170,200):c.drawLine(10,-396,X,-70,pt(0x1c110a,3))
    f=12*math.sin(t*6+seed);F(c,[(10,-402),(-30,-420+f*.4,-82,-408+f),(-46,-440+f*.5,10,-442)],0xd8422f)
    hp=P_([(-262,-150),(-250,-60,-205,-18),(-120,26,20,24),(170,22,252,-52),(300,-92,330,-96),(292,-64,262,-34),(262,-58,205,-62),(0,-40,-170,-72),(-210,-86,-226,-158)])
    c.drawPath(hp,pt(hull));c.save();c.clipPath(hp,skia.ClipOp.kIntersect,True)
    for k in range(5):L(c,[(-270,-66+k*22),(0,-26+k*22,300,-76+k*22)],0x2e180b,3.5,170)
    fill(c,skia.GradientShader.MakeLinear([skia.Point(0,-80),skia.Point(0,30)],[0x00000000,0x88000010]),skia.Rect.MakeLTRB(-300,-170,350,40));c.restore();c.drawPath(hp,pt(0x150c07,8))
    L(c,[(-226,-92),(-150,-64,0,-50),(170,-56,250,-60)],0xe0a94f,6)
    for i in range(6):F(c,[(-150+i*58,-58+abs(i-3)*-2),(-150+i*58-9,-92),(-150+i*58,-112,-150+i*58+9,-92)],0x17110f);
    for i in range(6):c.drawCircle(-150+i*58,-112,9,pt(0xc9a27a if i%2 else 0xe9dfc8))
    if lamp:glow(c,-236,-166,120,0xff9a30,.6*lit);c.drawCircle(-236,-166,9,pt(0xffe3a0))
    if cradle:
        for X in(-150,0,150):c.drawCircle(X,38,22,pt(0x150c07));c.drawCircle(X,38,15,pt(0x8a5a34));c.drawCircle(X,38,5,pt(0x150c07))
        c.drawLine(-200,26,210,26,pt(0x150c07,16));c.drawLine(-196,26,206,26,pt(0x7a4b28,8))
    c.restore()
def tower(c,x,y,w_,h,col,win=0xffb04a,t=0,roof=False,edge=None):
    c.drawRect(skia.Rect.MakeLTRB(x-w_/2,y-h,x+w_/2,y),skia.Paint(AntiAlias=True,Shader=lin(c,x-w_/2,0,x+w_/2,0,col)))
    n=5;cw=w_*1.16/(2*n-1)
    c.drawRect(skia.Rect.MakeLTRB(x-w_*.58,y-h-w_*.14,x+w_*.58,y-h),pt(col[1]))
    for i in range(n):c.drawRect(skia.Rect.MakeXYWH(x-w_*.58+i*2*cw,y-h-w_*.14-cw*1.1,cw,cw*1.2),pt(col[1] if i>n//2 else col[0]))
    R=random.Random(int(x))
    for i in range(int(h/46)):
        yy=y-h+30+i*46;c.drawLine(x-w_/2+R.uniform(4,w_*.5),yy,x-w_/2+R.uniform(w_*.5,w_*.9),yy,pt(0x000000,3,50))
    if win:
        for k in(.3,.62):X,Y=x,y-h*(1-k);glow(c,X,Y,w_*.55,win,.5);F(c,[(X-w_*.07,Y+w_*.14),(X-w_*.07,Y-w_*.05),(X,Y-w_*.18,X+w_*.07,Y-w_*.05),(X+w_*.07,Y+w_*.14)],0xffdf9a)
def skyline(c,y,col,a=255,s=1,x0=0,lit=True):
    """the old city: long sea wall, houses, one great dome (no minarets: 1453)"""
    R=random.Random(8);p=[(x0-300,y)]
    for i in range(30):X=x0-300+i*62*s;h=R.uniform(40,105)*s;p+=[(X,y-h),(X+31*s,y-h-22*s*R.random()),(X+62*s,y-h)]
    F(c,p+[(x0+1600*s,y)],col,a);D=x0+700*s;c.drawRect(skia.Rect.MakeLTRB(D-150*s,y-150*s,D+150*s,y),pt(col,None,a));c.drawOval(skia.Rect.MakeLTRB(D-104*s,y-252*s,D+104*s,y-90*s),pt(col,None,a))
    for k in(-1,1):c.drawOval(skia.Rect.MakeLTRB(D+k*118*s-58*s,y-192*s,D+k*118*s+58*s,y-90*s),pt(col,None,a))
    c.drawLine(D,y-250*s,D,y-286*s,pt(col,6*s,a))
    for i in range(24):
        X=x0-300+i*82*s;c.drawRect(skia.Rect.MakeXYWH(X,y-56*s,82*s,58*s),pt(col,None,a))
        for k in range(3):c.drawRect(skia.Rect.MakeXYWH(X+k*27*s,y-68*s,15*s,14*s),pt(col,None,a))
        if i%4==0:c.drawRect(skia.Rect.MakeXYWH(X,y-112*s,44*s,112*s),pt(col,None,a))
        if lit and R.random()<.7:xx,yy=X+R.uniform(0,60)*s,y-R.uniform(20,90)*s;glow(c,xx,yy,26*s,0xffa040,.5);c.drawCircle(xx,yy,3.2*s,pt(0xffdf9a))
def chain(c,x0,y0,x1,y1,sag,s,t,n=26):
    def q(u):return x0+(x1-x0)*u,y0+(y1-y0)*u+sag*4*u*(1-u)+5*s*math.sin(t*1.6+u*9)
    for i in range(7):
        X,Y=q((i+.5)/7);R=skia.Rect.MakeXYWH(X-46*s,Y+4*s,92*s,26*s);c.drawRoundRect(R,13*s,13*s,pt(0x5b3820));c.drawRoundRect(R,13*s,13*s,pt(0x140c08,5*s));c.drawLine(X-30*s,Y+12*s,X+30*s,Y+12*s,pt(0xa8713f,4*s))
    for i in range(n):
        X,Y=q((i+.5)/n);X2,Y2=q((i+.6)/n);an=math.degrees(math.atan2(Y2-Y,X2-X));c.save();c.translate(X,Y);c.rotate(an);ww=(x1-x0)/n*.66
        R=skia.Rect.MakeLTRB(-ww,-15*s,ww,15*s) if i%2==0 else skia.Rect.MakeLTRB(-ww,-6*s,ww,6*s);r=15*s if i%2==0 else 6*s
        c.drawRoundRect(R,r,r,pt(0x0c0f16,15*s));c.drawRoundRect(R,r,r,pt(0x7c8798,8.5*s));c.drawRoundRect(R.makeOffset(0,-2*s),r,r,pt(0xd5dde8,2.2*s));c.restore()
def man(c,x,y,s,t,ph=0,pull=1,col=0x120d12,rim=0xff9a3a):
    """silhouette leaning to the right on a rope"""
    a=t*5+ph;c.save();c.translate(x,y);c.scale(s,s);le=14+5*math.sin(a) if pull else 0
    for k in(0,1):q=math.sin(a+k*math.pi)*14 if pull else (-7+14*k);c.drawLine(-4,-34,q-8*pull,0,pt(col,9))
    c.drawLine(-4,-34,le*.9,-70,pt(col,19));c.drawLine(le*.7,-64,le+22,-50 if pull else -40,pt(col,8));c.drawCircle(le*1.15+2,-86,10.5,pt(col));F(c,[(le*1.15-10,-90),(le*1.15+1,-112,le*1.15+14,-90)],col);c.drawLine(le*.9-9,-66,-12,-38,pt(rim,2.4,150));c.restore()
def ox(c,x,y,s,t,ph=0,col=0x17100f,rim=0xff9a3a):
    a=t*4+ph;c.save();c.translate(x,y+2*math.sin(a*2));c.scale(s,s)
    for k,X in enumerate((-58,-40,36,54)):q=math.sin(a+k*1.7)*10;c.drawLine(X,-46,X+q,0,pt(col,12))
    F(c,[(-78,-62),(-82,-112,-40,-110),(10,-104,40,-116),(72,-128,92,-104),(118,-98,128,-76),(132,-58,112,-58),(92,-60,80,-66),(60,-38,0,-38),(-60,-36,-78,-62)],col);L(c,[(96,-108),(100,-134,120,-140)],0xe8dcc0,6);L(c,[(84,-108),(74,-132,88,-144)],0xe8dcc0,6);L(c,[(-80,-96),(-98,-80,-92,-52)],col,5);L(c,[(-70,-108),(-20,-112,38,-117)],rim,2.6,150);c.restore()
def vig(c,a=150):c.drawRect(skia.Rect.MakeWH(W,H),skia.Paint(Shader=skia.GradientShader.MakeRadial(skia.Point(540,900),1250,[0x00000000,0x00000000,a<<24],[0,.55,1])))
def fog(c,y,t,col=0x9fc2d8,a=26,n=7,s=1):
    for i in range(n):
        X=(i*260+t*(14+4*i))%1700-300;c.drawOval(skia.Rect.MakeXYWH(X,y+18*math.sin(i*2),620*s,70*s),skia.Paint(AntiAlias=True,Color=skia.Color((col>>16)&255,(col>>8)&255,col&255,a),MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle,26)))
# ---------------------------------------------------------------- map (simplified, from the real coast)
CITY=[(28.922,40.990),(28.935,40.997),(28.950,41.001),(28.963,41.002),(28.975,41.003),(28.984,41.008),(28.988,41.015),(28.984,41.018),(28.976,41.0175),(28.968,41.020),(28.960,41.0245),(28.953,41.030),(28.946,41.035),(28.941,41.040),(28.938,41.047),(28.934,41.056),(28.926,41.066),(28.915,41.080),(28.80,41.12),(28.80,40.93),(28.90,40.975)]
GAL=[(28.936,41.070),(28.9435,41.055),(28.948,41.047),(28.955,41.041),(28.960,41.0365),(28.966,41.0325),(28.9655,41.0275),(28.970,41.0235),(28.975,41.0212),(28.981,41.0243),(28.988,41.030),(28.993,41.0345),(29.001,41.0395),(29.010,41.042),(29.022,41.047),(29.036,41.056),(29.050,41.075),(29.06,41.12),(28.90,41.12)]
ASIA=[(29.085,41.09),(29.062,41.072),(29.047,41.052),(29.037,41.041),(29.022,41.032),(29.0125,41.0265),(29.006,41.0185),(29.011,41.009),(29.019,41.000),(29.022,40.985),(29.06,40.93),(29.20,40.93),(29.20,41.09)]
ML,MB,MK=28.972,41.024,14200
def mp(lo,la):return (lo-ML)*.755*MK,-(la-MB)*MK
def mpath(P):
    q=[mp(*p) for p in P];n=len(q);p=skia.Path();m=lambda a,b:((a[0]+b[0])/2,(a[1]+b[1])/2);p.moveTo(*m(q[-1],q[0]))
    for i in range(n):p.quadTo(*q[i],*m(q[i],q[(i+1)%n]))
    p.close();return p
MPS=[mpath(CITY),mpath(GAL),mpath(ASIA)]
ROUTE=[(28.9945,41.0325),(28.989,41.0345),(28.981,41.0368),(28.973,41.0352),(28.966,41.0312),(28.9615,41.0295)]
def cr(P,u):
    n=len(P)-1;u=min(max(u,0),.9999)*n;i=int(u);f=u-i;a,b,d,e=P[max(0,i-1)],P[i],P[i+1],P[min(n,i+2)];return tuple(.5*(2*b[k]+(d[k]-a[k])*f+(2*a[k]-5*b[k]+4*d[k]-e[k])*f*f+(3*b[k]-a[k]-3*d[k]+e[k])*f**3) for k in(0,1))
def minis(c,x,y,s,t,k=0,col=0xd8422f):
    c.save();c.translate(x,y+2*math.sin(t*2.4+k));c.scale(s,s);F(c,[(-22,-6),(-14,10,0,10),(16,10,26,-8),(0,-2,-22,-6)],0x6b3f22);c.drawPath(P_([(-22,-6),(-14,10,0,10),(16,10,26,-8),(0,-2,-22,-6)]),pt(0x120b07,4));c.drawLine(1,-4,1,-42,pt(0x120b07,4));F(c,[(-13,-40),(16,-40),(20,-24,14,-10),(0,-6,-12,-10),(-8,-24,-13,-40)],0xf2e3c2);F(c,[(-3,-40),(6,-40),(8,-24,5,-9),(-3,-8),(1,-24,-3,-40)],col);c.restore()
def lab(c,s,lo,la,sz,t0,t,col=0xfff3d6,it=False):
    k=ease((t-t0)/.35)
    if k>0:x,y=mp(lo,la);text(c,s,x,y+14*(1-k),sz,col,7,0x0a1020,int(255*k))
def themap(c,t,zx,zy,z,night=1,chainon=1,routeu=0,hill=0,cityred=0,ships=0,tb=0,names=True,t0=0):
    fill(c,lin(c,0,0,0,H,[0x0b2a44,0x0a1c36]));c.save();c.translate(540,930);m=skia.Matrix();m.setAll(1,0,0,0,1,0,0,.00016,1);c.concat(m);c.scale(z,z);x,y=mp(zx,zy);c.translate(-x,-y)
    R=random.Random(5)
    for i in range(170):X=R.uniform(-1500,1500);Y=R.uniform(-1500,1300);a=6*math.sin(t*1.4+i);L(c,[(X+a,Y),(X+a+13,Y-7,X+a+26,Y),(X+a+39,Y-7,X+a+52,Y)],0x5f9dbd,2.6,70)
    for p in MPS:
        for wd,a in((70,26),(44,34),(20,52)):c.drawPath(p,pt(0x57b0c4,wd,a))
    for i,p in enumerate(MPS):
        c.save();c.translate(9,16);c.drawPath(p,pt(0x020713,None,150));c.restore();c.drawPath(p,pt((0xcdb486,0x8f9c62,0xa59766)[i]))
        c.save();c.clipPath(p,skia.ClipOp.kIntersect,True);R=random.Random(20+i);bx=p.getBounds()
        for k in range(330):
            X=R.uniform(max(-560,bx.left()),min(760,bx.right()));Y=R.uniform(max(-760,bx.top()),min(560,bx.bottom()))
            if i==0 and X>mp(28.925,0)[0]:
                sz=R.uniform(9,17);c.drawRect(skia.Rect.MakeXYWH(X,Y,sz,sz*.8),pt((0xb98f5e,0xa9774c,0xd9c49b)[k%3]));F(c,[(X-2,Y),(X+sz/2,Y-sz*.6),(X+sz+2,Y)],0x9c4a34)
            elif i or k%3==0:r=R.uniform(6,14);c.drawCircle(X+3,Y+4,r,pt(0x1e2a14,None,70));c.drawCircle(X,Y,r,pt((0x5f7a3c,0x6f8a46,0x52703a)[k%3]))
        if i==1:
            X,Y=mp(28.980,41.0368)
            for q in range(6):c.drawOval(skia.Rect.MakeLTRB(X-(230-34*q),Y-(118-18*q)-q*9,X+(230-34*q),Y+(104-16*q)-q*9),pt(0xe7d79a,None,20))
            if hill:glow(c,X,Y-20,300,0xffc04a,.55*hill*(.8+.2*math.sin(t*6)))
        if i==0 and cityred:
            q=pt(0xb3261e,None,int(150*cityred));c.drawPath(p,q)
        c.restore();c.drawPath(p,pt(0x2a1d12,6));c.drawPath(p,pt(0xf0dfae,2,120))
    # land walls + sea wall
    for (lo0,la0),(lo1,la1) in(((28.9225,40.991),(28.9405,41.0395)),):
        x0,y0=mp(lo0,la0);x1,y1=mp(lo1,la1)
        c.drawLine(x0,y0,x1,y1,pt(0x2a1d12,19));c.drawLine(x0,y0,x1,y1,pt(0xf1e6cb,11))
        for i in range(15):X,Y=x0+(x1-x0)*i/14,y0+(y1-y0)*i/14;c.drawRect(skia.Rect.MakeXYWH(X-9,Y-11,18,20),pt(0x2a1d12));c.drawRect(skia.Rect.MakeXYWH(X-6,Y-8,12,14),pt(0xfff6df))
    X,Y=mp(28.9800,41.0085);c.drawOval(skia.Rect.MakeLTRB(X-25,Y-31,X+25,Y+12),pt(0x2a1d12));c.drawOval(skia.Rect.MakeLTRB(X-20,Y-27,X+20,Y+8),pt(0xe9d9b4));c.drawRect(skia.Rect.MakeLTRB(X-29,Y-6,X+29,Y+15),pt(0x2a1d12));c.drawRect(skia.Rect.MakeLTRB(X-25,Y-3,X+25,Y+11),pt(0xd8b98a))
    if chainon:
        a,b=mp(28.9788,41.0178),mp(28.9762,41.0213);n=9;gl=.5+.5*math.sin(t*5)
        glow(c,(a[0]+b[0])/2,(a[1]+b[1])/2,80,0xff4b3a,.45*chainon*gl)
        for i in range(n):
            u=(i+.5)/n;X,Y=a[0]+(b[0]-a[0])*u,a[1]+(b[1]-a[1])*u;c.drawOval(skia.Rect.MakeLTRB(X-5.5,Y-5,X+5.5,Y+5),pt(0x0c0f16,7));c.drawOval(skia.Rect.MakeLTRB(X-5.5,Y-5,X+5.5,Y+5),pt(0xe6edf6,3))
        for X,Y in(a,b):c.drawRect(skia.Rect.MakeLTRB(X-9,Y-12,X+9,Y+8),pt(0x2a1d12));c.drawRect(skia.Rect.MakeLTRB(X-6,Y-9,X+6,Y+5),pt(0xfff6df))
    if routeu>0:
        n=max(2,int(44*routeu));q=[mp(*cr(ROUTE,i/44)) for i in range(n+1)]
        for wd,cc,a in((18,0x0a1020,190),(9,0xffc94a,255)):
            for i in range(0,len(q)-1):
                if i%3<2:c.drawLine(*q[i],*q[i+1],pt(cc,wd,a))
        X,Y=q[-1];glow(c,X,Y,70,0xffc94a,.8)
        for k in range(6):
            u=(t*.28+k/6)%1
            if u<routeu:X,Y=mp(*cr(ROUTE,u));minis(c,X,Y-8,.62,t,k)
    for k in range(7):
        q=ships*ease((t-tb)/1.0);lo=29.0035+.0045*(k%3)-.018*q*(1 if k<3 else .25);la=41.0295-.0052*(k//3)-.009*q*(1 if k<3 else .2)+.0016*(k%2);X,Y=mp(lo,la);minis(c,X,Y,.8,t,k)
    if names:lab(c,'CONSTANTINOPLE',28.9600,41.0125,40,t0+.2,t);lab(c,'GOLDEN HORN',28.9535,41.0450,30,t0+.5,t,0xa9e4f5)
    c.restore()
# ---------------------------------------------------------------- the hill shot (one long camera move)
def hy(x):
    if x<0:return 1180
    u=min(1,x/2300);y=1180-760*(u*u*(3-2*u))
    return y if x<2300 else 420+700*ease((x-2300)/2000)
def slope(x):return math.degrees(math.atan2(hy(x+30)-hy(x-30),60))
def hillshot(c,t):
    a=S[4]-.1;b=S[7]-.1;t5,t6=S[5]-.1,S[6]-.1
    sx=lambda T:(-420 if T<t5 else -420+1120*ease((T-t5)/(t6-t5)) if T<t6 else 700+1640*ease((T-t6)/(b-t6-.35)))  # first ship
    ship=sx(t);u=ease((t-t5)/1.2);cx=(520+40*(t-a))*(1-u)+(ship+170)*u;cy=(hy(520)-120)*(1-u)+(hy(max(ship,0)+120)-190)*u;z=1.18*(1-u)+.94*u;k=ease((t-t6-.5)/1.6);z+=(.80-.94)*k
    fill(c,lin(c,0,0,0,H,[0x050a1d,0x12305a,0x3f6f8f],[0,.55,1]));stars(c,80,1000,t);mx=760-170*k;my=560-10*k;moon(c,mx,my,120+90*k)
    c.save();c.translate(-(cx)*.10,0);c.restore()
    for d,col,base in((.18,0x1b3c60,1180),(.34,0x12294a,1330)):
        R=random.Random(int(d*100));p=[(-400,2300)]
        for i in range(16):X=i*190-400-cx*d*.35;p.append((X,base-R.uniform(60,230)-(cy-900)*-.05,X+95,base-R.uniform(40,150)))
        F(c,p+[(2600,2300)],col)
    fog(c,1120,t,0x8fb6d4,30)
    c.save();c.translate(540,1010);c.scale(z,z);c.translate(-cx,-cy)
    # sea at the left
    water(c,1185,t,0x1a4562,0x0a1b33,mx=-500,bot=2000,x0=-1700,x1=120,n=70)
    for i in range(3):galley(c,-760-i*430+30*math.sin(t+i),1196+i*26,.82,t,1,0,True,True,i)
    g=[(-60,1190)]+[(x,hy(x)+34) for x in range(-20,4700,40)];hp=P_([g[0]]+g[1:]+[(4700,3200),(-900,3200),(-620,1560,-60,1190)]);c.drawPath(hp,skia.Paint(AntiAlias=True,Shader=lin(c,0,400,0,1700,[0x3a4a35,0x1c2a26,0x0a1216])))
    L(c,g,0x9fc0cf,5,150);R=random.Random(4)
    for i in range(170):
        X=R.uniform(0,4600);Y=hy(X)+60+R.random()**1.5*700;c.drawLine(X,Y,X+R.uniform(-6,8),Y-R.uniform(14,34),pt(0x5d7350 if i%3 else 0x2c3b2c,4,150))
    for i in range(26):
        X=R.uniform(150,4500);Y=hy(X)+190+R.random()*420;s=R.uniform(.7,1.3);c.drawLine(X,Y,X,Y-40*s,pt(0x0b110f,10*s));F(c,[(X-46*s,Y-30*s),(X-20*s,Y-150*s,X,Y-200*s),(X+20*s,Y-150*s,X+46*s,Y-30*s)],0x0f1d1a)
    # road of logs, laid one after the other
    laid=(.18+.82*ease((t-a)/2.6)) if t<t5 else 1;grease=ease((t-wt(4,'grease'))/.9)
    for x in range(40,4400,46):
        if x>150+laid*1100 and t<t5:break
        y=hy(x);an=slope(x);dr=0
        if t<t5:dr=-120*(1-ease((laid*1100+150-x)/90))
        c.save();c.translate(x,y+dr);c.rotate(an);c.drawRoundRect(skia.Rect.MakeLTRB(-20,-2,20,38),17,17,pt(0x140b06));c.drawRoundRect(skia.Rect.MakeLTRB(-16,2,16,34),14,14,pt(0x8a5a34));c.drawCircle(0,18,9,pt(0xb98352));c.drawCircle(0,18,4,pt(0x6d4324))
        if grease>0:c.drawLine(-11,5,11,5,pt(0xffe49a,5,int(230*grease*(.6+.4*math.sin(t*5+x)))))
        c.restore()
    for i,x in enumerate(range(120,4400,290)):torch(c,x,hy(x)-2,1.0,t,i)
    if t<t5+.3:
        for i in range(5):X=230+i*205;man(c,X,hy(X)-1,1.5,t*.8,i*1.9,1 if i%2 else 0)
        for i in(1,3):
            X=300+i*205;Y=hy(X)-74;F(c,[(X-20,Y),(X+20,Y),(X+15,Y+38),(X-15,Y+38)],0x5d3a20)
            if grease>0:L(c,[(X+10,Y+20),(X+30,Y+30,X+34,hy(X+34)-4)],0xffd977,9)
    def convoy(x,sail,i):
        if x>-380:
            y=hy(max(x,-20));an=slope(x) if x>40 else slope(60)*ease((x+380)/420);Y=y-46 if x>40 else 1196-(1196-(hy(40)-46))*ease((x+380)/420)
            f=x+300;hx,hyy=x+300*math.cos(math.radians(an)),Y+300*math.sin(math.radians(an))-70
            far=x+1010
            L(c,[(hx,hyy),((hx+far)/2,min(hyy,hy(far)-60)+26,far,hy(far)-70)],0x1a120e,9);L(c,[(hx,hyy),((hx+far)/2,min(hyy,hy(far)-60)+26,far,hy(far)-70)],0xc9a46c,3.5)
            galley(c,x,Y,1.0,t,sail,an,False,True,i,cradle=x>20)
            for k in range(3):X=x+760+k*190;c.save();c.translate(X,hy(X));c.rotate(slope(X)*.8);ox(c,0,0,1.12,t,k);c.restore()
            for k in range(6):X=x+380+k*62;man(c,X,hy(X)-1,1.28,t,k*1.3)
            for k in range(4):X=x-330-k*56;(man(c,X,hy(X)-1,1.25,t,k*2.1) if X>30 else None)
    op=ease((t-wt(6,'Sails'))/.8)
    if t>t5-.05:
        for i in(3,2,1):convoy(ship-i*1480,op,i)
        convoy(ship,op,0)
    c.restore();vig(c,170)
def scene(c,t):
    E.TF=TFB
    if t<S[1]-.08:
        fill(c,lin(c,0,0,0,1000,[0x050a1d,0x12305a,0x4a7f9c],[0,.6,1]));stars(c,90,800,t);z=1+.10*ease(t/5);c.save();c.translate(540,1080);c.scale(z,z);c.translate(-540,-1080);moon(c,740,470,104)
        F(c,[(-300,1010),(-100,900,140,930),(330,880,560,950),(800,900,1000,930),(1200,900,1400,1010)],0x17385a);skyline(c,1012,0x0d2140,255,.62,40);water(c,1005,t,0x2c6280,0x07142a,mx=740);fog(c,985,t)
        q=ease(t/2.6);hit=t>2.2;sh=5*math.sin(t*40)*max(0,1-abs(t-2.35)*3)
        for i,(x,yy,s) in enumerate(((250,1100,.34),(830,1096,.32))):galley(c,x,yy-14,s,t,1,0,True,True,i,flip=i==1,hull=0x54402f,sc=(0x3f6ea8,0xe8e2d0))
        chain(c,150,1150+sh,930,1150+sh,70,1.6,t,22);tower(c,80,1330,230,560,[0x5f6a80,0x232b40]);tower(c,1000,1330,230,560,[0x46526a,0x161d30])
        for X in(80,1000):torch(c,X,775,1.3,t,X,50)
        galley(c,500+10*q,2130-640*ease(t/2.35)+sh,1.05,t,1,2*math.sin(t*1.4),True,True,5);fog(c,1330,t,0x9fc2d8,20);c.restore()
        k=pop((t-wt(0,'how'))/.35)
        if k>0:c.save();c.translate(540,430);c.scale(k,k);glow(c,0,-60,330,0xffb040,.5);text(c,'?',0,90,400,0xffd060,26,0x0a1020);c.restore()
        vig(c)
    elif t<S[4]-.1:
        u=t-S[1];z2=ease((t-S[2]+.2)/.9);h=ease((t-S[3]+.1)/.8);zx=28.966+.014*z2-.002*h;zy=41.020+.001*z2+.011*h;z=.94+.62*z2+.1*h+.02*u
        themap(c,t,zx,zy,z,chainon=1,hill=h,routeu=0,ships=1 if S[2]<t else 0,tb=wt(2,'ships')-.5,t0=S[1],names=z2<.9)
        if S[2]+.0<t<S[3]-.05:
            k=pop((t-wt(2,"can't"))/.3)
            if k>0:c.save();c.translate(600,985);c.scale(k,k);g=pt(0x0a1020,44);c.drawLine(-62,-62,62,62,g);c.drawLine(62,-62,-62,62,g);g=pt(0xff4b3a,26);c.drawLine(-62,-62,62,62,g);c.drawLine(62,-62,-62,62,g);c.restore()
        tag(c,'1453',wt(1,'1453')-.05,t,540,330) if t<S[2]-.1 else None;vig(c)
    elif t<S[7]-.1:hillshot(c,t)
    elif t<S[9]-.1:                                   # dawn, from the city wall
        u=t-S[7];z=1+.05*ease(u/3)+.30*ease((t-S[8]+.1)/.7);fill(c,lin(c,0,0,0,1000,[0x35305f,0xc8607a,0xffc27a],[0,.6,1]));c.save();c.translate(540,1010);c.scale(z,z);c.translate(-540,-1010)
        glow(c,330,905,620,0xffb060,.8);c.drawCircle(330,905,82,pt(0xfff1c9))
        for i in range(5):c.drawOval(skia.Rect.MakeXYWH(-100+i*270+u*6,420+70*(i%3),330,26),pt(0xffd9b0,None,90))
        F(c,[(-300,1010),(-60,830,230,800),(520,690,760,760),(980,800,1400,900),(1400,1010)],0x6a4a63);L(c,[(1180,860),(900,770,690,745),(520,752,470,1002)],0xffd88a,9,210)
        for i in range(9):X,Y=cr([(1180,856),(900,772),(690,742),(540,770),(480,900),(470,1000)],i/9+.03*((t*1.2)%1));galley(c,X,Y,.085,t,1,0,False,False,i,flip=True)
        fog(c,975,t,0xffe0c0,40);water(c,1005,t,0xd98a78,0x3a3560,mx=330,mc=0xffe9bd)
        R=random.Random(6);fl=sorted([(R.uniform(-40,1120),1030+ (i/30)**1.5*265,i) for i in range(30)],key=lambda q:q[1])
        for X,Y,i in fl:s=.15+.26*((Y-1030)/265);galley(c,X+10*math.sin(t+i),Y,s,t,1,1.5*math.sin(t*1.5+i),True,False,i,flip=i%3==0)
        c.restore();dn=420*ease((t-S[8]+.1)/.7);c.save();c.translate(0,dn)
        c.drawRect(skia.Rect.MakeLTRB(0,1395,W,2100),skia.Paint(Shader=lin(c,0,1395,0,1900,[0x3a2c42,0x140f1f])))
        for i in range(5):X=-30+i*245;c.drawRect(skia.Rect.MakeLTRB(X,1290,X+140,1400),pt(0x3a2c42));c.drawLine(X,1292,X+140,1292,pt(0xffc690,6,210))
        for i in range(40):r=random.Random(i);X=r.uniform(0,1080);Y=1420+r.uniform(0,480);c.drawLine(X,Y,X+r.uniform(30,90),Y,pt(0x0a0712,4,110))
        for i,X in enumerate((205,455,700,945)):
            Y=1405+3*math.sin(t*2+i);col=0x1a1426;c.drawLine(X+58,Y+20,X+58,Y-330,pt(col,10));F(c,[(X+46,Y-326),(X+58,Y-376),(X+70,Y-326)],0xcfc4d6);F(c,[(X-66,Y+10),(X-70,Y-120,X,Y-126),(X+70,Y-120,X+66,Y+10)],0x5a2334 if i%2 else 0x2c3658);c.drawCircle(X,Y-160,38,pt(0xc59a78));F(c,[(X-44,Y-150),(X-48,Y-214,X,Y-226),(X+48,Y-214,X+44,Y-150)],0x8f97a8);L(c,[(X-40,Y-168),(X-38,Y-206,X-6,Y-220)],0xffd9a0,6);c.drawPath(P_([(X-44,Y-150),(X-48,Y-214,X,Y-226),(X+48,Y-214,X+44,Y-150)]),pt(col,6))
        c.restore();tag(c,'APRIL 22, 1453',wt(7,'April')-.05,t,540,330) if t<S[8]-.1 else None
        k=pop((t-S[8])/.3)
        if k>0:c.save();c.translate(540,400);c.scale(k,k);text(c,'70 SHIPS',0,0,170,0xffd060,24,0x1a1030);c.restore()
        vig(c,120)
    else:
        u=t-S[9];r=ease((t-S[9]-.3)/1.3);l=t>S[10]-.15;ru=ease((t-wt(10,'around')+.55)/1.5) if l else 0;k=ease((t-S[10]+.2)/.8);themap(c,t,28.962+.016*k,41.019+.0085*k,1.0+.58*k,chainon=1,routeu=ru,cityred=r,hill=0,t0=S[9]-1,names=k<.6);tag(c,'MAY 29, 1453',S[9]+.05,t,540,330) if t<S[10]-.15 else None;vig(c)
TFB=skia.Typeface.MakeFromFile('../../dusk/NB.ttf')
cues=[[S[1]-.3,'whoosh',.05],[S[4]-.3,'whoosh',.05],[S[7]-.3,'whoosh',.05],[S[9]-.3,'whoosh',.05],[2.15,'clank',.16],[wt(0,'how'),'boom',.13],[S[1]+.1,'boom',.12],[wt(2,"can't"),'clank',.12],[S[3]-.05,'riser',.05],[S[7]+.1,'boom',.14],[S[8]-.05,'boom',.2],[S[9]+.1,'bell',.08],[wt(10,'around')-.4,'riser',.05],[END[10]+.1,'boom',.16],[0,'sea',.03],[3,'sea',.02],[S[7],'sea',.03]]
cues+=[[S[4]+.1+i*.19,'wood',.09] for i in range(14)]+[[S[5]+.2+i*.62,'heave',.07] for i in range(9)]+[[S[5]+i*.31,'step',.08] for i in range(18)]+[[wt(6,'Sails')+.05,'whoosh',.09]]
tunes=[[0,S[4]-.15,'epic'],[S[4]-.1,S[7]-.15,'epic2'],[S[7]-.1,TEND-.3,'epic']]
run(scene,cues,tunes,[1.0,3.2,S[1]+1.6,wt(2,"can't")+.5,S[3]+1.1,S[4]+2.2,S[5]+1.4,S[6]+.9,wt(6,'dry')+.2,S[7]+1.6,S[8]+1.0,S[9]+1.5,S[10]+1.9,TEND-.3])
