"""Empire War LIVE (owner, 28 Dec 2026: "hn sai hai ab isko live kar do"): twelve empires fight for the map, one survives. Every war is a real simulation: nobody
knows the winner before. python war.py make <number> <out-folder> -> war-<number>.ts (about 4-5 minutes, 1080p30)   python war.py voices <folder>
Needs war.so (gcc -O3 -shared -fPIC war.c), topo.png + marble.jpg (NASA, npm three-globe), Barlow-600/700/800.ttf (npm @fontsource/barlow-condensed, OFL)."""
import sys,os,json,math,subprocess,time,tempfile,ctypes as C,numpy as np,cv2
from PIL import Image,ImageDraw,ImageFont
import cairocffi as cairo
import quiz
HERE=quiz.HERE;cv2.setNumThreads(1);mix=lambda a,b,t:a+(b-a)*t
MW,MH=1500,1080;GW,GH=750,540;LON0,LON1=-13.,76.;K=math.cos(math.radians(40));PPD=MW/((LON1-LON0)*K);CY=40.0
X=lambda lon:(lon-LON0)*K*PPD;Y=lambda lat:MH/2-(lat-CY)*PPD
E=[('rome','ROME',12.5,41.9,(206,48,48)),('carthage','CARTHAGE',10.2,36.2,(150,88,214)),('ottoman','OTTOMANS',33.0,39.6,(20,150,92)),('mongol','MONGOLS',68,48.5,(234,98,26)),('persia','PERSIA',53,32.5,(24,160,190)),('egypt','EGYPT',31.0,27.5,(240,206,96)),
('byzantine','BYZANTIUM',22.8,40.9,(196,60,150)),('frank','FRANKS',2.4,47.6,(56,104,226)),('viking','VIKINGS',14.5,59.6,(150,196,226)),('caliphate','CALIPHATE',42,24.5,(120,140,60)),('poland','POLAND',21.5,51.8,(244,120,130)),('russia','RUSSIA',40,56.5,(86,120,150))]
lib=C.CDLL(os.path.join(HERE,'war.so'));lib.seed.argtypes=[C.c_uint64];P=lambda a:a.ctypes.data_as(C.c_void_p)
def poly(fs,w,h):
    m=np.zeros((h,w),np.uint8);s=w/MW
    for f in fs:
        for rr in quiz.polys(f.get('geometry')):cv2.fillPoly(m,[np.round(np.c_[X(r[:,0]),Y(r[:,1])]*s*16).astype(np.int32) for r in rr],255,cv2.LINE_AA,4)
    return m
LAND=poly(quiz.feats(2010),MW,MH);LG=poly(quiz.feats(2010),GW,GH)>110
yy,xx=np.mgrid[0:MH,0:MW].astype(np.float32);lon=xx/(K*PPD)+LON0;lat=CY-(yy-MH/2)/PPD
topo=cv2.imread(os.path.join(HERE,'topo.png'),0).astype(np.float32)/255
HL=cv2.remap(cv2.GaussianBlur(topo,(0,0),.8),((lon+180)/360*2048).astype(np.float32),((90-lat)/180*1024).astype(np.float32),cv2.INTER_CUBIC)
class Sim:
    def __init__(s,seed,frames):
        s.k=k=frames/900.;fill=130*k*.75;speed=1./k
        s.o=np.where(LG,0,255).astype(np.uint8);s.h=np.zeros_like(s.o);s.rng=np.random.default_rng(seed);lib.seed(seed);s.F=frames;s.t=0;s.fill=fill;s.speed=speed;s.snow=.55
        s.ter=np.clip(cv2.resize(HL,(GW,GH))*330,0,150).astype(np.uint8);s.alive=[True]*12;s.x=s.rng.normal(0,.18,12);s.tgt=s.rng.normal(0,.35,12);s.fall=[];s.c=np.zeros(16,np.int32);s.surge=[]
        for i,e in enumerate(E):
            m=np.zeros((GH,GW),np.uint8);cv2.circle(m,(int(X(e[2])/2),int(Y(e[3])/2)),12,1,-1);s.o[(m>0)&LG]=i+1
    def step(s):
        f=s.t;s.t+=1;prog=max(0,(f-s.fill)/(s.F-s.fill))
        if f%max(26,int(26*s.k*.42))==0:
            s.tgt=s.rng.normal(0,.85,12)+(s.rng.random(12)<.12)*1.0
            if f>s.fill*1.2+40:
                k=[i for i in range(12) if s.alive[i] and s.tgt[i]>1.15]
                if k and (not s.surge or f-s.surge[-1][0]>max(105,430)):s.surge.append((f,max(k,key=lambda i:s.tgt[i])))
        s.x+=(s.tgt-s.x)*max(.012,.06/s.k*1.6);tot=max(1,s.c[1:13].sum());sh=s.c[1:13]/tot
        v=s.x*1.0+ (np.log(np.maximum(sh,.004)*12)*(.10+s.snow*prog**1.2) if f>60 else 0)
        more=1.
        if hasattr(s,'push'):more=s.push(v,sh) if f>60 else 1.;v=s.v_ if hasattr(s,'v_') else v
        p=np.zeros((16,16),np.uint16);sharp=1.2+2.6*prog
        for a in range(12):
            for b in range(12):p[a+1,b+1]=int(65535*min(.97,1/(1+math.exp(-sharp*(v[a]-v[b])))))
        p=np.ascontiguousarray(p);n=int((2100000 if f<s.fill*.7 else 700000+900000*prog)*s.speed*more)
        lib.step(P(s.o),P(s.h),P(s.ter),GW,GH,P(p),n,0 if f<60 else 26+int(40*prog));lib.count(P(s.o),GW*GH,P(s.c))
        for i in range(12):
            if f>60 and s.alive[i] and s.c[i+1]<140:
                s.alive[i]=False;s.o[s.o==i+1]=0;s.fall.append((f,i))
class Drama(Sim):
    """Wars from number 101 (owner, 28 Dec 2026: "jo battle haar rahi ho wo hi jeet jaye kisi kisi battle mein ... suspense hona chahiye"): the same simulation, with two more rules.
    LAST STAND: an empire that is nearly gone can get one big push back. DUEL: the last two swing to and fro, in some wars the one with a few percent left wins. Not in every war."""
    EVEN=dict(rome=.12,carthage=.02,ottoman=.12,mongol=-.55,persia=-.22,egypt=.08,byzantine=.16,frank=.36,viking=.34,caliphate=.12,poland=.28,russia=.05)
    def __init__(s,seed,frames,force=None):
        super().__init__(seed,frames);s.force=force;s.low=False;s.least=[1,1];s.dr=np.random.default_rng(seed*7+1);s.even=np.array([s.EVEN[e[0]] for e in E]);s.rage={};s.top=np.zeros(12);s.tag=[];s.legs=None;s.kind='';s.nstand=0;s.leg0=0;s.trace=[]
        s.maxstand=int(s.dr.choice([0,1,2],p=[.25,.45,.30]))
    def share(s):c=s.c[1:13].astype(float);return c/max(1,c.sum())
    def duel(s):
        a,b=[i for i in range(12) if s.alive[i]];sh=s.share();a,b=(a,b) if sh[a]<=sh[b] else (b,a);r=s.dr;u=r.uniform;p=sh[a]      # a = the smaller one now
        for _ in range(60):
          s.kind=str(r.choice(['plain','comeback','seesaw','drop'],p=[.22,.33,.30,.15]))
          s.legs={'plain':[0],'comeback':[u(.03,.12),u(.50,.62),u(.34,.42),1] if r.random()<.6 else [u(.03,.12),1],'seesaw':[max(.12,p*.6),u(.58,.74),u(.22,.38)]+([u(.55,.70)] if r.random()<.5 else [])+[int(r.random()<.5)],'drop':[u(.62,.78),u(.06,.16),1] if r.random()<.6 else [u(.80,.92),0]}[s.kind]
          if s.force not in (a,b) or (s.legs[-1]==1)==(s.force==a):break
        if s.kind in('comeback','seesaw') and s.legs[0]>p:s.legs[0]=p      # so small already: the comeback starts from here
        s.a,s.b=a,b;s.i=0;s.up=s.legs[0]>p;s.leg0=s.d0=s.t
    def push(s,v,sh):
        """changes the strengths of this moment; returns how many cells are tried, as a factor"""
        n=sum(s.alive);f=s.t;v=v+s.even*(.9 if n>2 else 0);s.v_=v
        s.top=np.maximum(s.top,sh)
        if n>4 and f>s.fill*1.6 and s.nstand<s.maxstand:
            for i in range(12):
                if s.alive[i] and i not in s.rage and sh[i]<.035 and s.top[i]>.065 and s.dr.random()<.35:s.rage[i]=[f,s.dr.uniform(.13,.22)];s.nstand+=1;s.tag.append((f,i,'stand'));break
                elif s.alive[i] and i not in s.rage and sh[i]<.035:s.rage[i]=[0,0]
        for i,(t0,to) in s.rage.items():
            if t0 and s.alive[i]:
                if sh[i]<to and f-t0<900:v[i]=max(v[j] for j in range(12) if s.alive[j])+1.5
                else:s.rage[i]=[0,0]
        if n!=2:return 1.
        if s.legs is None:s.duel()
        to=s.legs[s.i];x=sh[s.a];s.least=[min(s.least[0],x),min(s.least[1],1-x)]
        if f-s.d0<250 and s.i==0 and len(s.legs)>1 and ((x>=to) if s.up else (x<=to)):v[s.a]=v[s.b]=0;return .6      # nothing turns behind the FINAL BATTLE sign
        if s.i<len(s.legs)-1 and ((x>=to) if s.up else (x<=to)):
            s.i+=1;to=s.legs[s.i];up=to>x;who=s.a if up else s.b;new=up!=s.up;s.up=up;s.leg0=f
            if new:s.tag.append((f,who,'back' if (x if up else 1-x)<.30 else 'turn'))
        if not s.low and s.i<len(s.legs)-1 and min(to,1-to)<.13 and min(x,1-x)<.24 and s.up==(to>.5):s.low=True;s.tag.append((f,s.a if x<.5 else s.b,'low'))
        last=s.i==len(s.legs)-1;d=1.15+min(1.4,(f-s.leg0)/300) if not last else 1.25+2.2*cl(((x if s.up else 1-x)-.62)/.25)+min(1.,(f-s.leg0)/900);v[s.a],v[s.b]=(d/2,-d/2) if s.up else (-d/2,d/2)
        w=x if s.up else 1-x;return 1.7 if not last else 1.7+4.2*cl((w-.68)/.2)      # quick only when it is decided
W,H,FPS=1920,1080,30;PWD=W-MW
Fo=lambda s,w=800:ImageFont.truetype(os.path.join(HERE,f'Barlow-{w}.ttf'),s)
cl=lambda x,a=0,b=1:min(max(x,a),b);ease=lambda x:(lambda x:x*x*(3-2*x))(cl(x));eout=lambda x:1-(1-cl(x))**3
def back(x,c=1.6):x=cl(x);return 1+(c+1)*(x-1)**3+c*(x-1)**2
# ---- ground: relief of the land, deep sea
hs=cv2.GaussianBlur(HL,(0,0),1.3);gx=cv2.Sobel(hs,cv2.CV_32F,1,0,ksize=3);gy=cv2.Sobel(hs,cv2.CV_32F,0,1,ksize=3);SH=np.clip(1.0-(gx+gy)*5.2,.55,1.5)
marble=cv2.imread(os.path.join(HERE,'marble.jpg'));mb=cv2.remap(marble,((lon+180)/360*4096).astype(np.float32),((90-lat)/180*2048).astype(np.float32),cv2.INTER_CUBIC).astype(np.float32).mean(2)/255
SH=(SH*(.80+.42*np.clip(mb,0,.8)))[...,None].astype(np.float32);LA=(LAND.astype(np.float32)/255)[...,None]
d=cv2.distanceTransform((LAND<128).astype(np.uint8),cv2.DIST_L2,5);SEA=np.empty((MH,MW,3),np.float32);SEA[:]=(12,24,48);k=np.exp(-d/26)[...,None];SEA=SEA+k*np.array([22,54,86],np.float32)+np.exp(-d/3.)[...,None]*np.array([24,44,60],np.float32)
COL=np.zeros((256,3),np.float32);COL[0]=(122,118,104);COL[255]=(60,60,60)
for i,e in enumerate(E):COL[i+1]=e[4]
def spr(s,size,col,stroke=0,sc=(0,0,0),w=800):
    f=Fo(size,w);x0,y0,x1,y1=f.getbbox(s,stroke_width=stroke);im=Image.new('RGBA',(x1-x0+24,y1-y0+24));ImageDraw.Draw(im).text((12-x0,12-y0),s,font=f,fill=col,stroke_width=stroke,stroke_fill=sc);a=np.asarray(im).astype(np.float32);a[...,:3]*=a[...,3:]/255;return a
def put(f,s,cx,cy,sc=1.,al=1.,left=False):
    if al<=.01 or sc<=.03:return
    h,w=s.shape[:2]
    if left:cx+=w/2*sc
    M=np.float32([[sc,0,cx-sc*w/2],[0,sc,cy-sc*h/2]]);x0,y0=max(0,int(M[0,2])),max(0,int(M[1,2]));x1,y1=min(f.shape[1],int(cx+sc*w/2)+2),min(f.shape[0],int(cy+sc*h/2)+2)
    if x1-x0<2 or y1-y0<2:return
    M[0,2]-=x0;M[1,2]-=y0;r=cv2.warpAffine(s,M,(x1-x0,y1-y0),flags=cv2.INTER_AREA if sc<.5 else cv2.INTER_LINEAR);a=r[...,3:]/255*al;f[y0:y1,x0:x1]=(f[y0:y1,x0:x1]*(1-a)+r[...,:3]*al).clip(0,255).astype(np.uint8)
def rr(f,x0,y0,x1,y1,c,al=1.,r=10):
    x0,y0,x1,y1=[int(v) for v in(x0,y0,x1,y1)]
    if x1-x0<2:return
    s=f[y0:y1,x0:x1];m=np.zeros(s.shape[:2],np.uint8);r=min(r,(x1-x0)//2,(y1-y0)//2);cv2.rectangle(m,(r,0),(x1-x0-r-1,y1-y0),255,-1);cv2.rectangle(m,(0,r),(x1-x0,y1-y0-r-1),255,-1)
    for p in((r,r),(x1-x0-r-1,r),(r,y1-y0-r-1),(x1-x0-r-1,y1-y0-r-1)):cv2.circle(m,p,r,255,-1,cv2.LINE_AA)
    a=m[...,None]/255.*al;f[y0:y1,x0:x1]=(s*(1-a)+np.array(c)*a).astype(np.uint8)
WH=(255,255,255)
BIG=[spr(e[1],120,WH,9,(10,12,20)) for e in E];ROW=[spr(e[1],44,WH,0,w=700) for e in E];OUT=[spr(e[1],44,(120,128,146),0,w=700) for e in E]
PC={i:spr(f'{i}%',40,(214,222,240),0,w=700) for i in range(101)};T1=spr('EMPIRE WAR',98,(255,214,84));LEFTS={i:spr(f'{i} EMPIRES LEFT' if i>1 else 'ONE WINNER',46,WH,w=700) for i in range(1,13)};CHAT=spr('Type your empire in the chat',38,(20,24,36),w=700);NOTE=spr('A simulation, not real history',28,(150,164,190),w=600)
FELL=[spr(f'{e[1]} {"HAS" if e[0] in("rome","carthage","persia","egypt","byzantine","caliphate","poland","russia") else "HAVE"} FALLEN',92,WH) for e in E];WIN=[spr(e[1],230,(255,216,96),14,(16,14,10)) for e in E];WINS=[spr('WIN THE WAR' if e[1].endswith('S') else 'WINS THE WAR',110,WH,9,(16,14,10)) for e in E];IN1=spr('12 EMPIRES',250,WH,14,(10,12,20));IN2=spr('ONLY ONE SURVIVES',120,(255,214,84),10,(10,12,20));NXT=spr('NEXT WAR STARTS SOON',64,WH,6,(16,14,10),w=700);FB=spr('FINAL BATTLE',150,(255,90,70),12,(10,12,20))
cr=np.random.default_rng(3);CF=[(cr.uniform(0,MW),cr.uniform(-900,-20),cr.uniform(260,520),cr.uniform(0,6),cr.integers(0,12),cr.uniform(8,17)) for _ in range(140)]

# ---- emblems, drawn here: a coloured shield with a simple white sign
def shield(i,sz=160):
    sf=cairo.ImageSurface(cairo.FORMAT_ARGB32,sz,sz);c=cairo.Context(sf);c.scale(sz/100,sz/100);r,g,b=[v/255 for v in E[i][4]]
    def sh(m):c.move_to(50,m);c.curve_to(68,m+7,82,m+8,92-m,m+8);c.curve_to(94-m,58,78,82,50,98-m);c.curve_to(22,82,6+m,58,8+m,m+8);c.curve_to(18,m+8,32,m+7,50,m);c.close_path()
    sh(2);c.set_source_rgb(1,.93,.72);c.fill();sh(7);p=cairo.LinearGradient(0,0,0,100);p.add_color_stop_rgb(0,min(1,r*1.25),min(1,g*1.25),min(1,b*1.25));p.add_color_stop_rgb(1,r*.6,g*.6,b*.6);c.set_source(p);c.fill()
    c.set_source_rgb(1,1,1);c.set_line_width(5);c.set_line_cap(cairo.LINE_CAP_ROUND);c.set_line_join(cairo.LINE_JOIN_ROUND);L=lambda *q:[c.move_to(*q[0])]+[c.line_to(*z) for z in q[1:]];A=lambda x,y,r_,a=0,b_=2*math.pi:c.arc(x,y,r_,a,b_);k=E[i][0]
    if k=='rome':
        L((24,38),(50,22),(76,38));c.close_path();c.fill();[(c.rectangle(x,42,7,24),c.fill()) for x in(28,40,53,65)];c.rectangle(24,69,52,6);c.fill()
    elif k=='carthage':
        L((22,58),(78,58),(68,74),(32,74));c.close_path();c.fill();L((48,24),(48,54),(74,54));c.close_path();c.fill();L((43,32),(43,54),(26,54));c.close_path();c.fill()
    elif k=='ottoman':
        c.push_group();c.set_source_rgb(1,1,1);A(46,48,22);c.fill();c.set_operator(cairo.OPERATOR_DEST_OUT);A(55,48,18);c.fill();c.pop_group_to_source();c.paint();c.set_source_rgb(1,1,1)
        for q in range(10):a=-math.pi/2+q*math.pi/5;rr_=9 if q%2==0 else 4;(c.move_to if q==0 else c.line_to)(64+rr_*math.cos(a),48+rr_*math.sin(a))
        c.close_path();c.fill()
    elif k=='mongol':
        A(38,48,28,-1.15,1.15);c.stroke();L((50,23),(50,73));c.set_line_width(2.5);c.stroke();c.set_line_width(5);L((28,48),(76,48));c.stroke();L((80,48),(68,41),(68,55));c.close_path();c.fill()
    elif k=='persia':
        A(50,48,12);c.fill()
        for q in range(12):a=q*math.pi/6;L((50+18*math.cos(a),48+18*math.sin(a)),(50+27*math.cos(a),48+27*math.sin(a)));c.stroke()
    elif k=='egypt':
        L((50,22),(80,70),(20,70));c.close_path();c.fill();c.set_source_rgba(0,0,0,.28);L((50,22),(80,70),(60,70));c.close_path();c.fill()
    elif k=='byzantine':
        c.rectangle(26,56,48,18);c.fill();A(50,56,18,math.pi,0);c.fill();L((50,24),(50,38));c.stroke();c.rectangle(20,48,6,26);c.fill();c.rectangle(74,48,6,26);c.fill()
    elif k=='frank':
        L((50,20),(56,30),(56,60),(44,60),(44,30));c.close_path();c.fill();L((34,62),(66,62));c.stroke();L((50,64),(50,78));c.stroke()
    elif k=='viking':
        L((40,24),(62,80));c.stroke();c.move_to(46,24);c.curve_to(60,16,76,22,80,34);c.curve_to(76,44,66,52,58,50);c.close_path();c.fill()
    elif k=='caliphate':
        c.move_to(28,26);c.curve_to(34,54,52,68,76,66);c.curve_to(56,60,42,46,38,24);c.close_path();c.fill();L((70,58),(80,74));c.stroke();L((74,68),(82,78));c.stroke()
    elif k=='poland':
        for q in range(5):c.move_to(26,70-q*3);c.curve_to(36,40-q*4,50+q*4,30-q,74-q*2,24+q*10);c.set_line_width(4);c.stroke()
    else:
        c.rectangle(34,50,32,26);c.fill();c.move_to(32,50);c.curve_to(26,34,48,34,50,18);c.curve_to(52,34,74,34,68,50);c.close_path();c.fill()
    a=np.ndarray((sz,sz,4),np.uint8,sf.get_data()).astype(np.float32)[...,[2,1,0,3]].copy();return a
SHI=[shield(i) for i in range(12)];SHG=[np.dstack([np.repeat(s[...,:3].mean(2,keepdims=True)*.45,3,2),s[...,3:]*.8]) for s in SHI]
def vec(w,h,fn):
    sf=cairo.ImageSurface(cairo.FORMAT_ARGB32,w,h);fn(cairo.Context(sf));return np.ndarray((h,w,4),np.uint8,sf.get_data()).astype(np.float32)[...,[2,1,0,3]].copy()
def _sw(c):
    c.translate(60,60);c.set_line_cap(cairo.LINE_CAP_ROUND)
    for sgn in(1,-1):
        c.save();c.scale(sgn,1);c.rotate(.78)
        for wd,col in((11,(.05,.06,.1)),(6,(.95,.97,1))):c.set_line_width(wd);c.set_source_rgb(*col);c.move_to(0,-44);c.line_to(0,22);c.stroke()
        for wd,col in((11,(.05,.06,.1)),(6,(1,.78,.3))):c.set_line_width(wd);c.set_source_rgb(*col);c.move_to(-13,24);c.line_to(13,24);c.move_to(0,26);c.line_to(0,40);c.stroke()
        c.restore()
SWORD=vec(120,120,_sw)
def _ship(c):
    c.scale(1.3,1.3);c.set_source_rgba(.75,.9,1,.35);c.move_to(2,44);c.line_to(60,40);c.line_to(60,48);c.close_path();c.fill()
    c.set_source_rgb(.45,.27,.14);c.move_to(12,34);c.line_to(58,34);c.line_to(50,46);c.line_to(20,46);c.close_path();c.fill();c.set_source_rgb(.98,.95,.86);c.move_to(36,6);c.curve_to(54,12,54,26,38,31);c.line_to(20,31);c.curve_to(30,24,32,14,36,6);c.fill();c.set_source_rgb(.3,.18,.1);c.set_line_width(2);c.move_to(35,4);c.line_to(35,34);c.stroke()
SHIP=vec(84,64,_ship)
def _crown(c):
    c.scale(2,2);P_=[(12,56),(6,20),(24,36),(40,8),(56,36),(74,20),(68,56)];c.move_to(*P_[0]);[c.line_to(*q) for q in P_[1:]];c.close_path();c.set_source_rgb(1,.80,.25);c.fill_preserve();c.set_source_rgb(.25,.14,.02);c.set_line_width(3);c.set_line_join(cairo.LINE_JOIN_ROUND);c.stroke()
    for x,col in((24,(.85,.2,.2)),(40,(.2,.6,.9)),(56,(.85,.2,.2))):c.arc(x,46,4,0,7);c.set_source_rgb(*col);c.fill()
CROWN=vec(160,130,_crown)
PB={i:spr(f'{i}%',48,WH,5,(10,12,20)) for i in range(101)}
BAN={'stand':[spr(f'{e[1]}: LAST STAND!',84,WH,6,(10,12,20)) for e in E],'back':[spr(f'{e[1]}: COMEBACK!',92,(255,226,90),7,(10,12,20)) for e in E],'turn':[spr(f'{e[1]} STRIKE'+('' if e[1][-1]=='S' else 'S')+' BACK!',84,WH,6,(10,12,20)) for e in E]}
SUR=[spr(f'{e[1]}: POWER SURGE!',54,WH,0) for e in E];LAB=spr('LIVE WAR MAP',30,(255,214,84),0,w=700)
DIG={c_:spr(c_,40,(196,208,232),0,w=700) for c_ in '0123456789:'}
SEAD=cv2.distanceTransform((LAND<128).astype(np.uint8),cv2.DIST_L2,5);WN=cv2.GaussianBlur(np.random.default_rng(1).normal(0,1,(MH//4,MW//4+200)).astype(np.float32),(0,0),sigmaX=5,sigmaY=1.3);WN/=WN.std()
CN=cv2.GaussianBlur(np.random.default_rng(8).normal(0,1,(140,420)).astype(np.float32),(0,0),14);CN/=CN.std()
yyv,xxv=np.mgrid[0:MH,0:MW].astype(np.float32);VIG=np.clip(1.10-.42*(((xxv-MW/2)/(MW*.62))**2+((yyv-MH/2)/(MH*.66))**2),.45,1.05)[...,None]
class Film:
    def __init__(s,sim,over):
        s.m=sim;s.pos=[None]*12;s.sz=np.zeros(12);s.rowy=np.arange(12)*1.;s.win=None;s.shake=0;s.fxs=[];s.arr=[];s.pc=np.zeros(256,np.int32);s.px=np.zeros(256,np.float32);s.py=np.zeros(256,np.float32);s.acc=np.zeros(256);s.cam=[MW/2,MH/2,1.];s.r=np.random.default_rng(77);s.last=[None]*12
        s.ships=[]
        while len(s.ships)<14:
            x,y=s.r.uniform(20,MW-20),s.r.uniform(20,MH-20)
            if SEAD[int(y),int(x)]>26:s.ships.append([x,y,s.r.uniform(0,6.28),s.r.uniform(.35,.8)])
    def frame(s):
        m=s.m;t=m.t/FPS
        if s.win is None:m.step();lib.pairs(P(s.pc),P(s.px),P(s.py))
        else:m.t+=1
        if s.win is None and m.t>60 and sum(m.alive)==1:s.win=m.t;s.wi=m.alive.index(True)
        o=m.o;small=cv2.GaussianBlur(COL[o],(0,0),.75)
        ed=((o[:,1:]!=o[:,:-1])[:-1]|(o[1:]!=o[:-1])[:,:-1]);e=np.zeros((GH,GW),np.float32);e[:-1,:-1]=ed;sea=cv2.dilate((~LG).astype(np.uint8),np.ones((3,3),np.uint8))>0;e[sea]=0
        gl=cv2.GaussianBlur(e,(0,0),3.2);heat=m.h.astype(np.float32)/255;m.h=(m.h.astype(np.float32)*.82).astype(np.uint8);hb=cv2.GaussianBlur(heat,(0,0),2.4)
        small=small*(.86+.62*np.clip(gl,0,.5)[...,None])+hb[...,None]*np.array([360,200,70],np.float32)*(.85+.15*math.sin(t*23));small[heat>.5]+=np.array([80,66,40])
        big=cv2.resize(small,(MW,MH),interpolation=cv2.INTER_LINEAR);line=cv2.resize(cv2.GaussianBlur(e,(0,0),.7),(MW,MH),interpolation=cv2.INTER_LINEAR)[...,None]
        g=big*SH;g=g*(1-.66*np.clip(line*1.5,0,1))
        sx=int(t*9)%190;wv=cv2.resize(WN[:,sx:sx+MW//4],(MW,MH),interpolation=cv2.INTER_LINEAR)[...,None];se=SEA*(1+.10*wv)+np.clip(wv-1.35,0,1)*np.array([26,44,58],np.float32)
        cx_=(t*2.6)%40;cs=cv2.warpAffine(CN,np.float32([[7,0,-cx_*7-60],[0,9,-40]]),(MW,MH),flags=cv2.INTER_LINEAR);mp=se*(1-LA)+g*LA;mp*=(1-.17*np.clip(cs-.25,0,1))[...,None];mp=np.clip(mp*VIG,0,255).astype(np.uint8)
        # ships
        for q in s.ships:
            a=q[2]+.25*math.sin(t*.4+q[0]);nx,ny=q[0]+math.cos(a)*q[3],q[1]+math.sin(a)*q[3]*.6
            if 12<nx<MW-12 and 12<ny<MH-12 and SEAD[int(ny),int(nx)]>15:q[0],q[1]=nx,ny
            else:q[2]+=.35
            z=.56;sp=SHIP if math.cos(q[2])>0 else SHIP[:,::-1];put(mp,sp,q[0],q[1]+1.5*math.sin(t*2+q[0]),z,.95)
        # names, shields
        tot=max(1,m.c[1:13].sum());qq=cv2.resize(o,(GW//3,GH//3),interpolation=cv2.INTER_NEAREST)
        for i in range(12):
            if not m.alive[i]:continue
            b=cv2.copyMakeBorder((qq==i+1).astype(np.uint8),1,1,1,1,cv2.BORDER_CONSTANT);dt=cv2.GaussianBlur(cv2.distanceTransform(b,cv2.DIST_L2,3),(0,0),2);_,v,_,p=cv2.minMaxLoc(dt);p=np.array([(p[0]-1)*6.,(p[1]-1)*6.]);z=min(.86,.17+math.sqrt(m.c[i+1])*.0019);s.pos[i]=p if s.pos[i] is None else s.pos[i]+(p-s.pos[i])*.10;s.sz[i]+=(z-s.sz[i])*.15
        # attack arrows: who takes the most land from whom
        if s.win is None:
            s.acc=s.acc*(1-.1/m.k**.4)+s.pc
            if m.t%24==0 and t>6 and len(s.arr)<3:
                for k in np.argsort(-s.acc)[:4]:
                    a,b=k//16-1,k%16-1
                    if s.acc[k]>260/m.k**.55 and s.pc[k] and 0<=a<12 and 0<=b<12 and m.alive[a] and m.alive[b] and not any(z[1]==a and z[2]==b for z in s.arr):
                        e_=np.array([s.px[k]*2,s.py[k]*2]);d_=e_-s.pos[a];L_=np.hypot(*d_)
                        if L_>70:s.arr.append([m.t,a,b,s.pos[a]+d_*max(.25,1-330/L_) if L_>330 else s.pos[a]+d_*.2,e_+d_/L_*26]);break
            for k in np.argsort(-s.pc)[:3]:
                if s.pc[k]>28/m.k**.75 and s.r.random()<.10 and len(s.fxs)<9:s.fxs.append([m.t,float(s.px[k]*2+s.r.normal(0,24)),float(s.py[k]*2+s.r.normal(0,24)),s.r.uniform(.42,.62),s.r.integers(1<<30)])
        s.arr=[z for z in s.arr if m.t-z[0]<66]
        for t0,a,b,p0,p1 in s.arr:
            u=(m.t-t0)/66;gr=eout(u/.45);al=min(1,(1-u)/.3)*.92;d_=p1-p0;L_=max(1,np.hypot(*d_));nrm=np.array([-d_[1],d_[0]])/L_;cc=(p0+p1)/2+nrm*L_*.20;Q=np.array([(1-w)**2*p0+2*w*(1-w)*cc+w*w*p1 for w in np.linspace(0,gr,22)]);dv=np.gradient(Q,axis=0);dv/=np.maximum(1e-6,np.hypot(dv[:,0],dv[:,1]))[:,None];nn=np.c_[-dv[:,1],dv[:,0]];wd=np.linspace(3,15,22)[:,None]*min(1,L_/150);tip=Q[-1]+dv[-1]*34*min(1,L_/150);hd=[Q[-1]+nn[-1]*wd[-1]*2.1,tip,Q[-1]-nn[-1]*wd[-1]*2.1];pl=np.vstack([Q+nn*wd,hd,(Q-nn*wd)[::-1]]);x0,y0=np.maximum(0,pl.min(0)-8).astype(int);x1,y1=np.minimum([MW,MH],pl.max(0)+8).astype(int)
            if x1-x0<4 or y1-y0<4:continue
            sub=mp[y0:y1,x0:x1];ov=sub.copy();ip=np.round((pl-[x0,y0])*16).astype(np.int32);cv2.fillPoly(ov,[ip],[min(255,int(v*1.15)) for v in E[a][4]],cv2.LINE_AA,4);cv2.polylines(ov,[ip],True,(255,255,255),3,cv2.LINE_AA,4);mp[y0:y1,x0:x1]=cv2.addWeighted(sub,1-al,ov,al,0)
        for i in range(12):
            if not m.alive[i] or s.win is not None:continue
            a_=eout((t-.5)/.4);z=s.sz[i];hw=BIG[i].shape[1]*z/2;x=cl(s.pos[i][0],hw+6,MW-hw-6);y=cl(s.pos[i][1],90 if sum(m.alive)>2 else 210,MH-60);zs=max(.24,z*.62);put(mp,SHI[i],x,y-z*62-zs*70,zs,a_);put(mp,BIG[i],x,y,z,a_)
        # battles: swords and sparks
        s.fxs=[z for z in s.fxs if m.t-z[0]<20]
        for t0,x,y,z,sd in s.fxs:
            u=(m.t-t0)/20;rg=np.random.default_rng(int(sd))
            for _ in range(9):
                a=rg.uniform(0,6.28);d_=rg.uniform(20,62)*eout(u);px,py=x+d_*math.cos(a),y+d_*math.sin(a)*.8+18*u*u
                if 3<px<MW-3 and 3<py<MH-3:cv2.circle(mp,(int(px*8),int(py*8)),int(8*(3.6*(1-u)+.4)),(255,int(230-120*u),int(120*(1-u))),-1,cv2.LINE_AA,3)
            put(mp,SWORD,x,y,z*back(u/.3),1-ease((u-.7)/.3))
        # camera goes to the empire that falls, or to the final
        tx,ty,tz=MW/2,MH/2,1.0
        if s.win is None:
            for i in range(12):
                if m.alive[i]:s.last[i]=s.pos[i].copy()
            if m.fall and (m.t-m.fall[-1][0])<40:p=s.last[m.fall[-1][1]];tx,ty,tz=p[0],p[1],1.16
            elif sum(m.alive)==2:tx,ty,tz=MW/2+20*math.sin(t*.8),MH/2,1.04
        for k,v in enumerate((tx,ty,tz)):s.cam[k]+=(v-s.cam[k])*.07
        z=s.cam[2];x=cl(s.cam[0],MW/2/z,MW-MW/2/z);y=cl(s.cam[1],MH/2/z,MH-MH/2/z);s.shake*=.86;r=np.random.default_rng(m.t)
        if z>1.002 or s.shake>.4:mp=cv2.warpAffine(mp,np.float32([[z,0,MW/2-z*x+r.uniform(-1,1)*s.shake],[0,z,MH/2-z*y+r.uniform(-1,1)*s.shake]]),(MW,MH),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
        f=np.empty((H,W,3),np.uint8);f[:,:MW]=mp
        # side board
        f[:,MW:]=np.linspace([20,28,50],[9,13,26],H)[:,None].astype(np.uint8);f[:,MW:MW+5]=(255,214,84);put(f,T1,MW+PWD/2+2,58,min(1,(PWD-50)/T1.shape[1]));n=sum(m.alive);put(f,LEFTS[n],MW+PWD/2-52 if s.win is None else MW+PWD/2,122,.86)
        if s.win is None:
            tm=f'{int(t)//60}:{int(t)%60:02d}';x=W-106
            for ch in tm:d_=DIG[ch];w_=(d_.shape[1]-24);put(f,d_,x+w_/2,122,.95);x+=w_+2
        order=sorted(range(12),key=lambda i:(-m.c[i+1] if m.alive[i] else 1e9-[k for k,(_,j) in enumerate(m.fall) if j==i][0]))
        for r_,i in enumerate(order):s.rowy[i]+=(r_-s.rowy[i])*.16
        mx=max(m.c[1:13].max(),1);sg=m.surge[-1] if getattr(m,'surge',[]) else None
        for i in order[::-1]:
            y=160+s.rowy[i]*64.5;x=MW+24;al=m.alive[i];rr(f,x,y,W-20,y+57,(26,36,62),1,12)
            if al:
                xe=x+max(16,(W-20-x)*m.c[i+1]/mx);rr(f,x,y,xe,y+57,[v*.80 for v in E[i][4]],1,12);rr(f,x+4,y+4,xe-4,y+16,WH,.16,6)
                if sg and sg[1]==i and 0<m.t-sg[0]<75:cv2.rectangle(f,(x,int(y)),(W-20,int(y)+57),(255,236,150),3,cv2.LINE_AA)
                put(f,SHI[i],x+31,y+28,.33);put(f,ROW[i],x+56,y+28,min(1,226/ROW[i].shape[1]),1,True);p=PC[int(round(100*m.c[i+1]/tot))];put(f,p,W-32-p.shape[1]/2+8,y+29)
                if order[0]==i and t>4:put(f,CROWN,x+31,y-2,.25)
            else:sc=min(1,226/OUT[i].shape[1]);put(f,SHG[i],x+31,y+28,.33);put(f,OUT[i],x+56,y+28,sc,1,True);cv2.line(f,(x+62,int(y+29)),(x+50+int(OUT[i].shape[1]*sc),int(y+29)),(214,62,56),4,cv2.LINE_AA)
        pu=.5+.5*math.sin(t*4);rr(f,MW+24-3*pu,950-2*pu,W-20+3*pu,1006+2*pu,(255,214,84),1,14);put(f,CHAT,MW+PWD/2+2,978,min(1,(PWD-70)/CHAT.shape[1]));put(f,NOTE,MW+PWD/2+2,1044)
        if t<3.4:
            a=1-ease((t-3.0)/.35);f[:,:MW]=(f[:,:MW]*(1-.42*a)).astype(np.uint8);put(f,IN1,MW/2,400,back((t-.15)/.4),a);put(f,IN2,MW/2,580,back((t-1.5)/.35),a if t>1.5 else 0)
            for i in range(12):put(f,SHI[i],MW/2+(i-5.5)*112,760,.62*back((t-.5-.07*i)/.35),a if t>.5+.07*i else 0)
        for fr,i in m.fall[-1:]:
            u=(m.t-fr)/FPS
            if u<.05:s.shake=13
            if 0<=u<1.7 and s.win is None:
                a=eout(u/.16)*(1-ease((u-1.4)/.3));sp=FELL[i];sc=min(1,1100/sp.shape[1]);w=(sp.shape[1]*sc+130)/2+30;rr(f,MW/2-w*a-5,59,MW/2+w*a+5,189,(255,232,170),min(1,a*1.4),20);rr(f,MW/2-w*a,64,MW/2+w*a,184,[v*.70 for v in E[i][4]],min(1,a*1.4),16);put(f,SHI[i],MW/2-w+76,124,.70*back(u/.3),a);put(f,sp,MW/2+58,124,sc*mix(1.25,1,eout(u/.18)),a)
        if sg and s.win is None:
            u=(m.t-sg[0])/FPS
            if 0<u<2.1 and m.alive[sg[1]]:
                i=sg[1];sp=SUR[i];xo=mix(-700,0,eout(u/.3))-700*ease((u-1.8)/.3);wd=sp.shape[1]+110;rr(f,max(0,30+xo),970,max(3,30+xo+wd),1046,[v*.62 for v in E[i][4]],.95,14)
                if xo>-60:put(f,SHI[i],76+xo,1008,.50);put(f,sp,116+xo,1008,1,1,True)
        for fr,i,k_ in [z for z in getattr(m,'tag',[]) if z[2] in BAN][-1:]:   # last stand, comeback, strike back
            u=(m.t-fr)/FPS;hot=k_=='back'
            if u<.05:s.shake=12 if hot else 7
            if 0<=u<2.0 and s.win is None and m.alive[i]:
                if hot and u<.25:f[:,:MW]=cv2.addWeighted(f[:,:MW],1,np.full_like(f[:,:MW],255),.45*(1-u/.25),0)
                a=eout(u/.16)*(1-ease((u-1.7)/.3));sp=BAN[k_][i];sc=min(1,1150/sp.shape[1]);w=(sp.shape[1]*sc+140)/2+30;y_=232;rr(f,MW/2-w*a-5,y_-70,MW/2+w*a+5,y_+70,(255,222,84) if hot else (255,232,170),min(1,a*1.4),20);rr(f,MW/2-w*a,y_-64,MW/2+w*a,y_+64,[v*.62 for v in E[i][4]],min(1,a*1.4),16);put(f,SHI[i],MW/2-w+82,y_,.72*back(u/.3),a);put(f,sp,MW/2+62,y_,sc*mix(1.35,1,eout(u/.18)),a)
        if n==2 and s.win is None and hasattr(m,'tag') and (m.t-m.fall[-1][0])/FPS>4.0:   # the final: who has how much, as one bar
            a_,b_=[i for i in range(12) if m.alive[i]];q=getattr(s,'bar',.5);q+=(m.c[a_+1]/max(1,m.c[a_+1]+m.c[b_+1])-q)*.12;s.bar=q;x0,x1=190,MW-190;xm=x0+(x1-x0)*cl(q,.012,.988);k=eout(((m.t-m.fall[-1][0])/FPS-4.0)/.4);y0=22
            rr(f,x0-7,y0-7,x1+7,y0+63,(8,10,20),.9*k,16);rr(f,x0,y0,xm,y0+56,[min(255,v*1.05) for v in E[a_][4]],k,10);rr(f,xm,y0,x1,y0+56,[min(255,v*1.05) for v in E[b_][4]],k,10);rr(f,xm-4,y0-10,xm+4,y0+66,WH,k,3)
            if min(q,1-q)<.16:rr(f,x0-7,y0-7,x1+7,y0+63,(255,60,40),.10+.10*math.sin(t*9),16)
            for i,x_,p_ in((a_,x0-52,q),(b_,x1+52,1-q)):put(f,SHI[i],x_,y0+30,.52,k)
            pa,pb=PB[int(round(100*q))],PB[int(round(100*(1-q)))];put(f,pa,x0+72,y0+29,1,k);put(f,pb,x1-72,y0+29,1,k)
        if n==2 and s.win is None:
            u=(m.t-m.fall[-1][0])/FPS-1.7;ab=[i for i in range(12) if m.alive[i]]
            if 0<u<2.6:
                a=1-ease((u-2.2)/.3);f[:,:MW]=(f[:,:MW]*(1-.45*a*eout(u/.3))).astype(np.uint8);put(f,FB,MW/2,300,back(u/.3),a)
                for sd,i in zip((-1,1),ab):put(f,SHI[i],MW/2+sd*mix(900,300,eout(u/.35)),560,1.7,a);put(f,BIG[i],MW/2+sd*mix(900,300,eout(u/.35)),740,.72,a)
                put(f,SWORD,MW/2,560,1.6*back((u-.25)/.3),a if u>.25 else 0)
        if s.win is not None:
            u=(m.t-s.win)/FPS;f[:,:MW]=(f[:,:MW]*(1-.45*eout(u/.4))).astype(np.uint8);sp=WIN[s.wi]
            ry=np.arctan2(yyv[::4,::4]-330,xxv[::4,::4]-MW/2);ray=(np.sin(ry*14+u*.9)>0).astype(np.float32)*np.clip(1-np.hypot(yyv[::4,::4]-330,xxv[::4,::4]-MW/2)/760,0,1);ray=cv2.resize(cv2.GaussianBlur(ray,(0,0),1),(MW,MH))[...,None]*eout(u/.5)*.34;f[:,:MW]=np.clip(f[:,:MW]+ray*np.array([255,214,120]),0,255).astype(np.uint8)
            put(f,SHI[s.wi],MW/2,320,2.1*back(u/.45));put(f,CROWN,MW/2,120+mix(-160,0,eout((u-.3)/.35)),1.15,1 if u>.3 else 0);put(f,sp,MW/2,640,back((u-.15)/.4)*min(1,1300/sp.shape[1]),1 if u>.15 else 0);put(f,WINS[s.wi],MW/2,830,back((u-.45)/.4),1 if u>.45 else 0)
            put(f,NXT,MW/2,985,1,eout((u-2.5)/.5)*(.75+.25*math.sin(u*5)))
            for x,y,v,ph,c_,sz in CF:
                yy_=y+v*u+60*u*u
                if -10<yy_<H:p=np.array([[-1,-.6],[1,-.6],[1,.6],[-1,.6]])*[sz*abs(math.cos(u*5+ph))+1,sz];a=u*3+ph;R=np.array([[math.cos(a),-math.sin(a)],[math.sin(a),math.cos(a)]]);cv2.fillPoly(f,[np.round(((p@R)+[x+30*math.sin(u*2+ph),yy_])*16).astype(np.int32)],[int(v) for v in E[c_][4]],cv2.LINE_AA,4)
            if u<.3:f=cv2.addWeighted(f,1,np.full_like(f,255),.6*(1-u/.3),0)
        return f

# --- commentary
NAMES=dict(rome='Rome',carthage='Carthage',ottoman='The Ottomans',mongol='The Mongols',persia='Persia',egypt='Egypt',byzantine='Byzantium',frank='The Franks',viking='The Vikings',caliphate='The Caliphate',poland='Poland',russia='Russia')
def lines():
    T={'intro0':'Twelve empires. One map. Only one will survive!','intro1':'A new war begins! Twelve empires fight for the world!','intro2':'Here we go again! Twelve empires, one winner. Who will it be?','intro3':'The map is empty, and twelve empires want all of it!',
     'chat0':'Which empire are you fighting for? Type it in the chat!','chat1':'Who will win this war? Tell us in the chat!','chat2':'Is your empire still alive? Say it in the chat!','chat3':'If you enjoy the battle, subscribe for more wars!','chat4':'Every war is different. Nobody knows who will win!','chat5':'Look at those borders move!',
     'left6':'Only six empires are left!','left4':'Four empires left. It is getting serious!','left3':'Three empires left!','final0':'Only two empires left! This is the final battle!','final1':'It is one against one now! The final battle begins!','next':'The next war starts soon. Pick your empire!'}
    for k,n in NAMES.items():
        p=n in('The Ottomans','The Mongols','The Franks','The Vikings');h='have' if p else 'has';s='' if p else 's'
        T['fa_'+k]=f'{n} {h} fallen!';T['fb_'+k]=f'{n} {"are" if p else "is"} out of the war!';T['ld_'+k]=f'{n} take{s} the lead!';T['su_'+k]=f'Power surge! {n} {"are" if p else "is"} on the attack!';T['wi_'+k]=f'{n} win{s} the war! What a battle!'
        T['st_'+k]=f'{n} refuse{s} to die! This is the last stand!';T['cb_'+k]=f'Wait! {n} {"are" if p else "is"} coming back!';T['tu_'+k]=f'The battle turns! {n} strike{s} back!';T['wc_'+k]=f'{n} win{s} the war! What an unbelievable comeback!'
    T.update(low0='It looks like it is over!',low1='Only a few percent left! Can they survive?',low2='One more push, and this war is over!')
    return T
def voices(d):
    import asyncio,edge_tts
    os.makedirs(d,exist_ok=True)
    async def go():
        sem=asyncio.Semaphore(3)
        async def one(k,t):
            p=f'{d}/{k}.mp3'
            async with sem:
                for a in range(9):
                    if os.path.exists(p) and os.path.getsize(p)>4000:return
                    try:await edge_tts.Communicate(t,'en-US-AndrewMultilingualNeural',rate='+8%').save(p)
                    except Exception as e:await asyncio.sleep(3+3*a)
        await asyncio.gather(*[one(k,t) for k,t in lines().items()])
    asyncio.run(go());bad=[k for k in lines() if not os.path.exists(f'{d}/{k}.mp3') or os.path.getsize(f'{d}/{k}.mp3')<=4000];print(len(lines()),'lines, missing',bad)
    if bad:raise SystemExit(1)
SR=48000
def rd(f,c=1,af=None):x=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',f]+(['-af',af] if af else [])+['-ac',str(c),'-ar',str(SR),'-f','f32le','-'],capture_output=True,check=True).stdout,np.float32);return x.reshape(-1,c) if c>1 else x
def sound(ev,num,vd,tmp):
    sys.path.insert(0,os.environ.get('MUSIC_DIR',os.path.join(HERE,'..','music')));import tunes,wave;from voicefirst import under
    D=ev['n']/FPS;n=int(round(D*SR));v=np.zeros(n);fx=np.zeros(n);r=np.random.default_rng(num);Lc={}
    def L(k):
        if k not in Lc:x=rd(f'{vd}/{k}.mp3');y=np.where(abs(x)>.01)[0];Lc[k]=x[y[0]:y[-1]+2400]
        return Lc[k]
    def put_(b,x,t):k=int(t*SR);x=x[:max(0,n-k)];b[k:k+len(x)]+=x
    win=ev['win'];two=ev['fall'][-2][0];C_=[(.3,9,f'intro{num%4}',1)]                       # (time, weight, line, how late it may come)
    for q,(t,k) in enumerate(ev['fall'][:-1]):C_.append((t+.15,8,('fa_','fb_')[r.random()<.35]+k,2.6))
    for t,k in ev['lead']:C_.append((t+.2,4,'ld_'+k,1.5))
    for t,k,q in ev.get('tag',[]):
        if q=='low':C_.append((t+.1,7,f'low{num%3}',1.5))
        else:C_.append((t+.1,{'back':9,'turn':7,'stand':6}[q],{'back':'cb_','turn':'tu_','stand':'st_'}[q]+k,1.6))
    for t,k in ev['surge']:C_.append((t+.1,5,'su_'+k,1.2))
    for c,k in ((6,'left6'),(4,'left4'),(3,'left3')):
        if len(ev['fall'])>=12-c:C_.append((ev['fall'][11-c][0]+2.3,6,k,2.5))
    C_+=[(two+2.0,9,f'final{num%2}',3),(win[0]+.35,10,('wc_' if ev.get('cb') else 'wi_')+win[1],9),(win[0]+4.2,3,'next',2)]
    busy=[]                                                                             # heavy lines first, the others only where nobody talks
    for t,w,k,late in sorted(C_,key=lambda c:-c[1]):
        d=len(L(k))/SR
        for q in np.arange(0,late+.01,.2):
            a=t+q
            if a+d<D-.2 and not any(a<y+.35 and a+d>x-.35 for x,y in busy):busy.append((a,a+d));put_(v,L(k),a);break
    t=9.;ch=[f'chat{c}' for c in r.permutation(6)];q=0
    while t<win[0]-8:                                                                   # a talking line when it was quiet for a while
        k=ch[q%6];d=len(L(k))/SR
        if not any(t-9<y and t+d+3>x for x,y in busy):busy.append((t,t+d));put_(v,L(k),t);q+=1;t+=20
        t+=1.
    T=lambda d:np.arange(int(d*SR))/SR
    def tone(f,d,g,f1=None):t=T(d);w=f*np.ones(len(t)) if f1 is None else f1+(f-f1)*np.exp(-t*9);return np.sin(2*np.pi*np.cumsum(w)/SR)*np.exp(-t*4.5/d)*np.minimum(1,t/.006)*np.minimum(1,(d-t)/.02)*g
    for t,_ in ev['fall']:put_(fx,tone(300,.7,.6,150),t);put_(fx,tone(600,.5,.18,300),t)
    for t,_ in ev['surge']:[put_(fx,tone(f,.3,.22),t+q*.09) for q,f in enumerate((392,523,659))]
    for t,_,k in ev.get('tag',[]):
        if k in('back','turn'):[put_(fx,tone(f,.34,.26),t+q*.08) for q,f in enumerate((440,554,659,880) if k=='back' else (392,494,587))]
        elif k=='stand':put_(fx,tone(262,.6,.35,392),t)
    for q in range(2):put_(fx,tone(330,.35,.4,220),.15+1.35*q)
    for q,f in enumerate((523,659,784,1047)):put_(fx,tone(f,1.4,.22),win[0]+.05+q*.09)
    if not hasattr(tunes.Song,'soft'):
        tunes.Song.soft=True;n0=tunes.Song.note;tunes.Song.note=lambda o,p,*a,**k:None if p in(-1,116) else n0(o,p,*a,**k);tunes.Song.hit=lambda o,*a:None;tunes.drums=lambda o:np.zeros((int((o.X.T+3)*SR),2))
    f=f'{tmp}/m.wav';tunes.make(D,f,drop=two+.1,hit=min(win[0]+1.2,D-2),pick=(5,8,7,1,6,4,3,2)[num%8],start2=min(14,two*.2))
    m=rd(f,2,'highpass=f=130,highpass=f=130,lowpass=f=4500')[:n];m=np.pad(m,((0,n-len(m)),(0,0)));v*=.16/np.sqrt((v[abs(v)>.01]**2).mean())
    x=under(v,m,SR,-23,-14)+(v+under(v,fx,SR,-18,-8))[:,None];k=int(.5*SR);x[:k//4]*=np.linspace(0,1,k//4)[:,None];x[-k:]*=np.linspace(1,0,k)[:,None];x*=min(1,.9/abs(x).max());raw=f'{tmp}/raw.wav'
    with wave.open(raw,'wb') as z:z.setnchannels(2);z.setsampwidth(2);z.setframerate(SR);z.writeframes((x*32000).astype('<i2').tobytes())
    t=subprocess.run(['ffmpeg','-hide_banner','-nostats','-i',raw,'-af','ebur128=framelog=quiet','-f','null','-'],capture_output=True,text=True).stderr;g=-15.5-float(t[t.rindex('I:')+2:].split()[0]);a=f'{tmp}/a.wav'
    subprocess.run(['ffmpeg','-v','error','-y','-i',raw,'-af',f'volume={g:.2f}dB,aresample=192000,alimiter=limit=0.8:attack=4:release=60:level=false,aresample={SR}','-ar',str(SR),a],check=True)
    w=rd(a,2);best=None                                                                  # ffmpeg's AAC encoder can put pops ("karr karr") into speech: compare, take the clean one
    for coder,br,db in(('fast',192,0),('twoloop',192,0),('fast',224,0),('twoloop',224,0),('fast',256,0),('twoloop',256,0),('fast',192,-1.5),('twoloop',256,-1.5),('fast',256,-3),('twoloop',224,-3),('fast',320,-3),('twoloop',320,-3)):
        e=f'{tmp}/e.aac';subprocess.run(['ffmpeg','-v','error','-y','-i',a,'-af',f'volume={db}dB','-c:a','aac','-aac_coder',coder,'-b:a',f'{br}k','-ar',str(SR),'-ac','2','-f','adts',e],check=True)
        d=rd(e,2);N_=min(len(w),len(d)-1024);er=float(np.abs(d[1024:1024+N_]-w[:N_]*10**(db/20)).max())
        if best is None or er<best[0]:os.replace(e,f'{tmp}/best.aac');best=(er,coder,br,db)
        if er<.07:break
    print('aac',best,'lines',len(busy),flush=True)
    if best[0]>.13:raise SystemExit('sound has pops')
    return f'{tmp}/best.aac'
def trial(seed,frames):                          # the same war without pictures: is it a good one?
    m=Sim(seed,frames);two=None;lead=[];cur=-1;since=0
    while sum(m.alive)>1 and m.t<frames*1.5:
        m.step();b=int(m.c[1:13].argmax())
        if b!=cur:
            if m.t-since>0:cur,since=b,m.t;lead.append(m.t)
        if two is None and sum(m.alive)==2:two=m.c[1:13].max()/m.c[1:13].sum()
    ok=sum(m.alive)==1 and two<.90 and frames*.75<m.t;return ok,m.t,two,len(lead),E[m.alive.index(True)][0]
def new_sim(num):
    """wars from 101: the winners take turns (every empire wins equally often); a seed is taken in which that empire really reaches the final"""
    want=[0,9,4,2,8,11,7,5,1,6,3,10][num%12];best=None
    for q in range(40):
        seed=num*100+q;fr=int(np.random.default_rng(seed).integers(5000,5900));m=Drama(seed,fr,want)
        while sum(m.alive)>2 and m.t<fr*1.6:
            m.step()
            if not m.alive[want]:break
        if sum(m.alive)!=2 or not m.alive[want]:continue
        t2=m.t
        while sum(m.alive)>1 and m.t<t2+30*130:m.step()
        d=(m.t-t2)/30;ok=sum(m.alive)==1 and m.alive[want];print('try',seed,E[want][0],m.kind,'duel %.0f s, all %.0f s'%(d,m.t/30),ok,flush=True)
        if ok and (d>14 or m.kind=='plain' and d>9) and m.t<30*330:return seed,fr,want
        if ok:best=(seed,fr,want)
    return best
def make(num,out,vd,frames=None,crf='24'):
    if num>100:frames=1
    t0=time.time();frames=frames or int(np.random.default_rng(num).integers(5400,6700));best=None
    for q in range(9 if num<=100 else 0):
        r=trial(num*100+q,frames);print('trial',num*100+q,r,flush=True)
        if r[0]:best=num*100+q;break
        if best is None and r[1]<frames*1.49 and r[2]:best=num*100+q
    if num>100:best,frames,want=new_sim(num)
    s=Film(Sim(best,frames) if num<=100 else Drama(best,frames,want),0);tmp=tempfile.mkdtemp();vf=f'{tmp}/v.ts'
    p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1920x1080','-r','30','-i','-','-c:v','libx264','-preset','veryfast','-threads','2','-profile:v','high','-level','4.1','-pix_fmt','yuv420p','-crf',crf,'-maxrate','3300k','-bufsize','6600k','-g','60','-keyint_min','60','-sc_threshold','0','-bf','2',
        '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-f','mpegts',vf],stdin=subprocess.PIPE)
    n=0;lead=[];cur=None;cand=None
    while s.win is None or s.m.t<s.win+FPS*8:
        p.stdin.write(s.frame().tobytes());n+=1
        if s.win is None and s.m.t>300:
            b=int(s.m.c[1:13].argmax())
            if cur is None:cur=b
            if b==cur:cand=None
            elif cand is None or cand[0]!=b:cand=(b,s.m.t)
            elif s.m.t-cand[1]>60:cur=b;cand=None;lead.append((s.m.t/FPS,E[b][0]))
        if n%900==0:print(n,'frames %.0f s'%(time.time()-t0),flush=True)
        if n>max(frames*1.7,30*345):raise SystemExit('war without end')
    p.stdin.close()
    if p.wait():raise SystemExit('ffmpeg failed')
    ev=dict(n=n,fall=[(a/FPS,E[b][0]) for a,b in s.m.fall],win=(s.win/FPS,E[s.wi][0]),surge=[(a/FPS,E[b][0]) for a,b in s.m.surge],lead=lead)
    if num>100:ev.update(tag=[(a/FPS,E[b][0],k) for a,b,k in s.m.tag],cb=s.m.least[0 if s.wi==s.m.a else 1]<.2);print('kind',s.m.kind,ev['tag'],flush=True)
    a=sound(ev,num,vd,tmp);o=f'{out}/war-{num:03d}.ts';subprocess.run(['ffmpeg','-v','error','-y','-i',vf,'-i',a,'-map','0:v','-map','1:a','-c','copy','-t','%.4f'%(n/FPS),'-f','mpegts',o],check=True)
    print(num,'winner',ev['win'],'%.0f s long, made in %.0f s, %d MB'%(n/FPS,time.time()-t0,os.path.getsize(o)>>20),flush=True);return ev
if __name__=='__main__':
    if sys.argv[1]=='voices':voices(sys.argv[2])
    elif sys.argv[1]=='make':os.makedirs(sys.argv[3],exist_ok=True);make(int(sys.argv[2]),sys.argv[3],sys.argv[4])
    elif sys.argv[1]=='trial':
        for q in range(int(sys.argv[2]),int(sys.argv[3])):t=time.time();print(q,trial(q,7000),'%.0f s'%(time.time()-t),flush=True)
    elif sys.argv[1]=='still':
        s=Film(Sim(int(sys.argv[2]),7000),0);ts=[int(float(x)*30) for x in sys.argv[3].split(',')];o=[]
        for k in range(max(ts)+1):
            f=s.frame()
            if k in ts:o.append(cv2.resize(f,(960,540),interpolation=cv2.INTER_AREA))
        cv2.imwrite(sys.argv[4],cv2.cvtColor(np.vstack([np.hstack(o[i:i+2]) for i in range(0,len(o)-1,2)]),cv2.COLOR_RGB2BGR))
