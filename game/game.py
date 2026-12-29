"""Shorts test "Guess The Empire" (owner OK 29 Dec 2026: "hn kar lo test"): five maps, 3-2-1, wrong answers fall. Pictures here, sound and film in guess.py; aura.py uses the same tools.
Borders: historical-basemaps by A. Ourednik (GPL-3.0). Earth pictures: NASA."""
import sys,os,math,wave,subprocess,json
D=os.path.dirname(os.path.abspath(__file__))+'/';L=D+'../live/';sys.path.insert(0,L);os.environ['MUSIC_DIR']=L+'../music'
import quiz,cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
W,H,FPS,SR=1080,1920,30,48000
F=lambda s,w=800:ImageFont.truetype(L+f'Barlow-{w}.ttf',s)
G=(255,214,40);DK=(10,12,24)
# (year, names on the map, label on the map, options, right one, level, colour, zoom out factor)
# 30 Dec 2026 (owner: one game a day): every game is a file in game/queue with its own subject, hook, voice and a fact for each answer
from empires import E
SP=json.load(open(os.environ.get('GAME_SPEC',D+'queue/game-01-europe.json')))
MORE={'mali':['Mali'],'songhai':['Songhai'],'gokturk':['Göktürks'],'delhi':['Sultanate of Delhi'],'austria_hungary':['Austro-Hungarian Empire','Austria Hungary'],'poland_lithuania':['Poland-Lithuania','Polish–Lithuanian Commonwealth'],'tiwanaku':['Tiahuanaco Empire'],'wari':['Huari Empire']}
LVL=['EASY','MEDIUM','HARD','EXPERT','IMPOSSIBLE'];COL=[(214,52,48),(22,170,104),(28,168,205),(240,140,40),(176,84,226),(226,70,140),(235,190,40)]
def rnd(i,q):
    ns=MORE.get(q['empire']) or E[q['empire']]['names'];a=quiz.area(quiz.grid([f for f in quiz.feats(q['year']) if quiz.mine(f,ns)]))/1e6
    if a<.05:raise SystemExit('not on the map: %s %s'%(q['empire'],q['year']))
    return (q['year'],ns,q['options'][q['answer']],q['options'],q['answer'],LVL[i],COL[(i+sum(map(ord,SP['id'])))%7],1.12 if a>3 else 1.35 if a>1.5 else 1.8,q['fact'])
R=[rnd(i,q) for i,q in enumerate(SP['rounds'])]
T0=1.9;RD=5.6;ASK=.35;CNT=.95;REV=CNT+2.55;END=3.0;DUR=T0+5*RD+END      # inside a round: tiles land, 3-2-1 from CNT, answer at REV
marble=cv2.cvtColor(cv2.imread(L+'marble.jpg'),cv2.COLOR_BGR2RGB);topo=cv2.imread(L+'topo.png',0)
CX,CY=W/2,690
def ease(x):x=min(max(x,0),1);return 1-(1-x)**3
def back(x):x=min(max(x,0),1);return 1+2.7*(x-1)**3+1.7*(x-1)**2
def layer(r):
    y,ns,_,_,_,_,col,zo,_=r;S=1.12;w,h=int(W*S),int(H*S);fs=quiz.feats(y);me=[f for f in fs if quiz.mine(f,ns)];m=quiz.grid(me);yy,xx=np.where(m)
    lo,hi=xx.min()/10-180,xx.max()/10-180;b,t=90-yy.max()/10,90-yy.min()/10;lat=(b+t)/2;lon=(lo+hi)/2;c=math.cos(math.radians(lat))
    ppd=min(960/((hi-lo)*c),690/(t-b))/zo;cx,cy=w/2,CY*S                      # pixels per degree
    X,Y=np.meshgrid(np.arange(w,dtype=np.float32),np.arange(h,dtype=np.float32));LO=(X-cx)/(ppd*c)+lon;LA=lat-(Y-cy)/ppd
    img=cv2.remap(marble,((LO+180)%360*marble.shape[1]/360).astype(np.float32),((90-LA)*marble.shape[0]/180).astype(np.float32),cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
    q=cv2.remap(topo,((LO+180)%360*topo.shape[1]/360).astype(np.float32),((90-LA)*topo.shape[0]/180).astype(np.float32),cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
    q=cv2.GaussianBlur(q,(0,0),2.2);sh=np.clip(1+(cv2.Sobel(q,cv2.CV_32F,1,0)+cv2.Sobel(q,cv2.CV_32F,0,1))*.05,.6,1.5)[...,None]
    P=lambda ring:np.round(np.c_[(ring[:,0]-lon)*ppd*c+cx,(lat-ring[:,1])*ppd+cy]*16).astype(np.int32)
    land=np.zeros((h,w),np.uint8);line=np.zeros((h,w),np.uint8);mk=np.zeros((h,w),np.uint8)
    for f in fs:
        for rings in quiz.polys(f.get('geometry')):
            pp=[P(a) for a in rings];cv2.fillPoly(land,pp,255,cv2.LINE_AA,4);cv2.polylines(line,pp,True,255,2,cv2.LINE_AA,4)
    for f in me:
        for rings in quiz.polys(f.get('geometry')):cv2.fillPoly(mk,[P(a) for a in rings],255,cv2.LINE_AA,4)
    mk=cv2.morphologyEx(mk,cv2.MORPH_CLOSE,np.ones((5,5),np.uint8));La=land[...,None]/255.;gray=img.mean(2,keepdims=True)
    lnd=(gray*.45+np.array([52,58,74]))*sh;sea=np.array([9,22,48])+img*np.array([.10,.18,.34]);base=sea*(1-La)+lnd*La
    dis=cv2.GaussianBlur(land,(0,0),16)[...,None]/255.;base+= (1-La)*dis*np.array([14,34,60]);base=base*(1-line[...,None]/255.*.28*La)
    C=np.array(col,float);A=mk[...,None]/255.;fill=(C*.78+gray*.42)*sh;edge=cv2.morphologyEx(mk,cv2.MORPH_GRADIENT,np.ones((7,7),np.uint8))[...,None]/255.
    glow=cv2.GaussianBlur(mk,(0,0),26)[...,None]/255.;on=base*(1-.25*(1-A))+(1-A)*glow*C*.75;on=on*(1-A)+fill*A;on=on*(1-edge)+np.array([255,250,235])*edge
    yv=np.arange(h)[:,None,None]/h;v=np.clip((yv-.55)*3.2,0,.82)+np.clip((.13-yv)*5,0,.6);k=1-np.clip(v,0,.86)
    return (base*k).clip(0,255).astype(np.uint8),(on*k).clip(0,255).astype(np.uint8)
def spr(fn,w,h):im=Image.new('RGBA',(w,h));fn(ImageDraw.Draw(im));return np.array(im)
def put(f,s,cx,cy,sc=1,a=1,rot=0):
    if a<=0.01 or sc<=.01:return
    h,w=s.shape[:2];M=cv2.getRotationMatrix2D((w/2,h/2),rot,sc);d=math.radians(rot);nw=int((abs(w*math.cos(d))+abs(h*math.sin(d)))*sc)+4;nh=int((abs(w*math.sin(d))+abs(h*math.cos(d)))*sc)+4
    fx,fy=cx-nw/2,cy-nh/2;ix,iy=int(math.floor(fx)),int(math.floor(fy));M[0,2]+=nw/2-w/2+fx-ix;M[1,2]+=nh/2-h/2+fy-iy
    x0,y0,x1,y1=max(ix,0),max(iy,0),min(ix+nw,W),min(iy+nh,H)
    if x1<=x0 or y1<=y0:return
    pm=s.astype(np.float32);pm[...,:3]*=pm[...,3:]/255;o=cv2.warpAffine(pm,M,(nw,nh),flags=cv2.INTER_LINEAR)[y0-iy:y1-iy,x0-ix:x1-ix];r=f[y0:y1,x0:x1];r[:]=(r*(1-o[...,3:]/255*a)+o[...,:3]*a).clip(0,255).astype(np.uint8)
def text(t,s,col=(255,255,255),st=8,w=800,mx=1000):
    f=F(s,w)
    while f.getlength(t)>mx:s-=2;f=F(s,w)
    ww,hh=int(f.getlength(t))+2*st+20,int(s*1.35)+2*st;return spr(lambda d:d.text((ww/2,hh/2),t,font=f,fill=col+(255,),anchor='mm',stroke_width=st,stroke_fill=DK+(255,)),ww,hh)
def tile(t,k,letter):      # k: 0 question, 1 right, 2 wrong
    bg,ol,tx=[((24,34,66,245),(120,150,220,255),(255,255,255)),((28,178,92,255),(210,255,220,255),(255,255,255)),((150,36,40,255),(255,140,130,255),(255,225,225))][k]
    def d(g):
        g.rounded_rectangle((6,6,894,122),30,fill=bg,outline=ol,width=6);g.ellipse((26,22,110,106),fill=G if k==0 else (255,255,255,255))
        g.text((68,64),letter if k==0 else (letter),font=F(66),fill=DK,anchor='mm');f=F(74)
        k_=74
        while f.getlength(t)>740:k_-=2;f=F(k_)
        g.text((500,64),t,font=f,fill=tx,anchor='mm')
    return spr(d,900,128)
def ring(n,fr):
    def d(g):
        g.ellipse((14,14,206,206),fill=(10,14,30,225));g.arc((14,14,206,206),-90,-90+360*fr,fill=G if n>1 else (255,80,60),width=18);g.text((110,108),str(n),font=F(140),fill=(255,255,255),anchor='mm')
    return spr(d,220,220)
def pill(t,c):
    f=F(58);w=int(f.getlength(t))+70;return spr(lambda g:(g.rounded_rectangle((2,2,w-2,84),41,fill=c+(255,)),g.text((w/2,43),t,font=f,fill=DK,anchor='mm')),w,86)
LV={'EASY':(110,220,120),'MEDIUM':(255,214,40),'HARD':(255,150,40),'EXPERT':(255,96,70),'IMPOSSIBLE':(214,110,255)}
LAY=[layer(r) for r in R]
TI=[[ [tile(o,k,'ABC'[i]) for k in range(3)] for i,o in enumerate(r[3])] for r in R]
PIL=[pill(f'{i+1}/5  {r[5]}',LV[r[5]]) for i,r in enumerate(R)];YR=[text((f'{-r[0]} BC' if r[0]<0 else f'{r[0]} AD'),70,(255,236,170),6) for r in R]
NM=[text(r[2],150,G,11) for r in R];H1=text(SP['h1'],170,(255,255,255),12);H2=text(SP['h2'],230,G,14);H3=text(SP['h3'],96,(255,255,255),9);FA=[text(r[8],58,(255,255,255),7,600,960) for r in R]
E1=text('YOUR SCORE?',170,G,13);E2=text('COMMENT  ? / 5',118,(255,255,255),10);HD=text(SP['hd'],84,(255,255,255),8)
DOT=[spr(lambda g,c=c:g.ellipse((3,3,37,37),fill=c),40,40) for c in((60,74,110,255),(90,220,120,255),(255,214,40,255))]
def bg(i,on,z,dx=0,dy=0):
    a=LAY[i][1] if on>=1 else LAY[i][0] if on<=0 else cv2.addWeighted(LAY[i][1],on,LAY[i][0],1-on,0);h,w=a.shape[:2];s=z/1.12;cy=CY*1.12
    M=np.float32([[s,0,W/2-s*w/2+dx],[0,s,CY-s*cy+dy]]);return cv2.warpAffine(a,M,(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
rng=np.random.default_rng(4)
def frame(t):
    if t<T0:
        i=min(int(t/.3),4);u=(t%.3)/.3;f=bg(i,1,1.0+.10*u) if t<1.5 else bg(0,0,1.0)
        f=(f*.74).astype(np.uint8);k=back(t/.25)if t>0 else 0;k=max(k,.86);a=1-ease((t-1.72)/.18);put(f,H1,W/2,560,k,a);put(f,H2,W/2,745,k*(1+.03*math.sin(t*14)),a);put(f,H3,W/2,960,back((t-.45)/.3) if t>.45 else 0,a);return f
    t2=t-T0
    if t2<5*RD:
        i=int(t2/RD);u=t2-i*RD;r=R[i];on=ease(u/.22);sh=0
        rv=u-REV;z=1.0+.05*u/RD+(.05*ease(rv/.3) if rv>0 else 0)
        if 0<rv<.3:sh=9*(1-rv/.3)
        f=bg(i,on,z,sh*math.sin(t*90),sh*math.cos(t*77))
        put(f,HD,W/2,190,1);put(f,PIL[i],W/2,280,back(u/.3) if u>0 else 0);put(f,YR[i],W/2,362,1,ease((u-.1)/.2))
        for q in range(3):
            y=1172+q*138;ap=back((u-.12-q*.09)/.3) if u>.12+q*.09 else 0
            if rv<0:put(f,TI[i][q][0],W/2,y+(1-min(ap,1))*60,1 if ap>=1 else max(ap,0),min(1,max(0,ap)))
            elif q==r[4]:put(f,TI[i][q][1],W/2,y,1+.10*math.exp(-6*rv)*abs(math.sin(rv*16))+.05)
            else:
                g=max(0,rv-.10);put(f,TI[i][q][0 if rv<.1 else 2],W/2+(-1)**q*90*g,y+2600*g*g,1,1,(-1)**q*70*g)
        if CNT<=u<REV:
            v=(u-CNT)/((REV-CNT)/3);n=3-int(v);w=v%1;put(f,ring(n,1-(u-CNT)/(REV-CNT)),W/2,985,1+.22*(1-ease(w/.25)))
        if rv>0:
            put(f,NM[i],W/2,945,back(rv/.28));put(f,FA[i],W/2,1062,back((rv-.3)/.25) if rv>.3 else 0)
            if rv<.16:f=cv2.addWeighted(f,1,np.full_like(f,255),.42*(1-rv/.16),0)
        for q in range(5):put(f,DOT[1 if q<i or (q==i and rv>0) else 2 if q==i else 0],W/2+(q-2)*56,1572,1)
        if u>RD-.12:f=cv2.addWeighted(f,1,np.full_like(f,255),.35*(u-RD+.12)/.12,0)
        return f
    u=t2-5*RD;i=4;f=(bg(4,1,1.05+.03*u)*.5).astype(np.uint8);put(f,E1,W/2,640,back(u/.28) if u>0 else 0);put(f,E2,W/2,820,back((u-.25)/.28) if u>.25 else 0)
    for q in range(5):put(f,DOT[1],W/2+(q-2)*90,960,1.8*back((u-.4-q*.08)/.25) if u>.4+q*.08 else 0)
    return f
if __name__=='__main__' and sys.argv[1]=='still':
    o=[cv2.resize(frame(float(x)),(360,640),interpolation=cv2.INTER_AREA) for x in sys.argv[2:]];cv2.imwrite('st.jpg',cv2.cvtColor(np.hstack(o),cv2.COLOR_RGB2BGR))
