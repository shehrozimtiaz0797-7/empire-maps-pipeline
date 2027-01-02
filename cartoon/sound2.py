"""Sound for any country cartoon: voices, a small own band (fun, sad, march, chase) and sounds made in code. Reads plan.json (film.py still) and v/. Writes mix.wav."""
import json,numpy as np,subprocess,wave
P=json.load(open('plan.json'));w=json.load(open('v/w.json'));S,E,T=P['S'],P['END'],P['T'];sr=48000;n=int(T*sr);v=np.zeros(n);o=np.zeros(n);f=np.zeros(n);r=np.random.default_rng(1)
U=lambda s:np.arange(int(s*sr))/sr
def add(d,x,t,g=1):
    a=max(0,int(t*sr));x=x[:max(0,n-a)];d[a:a+len(x)]+=x*g
lp=lambda x,k:np.convolve(x,np.hanning(k)/np.hanning(k).sum(),'same')
for i in range(len(w)):
    x=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',f'v/{i}.mp3','-af','highpass=f=80,acompressor=ratio=2.5:threshold=0.1','-ac','1','-ar','48000','-f','f32le','-'],capture_output=True).stdout,np.float32).astype(float);add(v,x*.16/np.sqrt((x[np.abs(x)>.02]**2).mean()),S[i])
def pl(fr,d=.9,b=5):u=U(d);return (np.sin(2*np.pi*fr*u)+.45*np.sin(4*np.pi*fr*u)*np.exp(-u*7)+.2*np.sin(6*np.pi*fr*u)*np.exp(-u*11))*np.exp(-u*b)*np.minimum(1,u*400)
m=lambda k:440*2**((k-69)/12)
def snare(t,g):x=r.standard_normal(int(.09*sr));add(o,(x-lp(x,7))*np.exp(-U(.09)*38),t,g)
def tune(a,b,mode):
    C,F,G,A,D=[60,64,67],[60,65,69],[59,62,67],[57,60,64],[57,62,65];ch,bt,g={'fun':([C,F,G,C],.21,.045),'sad':([A,D],.3,.05),'march':([C,G],.2,.05),'chase':([A,A,D,G],.145,.042),'epic':([[50,57,62],[50,57,65],[46,53,62],[45,52,61]],.3,.05),'epic2':([[50,57,62],[46,53,62],[48,55,64],[45,52,61]],.24,.055)}[mode];t=a;k=0
    while t<b-.05:
        c=ch[(k//8)%len(ch)]
        if mode in('epic','epic2'):
            if k%8==0:
                for q in c:
                    u=U(bt*8+.6);e=np.minimum(1,u/.5)*np.minimum(1,(u[-1]-u)/.6);y=sum(np.sin(2*np.pi*m(q)*h*u*(1+.0015*d)+.02*np.sin(u*31))/h**1.3 for h in(1,2,3,4) for d in(-1,1));add(o,lp(y*e,25),t,g*.42)
            if k%8 in((0,3,6) if mode=='epic2' else (0,)):u=U(.7);add(o,np.sin(2*np.pi*(52*u+3.4*(1-np.exp(-u*18))))*np.exp(-u*6.5),t,g*4.2)
            if mode=='epic2' and k%2==0:x=lp(r.standard_normal(int(.12*sr)),30);add(o,x/x.std()*np.exp(-U(.12)*40),t,g*.5)
            if mode=='epic2' or k%2==0:add(o,pl(m(c[[0,2,1,2,0,2,1,2][k%8]]+12),.9,4.5),t,g*(.55 if mode=='epic2' else .35))
        elif mode=='sad':
            add(o,pl(m(c[[0,1,2,1,2,1,0,1][k%8]]+12),1.6,2.6),t,g*.9)
            if k%8==0:
                for q in c:u=U(bt*8+.5);add(o,np.sin(2*np.pi*m(q)*u)*np.minimum(1,u/.4)*np.minimum(1,(u[-1]-u)/.5),t,g*.35)
        else:
            if k%4==0 or (mode=='chase' and k%2==0):add(o,pl(m(c[0]-12),.5,7),t,g*1.5)
            if k%2==1:
                for q in c:add(o,pl(m(q),.3,12),t,g*.5)
            add(o,pl(m(c[[0,2,1,2,0,1,2,1][k%8]]+12),.5,8),t,g*.7)
            if mode=='march':snare(t,g*(.8 if k%4==0 else .35))
            elif k%4==2:snare(t,g*.35)
        t+=bt;k+=1
for a,b,k in P['tunes']:tune(a,b,k)
def noi(d,k,t,g):x=lp(r.standard_normal(int(d*sr)),k);u=np.linspace(0,1,len(x));add(f,x/x.std()*np.sin(np.pi*u)**2,t,g)
def cue(t,k,g):
    if k=='whoosh':noi(.35,18,t,g)
    elif k=='pop':u=U(.12);add(f,np.sin(2*np.pi*(420*u+900*u*u))*np.exp(-u*28),t,g)
    elif k=='buzz':u=U(.28);add(f,np.sign(np.sin(2*np.pi*150*u))*np.exp(-u*7)*.5,t,g)
    elif k=='sting':
        for i,q in enumerate((392,370,349)):u=U(.5);add(f,np.sin(2*np.pi*q*u)*np.exp(-u*(3 if i==2 else 9))*(1+.3*np.sin(u*36)),t+i*.15,g)
    elif k=='clack':
        for i in(0,.09):x=r.standard_normal(int(.05*sr));add(f,lp(x,5)*np.exp(-U(.05)*80),t+i,g)
    elif k=='step':u=U(.09);x=lp(r.standard_normal(len(u)),40);add(f,(np.sin(2*np.pi*78*u)+x/x.std()*.5)*np.exp(-u*55),t,g*(.7+.3*r.random()))
    elif k=='boom':u=U(.5);x=lp(r.standard_normal(len(u)),60);add(f,(np.sin(2*np.pi*(60*u+4*(1-np.exp(-u*20))))+x/x.std()*.4)*np.exp(-u*9),t,g)
    elif k=='honk':u=U(.13);add(f,np.sign(np.sin(2*np.pi*(560*u-900*u*u)))*np.exp(-u*16),t,g)
    elif k=='boing':u=U(.6);add(f,np.sin(2*np.pi*(190*u+9*np.sin(u*46)*np.exp(-u*5)/3))*np.exp(-u*5),t,g)
    elif k=='motor':u=U(2.3);add(f,lp(np.sign(np.sin(2*np.pi*(52*u+1.2*np.sin(u*13)))),30)*np.minimum(1,u*6)*np.minimum(1,(u[-1]-u)*4),t,g)
    elif k=='fanfare':
        for i,q in enumerate((523,523,659,784)):add(f,pl(q,.8,4)+.5*pl(q*1.5,.8,5),t+[0,.14,.28,.42][i],g)
    elif k=='chime':
        for q,d in((784,0),(988,.1),(1175,.2)):add(f,pl(q,1.6,3),t+d,g)
    elif k=='clank':
        u=U(.9);add(f,sum(np.sin(2*np.pi*q*u+i)*np.exp(-u*(7+2*i)) for i,q in enumerate((310,523,817,1290,2110)))*.5,t,g)
        for d in(.07,.13,.2):x=r.standard_normal(int(.05*sr));add(f,(x-lp(x,7))*np.exp(-U(.05)*90)*.5,t+d,g)
    elif k=='riser':u=U(1.1);x=lp(r.standard_normal(len(u)),14);add(f,x/x.std()*(u/1.1)**2.2*np.minimum(1,(1.1-u)/.06),t,g)
    elif k=='bell':u=U(2.6);add(f,sum(np.sin(2*np.pi*196*q*u)*np.exp(-u*(1.2+q*.5))/q for q in(1,2,2.76,4.1)),t,g)
    elif k=='wood':u=U(.14);a_=150*(.85+.35*r.random());add(f,(np.sin(2*np.pi*a_*u)+.5*np.sin(2*np.pi*a_*2.7*u))*np.exp(-u*42),t,g)
    elif k=='heave':
        u=U(.34);b_=r.standard_normal(len(u));y=0
        for q in(98,123,147):y=y+np.sign(np.sin(2*np.pi*q*u*(1-.12*u)+.5*np.sin(u*20)))
        add(f,(lp(y,60)+.15*lp(b_,20))*np.sin(np.pi*u/.34),t,g*.5)
    elif k=='sea':noi(4,110,t,g)
    elif k=='clink':u=U(.5);add(f,sum(np.sin(2*np.pi*q*u) for q in(2100,3170,4730))*np.exp(-u*13),t,g)
    else:raise SystemExit('unknown sound '+k)
for c in P['cues']:cue(*c)
g=lp((np.abs(v)>.02).astype(float),9600);o*=1-.4*np.clip(g*1.5,0,1);x=np.tanh((v*1.25+o+f)*1.1);x[-int(.25*sr):]*=np.linspace(1,0,int(.25*sr));rm=lambda a:np.sqrt((a[np.abs(v)>.01]**2).mean());print('voice over music + effects, dB',round(20*np.log10(rm(v*1.25)/rm(o+f)),1))
h=wave.open('raw.wav','wb');h.setnchannels(1);h.setsampwidth(2);h.setframerate(sr);h.writeframes((np.clip(x,-1,1)*32000).astype('<i2').tobytes());h.close();subprocess.run('ffmpeg -v error -y -i raw.wav -af loudnorm=I=-14:TP=-1.2:LRA=9 -ar 48000 -ac 2 mix.wav',shell=True,check=True)
