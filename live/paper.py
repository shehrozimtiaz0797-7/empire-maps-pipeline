"""LIVE quiz clips in the PAPER style (owner chose it on 27 Dec 2026: "hn sai hai set kar do"). Same questions, voice rules, length (51.2 s) and file format as quiz.py.
  python paper.py make <i> <out.ts>        FAKE_TTS=1: silent voice for tests
  python paper.py still <i> <t,t,..> <out-prefix>
Needs: questions.json (quiz.py list), topo.png (NASA height picture, npm three-globe), Fredoka-600.ttf / Fredoka-700.ttf (npm @fontsource/fredoka, OFL), paper.so (gcc -O3 -shared -fPIC paper.c)."""
import sys,os,json,math,ctypes as C,subprocess,tempfile,time,numpy as np,cv2
from PIL import Image,ImageDraw,ImageFont
import quiz
from quiz import HERE,FPS,DUR,N,SR,T,E,yshow
cv2.setNumThreads(1);Fo=lambda s,w=700:ImageFont.truetype(os.path.join(HERE,f'Fredoka-{w}.ttf'),s)
W,H=1920,1080;LW,LH=2112,1188
lib=C.CDLL(os.path.join(HERE,'paper.so'));P=lambda a:a.ctypes.data_as(C.c_void_p)
rng=np.random.default_rng(11);cl=lambda x,a=0,b=1:min(max(x,a),b)
def ease(x):x=cl(x);return x*x*(3-2*x)
def eout(x):x=cl(x);return 1-(1-x)**3
def back(x,c=1.5):x=cl(x);return 1+(c+1)*(x-1)**3+c*(x-1)**2
mix=lambda a,b,t:a+(b-a)*t
soft=lambda m,s=2.,g=2.2:np.clip((cv2.GaussianBlur(m,(0,0),s).astype(np.float32)-127)*g+127,0,255).astype(np.uint8)
# ---- paper
def nz(w,h,s,a):return cv2.resize(rng.normal(0,a,(int(h/s)+3,int(w/s)+3)).astype(np.float32),(w,h),interpolation=cv2.INTER_CUBIC)
def tex(w,h,k=1.):
    n=nz(w,h,1,1.0);n=cv2.GaussianBlur(n,(0,0),.8)*4.2
    fib=np.zeros((h,w),np.float32)
    for _ in range(int(w*h/2600)):
        x,y=rng.integers(0,w),rng.integers(0,h);a=rng.uniform(0,6.3);l=rng.uniform(6,20);cv2.line(fib,(int(x),int(y)),(int(x+l*math.cos(a)),int(y+l*math.sin(a))),float(rng.choice([-7,8])),1,cv2.LINE_AA)
    return k*(n+fib*.75+nz(w,h,5,2.2)+nz(w,h,120,3.5))
class Piece: pass
def piece(mask,col,torn=0,bev=1.,pad=0,art=None,rim=None,sb=9):
    """mask uint8 -> paper with a cut edge and its own shadow"""
    if pad:mask=cv2.copyMakeBorder(mask,pad,pad,pad,pad,cv2.BORDER_CONSTANT);art=None if art is None else cv2.copyMakeBorder(art,pad,pad,pad,pad,cv2.BORDER_REPLICATE)
    h,w=mask.shape;c=np.empty((h,w,3),np.float32);c[:]=col
    if art is not None:c=art.astype(np.float32)
    c=c+tex(w,h)[...,None]*(1 if np.mean(col)>90 else .7)
    if torn:
        d=cv2.distanceTransform((mask>127).astype(np.uint8),cv2.DIST_L2,5);r=np.clip(torn+nz(w,h,7,torn*.45)+nz(w,h,2.5,torn*.2)-d,0,1)[...,None];c=c*(1-r)+(np.array([252,249,242])+tex(w,h,.6)[...,None])*r
    m=cv2.GaussianBlur(mask.astype(np.float32),(0,0),1.6);gx=cv2.Sobel(m,cv2.CV_32F,1,0)+cv2.Sobel(m,cv2.CV_32F,0,1);c+=np.clip(gx*.10*bev,-34,46)[...,None]
    a=mask.astype(np.float32)[...,None]/255;p=Piece();p.im=np.ascontiguousarray(np.dstack([np.clip(c,0,255)*a,mask]).astype(np.uint8));p.sh=cv2.GaussianBlur(mask,(0,0),sb);p.w,p.h=w,h;return p
def _w(src,M,fl=cv2.INTER_LINEAR):
    h,w=src.shape[:2];q_=np.array([[0,0,1],[w,0,1],[0,h,1],[w,h,1]])@M.T;x0,y0=np.floor(q_.min(0)).astype(int)-1;x1,y1=np.ceil(q_.max(0)).astype(int)+1;x0,y0=max(0,x0),max(0,y0);x1,y1=min(W,x1),min(H,y1)
    if x1-x0<2 or y1-y0<2:return None
    M=M.copy();M[0,2]-=x0;M[1,2]-=y0;return np.ascontiguousarray(cv2.warpAffine(src,M,(int(x1-x0),int(y1-y0)),flags=fl)),int(x0),int(y0)
def put(f,p,cx,cy,sc=1.,ang=0.,z=0.,al=1.,sh=.42,sx=1.):
    if al<=.004:return
    s=sc*(1+.28*z);a=math.radians(ang);c,n=math.cos(a)*s,math.sin(a)*s
    def M(cx,cy):return np.array([[c*sx,n,cx-c*sx*p.w/2-n*p.h/2],[-n*sx,c,cy+n*sx*p.w/2-c*p.h/2]])
    o=5+z*70;r=_w(p.sh,M(cx+o*.8,cy+o*1.15))
    if r and sh:lib.shade(P(f),W,P(r[0]),r[0].shape[1],r[0].shape[0],r[1],r[2],int(256*sh*al/(1+1.6*z)),14,30,44)
    r=_w(p.im,M(cx,cy))
    if r:lib.blend(P(f),W,P(r[0]),r[0].shape[1],r[0].shape[0],r[1],r[2],int(256*al))
def txt(d,xy,s,f,c,an='mm'):d.text(xy,s,font=f,fill=c,anchor=an)
def strip(w,h,col,draw=None,torn=5,j=5):
    n=int(w/26);X=np.linspace(0,w,n);t=[(x+30,30+rng.uniform(-j,j)*.8) for x in X];b=[(x+30,30+h+rng.uniform(-j,j)*.8) for x in X[::-1]];r=[(30+w+rng.uniform(-j,j),30+h*k) for k in (.2,.4,.6,.8)];l=[(30+rng.uniform(-j,j),30+h*k) for k in (.8,.6,.4,.2)]
    m=np.zeros((h+60,w+60),np.uint8);cv2.fillPoly(m,[np.round(np.array(t+r+b+l)*16).astype(np.int32)],255,cv2.LINE_AA,4);a=Image.new('RGB',(w+60,h+60),col)
    if draw:draw(ImageDraw.Draw(a),w+60,h+60)
    return piece(m,col,torn=torn,art=np.asarray(a),sb=7)
INK=(34,42,58)
OC=[(255,138,126),(255,206,96),(120,212,178),(182,164,250)];GREEN=(46,170,104);WHITE=(255,253,247);YEL=(255,205,70);RED=(226,74,46)
def yt(y):return '%d AD'%y if 0<y<1000 else yshow(y)
def fitf(s,size,w,wt=700,lo=20):
    while size>lo and Fo(size,wt).getlength(s)>w:size-=1
    return size
def halves(s):
    w=s.split()
    if len(w)<2:return [s]
    j=min(range(1,len(w)),key=lambda j:abs(len(' '.join(w[:j]))-len(' '.join(w[j:]))));return [' '.join(w[:j]),' '.join(w[j:])]
def label(s,size,h,col,ink,maxw,wt=700,torn=5,pad=70):
    size=fitf(s,size,maxw-pad,wt);return strip(int(Fo(size,wt).getlength(s))+pad,h,col,lambda d,w,h:txt(d,(w/2,h/2+1),s,Fo(size,wt),ink),torn)
def clue(k,v,maxw=900):
    a=Fo(34,600);sz=fitf(v,48,maxw-90-a.getlength(k));w=int(a.getlength(k)+Fo(sz).getlength(v))+84
    def dr(d,W_,H_):txt(d,(62,H_/2+2),k,a,(120,112,100),'lm');txt(d,(62+a.getlength(k)+18,H_/2),v,Fo(sz),INK,'lm')
    return strip(w,84,WHITE,dr,4)
def opt(o,i,ok):
    s1=fitf(o,46,316);L=[o] if s1>=38 else halves(o);sz=s1 if len(L)==1 else min(fitf(x,40,316) for x in L)
    def dr(d,w,h):
        for n,x in enumerate(L):txt(d,(138,h/2+1+(n-(len(L)-1)/2)*(sz+2)),x,Fo(sz),(255,255,255) if ok else INK,'lm')
    p=strip(440,122,GREEN if ok else OC[i],dr,5);m=np.zeros((110,110),np.uint8);cv2.circle(m,(55*16,55*16),40*16,255,-1,cv2.LINE_AA,4);a=Image.new('RGB',(110,110),WHITE);txt(ImageDraw.Draw(a),(55,55),'ABCD'[i],Fo(58),GREEN if ok else INK);c=piece(m,WHITE,art=np.asarray(a),sb=4)
    x0,y0=27,p.h//2-55;A=p.im[y0:y0+110,x0:x0+110];s=np.roll(c.sh,(4,3),(0,1))[...,None]/255.*.35;A[...,:3]=A[...,:3]*(1-s);k=c.im[...,3:]/255.;A[...,:3]=(A[...,:3]*(1-k)+c.im[...,:3]).astype(np.uint8);return p
def fact(s):
    f=fitf(s,46,1040,600)
    if f>=40:L=[s]
    else:
        L=halves(s);f=min(fitf(x,42,1040,600) for x in L)
    w=int(max(Fo(f,600).getlength(x) for x in L))+80
    def dr(d,W_,H_):
        for n,x in enumerate(L):txt(d,(W_/2,H_/2+1+(n-(len(L)-1)/2)*(f+4)),x,Fo(f,600),INK)
    return strip(w,92 if len(L)==1 else 124,YEL,dr,5)
def disc(n,c):
    m=np.zeros((250,250),np.uint8);p=[(125+(104+rng.uniform(-2,2))*math.cos(a),125+(104+rng.uniform(-2,2))*math.sin(a)) for a in np.linspace(0,2*math.pi,60)[:-1]];cv2.fillPoly(m,[np.round(np.array(p)*16).astype(np.int32)],255,cv2.LINE_AA,4);a=Image.new('RGB',(250,250),c);txt(ImageDraw.Draw(a),(125,127),str(n),Fo(150),(255,253,247));return piece(m,c,torn=5,art=np.asarray(a),sb=8)
def poly(w,h,pts,col,**k):m=np.zeros((h,w),np.uint8);cv2.fillPoly(m,[np.round(np.array(pts)*16).astype(np.int32)],255,cv2.LINE_AA,4);return piece(m,col,**k)
def boat(c):
    b=poly(130,120,[(14,78),(116,78),(96,108),(34,108)],c,sb=5);s=poly(130,120,[(62,10),(62,72),(108,72)],(255,253,247),sb=4);s2=poly(130,120,[(56,22),(56,72),(24,72)],(255,232,190),sb=4)
    for p in (s2,s):
        k=p.im[...,3:]/255.;b.im[...,:3]=(b.im[...,:3]*(1-k)+p.im[...,:3]).astype(np.uint8);b.im[...,3]=np.maximum(b.im[...,3],p.im[...,3]);b.sh=np.maximum(b.sh,p.sh)
    return b
def cloud(w):
    h=int(w*.5);m=np.zeros((h+50,w+50),np.uint8)
    for x,y,r in ((.22,.68,.2),(.42,.46,.29),(.66,.52,.25),(.82,.72,.17),(.5,.74,.22)):cv2.circle(m,(int((25+x*w)*16),int((20+y*h)*16)),int(r*w*.86*16*.8),255,-1,cv2.LINE_AA,4)
    cv2.rectangle(m,(int(25+w*.16),int(20+h*.7)),(int(25+w*.86),int(22+h*.86)),255,-1);m[int(25+h*.86):]=0;return piece(soft(m,3,2),(255,253,248),sb=12)

def crown():
    r=poly(300,220,[(40,180),(24,64),(92,116),(150,30),(208,116),(276,64),(260,180)],YEL,torn=0,sb=8)
    for x,c in ((92,RED),(150,(46,170,150)),(208,RED)):
        g=np.zeros((220,300),np.uint8);cv2.circle(g,(x,152),13,255,-1,cv2.LINE_AA);p=piece(g,c,sb=3);k=p.im[...,3:]/255.;r.im[...,:3]=(r.im[...,:3]*(1-k)+p.im[...,:3]).astype(np.uint8)
    return r
def mount(s,c1,c2):
    w,h=int(s*1.5),int(s);m=np.zeros((h+16,w+16),np.uint8);pk=(8+w*rng.uniform(.42,.58),8);cv2.fillPoly(m,[np.int32([[8,h+8],[pk[0],pk[1]],[w+8,h+8]])],255,cv2.LINE_AA);a=np.empty((*m.shape,3),np.float32);a[:]=c1
    cv2.fillPoly(a,[np.int32([[pk[0],pk[1]],[w+8,h+8],[pk[0]+w*.08,h+8]])],[float(v) for v in c2]);k=.34;cv2.fillPoly(a,[np.int32([[pk[0],pk[1]-3],[pk[0]+(w+8-pk[0])*k+2,8+h*k],[pk[0]+w*.06,8+h*k*.75],[pk[0]-w*.03,8+h*k*1.15],[pk[0]-(pk[0]-8)*k-2,8+h*k]])],(255,253,246));return piece(m,c1,art=a,sb=4,bev=.8)
def bake(dst,p,x,y,s=.4,o=3):   # glue a small piece on a layer (premultiplied RGBA), only where the layer has paper
    x0,y0=int(x-p.w/2),int(y-p.h/2)
    if x0<0 or y0<0 or x0+p.w+o>LW or y0+p.h+o>LH:return
    A=dst[y0:y0+p.h,x0:x0+p.w];k=A[...,3:]/255.;sh=np.zeros((p.h,p.w));sh[o:,o:]=p.sh[:-o,:-o];A[...,:3]=(A[...,:3]*(1-sh[...,None]/255.*s)).astype(np.uint8);a=p.im[...,3:]/255.*k;A[...,:3]=(A[...,:3]*(1-a)+p.im[...,:3]*k).astype(np.uint8)
def drop(t,t0,d=.42):u=cl((t-t0)/d);return u,(1-u*u*(3-2*u)) if u<1 else 0.   # comes down on the table
def settle(t,t0,a=3.):u=t-t0;return a*math.exp(-u*9)*math.sin(u*38) if u>0 else 0
def boil(t,k,a=.35):return np.random.default_rng(int(t*6)*97+k).uniform(-a,a)
SAFE=(230,250,1690,860)                 # screen window that stays free of titles and answers

class Scene:
    def __init__(s,q):
        global rng;rng=np.random.default_rng(1000+q['tune']*7+abs(q['year']));s.q=q;names=set(E[q['id']]['names'])
        ys=q['all'] if len(q['all'])<7 else sorted(set([q['all'][0],q['year'],q['all'][-1]]+q['all'][::2]))[:7]
        s.ys=ys=ys if q['year'] in ys else sorted(ys+[q['year']]);s.at=ys.index(q['year']);mine=lambda y:[f for f in quiz.feats(y) if quiz.mine(f,names)]
        # view: the same rule as quiz.layers, but the empire has to fit between the title and the answers
        m=quiz.grid(mine(q['year'])).astype(float)*quiz.COS[:,None]
        for y in ys:m+=.15*quiz.grid(mine(y))*quiz.COS[:,None]
        def pct(v,off):c=np.cumsum(v)/v.sum();return off+.1*np.searchsorted(c,.006),off+.1*np.searchsorted(c,.994)
        col=m.sum(0);w0=pct(col,-180);w1=pct(np.r_[col[800:],col[:800]],-100);lo,hi=w1 if (w1[1]-w1[0])<.7*(w0[1]-w0[0]) else w0
        t,b=pct(m.sum(1),0);t,b=90-t,90-b;lc=float(np.clip((b+t)/2,-55,58));k=math.cos(math.radians(lc));z=1/1.1
        ppd=min(1240/z/max((hi-lo)*k,1),520/z/max(t-b,1),58);ppd=max(ppd,LW/(360*k));cx,cy=(lo+hi)/2,(b+t)/2-8/ppd;half=LH/2/ppd
        cy=float(np.clip(cy,-84+half,84-half)) if half<84 else 0.
        pr=lambda r,o:np.round(np.c_[(r[:,0]+o-cx)*k*ppd+LW/2,(cy-r[:,1])*ppd+LH/2]*16).astype(np.int32)
        def ras(fs,line=0):
            m=np.zeros((LH,LW),np.uint8)
            for f in fs:
                for rr in quiz.polys(f.get('geometry')):
                    for o in (-360,0,360):
                        pp=[pr(r,o) for r in rr];a=pp[0]
                        if a[:,0].max()<0 or a[:,0].min()>LW*16 or a[:,1].max()<0 or a[:,1].min()>LH*16:continue
                        if line:cv2.polylines(m,pp,True,255,line,cv2.LINE_AA,4)
                        else:cv2.fillPoly(m,pp,255,cv2.LINE_AA,4)
            return m
        land0=ras(quiz.feats(2010));land=soft(np.maximum(land0,ras(quiz.feats(q['year']))),1.8);emp=[soft(ras(mine(y)),1.6) for y in ys];un=np.maximum.reduce(emp)
        for e in emp:land=np.maximum(land,e)
        # height, for the paper mountains
        yy,xx=np.mgrid[0:LH,0:LW].astype(np.float32);hm=cv2.imread(os.path.join(HERE,'topo.png'),0).astype(np.float32)/255;lat=cy-(yy-LH/2)/ppd
        hl=cv2.remap(cv2.GaussianBlur(hm,(0,0),1.2),((((xx-LW/2)/(k*ppd)+cx+180)/360*2048)%2047.).astype(np.float32),((90-lat)/180*1024).astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
        d0=cv2.distanceTransform((land<128).astype(np.uint8),cv2.DIST_L2,5);wob=cv2.GaussianBlur(nz(LW,LH,34,9),(0,0),5);full=np.full((LH,LW),255,np.uint8)
        s.sea=[piece(full,(36,112,132))]+[piece(np.clip((r-d0+wob)*90,0,255).astype(np.uint8),c,sb=8) for r,c in ((74,(50,142,156)),(44,(82,176,180)),(19,(138,208,198)))]
        ok=(hl>np.where(un>128,.085,.17))&(cv2.erode(land,np.ones((25,25)))>200)&(np.abs(lat)<72);c=np.argwhere(ok);pts=[]
        if len(c):
            sc=hl+rng.normal(0,.012,hl.shape).astype(np.float32);c=c[rng.permutation(len(c))[:9000]];c=c[np.argsort(-sc[c[:,0],c[:,1]])];cnt=[0,0]
            for y,x in c:
                i=int(emp[s.at][y,x]>128)
                if cnt[i]>=(26 if i else 52):continue
                if all((x-a)**2+((y-b_)*1.4)**2>(52 if i else 66)**2 for a,b_,_,_ in pts):pts.append((x,y,26+44*cl(float(hl[y,x]))+rng.uniform(-3,3),int(rng.integers(1<<30))));cnt[i]+=1
            pts.sort(key=lambda v:v[1])
        ein=[cv2.erode(e,np.ones((31,31))) for e in emp];eo=[cv2.dilate(e,np.ones((55,55))) for e in emp]
        def mounts(dst,c1,c2,test):
            global rng;st=rng
            for x,y,sz,sd in pts:
                if test(y,x):rng=np.random.default_rng(sd);bake(dst,mount(sz,c1,c2),x,y)
            rng=st
        txl=tex(LW,LH)
        def flat(j):
            b_=cv2.GaussianBlur(ras(quiz.feats(ys[j]),2),(0,0),.7)[...,None]/255.*.75;la=np.empty((LH,LW,3),np.float32);la[:]=(250,234,200);la=la*(1-b_)+np.array([214,186,140])*b_
            p=piece(land,(250,234,200),art=la,sb=10);mounts(p.im,(196,206,140),(140,160,96),lambda y,x:eo[j][y,x]<100);return p
        def empire(e,ei,col,c1,c2):
            r=piece(cv2.dilate(e,cv2.getStructuringElement(2,(13,13))),WHITE,sb=11);a=np.empty((LH,LW,3),np.float32);a[:]=col;p=piece(e,col,art=a,sb=6);im=r.im;sh=np.roll(p.sh,(3,3),(0,1))[...,None]/255.*.3
            im[...,:3]=im[...,:3]*(1-sh);k_=p.im[...,3:]/255.;im[...,:3]=(im[...,:3]*(1-k_)+p.im[...,:3]).astype(np.uint8);mounts(im,c1,c2,lambda y,x:ei[y,x]>200);return r
        s.land=flat(s.at);s.red=empire(emp[s.at],ein[s.at],(236,84,56),(250,128,92),(196,58,40));s.gold=[empire(emp[j],ein[j],(250,188,44),(255,218,110),(222,146,24)) for j in range(len(ys))]
        global W,H;w,h=W,H;W,H=LW,LH;s.flat=[]
        try:
            f=np.zeros((LH,LW,3),np.uint8)
            for p in s.sea:put(f,p,LW/2,LH/2)
            for j in range(len(ys)):g=f.copy();put(g,s.land if j==s.at else flat(j),LW/2,LH/2);s.flat.append(g)
        finally:W,H=w,h
        # boats: open sea inside the window, far from each other; clouds: away from the empire
        S=lambda x,y:((x-W/2)/z+LW/2,(y-H/2)/z+LH/2);s.boats=[];d1=d0.copy();msk=np.zeros_like(d1);a_=S(90,270);b_=S(1830,850);msk[int(a_[1]):int(b_[1]),int(a_[0]):int(b_[0])]=1;d1*=msk
        for col_ in ((206,92,60),(92,84,150)):
            y,x=np.unravel_index(int(np.argmax(np.minimum(d1,150)+rng.uniform(0,25,d1.shape)*(d1>40))),d1.shape)
            if d1[y,x]>44:s.boats.append((boat(col_),(x-LW/2)*z+W/2,(y-LH/2)*z+H/2,min(1,d1[y,x]/95),min(34,d1[y,x]*.25)));cv2.circle(d1,(int(x),int(y)),420,0,-1)
        un_=cv2.GaussianBlur(un,(0,0),30).astype(np.float32);s.clouds=[];used=[(b[1],b[2]) for b in s.boats]
        for w_ in (320,250,280):
            best=None
            for _ in range(60):
                x,y=rng.uniform(120,1800),rng.uniform(290,820);u=S(x,y);o=un_[int(cl(u[1],0,LH-1)),int(cl(u[0],0,LW-1))]+sum(300 for a,b_ in used if abs(a-x)<430 and abs(b_-y)<190)+rng.uniform(0,20)
                if best is None or o<best[0]:best=(o,x,y)
            if best[0]<60:used.append(best[1:]);s.clouds.append((cloud(w_),*best[1:]))
        # strips
        s.title=strip(900,136,YEL,lambda d,w,h:txt(d,(w/2,h/2+2),('Which empire is this?','Can you name this empire?')[q['tune']%2],Fo(82 if q['tune']%2==0 else 66),INK),6)
        s.year=[label(yt(y),76,118,WHITE,RED,460,pad=80) for y in ys];s.size=clue('Size',q['size']);s.lands=clue('Today',', '.join(q['lands']),1300);s.hint=label('Type A, B, C or D in the chat',34,72,WHITE,INK,700,600,4)
        s.op=[opt(o,i,False) for i,o in enumerate(q['options'])];s.ok=opt(q['options'][q['answer']],q['answer'],True)
        s.name=label(q['name'],128,164,WHITE,RED,1150,torn=8,pad=150);s.fact=fact(q['fact']);s.next=label(('Next empire coming up','Subscribe: new maps every day')[q['tune']%2],42,84,WHITE,INK,900)
        cs=[(46,170,150),(246,160,40),(92,84,150),(230,76,60)];s.disc={n:disc(n,RED if n<4 else cs[n%4]) for n in range(1,11)};s.crown=crown()
        s.con=[poly(34,34,[(5,8),(28,5),(30,27),(8,29)],c,sb=3) for c in OC+[WHITE,RED]];s.cf=[(rng.uniform(0,W),rng.uniform(-800,-30),rng.uniform(210,420),rng.uniform(0,360),rng.uniform(-260,260),int(rng.integers(0,6)),rng.uniform(.7,1.3),rng.uniform(0,6)) for _ in range(90)]
        ci=Image.new('L',(760,26),0);ImageDraw.Draw(ci).text((380,13),'Borders are approximate · historical-basemaps, A. Ourednik (GPL-3.0)',font=Fo(18,600),fill=255,anchor='mm');s.cr=np.asarray(ci).copy();s.crb=strip(700,30,WHITE,None,2,2)
        s.cover=poly(2500,1300,[(40+rng.uniform(-14,14),y) for y in np.linspace(20,1280,40)]+[(2460+rng.uniform(-14,14),y) for y in np.linspace(1280,20,40)],YEL,torn=9,sb=14)
        s.g0=T['reveal']+4.2;s.step=min(2.3,9.2/max(1,len(ys)))
    def grow(s,t):                     # after the answer: which year is on the table (index, time it came)
        if t<s.g0 or len(s.ys)<2:return s.at,None,s.at
        k=int((t-s.g0)/s.step);k1=min(k,len(s.ys)-1);return k1,s.g0+k1*s.step,(k1-1 if k1 else s.at)
    def frame(s,t):
        q=s.q;ET=2.55;RV=T['reveal'];OPT=T['opts'];z=(1/1.1)*(1+.06*ease(t/DUR));cx,cy=W/2+6*math.sin(t*.3),H/2+4*math.cos(t*.23)
        if t>ET+.36:cy+=5*math.exp(-(t-ET-.36)*9)*math.sin((t-ET)*70)
        gi,gt,gp=s.grow(t);warp=lambda im:np.ascontiguousarray(cv2.warpAffine(im,np.array([[z,0,cx-z*LW/2],[0,z,cy-z*LH/2]]),(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE))
        if t<2.15:
            f=np.empty((H,W,3),np.uint8);f[:]=(24,82,100)
            for k,p in enumerate(s.sea+[s.land]):
                t0=[-1,.05,.3,.55,.95][k];u=eout((t-t0)/.6)
                if t<t0:continue
                dx,dy=[(0,0),(-1,.2),(1,-.2),(-.3,-1),(.2,1)][k];put(f,p,cx+dx*2000*(1-u),cy+dy*1250*(1-u),z,(1-u)*4*(dx or dy),.5*(1-u))
        else:
            u=1 if gt is None else ease((t-gt)/.35);f=warp(s.flat[gi] if u>=1 else cv2.addWeighted(s.flat[gp],1-u,s.flat[gi],u,0))
        for k,(p,x,y,sc,am) in enumerate(s.boats):
            if t>1.9:put(f,p,x+am*math.sin((t-2)*.22+k*2),y+4*math.sin(t*1.7+k*2),sc*back((t-1.9-k*.15)/.4)*z*1.1,5*math.sin(t*1.5+k),0,1)
        if t>ET:
            r=(t-RV)/.5
            if r<=0:u,zz=drop(t,ET);put(f,s.red,cx,cy-40*zz,z,3*zz+settle(t,ET+.42,.35),zz,min(1,u*4),.5)
            elif gt is None:j=math.sin(math.pi*cl(r))*.16;put(f,s.red if r<.5 else s.gold[s.at],cx,cy-84*j,z,0,j+.012,1,.5)
            else:                       # the old shape is lifted off, the next one is put down
                u,zz=drop(t,gt,.34)
                if u<1:v=cl((t-gt)/.3);put(f,s.gold[gp],cx,cy-60*v,z,0,.22*v,1-v,.4)
                put(f,s.gold[gi],cx,cy-24*zz,z,1.2*zz*(-1)**gi,.5*zz+.012,min(1,u*3),.5)
        for k,(p,x,y) in enumerate(s.clouds):
            if t>1.7:put(f,p,x+30*math.sin(t*.13+k*2)+(1-eout((t-1.7-k*.12)/.8))*(700 if x>W/2 else -700),y+4*math.sin(t*.8+k),.9,1.2*math.sin(t*.7+k),.34,1,.30)
        out=ease((t-RV)/.35)
        def fly(p,t0,x,y,an,k,al=1,sc=1.,dx=0,dy=0,rot=0):
            if t<t0:return
            u,zz=drop(t,t0);put(f,p,x+dx,y+dy-90*zz,sc,an+9*zz*(-1)**k+settle(t,t0+.4,1.2)+boil(t,k)+rot,zz,min(1,u*5)*al)
        yx=W-46-s.year[s.at].w/2+30
        if out<1:
            fly(s.title,.25,506,106,1.4,1,dy=-320*out,rot=-8*out);fly(s.size,T['size'],70+s.size.w/2-30,222,-1,4,dy=-420*out,rot=6*out)
            fly(s.lands,T['lands'],W/2,866 if t>OPT-.4 else 980,.6,5,dy=60*out,al=1-out) if t<OPT-.4 or t>OPT-.0 else put(f,s.lands,W/2,mix(980,866,ease((t-OPT+.4)/.4)),1,.6)
            fly(s.year[s.at],T['year']+1.3,yx,104,-3,2,dy=-320*out,rot=8*out)
        for i in range(4):
            x=W/2+(i-1.5)*468;y=982;an=(-1.4,1.0,-.8,1.5)[i];t0=OPT+.15+i*.5
            if t<RV:fly(s.op[i],t0,x,y,an,10+i)
            elif i==q['answer']:r=(t-RV)/.4;x=mix(x,268,ease((t-RV-.8)/.6));put(f,s.ok,x,y-8*eout(r),1+.12*math.sin(math.pi*cl(r))+.03*eout(r),an*.3+boil(t,10+i,.25),.10*math.sin(math.pi*cl(r)))
            else:r=cl((t-RV-.1-.1*i)/.7);put(f,s.op[i],x+(-1)**i*60*r,y+260*r*r,1,an+(-1)**i*26*r,.1*r)
        c0=RV-10
        if c0<=t<RV:
            n=10-int(t-c0);u=(t-c0)%1;a0=back((t-c0)/.35) if t<c0+.4 else 1
            for m in range(max(1,n-3),n+1):
                if m==n and u>.72:v=(u-.72)/.28;put(f,s.disc[m],1752+260*v*v,372-60*v+260*v*v,.92,30*v,.4*v,1-v*.3)
                else:
                    k=n-m
                    if k<3 or u>.72:put(f,s.disc[m],1752+min(k,3)*6,372+min(k,3)*6,.92*a0*(1+(.10*(1-eout(u/.25)) if m==n else 0)),(-4,5,-2,3)[m%4]+boil(t,20+m,.4))
        if T['count']-1.6<t<RV+.3:fly(s.hint,T['count']-1.6,W-60-s.hint.w/2+30,104+112 if t<c0-.2 else 104+112,-.6,3,dy=-420*out)
        if t>RV:
            nx=W/2-90 if s.name.w>1000 else W/2-40;fly(s.name,RV+.05,nx,104,-1.,30);fly(s.crown,RV+.55,nx-s.name.w/2+16,92,-14,32,sc=.74);fly(s.fact,RV+1.4,mix(520,W-20,.5),978,.6,31)
            if gt is None:fly(s.year[s.at],RV+.9,yx,104,-3,2)
            else:
                g=s.year[gi];x_=W-46-g.w/2+30;v=cl((t-gt)/.3)
                if v<1:put(f,s.year[gp],W-46-s.year[gp].w/2+30,104-160*v*v,1,-3+10*v,.2*v,1-v)
                fly(g,gt,x_,104,-3+gi%2*4,2)
            if t>DUR-5:fly(s.next,DUR-5,mix(520,W-20,.5),874,-.8,33)
            a=t-RV
            if a<8:
                for x,y,v,an,va,c,sc,p_ in s.cf:
                    y2=y+v*a+80*a
                    if -30<y2<H+30:put(f,s.con[c],x+34*math.sin(a*2+p_),y2,sc,an+va*a,.12,1,.25,sx=max(.12,abs(math.cos(a*3.2+p_))))
        al=eout((t-3)/.5)
        if al>0:put(f,s.crb,W/2,H-15,.86,0,0,al*.8,.2);lib.shade(P(f),W,P(s.cr),760,26,W//2-380,H-28,int(250*al),70,58,44)
        if t<.5:put(f,s.cover,mix(1500,W+1400,ease((t+.12)/.6)),H/2,1,2,.05)
        if t>DUR-.5:put(f,s.cover,mix(-1400,W/2,ease((t-DUR+.5)/.45)),H/2,1,2,.05)
        return f
    def cues(s):                        # (time, loudness) of every piece that lands
        o=T['opts'];r=T['reveal'];return [(.25,.8),(2.55,1.2),(T['year']+1.3,.6),(T['size'],.6),(T['lands'],.6)]+[(o+.15+i*.5,.7) for i in range(4)]+[(T['count']-1.6,.4),(r+.05,1.),(r+.55,.5),(r+1.4,.6)]+([(s.g0+i*s.step,.6) for i in range(len(s.ys))] if len(s.ys)>1 else [])+[(DUR-5,.5)]

# --- sound: voice in front, quiet music, paper noises
def sfx(cues,n,speech=()):          # 27 Dec: the owner heard the paper noises as "karr karr", so there are only clean tones now, and none while somebody speaks
    fx=np.zeros(n);t_=lambda d:np.arange(int(d*SR))/SR;talk=lambda t:any(a-.5<t<b+.2 for a,b in speech)
    def put_(x,t):k=int(t*SR);x=x[:n-k];fx[k:k+len(x)]+=x
    def tone(f,d,g,at=.006):t=t_(d);return np.sin(2*np.pi*f*t)*np.exp(-t*(5/d))*np.minimum(1,t/at)*np.minimum(1,(d-t)/.01)*g
    for t0,g in cues:
        if not talk(t0):put_(tone(330,.22,.32*g),t0+.36)                     # a piece lands: soft low tap
    for i in range(10):
        if not talk(T['reveal']-10+i):put_(tone(523 if i<9 else 784,.16,.35+.03*i),T['reveal']-10+i)
    put_(sum(tone(f,1.8,.16) for f in (784,988,1175,1568)),T['reveal']+.02);return fx
def aac(wav,tmp):
    """ffmpeg's AAC encoder sometimes puts loud pops into speech (28 Dec: the owner heard "karr karr"). So: encode in several ways, compare each with the
    original sound and take the one without pops; a clip with pops is never used."""
    dec=lambda f:np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',f,'-ac','2','-ar',str(SR),'-f','f32le','-'],capture_output=True,check=True).stdout,np.float32).reshape(-1,2)
    w=dec(wav);best=None
    for k,(coder,br,db) in enumerate((('fast',192,0),('twoloop',192,0),('fast',224,0),('twoloop',224,0),('fast',256,0),('twoloop',256,0),('fast',192,-1.5),('twoloop',192,-1.5),('fast',256,-2.5),('twoloop',256,-2.5),('fast',192,-4),('twoloop',224,-4))):
        f=f'{tmp}/e{k}.aac';subprocess.run(['ffmpeg','-v','error','-y','-i',wav,'-af',f'volume={db}dB','-c:a','aac','-aac_coder',coder,'-b:a',f'{br}k','-ar',str(SR),'-ac','2','-t',str(DUR),'-f','adts',f],check=True)
        d=dec(f);n=min(len(w),len(d)-1024);e=np.abs(d[1024:1024+n]-w[:n]*10**(db/20)).max()
        if best is None or e<best[0]:best=(float(e),f,(coder,br,db))
        if e<.06:break
    print('aac',best[2],'largest error %.3f'%best[0],flush=True)
    if best[0]>.10:raise SystemExit('sound has pops')
    return best[1]
def resound(q,i,src,out):           # new sound for a clip that exists: the picture is copied
    s=Scene.__new__(Scene);s.q=q;ys=q['all'] if len(q['all'])<7 else sorted(set([q['all'][0],q['year'],q['all'][-1]]+q['all'][::2]))[:7];s.ys=ys if q['year'] in ys else sorted(ys+[q['year']]);s.g0=T['reveal']+4.2;s.step=min(2.3,9.2/max(1,len(s.ys)))
    with tempfile.TemporaryDirectory() as tmp:
        a=aac(quiz.sound(q,i,tmp,sfx(s.cues(),int(DUR*SR),SPEECH)),tmp);subprocess.run(['ffmpeg','-v','error','-y','-i',src,'-i',a,'-map','0:v','-map','1:a','-c','copy','-t',str(DUR),'-f','mpegts',out],check=True)
SPEECH=((.7,3.3),(T['opts']+.2,T['count']+2.4),(T['reveal']+.45,T['reveal']+9.5))
def make(q,i,out):
    t0=time.time();s=Scene(q);t1=time.time()
    with tempfile.TemporaryDirectory() as tmp:
        a=aac(quiz.sound(q,i,tmp,sfx(s.cues(),int(DUR*SR),SPEECH)),tmp)
        p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1920x1080','-r',str(FPS),'-i','-','-i',a,'-map','0:v','-map','1:a','-frames:v',str(N),
            '-c:v','libx264','-preset','veryfast','-profile:v','high','-level','4.1','-pix_fmt','yuv420p','-crf','22','-maxrate','4000k','-bufsize','8000k','-g','60','-keyint_min','60','-sc_threshold','0','-bf','2',
            '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-c:a','copy','-t',str(DUR),'-f','mpegts',out],stdin=subprocess.PIPE)
        for f in range(N):p.stdin.write(s.frame(f/FPS).tobytes())
        p.stdin.close()
        if p.wait():raise SystemExit('ffmpeg failed')
    print(i,q['name'],q['year'],'scene %.0f s, all %.0f s'%(t1-t0,time.time()-t0),os.path.getsize(out)//1024,'KB',flush=True)
if __name__=='__main__':
    Q=json.load(open(os.path.join(HERE,'questions.json')));i=int(sys.argv[2]);q=Q[i]
    if sys.argv[1]=='make':make(q,i,sys.argv[3])
    elif sys.argv[1]=='sound':resound(q,i,sys.argv[3],sys.argv[4])
    else:
        s=Scene(q)
        for t in sys.argv[3].split(','):Image.fromarray(s.frame(float(t))).save('%s-%s.jpg'%(sys.argv[4],t),quality=90)
