"""Empire Maps style sample "dot world": every dot = 20,000 km2 of land (equal-area map), so the picture is the statistic."""
import json,math,os,pickle,subprocess,sys
import numpy as np,cv2,shapely,pyproj
from PIL import Image,ImageDraw,ImageFont
W,H,FPS=1080,1920,60;V='sv/';PB=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','fonts','Poppins-Bold.ttf');PM=PB.replace('Bold','Medium')
E=[dict(k='spain',n='SPANISH EMPIRE',y='1810',a=13.7,c=(255,190,60),cap=(-99.1,19.4)),dict(k='qing',n='QING CHINA',y='1790',a=14.7,c=(255,122,60),cap=(116.4,39.9)),dict(k='russia',n='RUSSIAN EMPIRE',y='1895',a=22.8,c=(96,170,255),cap=(30.3,59.9)),dict(k='mongol',n='MONGOL EMPIRE',y='1270',a=24.0,c=(60,224,150),cap=(102.8,47.2)),dict(k='britain',n='BRITISH EMPIRE',y='1920',a=35.5,c=(255,70,92),cap=(-.1,51.5))]
# ---- dots: a hexagonal grid on the Equal Earth map, one dot per 20,000 km2
if not os.path.exists('dots.npz'):
    R,L=pickle.load(open('g/m.pkl','rb'));T=pyproj.Transformer.from_crs(4326,'+proj=eqearth',always_xy=True);s=math.sqrt(2e10*2/math.sqrt(3));h=s*math.sqrt(3)/2;P=[]
    for j in range(int(-8.4e6/h),int(8.4e6/h)+1):
        for i in range(int(-17.3e6/s),int(17.3e6/s)+1):P.append(((i+.5*(j%2))*s,j*h))
    P=np.array(P);lo,la=T.transform(P[:,0],P[:,1],direction='INVERSE');ok=np.isfinite(lo)&np.isfinite(la)&(la>-57)
    x2,y2=T.transform(np.where(ok,lo,0),np.where(ok,la,0));ok&=np.hypot(x2-P[:,0],y2-P[:,1])<3e4;P,lo,la=P[ok],lo[ok],la[ok]
    land=shapely.contains_xy(L,lo,la);M=np.array([shapely.contains_xy(R[e['k']],lo,la) for e in E]);land|=M.any(0);np.savez('dots.npz',P=P[land]/1e6,M=M[:,land]);print('dots',land.sum(),M.sum(1)*.02)
Z=np.load('dots.npz');P,M=Z['P'].astype(np.float32),Z['M'];N=len(P)
TT=pyproj.Transformer.from_crs(4326,'+proj=eqearth',always_xy=True)
for e in E:e['p']=np.array(TT.transform(*e['cap']))/1e6
for i,e in enumerate(E):d=np.hypot(*(P-e['p']).T);e['d']=d/d[M[i]].max()
w0=json.load(open(V+'words.json'));dur=[float(subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',V+f's{i}.mp3'],capture_output=True,text=True).stdout) for i in range(7)]
end=[x['words'][-1][1]+x['words'][-1][2] if x['words'] else d-.8 for x,d in zip(w0,dur)]
def groups(x):      # at most three words together, never across the end of a sentence
    tk=x['text'].split();out=[];a=0
    for i in range(len(x['words'])):
        if i-a==2 or i==len(x['words'])-1 or (len(tk)==len(x['words']) and tk[i][-1] in '.?!'):out.append((a,i+1));a=i+1
    return out
GR=[groups(x) for x in w0]
S=[];t=.25
for i in range(7):S.append(t);t+=end[i]+(.42 if i in(0,5) else .30)
RV=w0[5]['words'][3][1]-.05      # number one is only shown when it is named
TEND=round(S[6]+end[6]+1.5,2)
ease=lambda x:1-(1-min(1,max(0,x)))**4
def io(x):x=min(1,max(0,x));return 4*x**3 if x<.5 else 1-(-2*x+2)**3/2
back=lambda x:1+2.2*(min(1,max(0,x))-1)**3+1.2*(min(1,max(0,x))-1)**2
# camera: centre on the map, zoom (px per 1000 km), tilt, turn
C=[dict(c=(-1.5,2.2),z=50,t=46,r=-16),dict(c=(-7.0,1.2),z=74,t=50,r=9),dict(c=(8.3,4.6),z=118,t=50,r=-10),dict(c=(6.0,6.3),z=74,t=50,r=8),dict(c=(5.6,5.2),z=76,t=48,r=-9),dict(c=(.2,1.0),z=33.5,t=30,r=0),dict(c=(0,1.0),z=30,t=0,r=0)]
def cam(t):
    i=max(k for k in range(7) if t>=S[k]-.28 or k==0);a=C[i];b=C[max(0,i-1)];x=io((t-(S[i]-.28))/.62) if i else 1;u=t-S[i]
    if i==5:      # flight from Canada to Australia, then the whole world
        v=io((u-RV+.2)/2.7);w=io((u-(end[5]-2.0))/.9);a=dict(a,c=((-8.5+18.5*v)*(1-w)+.2*w,(5.2-5.6*v+1.6*math.sin(math.pi*v))*(1-w)+1.0*w),z=math.exp(math.log(80)*(1-w)+math.log(33.5)*w),t=44*(1-w)+26*w,r=(-12+22*v)*(1-w))
    if i==6:b=C[5]
    if i==0:a=dict(a,c=(-4+3.2*t,2.2),r=-16+5*t)
    g=lambda f:f(b)*(1-x)+f(a)*x;z=math.exp(math.log(b['z'])*(1-x)+math.log(a['z'])*x)*(1-.16*math.sin(math.pi*x) if 0<x<1 else 1);dr=.9*u if i not in(5,6) else 0
    return g(lambda q:q['c'][0]),g(lambda q:q['c'][1]),z*(1+.012*u*(i<5)),math.radians(g(lambda q:q['t'])),math.radians(g(lambda q:q['r'])+dr),i,x
def proj(p,h,c):
    cx,cy,z,ti,r,_,_=c;x=(p[:,0]-cx)*z;y=(p[:,1]-cy)*z;X=x*math.cos(r)-y*math.sin(r);Y=x*math.sin(r)+y*math.cos(r);h=h*z
    yy=Y*math.cos(ti)+h*math.sin(ti);d=Y*math.sin(ti)-h*math.cos(ti);k=1700/(1700+d);return np.stack([W/2+X*k,900-yy*k],1),k
# finale: every empire's dots fall into its own column
cols=[];cw=13;gap=11.2;bx=[W/2+(i-2)*196 for i in range(5)];F=[]
for i,e in enumerate(E):
    n=int(round(e['a']/.02));ix=np.where(M[i])[0];rg=np.random.default_rng(i);ix=rg.choice(ix,n,replace=len(ix)<n);k=np.arange(n);tx=bx[i]+(k%cw-(cw-1)/2)*gap;ty=1500-(k//cw)*gap*.585
    F.append((ix,np.stack([tx,ty],1),rg.uniform(0,.5,n)+k/n*.35))
FT={}
def f(b,s):
    if (b,s) not in FT:FT[b,s]=ImageFont.truetype(b,s)
    return FT[b,s]
def tx(d,xy,t,fo,fill,an='mm',**k):d.text(xy,t,font=fo,fill=fill,anchor=an,**k)
yy,xx=np.mgrid[0:H,0:W].astype(np.float32);R0=np.exp(-(((xx-W/2)/760)**2+((yy-900)/820)**2));BGA=np.stack([10+26*R0,7+7*R0,10+9*R0],2);VI=np.clip(1.12-.55*(((xx/W-.5)*1.5)**2+((yy/H-.5)*1.35)**2),0,1)[...,None]
rgs=np.random.default_rng(2);ST=[(rgs.uniform(0,W),rgs.uniform(0,H),rgs.uniform(.6,1.7),rgs.uniform(0,6)) for _ in range(90)]
def dots(img,q,r,col):
    qi=(q*16).astype(int);ri=np.maximum(8,(r*16)).astype(int);ok=(q[:,0]>-20)&(q[:,0]<W+20)&(q[:,1]>-20)&(q[:,1]<H+20)
    for a,b,c in zip(qi[ok],ri[ok],col[ok]):cv2.circle(img,(int(a[0]),int(a[1])),int(b),(float(c[0]),float(c[1]),float(c[2])),-1,cv2.LINE_AA,4)
base=np.array([74,54,58],np.float32)
def world(t):
    c=cam(t);i=c[5];img=(BGA.copy()).astype(np.float32)
    for x,y,r,p in ST:cv2.circle(img,(int(x),int((y-t*9)%H)),1,(60+30*math.sin(t+p),)*3,-1,cv2.LINE_AA)
    if i==6:
        u=t-S[6]+.28;fade=1-ease(u/.5);q,k=proj(P,np.zeros(N),c);dots(img,q,k*c[2]*.040,np.outer(np.full(N,fade),base))
        for j,(ix,to,dl) in enumerate(F):
            x=np.array([io((u-.05-v*.62)/.75) for v in dl]);a,k=proj(P[ix],np.zeros(len(ix)),c);b=a*(1-x[:,None])+to*x[:,None];b[:,1]-=np.sin(np.pi*x)*170;dots(img,b,np.full(len(ix),3.45),np.tile(np.array(E[j]['c'],np.float32),(len(ix),1)))
        return img
    h=np.zeros(N,np.float32);col=np.tile(base,(N,1));lit=np.zeros(N,np.float32);rr=np.full(N,.046,np.float32)
    if i==0:
        x=np.hypot(P[:,0]*.7,P[:,1])/13;a=np.array(np.clip((t+.9-x*.9)/.35,.35,1));wv=np.clip(1-np.abs(t*1.15-x*1.1-.15)/.16,0,1);col=col*a[:,None]+wv[:,None]*np.array([255,150,70]);h=wv*.5;rr=rr*a+wv*.02
    else:
        for j,aa in((i-1,1.),(i-2,0.)):
            if j<0:continue
            e=E[j];u=t-S[j+1]-(RV if j==4 else 0)
            if aa:
                g=np.clip((u-.05-e['d']*.62)/.22,0,1)*M[j];fl=np.clip(1-np.abs(u-.10-e['d']*.62)/.16,0,1)*M[j]
            else:
                v=t-S[i]+.28;g=M[j]*max(0,1-v/.35);fl=np.zeros(N)
            hh=.55+.10*np.sin(e['d']*16-t*3.2);cc=np.array(e['c'],np.float32)
            if j==4:hh=hh*.8
            z=30/c[2] if c[2]<60 else 1;h=np.maximum(h,(g*hh+fl*.9)*(1.6 if j==4 else 1));lit=np.maximum(lit,g);m=g[:,None];col=col*(1-m)+cc*m*(.80+.20*np.sin(e['d']*16-t*3.2)[:,None])+fl[:,None]*(255-cc)*.8
        rr=rr*(1+.32*lit)
    q,k=proj(P,h,c);q0,_=proj(P,np.zeros(N),c);r=rr*c[2]*k;o=np.argsort(k)
    sel=o[lit[o]>.05]
    for s in sel:
        a,b=q0[s],q[s]
        if -20<a[0]<W+20 and -20<a[1]<H+20:cv2.line(img,(int(a[0]*16),int(a[1]*16)),(int(b[0]*16),int(b[1]*16)),tuple(float(v)*.20 for v in col[s]),max(1,int(r[s]*1.3)),cv2.LINE_AA,4)
    dots(img,q[o],r[o],col[o]);return img
def plate(img,t):
    i=cam(t)[5];small=cv2.resize(np.clip(img-70,0,255),(270,480),interpolation=cv2.INTER_AREA);b=cv2.GaussianBlur(small,(0,0),5)*.55+cv2.GaussianBlur(small,(0,0),20)*.85;img=(img+cv2.resize(b,(W,H)))*VI
    im=Image.new('RGBA',(W,H),(0,0,0,0));d=ImageDraw.Draw(im);WH=(255,246,236,255)
    # rank track
    if i>=1:
        a=int(255*ease((t-S[1]+.2)/.4))
        for j in range(5):
            x=W/2+(j-2)*128;on=j==i-1;dn=j<i-1 or i==6;c=E[j]['c'];r=38 if on else 27
            if j<4:d.line((x+44,170,x+84,170),fill=(*(E[j]['c'] if dn else (90,70,72)),a),width=4)
            if on:p=1+.10*math.sin(min(1,(t-S[i])/.35)*math.pi);r*=p
            d.ellipse((x-r,170-r,x+r,170+r),fill=(*c,a) if on or dn else (38,26,30,a),outline=(*c,a) if on or dn else (110,86,88,a),width=3);tx(d,(x,171),str(5-j),f(PB,40 if on else 28),(20,10,12,a) if on or dn else (190,165,160,a))
    if i==0:
        u=t-S[0]+.55
        for n,(s,z,y,c) in enumerate((('THE 5 BIGGEST',104,330,WH),('EMPIRES EVER',104,445,WH),('RANKED',150,585,(255,150,70,255)))):
            x=ease((u-n*.13)/.45);L=Image.new('RGBA',(W,H),(0,0,0,0));tx(ImageDraw.Draw(L),(W/2,y+70*(1-x)),s,f(PB,z),(*c[:3],int(255*x)));im.alpha_composite(L)
    elif i<6:
        e=E[i-1];u=t-S[i];u0=u
        if i==5:
            u-=RV
            if u<0:
                p=ease(u0/.3);tx(d,(W/2,340),'NUMBER ONE',f(PB,100),(255,246,236,int(255*p)));tx(d,(W/2,900),'?',f(PB,int(620*(.8+.2*p)+20*math.sin(u0*9))),(*e['c'],int(255*p)))
        x=ease((u+.02)/.4);y=300
        # the name is uncovered letter by letter
        fo=f(PB,92);tw=d.textlength(e['n'],font=fo);X=W/2-tw/2
        for n,ch in enumerate(e['n']):
            v=ease((u-n*.022)/.32);cwid=d.textlength(ch,font=fo)
            if v>0:d.text((X,y+60*(1-v)),ch,font=fo,fill=(255,246,236,int(255*v)),anchor='lm')
            X+=cwid
        c=e['c']
        if x>0:tx(d,(W/2,y+92),'AT ITS PEAK IN '+e['y'],f(PM,40),(*c,int(255*x)))
        v=ease((u-.12)/1.05);num='%.1f'%(e['a']*v);z=int(250*(1+.07*max(0,1-abs(u-1.0)/.18)));fo=f(PB,z);nw=d.textlength('%.1f'%e['a'],font=fo)
        if x>0:d.text((W/2-nw/2-20,1500),num,font=fo,fill=(*c,int(255*x)),anchor='ls');tx(d,(W/2,1556),'MILLION KM²',f(PM,54),(255,246,236,int(255*x)))
        if i==5:
            a=ease((u0-end[5]+1.35)/.4)
            if a>0:
                q=360*.2635*a;d.arc((W-250,1330,W-90,1490),-90,270,fill=(110,80,84,int(255*a)),width=20);d.arc((W-250,1330,W-90,1490),-90,-90+q,fill=(*c,int(255*a)),width=20);tx(d,(W-170,1410),'1/4',f(PB,48),(255,246,236,int(255*a)))
    else:
        u=t-S[6];a=int(255*ease((u-.75)/.4))
        tx(d,(W/2,330),'EVERY DOT',f(PB,96),(255,246,236,a));tx(d,(W/2,425),'= 20,000 KM² OF LAND',f(PM,46),(255,150,70,a))
        for j,e in enumerate(E):
            rows=math.ceil(e['a']/.02/cw);tx(d,(bx[j],1500-rows*gap*.585-46),'%.1fM'%e['a'],f(PB,46),(255,246,236,a));tx(d,(bx[j],1552),('SPAIN','QING','RUSSIA','MONGOL','BRITAIN')[j],f(PB,34),(*e['c'],a))
    # captions: three words at a time, a box jumps to the word that is spoken
    for k in range(7):
        ws=w0[k]['words'];u=t-S[k]
        if ws and -.05<=u<end[k]+.25:
            n=max([q for q,w in enumerate(ws) if u>=w[1]-.03] or [0]);G=GR[k];g,g2=next(z for z in G if z[0]<=n<z[1]);gr=ws[g:g2];fo=f(PB,62);wd=[d.textlength(w[0],font=fo) for w in gr];sp=26;T=sum(wd)+sp*(len(gr)-1);X=W/2-T/2;Y=1690;pos=[]
            for q in wd:pos.append((X,X+q));X+=q+sp
            m=n-g;e0=ease((u-ws[n][1]+.03)/.12);pa,pb=pos[max(0,m-1)],pos[m];xa=pa[0]*(1-e0)+pb[0]*e0;xb=pa[1]*(1-e0)+pb[1]*e0;c=E[min(4,max(0,k-1))]['c'] if 0<k<6 else (255,150,70)
            d.rounded_rectangle((xa-16,Y-46,xb+16,Y+46),16,fill=(*c,255))
            for q,(w,p) in enumerate(zip(gr,pos)):d.text((p[0],Y+1),w[0],font=fo,fill=(22,10,14,255) if q==(m if e0>.45 else max(0,m-1)) else (255,246,236,255 if q<m else 150),anchor='lm')
    a=np.asarray(im).astype(np.float32);al=a[...,3:]/255;sh=cv2.GaussianBlur(al[...,0],(0,0),10)[...,None];img=img*(1-np.clip(sh*.9,0,.7));img=img*(1-al)+a[...,:3]*al
    fz=max([0]+[1-(t-S[k])/.16 for k in range(1,6) if 0<=t-S[k]<.16]);return np.clip(img*(1+.35*fz)*min(1,(TEND-t)/.3),0,255).astype(np.uint8)
def frame(t):
    x=cam(t)[6]
    if 0<x<1:a=sum(world(t+d) for d in(-.012,-.004,.004,.012))/4
    else:a=world(t)
    return plate(a,t)
def sound():
    import wave
    sr=48000;n=int(TEND*sr);o=np.zeros((n,2));r=np.random.default_rng(1);tt=np.arange(n)/sr;v=np.zeros(n)
    for i in range(7):
        x=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',V+f's{i}.mp3','-ac','1','-ar','48000','-f','f32le','-'],capture_output=True).stdout,np.float32);a=int(S[i]*sr);x=x[:n-a];v[a:a+len(x)]+=x
    v*=.16/np.sqrt((v[np.abs(v)>.01]**2).mean());m=np.zeros(n)
    def add(x,t,g=1,p=0):
        a=int(t*sr);
        if a<0:x=x[-a:];a=0
        x=x[:max(0,n-a)];o[a:a+len(x),0]+=x*g*(1-max(0,p));o[a:a+len(x),1]+=x*g*(1+min(0,p))
    env=lambda L,a,d:np.minimum(1,np.arange(L)/a)*np.exp(-np.arange(L)/d)
    def whoosh(L=.7):
        k=int(L*sr);z=r.standard_normal(k);u=np.linspace(0,1,k);out=np.zeros(k);y=0;fc=300+5200*np.sin(np.pi*u)**2;al=1-np.exp(-2*np.pi*fc/sr);lp=0
        for q in range(k):lp+=al[q]*(z[q]-lp);out[q]=lp
        return out*np.sin(np.pi*u)**1.5
    def boom():k=int(1.1*sr);u=np.arange(k)/sr;return np.sin(2*np.pi*(46*u+9*(1-np.exp(-u*22))))*np.exp(-u*4.2)
    wh=whoosh()
    for i in range(1,7):add(wh,S[i]-.42,.34,.3*(-1)**i);add(boom(),S[i]+.03+(RV if i==5 else 0),.42 if i!=5 else .7)
    for i in range(1,6):
        for q in range(16):u=(q/16)**1.8*1.0+.12;k=900;add(np.sin(2*np.pi*(1150+E[i-1]['a']*18+q*22)*np.arange(k)/sr)*np.exp(-np.arange(k)/190),S[i]+u+(RV if i==5 else 0),.050,.4*(-1)**q)
        k=int(.9*sr);u=np.arange(k)/sr;add(sum(np.sin(2*np.pi*fq*u) for fq in(523.25,784,1046.5))*np.exp(-u*5)/3,S[i]+1.16+(RV if i==5 else 0),.075)
    k=int(1.2*sr);u=np.linspace(0,1,k);add(np.sin(2*np.pi*np.cumsum(180+620*u**2)/sr)*u**2*.5+r.standard_normal(k)*u**3*.18,S[5]+RV-1.2,.22)
    # pulse: low notes and a soft tick, 112 bpm
    b=60/112;rt=[55,55,65.41,49]
    for q in range(int(TEND/b*2)):
        t0=q*b/2;k=int(.26*sr);u=np.arange(k)/sr;fq=rt[int(t0/(b*4))%4];add((np.sin(2*np.pi*fq*u)+.4*np.sin(2*np.pi*2*fq*u))*np.minimum(1,u*200)*np.exp(-u*11),t0,.10 if q%2==0 else .055)
        if q%2:k=1500;x=r.standard_normal(k);add(np.diff(x,prepend=0)*np.exp(-np.arange(k)/260),t0,.018)
    dk=np.convolve(np.abs(v),np.ones(4800)/4800,'same');o*=(1-.45*np.clip(dk/.05,0,1))[:,None];o+=v[:,None];o[-int(.4*sr):]*=np.linspace(1,0,int(.4*sr))[:,None]
    w=wave.open('mix.wav','wb');w.setnchannels(2);w.setsampwidth(2);w.setframerate(sr);w.writeframes((np.clip(o,-1,1)*32767).astype('<i2').tobytes());w.close()
if __name__=='__main__':
    print('length',TEND,'dots',N)
    if sys.argv[1]=='st':
        ts=[float(x) for x in sys.argv[2:]] or [S[0]+.5,S[0]+1.5]+[S[i]+1.5 for i in range(1,5)]+[S[5]+1.2,S[5]+end[5]-.1,S[6]+.5,TEND-.5];o=Image.new('RGB',(360*len(ts),640))
        for i,t in enumerate(ts):o.paste(Image.fromarray(frame(t)).resize((360,640),Image.LANCZOS),(i*360,0))
        o.save('st.jpg',quality=90)
    elif sys.argv[1]=='part':
        a,b=int(sys.argv[2]),int(sys.argv[3]);p=subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','60','-i','-','-c:v','libx264','-crf','17','-preset','fast','-pix_fmt','yuv420p',f'p{a:05d}.mp4'],stdin=subprocess.PIPE)
        for i in range(a,min(b,int(TEND*60))):p.stdin.write(frame(i/60).tobytes())
        p.stdin.close();p.wait()
    else:sound()
