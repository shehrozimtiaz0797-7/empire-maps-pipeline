import json,numpy as np,subprocess,wave
P=json.load(open('plan.json'));w=json.load(open('v/w.json'));S,E,T=P['S'],P['END'],P['T'];sr=48000;n=int(T*sr);v=np.zeros(n);o=np.zeros(n);f=np.zeros(n);r=np.random.default_rng(1)
U=lambda s:np.arange(int(s*sr))/sr
def add(d,x,t,g=1):
    a=max(0,int(t*sr));x=x[:max(0,n-a)];d[a:a+len(x)]+=x*g
lp=lambda x,k:np.convolve(x,np.hanning(k)/np.hanning(k).sum(),'same')
for i,l in enumerate(w):
    x=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',f'v/{i}.mp3','-af','highpass=f=80,acompressor=ratio=2.5:threshold=0.1','-ac','1','-ar','48000','-f','f32le','-'],capture_output=True).stdout,np.float32).astype(float);add(v,x*.16/np.sqrt((x[np.abs(x)>.02]**2).mean()),S[i])
def pl(fr,d=.9,b=5):u=U(d);return (np.sin(2*np.pi*fr*u)+.45*np.sin(4*np.pi*fr*u)*np.exp(-u*7)+.2*np.sin(6*np.pi*fr*u)*np.exp(-u*11))*np.exp(-u*b)*np.minimum(1,u*400)
m=lambda k:440*2**((k-69)/12)
def tune(a,b,ch,bt,g,mode):
    t=a;k=0
    while t<b-.05:
        c=ch[(k//8)%len(ch)]
        if mode=='fun':
            if k%4==0:add(o,pl(m(c[0]-12),.5,6),t,g*1.5)
            if k%2==1:
                for q in c:add(o,pl(m(q),.35,11),t,g*.55)
            add(o,pl(m(c[[0,2,1,2,0,1,2,1][k%8]]+12),.5,8),t,g*.7)
            if k%4==2:x=r.standard_normal(int(.05*sr));add(o,(x-lp(x,9))*np.exp(-U(.05)*70),t,g*.35)
        else:
            add(o,pl(m(c[[0,1,2,1,2,1,0,1][k%8]]+12),1.6,2.6),t,g*.9)
            if k%8==0:
                for q in c:u=U(bt*8+.5);add(o,np.sin(2*np.pi*m(q)*u)*np.minimum(1,u/.4)*np.minimum(1,(u[-1]-u)/.5),t,g*.35)
        t+=bt;k+=1
C,F,Gg,Am,Dm=[60,64,67],[60,65,69],[59,62,67],[57,60,64],[57,62,65]
tune(0,P['war']-.05,[C,F,Gg,C],.21,.045,'fun');tune(P['took']+.5,S[5]-.1,[Am,Dm],.3,.05,'sad');tune(S[5]-.02,S[7]-.15,[C,F,C,Gg],.21,.045,'fun');tune(S[7]-.05,T-.5,[F,C,Gg,C],.3,.055,'sad')
def noi(d,k,t,g):x=lp(r.standard_normal(int(d*sr)),k);u=np.linspace(0,1,len(x));add(f,x/x.std()*np.sin(np.pi*u)**2,t,g)
def popp(t):u=U(.12);add(f,np.sin(2*np.pi*(420*u+900*u*u))*np.exp(-u*28),t,.16)
for t in(S[1]-.04,S[3]-.05,S[5]-.05,S[7]-.05):noi(.35,18,t-.18,.05)
nv=S[0]+[a for a,d,q in w[0][2] if 'navy' in q.lower()][0];se=S[0]+[a for a,d,q in w[0][2] if 'sea' in q.lower()][0];popp(nv);
u=U(.28);add(f,np.sign(np.sin(2*np.pi*150*u))*np.exp(-u*7)*.5,se,.07)
popp(S[1]+.05);popp(P['beach']-.1);noi(1.6,60,S[1]+.4,.022);noi(1.5,60,S[2]-.1,.025)
for i,d in enumerate((0,.32,.64,.96)):u=U(.5);x=lp(r.standard_normal(len(u)),60);add(f,(np.sin(2*np.pi*(60*u+4*(1-np.exp(-u*20))))+x/x.std()*.4)*np.exp(-u*9),P['war']+.1+d,.2)
u=U(.8);add(f,np.sin(2*np.pi*(250*u+420*u*u))*np.sin(np.pi*u/.8),P['took']-.05,.07)
u=U(1.1);add(f,sum(np.sin(2*np.pi*(q*u-30*u*u*q/330)) for q in(330,392))*np.exp(-u*2.2)*np.minimum(1,u*50),P['coast']+.3,.05)
noi(4,90,S[5],.02)
for d in(0,.17):u=U(.13);add(f,np.sign(np.sin(2*np.pi*(560*u-900*u*u)))*np.exp(-u*16),E[6]+.1+d,.045)
noi(4,140,S[7],.03)
for q,d in((784,0),(988,.1),(1175,.2)):add(f,pl(q,1.6,3),E[8]+.12+d,.06)
g=lp((np.abs(v)>.02).astype(float),9600);o*=1-.4*np.clip(g*1.5,0,1);x=np.tanh((v*1.25+o+f)*1.1);x[-int(.25*sr):]*=np.linspace(1,0,int(.25*sr));print('voice/music dB',20*np.log10(np.sqrt((v[np.abs(v)>.01]**2).mean())/np.sqrt((o**2).mean())))
h=wave.open('raw.wav','wb');h.setnchannels(1);h.setsampwidth(2);h.setframerate(sr);h.writeframes((np.clip(x,-1,1)*32000).astype('<i2').tobytes());h.close();subprocess.run('ffmpeg -v error -y -i raw.wav -af loudnorm=I=-14:TP=-1.2:LRA=9 -ar 48000 -ac 2 mix.wav',shell=True,check=True)
