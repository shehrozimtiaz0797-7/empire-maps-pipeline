"""python game/aura.py go -> aura.mp4: Rome from one city to 4.8 million km2 on the beat (own music, made here)."""
import sys;A_=sys.argv[:];sys.argv=['x','no']
from game import *
import multiprocessing as mp
BT=60/132.;ST=[(-400,['Roman Republic'],0,3.4),(-300,['Roman Republic'],3,2.7),(-200,['Rome'],6,1.9),(-100,['Roman Republic'],9,1.45),(-1,['Roman Empire'],12,1.0),(100,['Roman Empire'],15,1.0)]
DROP=12*BT;NB=31;DUR=NB*BT;S=1.16;wS,hS=int(W*S),int(H*S);LAT,LON=40.0,19.5;C0=math.cos(math.radians(LAT));PP=W/(61*C0)
def lay(y,ns,zo,col):
    lon,lat=(12.5+(LON-12.5)*(1-(zo-1)/2.4)),(41.9+(LAT-41.9)*(1-(zo-1)/2.4));ppd=PP*zo;cx,cy=wS/2,860*S;fs=quiz.feats(y);me=[f for f in fs if f['properties'].get('NAME') in ns]
    X,Y=np.meshgrid(np.arange(wS,dtype=np.float32),np.arange(hS,dtype=np.float32));LO=(X-cx)/(ppd*C0)+lon;LA=lat-(Y-cy)/ppd
    mp_=lambda im,i:cv2.remap(im,((LO+180)%360*im.shape[1]/360).astype(np.float32),((90-LA)*im.shape[0]/180).astype(np.float32),i,borderMode=cv2.BORDER_REPLICATE)
    img=mp_(marble,cv2.INTER_CUBIC);q=cv2.GaussianBlur(mp_(topo,cv2.INTER_CUBIC).astype(np.float32),(0,0),2.2*zo**.5);sh=np.clip(1+(cv2.Sobel(q,cv2.CV_32F,1,0)+cv2.Sobel(q,cv2.CV_32F,0,1))*.05*zo**.5,.55,1.55)[...,None]
    P=lambda r:np.round(np.c_[(r[:,0]-lon)*ppd*C0+cx,(lat-r[:,1])*ppd+cy]*16).astype(np.int32);land=np.zeros((hS,wS),np.uint8);mk=land.copy()
    for f in fs:
        for rs in quiz.polys(f.get('geometry')):cv2.fillPoly(land,[P(a) for a in rs],255,cv2.LINE_AA,4)
    for f in me:
        for rs in quiz.polys(f.get('geometry')):cv2.fillPoly(mk,[P(a) for a in rs],255,cv2.LINE_AA,4)
    mk=cv2.morphologyEx(mk,cv2.MORPH_CLOSE,np.ones((5,5),np.uint8));La=land[...,None]/255.;g=img.mean(2,keepdims=True)
    base=(np.array([6,8,16])+img*.05)*(1-La)+((g*.30+np.array([26,24,30]))*sh)*La;Cc=np.array(col,float);A=mk[...,None]/255.;fill=(Cc*.82+g*.40)*sh
    ed=cv2.morphologyEx(mk,cv2.MORPH_GRADIENT,np.ones((9,9),np.uint8))[...,None]/255.;out=base*(1-A)+fill*A;out=out*(1-ed)+np.array([255,226,140])*ed
    gl=cv2.GaussianBlur(cv2.resize(mk,(wS//4,hS//4)),(0,0),16);gl=cv2.resize(gl,(wS,hS))[...,None]/255.;gl2=(np.array([255,120,30])*gl*(1-.75*A)).clip(0,255)
    M=cv2.moments(mk);c=(M['m10']/max(M['m00'],1),M['m01']/max(M['m00'],1));v=np.clip((np.arange(hS)/hS-.66)*2.6,0,.75)[:,None,None]
    return (out*(1-v)).clip(0,255).astype(np.uint8),(gl2*(1-v)).astype(np.uint8),(mk,(c[0]/S,c[1]/S))
LA_=[lay(y,ns,zo,(205,34,30)) for y,ns,_,zo in ST]
yr=lambda y:f'{-y} BC' if y<0 else f'{y} AD'
YT=[text(yr(s[0]),230,(255,255,255),14) for s in ST];SUB=[text(x,92,G,9) for x in('ONE SMALL CITY','STILL SMALL...','WAIT...','WAIT FOR IT...','','')]
N1=text('ROMAN EMPIRE',190,G,14,mx=930);N2=text('4.8 MILLION KM\u00b2',118,(255,255,255),10);N3=text('BUILT IN 500 YEARS',112,(255,255,255),10);N4=text('AURA: MAX',200,G,14);N5=text('WHICH EMPIRE NEXT?',104,(255,255,255),10)
rg=np.random.default_rng(5);EM=[(rg.uniform(0,W),rg.uniform(0,1),rg.uniform(.25,.8),rg.uniform(2,7),rg.uniform(0,6)) for _ in range(150)]
yy,xx=np.mgrid[0:H//4,0:W//4].astype(np.float32);AN=np.arctan2(yy-215,xx-W/8);RAD=np.hypot(yy-215,xx-W/8)
def cam(im,z,dx,dy):M=np.float32([[z/S,0,W/2-z*W/2+dx],[0,z/S,860-z*860+dy]]);return cv2.warpAffine(im,M,(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
def frame(t):
    b=t/BT;k=max(i for i,s in enumerate(ST) if b>=s[2]-1e-6);u=(b-ST[k][2])*BT;ph=b%1;hit=math.exp(-ph*5.5);d=t>=DROP
    base,gl,(mk,c)=LA_[k];amp=(16 if d else 4)*math.exp(-u*7)+(9*hit if d else 0);dx,dy=amp*math.sin(t*131),amp*math.cos(t*97)
    z=(1.14-.10*ease(u/.35))+(.035*hit if d else .02*u)+(.016*(t-DROP) if d else 0)
    f=cam(base,z,dx,dy);g=cam(gl,z,dx,dy);f=cv2.addWeighted(f,1,g,(1.15 if d else .55)+(.9*hit if d else .3*hit),0)
    if d:
        ra=(np.clip(np.sin(AN*9+t*1.3),0,1)**3*.75+np.clip(np.sin(AN*5-t*.9),0,1)**4*.6)*np.clip(RAD/60,0,1)*np.exp(-RAD/230)*(.55+.75*hit)
        ra=cv2.resize(ra,(W,H));f=cv2.add(f,(ra[...,None]*np.array([120,62,16])).clip(0,255).astype(np.uint8))
        e=np.zeros((H//2,W//2,3),np.uint8)
        for x,p,sp,r,w in EM:
            q=(p-(t-DROP)*sp*.55)%1;cv2.circle(e,(int((x+36*math.sin(w+t*2))/2),int(q*H/2)),max(1,int(r*(.4+.6*q)/2)),(255,int(110+110*q),40),-1,cv2.LINE_AA)
        e=cv2.resize(e,(W,H));f=cv2.add(f,cv2.addWeighted(e,.9,cv2.GaussianBlur(cv2.resize(e,(W//4,H//4)),(0,0),4).repeat(4,0).repeat(4,1),1.2,0))
    if d and b<27 or not d:
        s=int((13 if d else 5)*(math.exp(-u*9)+(.5*hit if d else 0)))
        if s>0:h=f.copy();h[:,s:,0]=f[:,:-s,0];h[:,:-s,2]=f[:,s:,2];f=h
    if not d:
        sc=1+.35*math.exp(-u*11);put(f,YT[k],W/2,300,sc);put(f,SUB[k],W/2,1470,1,ease((u-.25)/.2))
        if k==0:p=.5+.5*math.sin(t*9);x,y=c;x=W/2+(x-W/2)*z+dx;y=860+(y-860)*z+dy;cv2.circle(f,(int(x),int(y)),int(46+22*p),(255,214,40),6,cv2.LINE_AA)
        if b>11.35:f=(f*(1-ease((b-11.35)/.3))).astype(np.uint8)
    else:
        q=b-12;pu=1+.05*hit;put(f,YT[k],W/2,300,1+.35*math.exp(-u*11))
        if q<3:pass
        elif q<8:put(f,N1,W/2,1400,back((q-3)*BT/.22)*pu);put(f,N2,W/2,1555,back((q-4)*BT/.22) if q>4 else 0)
        elif q<12:put(f,N1,W/2,1400,pu);put(f,N3,W/2,1555,back((q-8)*BT/.22))
        elif q<16:put(f,N4,W/2,1450,back((q-12)*BT/.2)*(1+.09*hit))
        else:put(f,N4,W/2,1430,pu);put(f,N5,W/2,1580,back((q-16)*BT/.22))
        fl=math.exp(-u*8)*(.95 if q<.6 else .5)
        if fl>.03:f=cv2.addWeighted(f,1,np.full_like(f,255),fl,0)
    return f
def snd():
    n=int(DUR*SR);o=np.zeros(n+2*SR);r=np.random.default_rng(1);E=lambda d:np.arange(int(d*SR))/SR
    def add(x,t,g=1):i=int(max(t,0)*SR);k=min(len(x),len(o)-i);o[i:i+k]+=x[:k]*g
    def bass(f,d=.42):t=E(d);return np.tanh(3.2*np.sin(2*np.pi*(f*t+26*np.exp(-t*34)*-.12+ .9*(1-np.exp(-t*40)))) *np.exp(-t*3.2))*.62
    def bell(f,d=.24):t=E(d);x=np.sign(np.sin(2*np.pi*f*t))+np.sign(np.sin(2*np.pi*f*1.48*t));x=np.convolve(x,np.ones(5)/5,'same');return x*np.exp(-t*15)*.17
    def clap():t=E(.22);x=r.normal(0,1,len(t));x=x-np.convolve(x,np.ones(12)/12,'same');return x*np.exp(-t*20)*.34
    def hat(d=.05):t=E(d);x=np.diff(r.normal(0,1,len(t)+1));return x*np.exp(-t*85)*.13
    def boom():t=E(1.6);return np.tanh(2.4*np.sin(2*np.pi*(38*t+18*(1-np.exp(-t*9))/3))*np.exp(-t*2.1))*.95
    A=220.;m=[0,None,0,3,None,0,-2,None,0,None,7,5,None,3,-2,0]
    for i in range(12*2-2):
        s=m[i%16]
        if s is not None:add(bell(A*2**(s/12)*2),i*BT/2,.55)
    for q in(0,3,6,9):add(boom(),q*BT,.55)
    t=E(2*BT*1.0);rise=r.normal(0,1,len(t));rise=np.convolve(rise,np.ones(6)/6,'same')*(t/t[-1])**2*.35;add(rise,9.35*BT)
    add(boom(),DROP,1.15)
    for i in range(19*4):
        T=DROP+i*BT/4;st=i%16
        if st in(0,3,6,10,13):add(bass(A/4*2**({0:0,3:0,6:3,10:-2,13:0}[st]/12)),T,.95)
        if st in(4,12):add(clap(),T,1)
        add(hat(),T,.9 if i%2==0 else .5)
        if i%2==0:
            s=m[(i//2)%16]
            if s is not None:add(bell(A*2**(s/12)*(4 if (i//32)%2 else 2)),T,1)
    o=np.tanh(o[:n]*1.05);o[-int(.02*SR):]*=np.linspace(1,0,int(.02*SR));dl=int(.011*SR);R_=np.r_[np.zeros(dl),o[:-dl]]*.35+o*.8;z=np.c_[o,R_];z*=.85/abs(z).max()
    with wave.open('b.wav','wb') as f:f.setnchannels(2);f.setsampwidth(2);f.setframerate(SR);f.writeframes((z*32000).astype('<i2').tobytes())
def part(a):
    k,i0,i1=a;p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','30','-i','-','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-c:v','libx264','-preset','veryfast','-crf','18','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',f'q{k}.mp4'],stdin=subprocess.PIPE)
    for i in range(i0,i1):p.stdin.write(frame(i/FPS).tobytes())
    p.stdin.close();return p.wait()
if A_[1:]==['go']:
    snd();N=int(DUR*FPS)
    with mp.Pool(4) as p:print(p.map(part,[(k,k*N//4,(k+1)*N//4) for k in range(4)]))
    open('l2.txt','w').write(''.join(f"file 'q{k}.mp4'\n" for k in range(4)));subprocess.run(['ffmpeg','-v','error','-y','-f','concat','-i','l2.txt','-i','b.wav','-c:v','copy','-af','loudnorm=I=-14:TP=-1.5,aresample=48000','-c:a','aac','-b:a','192k','-shortest','-movflags','+faststart','aura.mp4'],check=True)
else:
    o=[cv2.resize(frame(float(x)*BT),(270,480),interpolation=cv2.INTER_AREA) for x in A_[1:]];cv2.imwrite('st.jpg',cv2.cvtColor(np.vstack([np.hstack(o[:5]),np.hstack(o[5:10])]),cv2.COLOR_RGB2BGR))
