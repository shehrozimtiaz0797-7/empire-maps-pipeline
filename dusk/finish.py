"""Duskville: sound, words on the picture, check.  python finish.py story.json VOICEDIR PARTSDIR OUT.mp4"""
import json,math,subprocess,sys,wave,os,glob
import numpy as np,cv2
from PIL import Image,ImageDraw,ImageFont
HERE=os.path.dirname(os.path.abspath(__file__));ST=json.load(open(sys.argv[1]));VD,PD,OUTF=sys.argv[2:5];PL=json.load(open(VD+'/plan.json'));W,H,FPS=1080,1920,24;TEND=PL['total'];S=PL['lines'];WD=PL['words'];LN=ST['lines']
CUT=[a for a,b in PL['shots'][1:]];TENS=S[ST.get('tension',len(S)//3)]
F=ImageFont.truetype(HERE+'/Nunito.ttf',78);F.set_variation_by_axes([900]);KEEP={'I',"I'm","I'd","I'll","I've",'Mom','Dad','Eli','Ruby','Duskville',"Mom's","Dad's"}
def word(q,i,k):
    q=q.strip();return q if q in KEEP or q.isupper() and len(q)>1 and not q.isdigit() else q.lower() if not (q in('Mom','Dad')) else q
def cap(s,z):
    im=Image.new('RGBA',(1000,200),(0,0,0,0));d=ImageDraw.Draw(im);d.text((500,106),s,font=F,fill=(8,10,24,150),anchor='mm',stroke_width=10,stroke_fill=(8,10,24,150));im=Image.fromarray(cv2.GaussianBlur(np.asarray(im),(0,0),5));d=ImageDraw.Draw(im);d.text((500,100),s,font=F,fill=(255,255,255,255),anchor='mm',stroke_width=7,stroke_fill=(22,26,48,255))
    if z!=1:im=im.resize((int(1000*z),int(200*z)),Image.BICUBIC)
    return np.asarray(im).astype(np.float32)/255
def sound():
    sr=48000;n=int(TEND*sr);o=np.zeros(n);v=np.zeros(n);r=np.random.default_rng(1);lp=lambda x,k:np.convolve(x,np.hanning(k)/np.hanning(k).sum(),'same')
    def add(x,t,g=1,d=None):
        d=o if d is None else d;a=max(0,int(t*sr));x=x[:max(0,n-a)];d[a:a+len(x)]+=x*g
    U=lambda s:np.arange(int(s*sr))/sr
    for i,l in enumerate(LN):
        fl=dict(call='highpass=f=420,lowpass=f=3100,acompressor=ratio=6:threshold=0.05:makeup=3',behind='lowpass=f=1100,highpass=f=90,aecho=0.8:0.6:60|130:0.3|0.2',far='lowpass=f=2600,highpass=f=180,aecho=0.8:0.7:120|260:0.4|0.28').get(l['s'],'highpass=f=70,acompressor=ratio=2.5:threshold=0.1' if l['s'] in('n','eli') else 'highpass=f=70,aecho=0.8:0.5:45|90:0.18|0.09')
        x=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',f'{VD}/l{i:02d}.mp3','-af',fl,'-ac','1','-ar','48000','-f','f32le','-'],capture_output=True).stdout,np.float32).astype(float);x=x*(.165 if l['s']!='call' else .155)/np.sqrt((x[np.abs(x)>.02]**2).mean());add(x,S[i],1,v)
    CH=[(110,164.8,220,261.6),(87.3,174.6,220,261.6),(98,146.8,196,246.9),(110,164.8,220,246.9)];a=0;k=0
    while a<TENS:
        L=min(3.8,TENS-a)+.8;u=U(L);e=np.minimum(1,u/.6)*np.minimum(1,(L-u)/.8);add(sum(np.sin(2*np.pi*f*u*(1+d)+i)+.3*np.sin(4*np.pi*f*u*(1+d)) for i,f in enumerate(CH[k%4]) for d in(-.0022,.0019))*e,a,.0062);a+=3.8;k+=1
    N=[440,523.3,659.3,523.3,784,659.3,440,523.3,698.5,659.3,523.3,440,392,493.9,587.3,493.9,440,493.9,659.3,440]
    for i,q in enumerate(np.arange(0,TENS-.3,.6)):f=N[i%20];u=U(1.6);add((np.sin(2*np.pi*f*u)+.25*np.sin(4*np.pi*f*u)*np.exp(-u*5)+.1*np.sin(6*np.pi*f*u)*np.exp(-u*9))*np.exp(-u*3)*np.minimum(1,u*300),q,.028)
    z=lp(r.standard_normal(n),700);o+=z/z.std()*.010
    L=TEND-TENS;u=U(L);add(sum(np.sin(2*np.pi*f*u+i)*(1+.3*np.sin(2*np.pi*(.7+i*.23)*u)) for i,f in enumerate((55,58.3,110,116.5,164.8)))*np.minimum(1,u/1.2)*(.75+.45*u/L),TENS,.017)
    for i,q in enumerate(np.arange(TENS+1.0,TEND-1,2.4)):f=[440,415.3,523.3,466.2,392,415.3][i%6]/2;u=U(2.6);add((np.sin(2*np.pi*f*u)+.5*np.sin(2*np.pi*f*2.01*u)*np.exp(-u*3)+.25*np.sin(2*np.pi*f*3.98*u)*np.exp(-u*6))*np.exp(-u*1.7)*np.minimum(1,u*200),q,.040)
    for c in CUT:k=int(.20*sr);u=np.linspace(0,1,k);add(lp(r.standard_normal(k),18)*np.sin(np.pi*u)**2,c-.11,.15)
    def bell(t,L):
        u=U(L+.35);h=np.zeros(len(u))
        for q in np.arange(0,L,1/22):a=int(q*sr);uu=u[:len(u)-a];h[a:]+=(np.sin(2*np.pi*1180*uu)+.8*np.sin(2*np.pi*1490*uu)+.4*np.sin(2*np.pi*2950*uu))*np.exp(-uu*16)
        add(h*np.minimum(1,(L+.35-u)/.2),t,.030)
    def fx(k,t):
        nz=lambda s:r.standard_normal(int(s*sr))
        if k=='ring':bell(t-.35,.25);bell(t,.6);bell(t+.9,.45)
        elif k=='chime':u=U(2.2);add(sum(a*np.sin(2*np.pi*f*u)*np.exp(-u*d) for f,a,d in((392,1,1.6),(784,.5,2.4),(1045,.35,3),(1568,.2,4))),t,.07)
        elif k=='pick':u=U(.08);add((np.sin(2*np.pi*240*u)+nz(.08)*.5)*np.exp(-u*60),t,.22);add((np.sin(2*np.pi*310*u)+nz(.08)*.5)*np.exp(-u*80),t+.1,.14)
        elif k=='tick':
            for q in np.arange(0,1.2,.25):u=U(.04);add(np.sin(2*np.pi*2300*u)*np.exp(-u*150)+nz(.04)*np.exp(-u*400)*.5,t+q,.09)
        elif k=='heart':
            for q in np.arange(0,4.5,.8):
                for d,g in((0,1),(.19,.7)):u=U(.3);add(np.sin(2*np.pi*(48*u+2.5*(1-np.exp(-u*30))))*np.exp(-u*14),t+q+d,.20*g)
        elif k=='boom':u=U(2);x=lp(nz(2),300);add((np.sin(2*np.pi*(38*u+9*(1-np.exp(-u*9))))+x/x.std()*.2)*np.exp(-u*2.2)*np.minimum(1,u*120),t,.34)
        elif k=='sting':u=np.linspace(0,1,int(.9*sr));add(sum(np.sin(2*np.pi*np.cumsum(f0*(1+.4*u*u))/sr) for f0 in(440,466,622,659))/4*np.minimum(1,u*30)*(1-u)**.6,t,.13);fx('boom',t)
        elif k=='creak':u=U(.7);f=230+110*u+30*np.sin(2*np.pi*9*u);x=lp(np.sign(np.sin(2*np.pi*np.cumsum(f)/sr)),40)*(.5+.5*np.sin(2*np.pi*27*u))*np.sin(np.pi*u/.7);add(x,t-.3,.045)
        elif k=='knock':
            for q in(0,.24,.48):u=U(.14);add((np.sin(2*np.pi*150*u)+.5*np.sin(2*np.pi*330*u)+lp(nz(.14),20)*2)*np.exp(-u*38),t+q,.25)
        elif k=='steps':
            for i in range(5):u=U(.13);add((np.sin(2*np.pi*85*u)+lp(nz(.13),40)*3)*np.exp(-u*42),t+i*.42,.16)
        elif k=='static':x=lp(nz(1.5),9)-lp(nz(1.5),60);u=U(1.5);add(x/x.std()*np.minimum(1,u/.05)*np.minimum(1,(1.5-u)/.3),t,.020)
        elif k=='wind':x=lp(nz(3),160);u=U(3);add(x/x.std()*np.sin(np.pi*u/3)*(1+.4*np.sin(u*4)),t,.035)
        elif k=='click':u=U(.05);add((np.sin(2*np.pi*900*u)+nz(.05)*.6)*np.exp(-u*130),t,.16)
        elif k=='paper':x=nz(.35)-lp(nz(.35),12);u=U(.35);add(x*np.sin(np.pi*u/.35)*(.4+.6*(np.sin(u*95)>0)),t,.022)
        elif k=='bell':u=U(3);add(sum(a*np.sin(2*np.pi*f*u)*np.exp(-u*d) for f,a,d in((196,1,1),(392,.6,1.6),(466,.4,2),(588,.3,2.4),(784,.2,3))),t,.10)
        elif k=='rise':u=np.linspace(0,1,int(1.2*sr));add(sum(np.sin(2*np.pi*np.cumsum(f0*(1+.9*u*u))/sr) for f0 in(110,116.5,155.6,164.8))/4*u**2,t-1.2,.20)
        else:raise SystemExit('unknown sound '+k)
    for k,i,w in ST.get('sfx',[]):
        q=[x for x in WD if x['i']==i and x['k']==max(w,0)]
        if not q:raise SystemExit(f'sound {k} at a word that does not exist: {i} {w}')
        fx(k,S[i]-.1 if w<0 else q[0]['t'])
    u=TEND-.9;fx('boom',u);g=lp((np.abs(v)>.02).astype(float),9600);o*=1-.45*np.clip(g*1.5,0,1);m=np.tanh((v*1.25+o)*1.15);m[-int(.08*sr):]*=np.linspace(1,0,int(.08*sr));db=20*np.log10(np.sqrt((v[np.abs(v)>.01]**2).mean())/np.sqrt((o**2).mean()));print('RESULT voice over music dB',round(db,1))
    f=wave.open('raw.wav','wb');f.setnchannels(1);f.setsampwidth(2);f.setframerate(sr);f.writeframes((np.clip(m,-1,1)*32000).astype('<i2').tobytes());f.close();subprocess.run('ffmpeg -v error -y -i raw.wav -af loudnorm=I=-14:TP=-1.2:LRA=9 -ar 48000 -ac 2 mix.wav',shell=True,check=True);return db
def video():
    yy,xx=np.mgrid[0:H,0:W].astype(np.float32);V=np.clip(1.06-.67*(((xx/W-.5)*1.25)**2+((yy/H-.5)*1.15)**2),0,1.03)[...,None];r=np.random.default_rng(1);G=[(cv2.resize(r.standard_normal((H//2,W//2)).astype(np.float32),(W,H))*.008)[...,None] for _ in range(6)];P=sorted(glob.glob(PD+'/p*.mp4'));open('l.txt','w').write(''.join("file '%s'\n"%os.path.abspath(p) for p in P))
    rd=subprocess.Popen(['ffmpeg','-v','error','-f','concat','-safe','0','-i','l.txt','-vf',f'scale={W}:{H}:flags=lanczos,unsharp=5:5:.35','-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE)
    wr=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','24','-i','-','-i','mix.wav','-c:v','libx264','-preset','medium','-b:v','9M','-maxrate','13M','-bufsize','18M','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-shortest','-movflags','+faststart',OUTF],stdin=subprocess.PIPE);n=0;dark=0;ends=[max(x['t']+x['d'] for x in WD if x['i']==i) for i in range(len(S))]
    while 1:
        b=rd.stdout.read(W*H*3)
        if len(b)<W*H*3:break
        t=n/FPS;im=np.frombuffer(b,np.uint8).reshape(H,W,3).astype(np.float32)/255;s=cv2.resize(np.clip(im-.72,0,1),(W//8,H//8),interpolation=cv2.INTER_AREA);s=cv2.resize(cv2.GaussianBlur(s,(0,0),9),(W,H));im=(im+s*.55)*V+G[n%6];l=im.mean(2,keepdims=True);im=l+(im-l)*1.10;dark+=l.mean()<.02
        q=[x for x in WD if x['t']<=t+.02]
        if q and t<ends[q[-1]['i']]+.30:
            q=q[-1];c=cap(word(q['w'],q['i'],q['k']),1+.10*max(0,1-(t-q['t'])/.09));h,ww=c.shape[:2];y=1312-h//2;x=W//2-ww//2;x0=max(0,x);c=c[:,x0-x:x0-x+W];im[y:y+h,x0:x0+c.shape[1]]=im[y:y+h,x0:x0+c.shape[1]]*(1-c[...,3:])+c[...,:3]*c[...,3:]
        wr.stdin.write((np.clip(im,0,1)*255).astype(np.uint8).tobytes());n+=1
    wr.stdin.close();wr.wait();print('RESULT frames',n,'of',PL['frames'],'dark',dark);return n,dark
db=sound();n,dark=video();ok=n==PL['frames'] and dark<12 and db>7 and TEND<59.5
T=[a+(b-a)*.6 for a,b in PL['shots']];os.makedirs('sh',exist_ok=True)
for i,t in enumerate(T):subprocess.run(['ffmpeg','-v','error','-y','-ss',f'{t:.2f}','-i',OUTF,'-frames:v','1','-vf','scale=270:-1',f'sh/{i:02d}.jpg'])
I=[Image.open(f) for f in sorted(glob.glob('sh/*.jpg'))];k=Image.new('RGB',(9*274,-(-len(I)//9)*484));[k.paste(m,((i%9)*274,(i//9)*484)) for i,m in enumerate(I)];k.save(OUTF[:-4]+'.jpg',quality=88);print('RESULT seconds',TEND,'OK' if ok else 'BAD');sys.exit(0 if ok else 1)
