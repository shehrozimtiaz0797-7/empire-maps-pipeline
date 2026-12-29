"""GAME_SPEC=game/queue/x.json python game/guess.py -> guess.mp4 (33 seconds; the voice is made by game/say.py into game/v)"""
import sys;sys.argv=['x','no']
from game import *
import multiprocessing as mp
sys.path.insert(0,L+'../music');import tunes;from voicefirst import under
N=int(DUR*FPS)
def rd(p,ch=1):
    r=subprocess.run(['ffmpeg','-v','error','-i',p,'-ac',str(ch),'-ar',str(SR),'-f','f32le','-'],capture_output=True).stdout;x=np.frombuffer(r,np.float32).astype(float);return x.reshape(-1,ch) if ch>1 else x
def snd():
    n=int(DUR*SR);v=np.zeros(n+SR);fx=np.zeros(n+SR);rg=np.random.default_rng(3)
    def add(b,x,t,g=1):i=int(t*SR);k=min(len(x),len(b)-i);b[i:i+k]+=x[:k]*g
    def vo(k,t):
        x=rd(D+f'v/{k}.mp3');q=np.where(abs(x)>.012)[0];x=x[q[0]:q[-1]+1500];x*=.17/np.sqrt((x[abs(x)>.012]**2).mean());add(v,x,t);return len(x)/SR
    print('hook',vo('hook',.02),[ (round(vo(f'l{i+1}',T0+i*RD+.30),2) if i else 0,round(vo(f'r{i+1}',T0+i*RD+REV+.10),2)) for i in range(5)],vo('end',T0+5*RD+.05))
    E_=lambda d:np.arange(int(d*SR))/SR
    def tick(f):t=E_(.13);return np.sin(2*np.pi*f*t)*np.exp(-t*38)*.5
    def ding():t=E_(.9);return sum(np.sin(2*np.pi*f*t)*np.exp(-t*5)*a for f,a in((1046,.30),(1318,.22),(1568,.22),(2093,.12)))
    def whoosh(d=.35):
        t=E_(d);x=rg.normal(0,1,len(t));x=np.convolve(x,np.ones(14)/14,'same');return x*np.sin(np.pi*t/d)**2*1.1
    def thud():t=E_(.4);return np.sin(2*np.pi*(95*t-60*t*t))*np.exp(-t*11)*.8
    for i in range(5):
        a=T0+i*RD;add(fx,whoosh(),a-.12,.5)
        for q in range(3):add(fx,tick(420+80*q),a+.16+q*.09,.5)
        st=(REV-CNT)/3
        for q in range(3):add(fx,tick((880,880,1175)[q]),a+CNT+q*st,.8);add(fx,tick(660),a+CNT+(q+.5)*st,.35)
        add(fx,ding(),a+REV,.62);add(fx,whoosh(.5),a+REV+.12,.45);add(fx,thud(),a+REV+.42,.6)
    add(fx,thud(),0,.9);add(fx,ding(),T0+5*RD+.4,.5);v=v[:n];fx=fx[:n]
    tunes.make(DUR+6,'m.wav',drop=8,hit=DUR+1.6,pick=sum(map(ord,SP['id']))%8,start2=8);m=rd('m.wav',2)[4*SR:4*SR+n];m=np.pad(m,((0,n-len(m)),(0,0)))
    z=under(v,m,SR,-21,-13)+v[:,None]+fx[:,None]*.55;z[-int(.05*SR):]*=np.linspace(1,0,int(.05*SR))[:,None];z*=.85/abs(z).max()
    with wave.open('a.wav','wb') as f:f.setnchannels(2);f.setsampwidth(2);f.setframerate(SR);f.writeframes((z*32000).astype('<i2').tobytes())
def part(a):
    k,i0,i1=a;p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-c:v','libx264','-preset','veryfast','-crf','17','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',f'p{k}.mp4'],stdin=subprocess.PIPE)
    for i in range(i0,i1):p.stdin.write(frame(i/FPS).tobytes())
    p.stdin.close();return p.wait()
snd()
with mp.Pool(4) as p:print(p.map(part,[(k,k*N//4,(k+1)*N//4) for k in range(4)]))
open('l.txt','w').write(''.join(f"file 'p{k}.mp4'\n" for k in range(4)))
subprocess.run(['ffmpeg','-v','error','-y','-f','concat','-i','l.txt','-i','a.wav','-c:v','copy','-af','loudnorm=I=-14:TP=-1.5,aresample=48000','-c:a','aac','-b:a','192k','-shortest','-movflags','+faststart','guess.mp4'],check=True)
