"""Country cartoons: drawing engine (2 Jan 2027). A film folder holds film.py (from engine import *; def scene(c,t); run(scene,cues,tunes)), sound.py, meta.json (gaps, colors, end), v.zip (voices 0.mp3.. + w.json)."""
import re,json,math,sys,subprocess,random
import numpy as np,skia
from shapely.geometry import shape,box
from shapely.ops import unary_union
W,H,FPS=1080,1920,30
w=json.load(open('v/w.json'));META=json.load(open('meta.json'));N_=len(w);GAP=META['gaps'];S=[];t=.05
for i in range(N_):
    S.append(t);e=w[i][2][-1];t+=e[0]+e[1]+GAP[i]
TEND=t;END=[S[i]+w[i][2][-1][0]+w[i][2][-1][1] for i in range(N_)]
def wt(i,s):
    for a,d,q in w[i][2]:
        if s.lower() in q.lower():return S[i]+a
    raise KeyError(s)
K=.9
def country(name,b=None,r=.2,small=.25,simp=.05):
    gs=[shape(f['geometry']).buffer(0) for f in json.load(open('../../data/hb_world_2010.geojson'))['features'] if f['properties'].get('NAME')==name];g=unary_union(gs)
    if b:g=g.intersection(box(*b))
    g=g.simplify(simp).buffer(r).buffer(-2*r).buffer(r);return [p for p in (g.geoms if hasattr(g,'geoms') else [g]) if p.geom_type=='Polygon' and p.area>small]
INK=0xFF23233B
def path(ps):
    p=skia.Path()
    for q in ps:
        for c in [q.exterior]:
            for i,(x,y) in enumerate(c.coords):(p.moveTo if i==0 else p.lineTo)(x*K,-y)
            p.close()
    return p
def pt(c,st=None,a=255):
    p=skia.Paint(AntiAlias=True,Color=skia.Color((c>>16)&255,(c>>8)&255,c&255,a))
    if st:p.setStyle(skia.Paint.kStroke_Style);p.setStrokeWidth(st);p.setStrokeCap(skia.Paint.kRound_Cap);p.setStrokeJoin(skia.Paint.kRound_Join)
    return p
def ease(x):x=min(1,max(0,x));return x*x*(3-2*x)
def pop(x):
    if x<=0:return 0
    if x>=1:return 1
    return 1+2.7*(x-1)**3+1.7*(x-1)**2
def blob(c,p,col,sc,dark,lw=7,sh=10):
    """p in world units, canvas already scaled by sc"""
    c.save();c.translate(sh*.5/sc,sh/sc);c.drawPath(p,pt(0x12304a,None,70));c.restore()
    c.drawPath(p,pt(col));c.save();c.clipPath(p,skia.ClipOp.kIntersect,True);c.translate(-9/sc,-11/sc);q=pt(dark,26/sc,120);c.drawPath(p,q);c.restore()
    c.drawPath(p,pt(INK,lw/sc))
def face(c,x,y,u,t,eye='open',mouth='smile',brow=0,look=(0,0),tear=0,cheek=True,seed=0):
    bl=(t*1.0+seed*1.7)%2.9;op=1 if bl>.13 else abs(bl-.065)/.065
    for s in(-1,1):
        ex=x+s*u*1.25
        if eye=='open':
            c.save();c.translate(ex,y);c.scale(1,max(.08,op));c.drawOval(skia.Rect.MakeLTRB(-u,-u*1.2,u,u*1.2),pt(0xffffff));c.drawOval(skia.Rect.MakeLTRB(-u,-u*1.2,u,u*1.2),pt(INK,u*.16))
            lx,ly=look[0]*u*.38,look[1]*u*.45;c.drawCircle(lx,ly,u*.56,pt(INK));c.drawCircle(lx-u*.18,ly-u*.22,u*.2,pt(0xffffff));c.drawCircle(lx+u*.2,ly+u*.2,u*.1,pt(0xffffff));c.restore()
        elif eye=='happy':
            p=skia.Path();p.moveTo(ex-u*.8,y+u*.3);p.quadTo(ex,y-u*1.1,ex+u*.8,y+u*.3);c.drawPath(p,pt(INK,u*.3))
        elif eye=='smug':
            c.save();c.clipRect(skia.Rect.MakeLTRB(ex-u*1.2,y-u*.25,ex+u*1.2,y+u*1.4));c.drawOval(skia.Rect.MakeLTRB(ex-u,y-u*1.2,ex+u,y+u*1.2),pt(0xffffff));c.drawOval(skia.Rect.MakeLTRB(ex-u,y-u*1.2,ex+u,y+u*1.2),pt(INK,u*.16));c.drawCircle(ex+look[0]*u*.38,y+u*.3,u*.5,pt(INK));c.restore();c.drawLine(ex-u*1.05,y-u*.25,ex+u*1.05,y-u*.25,pt(INK,u*.24))
        if brow is not None and eye!='happy':
            by=y-u*1.75;c.drawLine(ex-s*u*.75,by+brow*u*.5,ex+s*u*.75,by-brow*u*.5,pt(INK,u*.32))
        if cheek:c.drawOval(skia.Rect.MakeXYWH(x+s*u*2.45-u*.55,y+u*1.05,u*1.1,u*.66),pt(0xff6f61,None,120))
        if tear:
            for k in range(2):
                q=((t*1.25+k*.5+s*.13)%1);yy=y+u*1.1+q*u*3.6;r=u*.34*(1-q*.35);p=skia.Path();p.moveTo(ex+s*u*.35,yy-r*2);p.quadTo(ex+s*u*.35+r*1.3,yy,ex+s*u*.35,yy+r);p.quadTo(ex+s*u*.35-r*1.3,yy,ex+s*u*.35,yy-r*2);c.drawPath(p,pt(0x58c7f3,None,int(255*(1-q)**.5)));c.drawPath(p,pt(0x1d7fb0,u*.08,int(255*(1-q)**.5)))
    my=y+u*2.0;p=skia.Path()
    if mouth=='smile':p.moveTo(x-u*.8,my-u*.1);p.quadTo(x,my+u*.85,x+u*.8,my-u*.1);c.drawPath(p,pt(INK,u*.28))
    elif mouth=='small':p.moveTo(x-u*.4,my);p.quadTo(x,my+u*.35,x+u*.4,my);c.drawPath(p,pt(INK,u*.28))
    elif mouth=='sad':
        j=math.sin(t*26)*u*.07;p.moveTo(x-u*.75,my+u*.45+j);p.quadTo(x,my-u*.5-j,x+u*.75,my+u*.45+j);c.drawPath(p,pt(INK,u*.28))
    elif mouth=='smirk':p.moveTo(x-u*.7,my+u*.15);p.quadTo(x+u*.2,my+u*.5,x+u*.9,my-u*.35);c.drawPath(p,pt(INK,u*.28))
    else: # open amount
        a=mouth;p.moveTo(x-u*.95,my-u*.3);p.quadTo(x,my-u*.05,x+u*.95,my-u*.3);p.cubicTo(x+u*.9,my+u*(.4+1.3*a),x-u*.9,my+u*(.4+1.3*a),x-u*.95,my-u*.3);c.drawPath(p,pt(0x7c1f33));c.save();c.clipPath(p,skia.ClipOp.kIntersect,True);c.drawCircle(x,my+u*(.75+.7*a),u*.6,pt(0xff7c86));c.restore();c.drawPath(p,pt(INK,u*.2))
def talk(i,t,base):
    for a,d,_ in w[i][2]:
        if S[i]+a-.02<t<S[i]+a+d+.03:return .25+.6*abs(math.sin(t*19))
    return base
def arm(c,x0,y0,x1,y1,b,col,wd=24):
    p=skia.Path();p.moveTo(x0,y0);mx,my=(x0+x1)/2,(y0+y1)/2;L=math.hypot(x1-x0,y1-y0)+1;p.quadTo(mx-(y1-y0)/L*b,my+(x1-x0)/L*b,x1,y1);c.drawPath(p,pt(INK,wd+13));c.drawPath(p,pt(col,wd));c.drawCircle(x1,y1,wd*.85,pt(col));c.drawCircle(x1,y1,wd*.85,pt(INK,7))
TF=skia.Typeface.MakeFromFile('../../dusk/NB.ttf')
def text(c,s,x,y,sz,col=0xffffff,st=14,stc=0x1b2340,a=255,left=False):
    f=skia.Font(TF,sz);f.setEdging(skia.Font.Edging.kAntiAlias);L=f.measureText(s);x0=x if left else x-L/2
    b=skia.TextBlob.MakeFromString(s,f)
    if st:c.drawTextBlob(b,x0,y,pt(stc,st,a))
    c.drawTextBlob(b,x0,y,pt(col,None,a));return L
def tag(c,s,t0,t,x=540,y=300):
    k=pop((t-t0)/.3)
    if k<=0:return
    f=skia.Font(TF,76);L=f.measureText(s);c.save();c.translate(x,y);c.scale(k,k);c.rotate(-3);R=skia.Rect.MakeLTRB(-L/2-44,-62,L/2+44,54);c.save();c.translate(6,10);c.drawRoundRect(R,26,26,pt(0x12304a,None,90));c.restore();c.drawRoundRect(R,26,26,pt(0xfff4d8));c.drawRoundRect(R,26,26,pt(INK,8));text(c,s,0,24,76,INK,0);c.restore()
def sea(c,t):
    g=skia.GradientShader.MakeLinear([skia.Point(0,0),skia.Point(0,H)],[0xFF3fb7c9,0xFF1f84a8]);c.drawPaint(skia.Paint(Shader=g))
    r=random.Random(4)
    for i in range(60):
        x=r.uniform(-60,W+60);y=r.uniform(0,H);a=10+5*math.sin(t*2+i);x+=14*math.sin(t*.9+i);p=skia.Path();p.moveTo(x,y);p.quadTo(x+17,y-a,x+34,y);p.quadTo(x+51,y-a,x+68,y);c.drawPath(p,pt(0xc9f3f5,6,110))
def puff(c,x,y,q):
    if 0<q<1:
        for j in range(6):
            A=j*1.05+x;R=70*ease(q*1.6);r=34*(1-q);c.drawCircle(x+math.cos(A)*R,y+math.sin(A)*R,r,pt(0xffffff));c.drawCircle(x+math.cos(A)*R,y+math.sin(A)*R,r,pt(INK,5))
def groups():
    O=[]
    for i,l in enumerate(w):
        toks=re.sub(r'\b([Ii]n) (\d{4})','\\1\u00a0\\2',l[1]).split(' ');ws=l[2];g=[];n=0
        if len(toks)!=len(ws):print('tokens differ',i,toks,[x[2] for x in ws])
        for k,x in enumerate(ws):
            s=toks[k] if len(toks)==len(ws) else x[2];g.append((S[i]+x[0],s))
            if len(g)==3 or s[-1] in '.,!' or sum(len(a[1]) for a in g)>13:O.append(g);g=[]
        if g:O.append(g)
    return O
GR=groups()
def caps(c,t):
    for j,g in enumerate(GR):
        e=GR[j+1][0][0] if j+1<len(GR) else END[-1]+.3;li=[i for i in range(N_) if S[i]<=g[0][0]+.001][-1];e=min(e,END[li]+.28)
        if g[0][0]-.03<=t<e:
            f=skia.Font(TF,92);sp=26;L=[f.measureText(a[1]) for a in g];tot=sum(L)+sp*(len(g)-1);k=.9+.1*ease((t-g[0][0])/.1);c.save();c.translate(540,1450);s=min(1,960/tot)*k;c.scale(s,s);x=-tot/2
            col={k:int(v,16) for k,v in META['colors'].items()}.get(w[li][0])
            for i,(a,b) in enumerate(g):
                on=a-.02<=t<(g[i+1][0]-.02 if i+1<len(g) else 99);text(c,b,x,0,92,col or (0xffd34d if on else 0xffffff),22,0x1b2340,left=True);x+=L[i]+sp
            c.restore();break
def grain():
    r=np.random.default_rng(3);n=r.normal(0,1,(H//2,W//2)).astype(np.float32);import cv2;return cv2.resize(cv2.GaussianBlur(n,(0,0),.8),(W,H))[...,None]*7
GN=grain()
def paint(c,c0,c1,y1=H):c.drawPaint(skia.Paint(Shader=skia.GradientShader.MakeLinear([skia.Point(0,0),skia.Point(0,y1)],[0xFF000000|c0,0xFF000000|c1])))
def poly(c,pts,col,lw=8,close=True):
    p=skia.Path();p.moveTo(*pts[0])
    for q in pts[1:]:
        (p.lineTo if len(q)==2 else p.quadTo if len(q)==4 else p.cubicTo)(*q)
    if close:p.close()
    if col is not None:c.drawPath(p,pt(col))
    if lw:c.drawPath(p,pt(INK,lw))
    return p
def nexttext(c,t):
    k=pop((t-END[-1]-.15)/.3)
    if k>0:c.save();c.translate(540,1600);c.scale(k,k);text(c,META.get('end','Which country is next?'),0,0,70,0xffd34d,16);c.restore()
def frame(scene,t):
    s=skia.Surface(W,H);c=s.getCanvas();c.save();scene(c,t);c.restore();caps(c,t);nexttext(c,t);a=s.toarray(colorType=skia.kRGBA_8888_ColorType)[...,:3].astype(np.float32);return np.clip(a+GN,0,255).astype(np.uint8)
def run(scene,cues,tunes,stills):
    """cues: [[seconds, kind, gain]], tunes: [[from, to, 'fun'|'sad'|'march']] for ../sound2.py; stills: seconds to look at"""
    json.dump(dict(S=S,END=END,T=TEND,cues=cues,tunes=tunes),open('plan.json','w'));N=int(TEND*FPS)
    if sys.argv[1]=='still':
        import cv2
        I=[cv2.resize(frame(scene,t),(405,720),interpolation=cv2.INTER_AREA) for t in stills];I+=[I[-1]*0]*(-len(I)%4);cv2.imwrite('st.jpg',cv2.cvtColor(np.vstack([np.hstack(I[i:i+4]) for i in range(0,len(I),4)]),cv2.COLOR_RGB2BGR));print(round(TEND,2),[round(x,2) for x in S])
    else:
        a,b=int(sys.argv[2]),min(int(sys.argv[3]),N);p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-c:v','libx264','-crf','15','-preset','fast','-pix_fmt','yuv420p',sys.argv[1]],stdin=subprocess.PIPE)
        for n in range(a,b):p.stdin.write(frame(scene,n/FPS).tobytes())
        p.stdin.close();p.wait();print('frames',b-a,'of',N)
