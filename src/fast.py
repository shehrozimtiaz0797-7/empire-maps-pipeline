"""Old map style with a fast start (owner OK 29 Dec 2026: "hn sai hai"): same parchment map, borders, fonts and gold year as render.py; the empire at its peak in frame 0,
territory grows and breaks in waves, no empty intro, no empty end. Called by src/fast.js:
  python fast.py areas spec.json          -> {"year": area in million km2} for spec {names, years, data_dir}
  python fast.py make spec.json out.mp4   -> film. spec: names, label, peak, brk, years, lines (hook 1, hook 2, one per year), segments, voice, hook [a, b], hook2, title [a, b], markers, data_dir, seed
Any problem = an error, and make-video.js makes the Short the old way."""
import sys,os,math,json,subprocess,wave
import numpy as np
RP=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','');sys.path.insert(0,RP+'src')
from geo import Topic,edge_glow,mask_box
SP=json.load(open(sys.argv[2]));FF=os.environ.get('FFMPEG_PATH','ffmpeg')
if sys.argv[1]=='areas':
    g=Topic(SP['names'],SP['years'],SP['data_dir'],max_px=2200,max_ppd=14,log=lambda *a:None);w=g.area_weights()[:,None]*(111.195/g.ppd)**2
    print(json.dumps({str(y):round(float((np.asarray(g.empire(y),np.float32)/255*w).sum())/1e6,3) for y in SP['years']}));sys.exit(0)
import cv2
from PIL import Image,ImageDraw,ImageFont,ImageFilter
W,H,FPS,SR=1080,1920,30,48000
NAMES=SP['names'];LINES=SP['lines'];PK,BY=SP['peak'],SP['brk'];YS_=SP['years'];HOOK=SP['hook'];HOOK2=SP['hook2'];TITLE=SP['title'];MK={i:[(m['name'],m['lon'],m['lat']) for m in v] for i,v in enumerate(SP['markers'])}
assert len(LINES)==len(YS_)+2==len(SP['segments'])
def gaps(x,mn):
    e=np.convolve(abs(x),np.ones(480)/480,'same')<.006;d=np.diff(np.r_[0,e.astype(int),0]);return [(a,b) for a,b in zip(np.where(d==1)[0],np.where(d==-1)[0]) if b-a>mn*SR]
def tight(x,keep=.17):
    for a,b in gaps(x,keep+.03)[::-1]:x=np.r_[x[:a+int(keep*SR/2)],x[b-int(keep*SR/2):]]
    return x
vx=np.frombuffer(subprocess.run([FF,'-v','error','-i',SP['voice'],'-ac','1','-ar',str(SR),'-f','f32le','-'],capture_output=True).stdout,np.float32).astype(float)
def cut(g):
    x=vx[max(0,int((g['start']-.04)*SR)):int((g['end']+.10)*SR)];q=np.where(abs(x)>.012*max(1,abs(vx).max()/.5))[0];x=tight(x[max(0,q[0]-300):q[-1]+2400]);x=x.copy();k=int(.012*SR);x[:k]*=np.linspace(0,1,k);x[-k:]*=np.linspace(1,0,k);return x*.16/np.sqrt((x[abs(x)>.012]**2).mean())
V=[cut(g) for g in SP['segments']];ST=[];t=.03
for x in V:ST.append(t);t+=len(x)/SR+.10
VE=t-.10;TOTAL=VE+.5;BRK=ST[1]-.04;NL=len(LINES)
if TOTAL>38:sys.exit('too long: %.1f s'%TOTAL)
F=lambda n,s,w=None:(lambda f:(f.set_variation_by_name(w) if w else None,f)[1])(ImageFont.truetype(RP+'fonts/'+n,s))
SER='Lora-Variable.ttf';BO='Poppins-Bold.ttf'
YR=[PK,BY]+YS_;geo=Topic(NAMES,sorted(set(YR)),SP['data_dir'],max_px=4600,max_ppd=80,log=lambda *a:None);land=geo.land();GW_,GH_=geo.W,geo.H
gy=np.linspace(0,1,GH_,dtype=np.float32)[:,None,None];oc=np.array([10,36,56],np.float32)*(1-gy)+np.array([18,62,86],np.float32)*gy
la=np.asarray(land,np.float32)[...,None]/255;rng=np.random.default_rng(7);ns=cv2.resize(((rng.normal(0,1,(GH_//16+1,GW_//16+1))+3)*40).clip(0,255).astype(np.uint8),(GW_,GH_),interpolation=cv2.INTER_CUBIC).astype(np.float32)[...,None]/255
lc=np.array([192,170,122],np.float32)*(1-ns)+np.array([222,204,160],np.float32)*ns;sh=np.asarray(land.filter(ImageFilter.GaussianBlur(geo.ppd/6)),np.float32)[...,None]/255
b=oc*(1-.35*sh);b=b*(1-la)+lc*la;co=np.asarray(edge_glow(land,geo.ppd*.6),np.float32)[...,None]/255;BASE=(b*(1-.35*co)+np.array([60,50,36],np.float32)*.35*co).clip(0,255).astype(np.uint8);del b,oc,lc,ns,sh,co
YS=sorted(set(YR));M={y:np.asarray(geo.empire(y)) for y in YS};B={y:np.asarray(geo.borders(y)) for y in YS};BX={y:mask_box(Image.fromarray(M[y])) for y in YS};NB={y:geo.neighbours(y) for y in YS}
EMPTY=np.zeros((GH_,GW_),np.uint8)
def wave_map(small,big):        # 0..1 for every pixel of big that is not in small: distance from small
    s=4;a=cv2.resize(small,(GW_//s,GH_//s),interpolation=cv2.INTER_AREA);d=cv2.distanceTransform((a<128).astype(np.uint8),cv2.DIST_L2,5) if a.max()>127 else np.hypot(*(np.mgrid[0:GH_//s,0:GW_//s]-np.array([[[GH_//s/2]],[[GW_//s/2]]])))
    d=d.astype(np.float32)+cv2.resize(rng.normal(0,1,(GH_//s//14+1,GW_//s//14+1)).astype(np.float32),(GW_//s,GH_//s),interpolation=cv2.INTER_CUBIC)*geo.ppd*.35/s*2
    q=cv2.resize(big,(GW_//s,GH_//s))>128;q&=a<128;m=d[q];lo,hi=(m.min(),np.percentile(m,99.8)) if q.any() else (0,1);return cv2.resize(((d-lo)/max(hi-lo,1e-3)).clip(0,1.0),(GW_,GH_))
SEQ=[(0,None,PK),(BRK,PK,BY)]+[(ST[i],YR[i-1],YR[i]) for i in range(2,NL)]      # time, from, to
WM={}
for _,a,b_ in SEQ:
    if a and (a,b_) not in WM:u=np.maximum(M[a],M[b_]);WM[(a,b_)]=(wave_map(M[a],M[b_]),wave_map(M[b_],M[a]))
VC=(540,800)
def cam(y,ex=1.):x0,y0,x1,y1=(BX[y] or BX[PK])[:4];s=min(940/((x1-x0)*1.10),900/((y1-y0)*1.10));s=min(s,W/(12*geo.ppd))/ex;return np.array([(x0+x1)/2,(y0+y1)/2,math.log(max(s,W/GW_,H/GH_))])
def eo(x):x=min(max(x,0),1);return 1-(1-x)**3
def bk(x):x=min(max(x,0),1);return 1+2.3*(x-1)**3+1.3*(x-1)**2
CS=[cam(PK,1.02)-np.array([0,90/math.exp(cam(PK,1.02)[2]),0]),cam(PK,1.06)-np.array([0,70/math.exp(cam(PK,1.06)[2]),0])]+[cam(y,1.2 if y==min(YS_,key=lambda q:M[q].sum()) else 1.03) for y in YS_]
def crop(im,c,fl=cv2.INTER_LINEAR):
    s=math.exp(c[2]);x=c[0]-VC[0]/s;y=c[1]-VC[1]/s;x=min(max(x,0),GW_-W/s);y=min(max(y,0),GH_-H/s);A=np.float32([[s,0,-x*s],[0,s,-y*s]]);return cv2.warpAffine(im,A,(W,H),flags=fl,borderMode=cv2.BORDER_REPLICATE),(x,y,s)
yy,xx=np.mgrid[0:H,0:W].astype(np.float32);v=np.clip((np.hypot((xx-540)/810,(yy-850)/1340)-.55)*1.2,0,1)**1.6*.7;VIG=1-np.maximum(v,np.maximum(np.clip(1-yy/430,0,1)**1.3*.9,np.clip((yy-1270)/380,0,1)**1.1*.88))[...,None]
RED=np.array([206,30,38],np.float32);GL=np.array([255,206,92],np.float32);NEW=np.array([255,232,130],np.float32);ASH=np.array([70,62,58],np.float32)
def ytx(y):y=int(round(y)) or 1;return f'{-y} BC' if y<0 else f'{y} AD' if y<1000 else str(y)
fT=F(SER,74,'Bold');fH=F(SER,150,'Bold');fY=F(SER,190,'Bold');fC=F(BO,64);fM=F(BO,38);fS=F('Poppins-Medium.ttf',22);fB=F(BO,30);fL=F(SER,64,'Bold')
def tx(d,x,y,s,f,c,st=6,a=255,anc='mm'):d.text((x,y),s,font=f,fill=tuple(c)+(int(a),),stroke_width=st,stroke_fill=(0,0,0,int(a)),anchor=anc)
def big(im,s,size,cx,cy,sc,col,a=255,mx=960):
    f=F(SER,max(8,int(size*sc)),'Bold')
    while f.getlength(s)>mx*max(1,sc):size*=.96;f=F(SER,max(8,int(size*sc)),'Bold')
    tx(ImageDraw.Draw(im,'RGBA'),cx,cy,s,f,col,max(3,int(9*sc)),a)
WT=[]
for i,l in enumerate(LINES):
    ws=l.split();k=[len(w)+2 for w in ws];ac=0;r=[]
    for w,q in zip(ws,k):r.append((w,ST[i]+len(V[i])/SR*ac/sum(k)));ac+=q
    WT.append(r)
def frame(t):
    k=max(i for i,s in enumerate(SEQ) if t>=s[0]-1e-6);t0,ya,yb=SEQ[k];u=t-t0
    c1=CS[k];c0=CS[k-1] if k else CS[0];e=eo(u/.55);c=c0+(c1-c0)*e;nx=SEQ[k+1][0] if k+1<len(SEQ) else TOTAL;c=c.copy();c[2]+=.05*u/max(.8,nx-t0)+.045*math.exp(-u*9)*(k>0)
    if k==0:c[2]+=.10*math.exp(-u*5)
    amp=15*math.exp(-u*8)*(k>0);c[0]+=amp*math.sin(t*120)/math.exp(c[2]);c[1]+=amp*math.cos(t*105)/math.exp(c[2])
    f,bx=crop(BASE,c);f=f.astype(np.float32);bd=crop(B[yb],c)[0].astype(np.float32)[...,None]/255*.42;f=f*(1-bd)+np.array([110,88,58],np.float32)*bd
    m1=crop(M[yb],c)[0].astype(np.float32)/255;fresh=ash=None
    if ya:
        m0=crop(M[ya],c)[0].astype(np.float32)/255;g,l_=WM[(ya,yb)];p=min(1,u/(.62 if k!=1 else .5));soft=.05
        gm=crop(g,c)[0];lm=crop(l_,c)[0];up=np.clip((p*(1+soft)-gm)/soft,0,1);dn=np.clip(((1-p)*(1+soft)-lm)/soft,0,1)   # grows outwards / breaks from the outside
        both=np.minimum(m0,m1);gain=np.clip(m1-m0,0,1);loss=np.clip(m0-m1,0,1);m=both+gain*up+loss*dn
        fresh=gain*up*max(0,1-u/1.5);ash=loss*(1-dn)*max(0,1-u/1.6)
    else:m=m1
    m=m.clip(0,1);A=m[...,None]
    if ash is not None:q=ash[...,None]*.75;f=f*(1-q)+ASH*q
    tex=(f.mean(2,keepdims=True)/195).clip(.55,1.2);f=f*(1-A*.86)+RED*tex*A*.86
    if fresh is not None:q=fresh[...,None]*.7;f=f*(1-q)+NEW*q
    m8=(m*255).astype(np.uint8);ed=cv2.morphologyEx(m8,cv2.MORPH_GRADIENT,np.ones((7,7),np.uint8)).astype(np.float32)[...,None]/255;gl=cv2.resize(cv2.GaussianBlur(cv2.resize(m8,(W//4,H//4)),(0,0),7),(W,H)).astype(np.float32)[...,None]/255*(1-A)
    pul=.55+.45*math.exp(-u*3);f=f+gl*np.array([255,150,50],np.float32)*pul*.75;f=f*(1-ed*.95)+GL*ed*.95
    if k>0 and u<.12:f=f+70*(1-u/.12)
    im=Image.fromarray((f*VIG).clip(0,255).astype(np.uint8));d=ImageDraw.Draw(im,'RGBA');X,Y,S=bx
    if k>=2:
        n=0
        for nm,nx_,ny_,ar in NB[yb]:
            px,py=(nx_-X)*S,(ny_-Y)*S
            if 90<px<W-90 and 450<py<1180 and ar*S*S>12000 and n<4:d.text((px,py),nm.upper()[:22],font=F('Poppins-Medium.ttf',27),fill=(70,52,30,190),anchor='mm');n+=1
        for j,(nm,lo,lt) in enumerate(MK.get(k-2,[]) if k>=2 else []):
            a=bk((u-.35-.2*j)/.25) if u>.35+.2*j else 0
            if a<=0:continue
            gx,gy_=geo.xy(lo,lt);px,py=(gx-X)*S,(gy_-Y)*S;r=(t*1.8+j*.3)%1;R_=12+34*r;d.ellipse((px-R_,py-R_,px+R_,py+R_),outline=(255,230,140,int(210*(1-r))),width=5);d.ellipse((px-13*a,py-13*a,px+13*a,py+13*a),fill=(255,214,90,255),outline=(30,16,6,255),width=4);tx(d,min(max(px,190),W-190),py-48,nm,fM,(255,255,255),6,255*min(1,a))
    if k<2:
        z=1+.05*math.exp(-t*7)
        if t<BRK:big(im,HOOK[0],140,540,215,z,(255,248,230));big(im,HOOK[1],140,540,365,z,(255,206,80))
        else:big(im,HOOK2,150,540,300,bk((t-BRK)/.2)*1.0,(255,92,76))
    else:
        for j,s in enumerate(TITLE):big(im,s,76,540,190+j*88,1,(255,248,230) if j==0 else (255,206,80))
        d=ImageDraw.Draw(im,'RGBA')
    # year: counts fast, big
    y0=ya or yb;yv=y0+(yb-y0)*eo(u/.5);sc=1+.22*math.exp(-u*9)*(k>0);big(im,ytx(yv),190,540,1360,sc,(242,193,78));d=ImageDraw.Draw(im,'RGBA')
    x0,x1,ty=130,950,1486;d.line((x0,ty,x1,ty),fill=(255,255,255,80),width=5);q=x0+(x1-x0)*(yv-min(YR))/max(1,max(YR)-min(YR));d.line((x0,ty,q,ty),fill=(242,193,78,255),width=7);d.ellipse((q-14,ty-14,q+14,ty+14),fill=(255,226,140),outline=(40,22,4),width=3)
    i=max([j for j in range(NL) if t>=ST[j]-.05] or [0]);wt=WT[i];cur=max([j for j,(w,s) in enumerate(wt) if t>=s] or [0]);g0=0;gs=[]
    while g0<len(wt):
        n=1
        while g0+n<len(wt) and n<4 and fC.getlength(' '.join(w for w,_ in wt[g0:g0+n+1]))<900:n+=1
        gs.append((g0,n));g0+=n
    g0,n=next(q for q in gs if q[0]<=cur<q[0]+q[1]);ws=wt[g0:g0+n];L_=[fC.getlength(w+' ') for w,_ in ws];x=540-(sum(L_)-fC.getlength(' '))/2
    for j,((w,_),l) in enumerate(zip(ws,L_)):tx(d,x,1590,w,fC,(255,206,80) if g0+j==cur else (255,255,255),7,255,'lm');x+=l
    tx(d,540,1868,'Borders: historical-basemaps (A. Ourednik, GPL-3.0)',fS,(255,255,255),0,80);tx(d,540,92,'E M P I R E   M A P S',fB,(242,193,78),0,220)
    return np.array(im)
def snd():
    n=int(TOTAL*SR);sp={'total':TOTAL,'line_starts':ST,'voice_end':VE,'seed':SP.get('seed',11)};json.dump(sp,open(T_+'s.json','w'));subprocess.run([sys.executable,RP+'src/music.py',T_+'s.json',T_+'m.wav'],check=True)
    m=np.frombuffer(subprocess.run([FF,'-v','error','-i',T_+'m.wav','-ac','2','-ar',str(SR),'-f','f32le','-'],capture_output=True).stdout,np.float32).reshape(-1,2)[:n].astype(float);m=np.pad(m,((0,n-len(m)),(0,0)));m*=.05/np.sqrt((m**2).mean())
    v_=np.zeros(n+SR);fx=np.zeros(n+SR);E=lambda s:np.arange(int(s*SR))/SR;rg=np.random.default_rng(2)
    def add(b,x,t,g=1):a=max(0,int(t*SR));q=min(len(x),len(b)-a);b[a:a+q]+=x[:q]*g
    for x,s in zip(V,ST):add(v_,x,s)
    def boom():q=E(1.);return np.tanh(2.2*np.sin(2*np.pi*(42*q+5*(1-np.exp(-q*16))))*np.exp(-q*4.2))*.5
    def wh(s=.4):q=E(s);x=np.convolve(rg.normal(0,1,len(q)),np.ones(10)/10,'same');return x*np.sin(np.pi*q/s)**2*.45
    def crack():q=E(.5);x=rg.normal(0,1,len(q));return x*np.exp(-q*13)*(rg.random(len(q))>.86)*.5
    add(fx,boom(),0,1)
    for j,(s,a,b_) in enumerate(SEQ[1:]):
        add(fx,wh(),s-.16,.8);add(fx,boom(),s,.7)
        if M[a].sum()>M[b_].sum()*1.02:add(fx,crack(),s+.05,.8)
        for q in range(9):p=E(.03);add(fx,np.sin(2*np.pi*1500*p)*np.exp(-p*130)*.12,s+.03+q*.045)
    env=np.convolve(abs(v_[:n]),np.ones(4800)/4800,'same');du=1/(1+env*22);z=v_[:n,None]+m*du[:,None]+fx[:n,None]*.5*(.45+.55*du[:,None]);z*=.85/abs(z).max()
    with wave.open(T_+'a.wav','wb') as f:f.setnchannels(2);f.setsampwidth(2);f.setframerate(SR);f.writeframes((z*32000).astype('<i2').tobytes())
def part(a):
    k,i0,i1=a;p=subprocess.Popen([FF,'-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r','30','-i','-','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-c:v','libx264','-preset','veryfast','-crf','18','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',T_+f'p{k}.mp4'],stdin=subprocess.PIPE)
    for i in range(i0,i1):p.stdin.write(frame(i/30).tobytes())
    p.stdin.close();return p.wait()
print('starts',[round(x,2) for x in ST],'break',round(BRK,2),'total',round(TOTAL,2),'canvas',GW_,GH_,flush=True)
if sys.argv[1]=='make':
    import multiprocessing as mp,tempfile
    T_=tempfile.mkdtemp()+'/';snd();N=int(TOTAL*30);P=max(2,min(4,os.cpu_count() or 2))
    with mp.Pool(P) as p:r=p.map(part,[(k,k*N//P,(k+1)*N//P) for k in range(P)])
    if any(r):sys.exit('ffmpeg failed')
    open(T_+'l.txt','w').write(''.join(f"file '{T_}p{k}.mp4'\n" for k in range(P)));subprocess.run([FF,'-v','error','-y','-f','concat','-safe','0','-i',T_+'l.txt','-i',T_+'a.wav','-c:v','copy','-af','loudnorm=I=-14:TP=-1.5,aresample=48000','-c:a','aac','-b:a','192k','-shortest','-movflags','+faststart',sys.argv[3]],check=True);print('done %.1f s'%TOTAL)
else:
    o=[cv2.resize(frame(float(x)*TOTAL),(270,480),interpolation=cv2.INTER_AREA) for x in sys.argv[4:]]
    while len(o)%6:o.append(o[0]*0)
    cv2.imwrite(sys.argv[3],cv2.cvtColor(np.vstack([np.hstack(o[i:i+6]) for i in range(0,len(o),6)]),cv2.COLOR_RGB2BGR))
