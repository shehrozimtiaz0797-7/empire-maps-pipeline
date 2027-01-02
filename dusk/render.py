"""Duskville: draws the pictures of one shot.  python render.py story.json plan.json SHOT A-B OUT [samples] [width]"""
import sys,os,json,math
HERE=os.path.dirname(os.path.abspath(__file__));__file__=os.path.join(HERE,'render.py')
ST=json.load(open(sys.argv[1]));PL=json.load(open(sys.argv[2]));SI=int(sys.argv[3]);A_,B_=[int(x) for x in sys.argv[4].split('-')];OUT_=sys.argv[5];NS=int(sys.argv[6]) if len(sys.argv)>6 else 12;WD=int(sys.argv[7]) if len(sys.argv)>7 else 720
exec(open(HERE+'/sets.py').read());exec(open(HERE+'/world.py').read())
sc.cycles.samples=NS;sc.render.resolution_x=WD;sc.render.resolution_y=int(WD*.725) if os.environ.get('PHOTO') else WD*16//9;OUT=OUT_;FPS=24
SH_=ST['shots'][SI];T0,T1=PL['shots'][SI];DUR=T1-T0;WORDS=PL['words']
FACE=dict(neutral=('flat',0,0,1),smile=('smile',0,.01,1),happy=('grin',.05,.05,1.06),worried=('wob',.30,.02,1.06),scared=('O',.34,.06,1.24),shock=('o',.18,.06,1.18),sad=('sad',.28,0,1),cry=('wob',.34,.02,1.08),angry=('flat',-.30,-.02,1),sly=('smile',-.16,0,1.02),creepy=('grin',-.17,.01,1.16),serious=('flat',.14,0,1),think=('flat',.16,.03,1))
LOOK=dict(c=(0,0),l=(-.85,0),r=(.85,0),u=(0,.9),d=(0,-.8))
def faceat(spec,u):
    'worried>scared@0.6'
    P=str(spec).split('>');c=P[0]
    for q in P[1:]:
        n,a=q.split('@')
        if u>=float(a):c=n
    return c
class Actor:
    def __init__(s,d,i):
        s.d=d;s.n=d['c'];s.x,s.y=d.get('at',[0,0]);s.rz=math.radians(d.get('turn',0));s.m=Man(s.x,s.y,s.rz,WHO[s.n]);s.h=s.it=None;s.seed=i*1.7;p=d.get('pose','stand')
        if p=='phone':s.h=handset(tuple(d.get('phone',RED if s.n in('eli','mom') else (.03,.03,.035))));holdear(s.m,d.get('hand',1),s.h)
        if d.get('hold'):k=d['hold'];k=k if isinstance(k,list) else [k];s.it=item(k[0],emp((0,-.54,.24),s.m.body),*(k[1:2]))
        if 'cry' in str(d.get('face')):s.m.tears()
    def pose(s,t,u):
        m,d=s.m,s.d;p=d.get('pose','stand');do=d.get('do','');z=t+s.seed;f=faceat(d.get('face','neutral'),u);mo,br,li,wi=FACE[f];tk=False
        for w in WORDS:
            if w['s']==s.n and w['t']-.02<=t+T0<=w['t']+w['d']*.9:tk=True
        if tk:mo='talk' if int((t+T0)*9)%2 else 'o'
        bl=(z%2.7)<.09 and f not in('scared','creepy');lk_=LOOK[faceat(d.get('look','c'),u)];m.face(mo,br,li,blink=bl,look=lk_,wide=wi)
        for o in m.tear:o.hide_render='cry'!=f;o.location.z=.28-.10*((t*.6)%1)
        bob=.009*S(z*4.2);hx,hy,hz=.03,0,.03*S(z*1.5)
        if 'nod' in do:hx+=.14*S(t*8)
        if 'no' in do.split(','):hz+=.24*S(t*9)
        if 'tremble' in do:hy+=.018*S(t*43);m.body.rotation_euler[1]=.006*S(t*47)
        if 'bounce' in do:bob+=.06*abs(S(t*9))
        if 'tilt' in do:hy+=.22*ez((u-.35)/.3)
        if 'down' in do:hx+=.24
        if 'up' in do.split(','):hx-=.16
        if 'lean' in do:m.body.rotation_euler[0]=.10*ez(u*1.5)
        if 'turnhead' in do:hz+=.75*ez((u-.25)/.35)*(1 if d.get('dir',1)>0 else -1)
        if 'turnback' in do:m.root.rotation_euler[2]=s.rz+PI*ez((u-.2)/.5)
        x,y=s.x,s.y
        if 'to' in d:
            k=ez(u) if 'run' not in do else u;x=s.x+(d['to'][0]-s.x)*k;y=s.y+(d['to'][1]-s.y)*k;L=math.hypot(d['to'][0]-s.x,d['to'][1]-s.y);a=.55*S(k*L*4.2);m.leg[0].rotation_euler[0]=a;m.leg[1].rotation_euler[0]=-a;bob+=.03*abs(C(k*L*4.2))
        m.root.location=(x,y,0);m.body.location.z=1+bob;m.head.rotation_euler=(hx,hy,hz);w=.03*S(z*3)
        L0,R0=(-.78,-.05,-.15),(.78,-.05,-.15);sw=0
        if 'to' in d:sw=.28*S(ez(u)*math.hypot(d['to'][0]-s.x,d['to'][1]-s.y)*4.2);L0=(-.76,-.05-sw,-.12);R0=(.76,-.05+sw,-.12)
        if d.get('hold') and p=='stand':p='hold'
        if p=='hold':L0=(-.20,-.54,.24);R0=(.20,-.54,.24);m.arm(0,L0,(-.9,.3,-.6));m.arm(1,R0,(.9,.3,-.6));return
        if p=='phone':
            i=d.get('hand',1);hand(m,i,s.h);m.arm(1-i,L0 if i else R0);return
        if p=='front':m.arm(0,(-.16,-.46,.34),(-.9,.3,-.6));m.arm(1,(.16,-.46,.34),(.9,.3,-.6));return
        if p=='hips':m.arm(0,(-.62,-.30,.22),(-1,.2,-.1));m.arm(1,(.62,-.30,.22),(1,.2,-.1));return
        if p=='mouth':m.arm(0,(-.22,-.58,1.0),(-.9,0,-.8));m.arm(1,(.22,-.58,1.0),(.9,0,-.8));return
        if p=='point':m.arm(0,L0);m.arm(1,(.55,-.95,.92+w),(.9,0,-.6));return
        if p=='wave' and d.get('mirror'):m.arm(1,R0);m.arm(0,(-.95-.10*S(t*11),-.25,1.45),(-.9,0,-.5));return
        if p=='wave':m.arm(0,L0);m.arm(1,(.95+.10*S(t*11),-.25,1.45),(.9,0,-.5));return
        if p=='reach':k=ez((u-.15)/.5);m.arm(0,L0);m.arm(1,mix((.75,-.3,.15),(.45,-.98,.72),k),(.9,.2,-.6));return
        if p=='knock':m.arm(0,L0);m.arm(1,(.38,-.80+.10*(S(t*16)>0),1.05),(.9,.2,-.6));return
        if p=='cheer':m.arm(0,(-.72,-.35,1.35+.05*S(t*9)),(-.9,0,-.5));m.arm(1,(.72,-.35,1.35-.05*S(t*9)),(.9,0,-.5));return
        if p=='hide':m.arm(0,(-.34,-.60,.92),(-.9,0,-.7));m.arm(1,(.34,-.60,.92),(.9,0,-.7));return
        m.arm(0,(L0[0],L0[1],L0[2]+w*.3));m.arm(1,(R0[0],R0[1],R0[2]-w*.3))
aux=None
if 'thing' in SH_:thing(SH_)
else:aux=PLACE[SH_['set']](SH_.get('opt',{}))
AC=[Actor(d,i) for i,d in enumerate(SH_.get('who',[]))];F=AC[SH_.get('focus',0)] if AC else None
if F and SH_['set'] not in('clock',):
    x,y=F.d.get('to',[F.x,F.y]) if 'to' in F.d else (F.x,F.y);rigm(SH_.get('light','warm'),x,y,F.rz)
    for a in AC:
        if a is not F:light('AREA',(a.x-.9,a.y-2.4,3.5),30 if SH_.get('light')!='dark' else 9,MOOD[SH_.get('light','warm')][0],.8,(a.x,a.y,2.1))
if SH_.get('phone'):px,py=SH_['phone'];table((px,py,1.35));PH=phone((px,py-.05,1.37),SH_.get('pturn',-.35));light('SPOT',(px-1.1,py-1.7,4.2),330,(1,.64,.34),.12,(px,py,1.45));q=[o for o in bpy.data.objects if o.type=='LIGHT'][-1].data;q.spot_size=.62;q.spot_blend=.8
else:PH=None
if SH_.get('exposure'):sc.view_settings.exposure+=SH_['exposure']
CAMS=dict(wide=(6.4,1.75,32,2.6),full=(5.2,1.62,34,2.6),medium=(3.7,2.02,35,2.0),close=(2.75,2.20,36,1.8),ecu=(1.62,2.32,38,1.8))
def camera(t,u):
    c=SH_.get('cam','medium');mv=SH_.get('move','in');e=ez(u);k=dict(out=.80+.24*e).get(mv,1-.20*e)
    if mv=='still':k=.94
    if mv=='snap':k=1-.06*u-.34*ez((u-SH_.get('snap',.5))/.10)
    sl=dict(left=-.35,right=.35).get(mv,0)*(e-.5);sh=shake(t,.006 if 'tremble' not in str(SH_.get('fx','')) else .016)
    if isinstance(c,dict):
        p=mix(c['p'],c.get('p2',c['p']),e);to=mix(c['to'],c.get('to2',c['to']),e);cset(Vector(p)+sh,to,c.get('lens',34),c.get('f',3),c.get('fo',to));return
    if 'thing' in SH_:cset(Vector((.25*(1-e)+sl,-2.5*k,3.9*k))+sh,(0,-.02,.05),SH_.get('lens',44),3.2,(0,0,.1));return
    if SH_['set']=='clock':cset(Vector(mix((-.75,-3.3,1.75),(-.35,-2.35,1.95),e))+shake(t,.008),(0,.8,1.9),42,2.2,(0,.7,2));return
    d,z,le,fs=CAMS[c];a=F.rz+math.radians(SH_.get('angle',8));x,y=F.m.root.location.x,F.m.root.location.y;o=SH_.get('off',0);cz=SH_.get('height',z+.14);Dx,Dy=S(a),-C(a);rx,ry=C(a),S(a)
    d*=k;p=Vector((x+Dx*d+rx*(sl+o),y+Dy*d+ry*(sl+o),cz));to=(x+rx*o,y+ry*o,z);cset(p+sh,to,le,SH_.get('blur',fs),(x+Dx*.33,y+Dy*.33,2.35))
for f in range(A_,B_+1):
    t=f/FPS-T0;u=max(0,min(1,t/DUR))
    for a in AC:a.pose(t,u)
    if 'set' in SH_ and SH_['set']=='clock':
        hh,mm,ss,pe=aux;k=min(1,max(0,(t-DUR*.42)/.10));mm.rotation_euler[1]=-.105+.105*(k+.25*S(PI*k));hh.rotation_euler[1]=-.01+.01*k;ss.rotation_euler[1]=-.3+min(.3,int(t*6)*.105);pe.rotation_euler[1]=.35*S(t*5)
    if SH_.get('set')=='hall' and SH_.get('opt',{}).get('door')=='opens':aux.rotation_euler[2]=1.75*ez((t+.1)/.9)
    if PH and SH_.get('ring'):r=(t%.9)<.62;k=.012 if r else 0;PH[1].location=(k*S(t*95),.09,.50+abs(k*1.6*S(t*70)));PH[0].rotation_euler[2]=SH_.get('pturn',-.35)+k*.5*S(t*83)
    if SH_.get('flicker'):
        for o in bpy.data.objects:
            if o.type=='LIGHT':
                if 'e0' not in o.data:o.data['e0']=o.data.energy
                o.data.energy=o.data['e0']*(.12 if (S(t*23)+S(t*37+1)>.9) else 1)
    camera(t,u);sc.render.filepath=f'{OUT}/f{f:05d}.png';bpy.ops.render.render(write_still=True)
