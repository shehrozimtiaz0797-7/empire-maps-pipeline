# Duskville: the places, things in hand, light moods and close-ups on things. exec'd by render.py after sets.py
NBF=None
def nb():
    global NBF
    if NBF is None:NBF=bpy.data.fonts.load(HERE+'/NB.ttf')
    return NBF
def write(s,p,sz,m,rot=(PI/2,0,0),ex=.0):o=text(s,p,sz,m,rot);o.data.font=nb();o.data.extrude=ex;return o
SKN=dict(boy=(.80,.45,.27),sis=(.80,.45,.27),dad=(.74,.40,.23),mom=(.86,.56,.40),man=(.45,.24,.13));HRC=dict(boy=(.03,.022,.028),sis=(.11,.035,.016),dad=(.07,.035,.018),mom=(.42,.20,.055),man=(.25,.24,.23));CLC=dict(boy=(.78,.42,.05),sis=(.16,.42,.40),dad=(.24,.07,.07),mom=(.55,.04,.05),man=(.16,.17,.20));WHO=dict(eli='boy',ruby='sis',dad='dad',mom='mom',man='man')
def grey(c,k):g=sum(c)/3;return tuple(x*(1-k)+(g*a)*k for x,a in zip(c,(1.15,.92,.62)))
def imgmat(f):
    m=M((1,1,1),.55);t,b=nodes(m);n=t.nodes.new('ShaderNodeTexImage');n.image=bpy.data.images.load(HERE+'/pics/'+f);t.links.new(n.outputs[0],b.inputs['Base Color']);return m
def picture(people,par,w=1.0,h=.72,old=True,text_=None,blank=None):
    'people: names, or the name of a picture file in pics/ (1200x870, made with PHOTO=1)'
    if isinstance(people,str):
        pb((w+.12,.05,h+.12),(0,.03,0),WOOD((.20,.09,.04)),par,.02);me=bpy.data.meshes.new('p');me.from_pydata([(-w/2,-.012,-h/2),(w/2,-.012,-h/2),(w/2,-.012,h/2),(-w/2,-.012,h/2)],[],[(0,1,2,3)]);u=me.uv_layers.new()
        for l,c in zip(u.data,((0,0),(1,0),(1,1),(0,1))):l.uv=c
        o=bpy.data.objects.new('p',me);bpy.context.collection.objects.link(o);me.materials.append(imgmat(people));o.parent=par;return
    'a framed photograph of townspeople, flat on the xz plane of its parent'
    k=.92 if old else 0;pb((w+.12,.05,h+.12),(0,.03,0),WOOD((.20,.09,.04)),par,.02);pb((w,.02,h),(0,-.002,0),M(grey((.55,.50,.40),k),.9),par,.002);pb((w,.004,h*.36),(0,-.014,-h*.32),M(grey((.20,.24,.16),k),.9),par,.001)
    n=len(people);W_=w*.88/n
    for i,c in enumerate(people):
        q=WHO.get(c,c);x=-w*.44+W_*(i+.5);u=min(W_*.50,h*.26);z=.02;f=lambda c_:M(grey(c_,k),.9)
        pb((u*1.5,.006,h*.34),(x,-.018,z-h*.24),f(CLC[q]),par,.004);pb((u,.008,u),(x,-.022,z+u*.42),f(SKN[q]),par,.012)
        pb((u*1.14,.008,u*.34),(x,-.027,z+u*.92),f(HRC[q]),par,.01)
        if q in('mom','sis'):
            for a in(-1,1):pb((u*.16,.008,u*1.1),(x+a*u*.52,-.027,z+u*.44),f(HRC[q]),par,.006)
        if blank==c:continue
        for a in(-1,1):o=ball((x+a*u*.22,-.030,z+u*.46),(u*.075,.004,u*.11),M((.01,.01,.01)),sub=2);o.parent=par
        o=tube([(x+u*.18*(j/4-1),-.031,z+u*(.13+.06*(j/4-1)**2)) for j in range(9)],u*.022,M((.02,.01,.01)));o.parent=par
    if text_:o=write(text_,(0,-.03,-h*.43),h*.12,M((.06,.04,.02),.9));o.parent=par
def item(kind,par,arg=None):
    'a thing that is held in the hands (origin: between the hands)'
    if kind=='photo':e=emp((0,-.04,.20),par);e.rotation_euler[0]=-.35;picture((arg or {}).get('who',['mom']),e,.86,.62,(arg or {}).get('old',True),(arg or {}).get('text'));return e
    if kind=='note':
        e=emp((0,-.05,.22),par);e.rotation_euler[0]=-.35;pb((.62,.012,.78),(0,0,0),M((.80,.74,.60),.95),e,.004)
        for i,l in enumerate(str(arg or '').split('|')):o=write(l,(0,-.012,.20-.17*i),.13,M((.10,.02,.02),.8));o.parent=e
        return e
    if kind=='key':
        g=M((.80,.58,.22),.25,me=1);e=emp((0,-.10,.16),par);e.rotation_euler[1]=.5;lk(tube([(.12*C(t),0,.26+.12*S(t)) for t in [2*PI*i/24 for i in range(24)]],.03,g,cyc=True),e);pb((.05,.05,.42),(0,0,-.06),g,e,.01);pb((.14,.04,.05),(.07,0,-.20),g,e,.006);pb((.11,.04,.05),(.055,0,-.11),g,e,.006);return e
    if kind=='cake':
        tr=emp((0,-.02,-.02),par);lathe([(0,0),(.34,0),(.37,.03),(.36,.035)],(0,0,0),M((.75,.72,.66),.3)).parent=tr;lathe([(0,.03),(.17,.03),(.22,.20)],(0,0,0),M((.55,.16,.12),.7)).parent=tr
        for i in range(4):o=lathe([(0,.1),(.24-.055*i,.06),(.25-.055*i,.02),(.20-.055*i,-.02),(0,-.02)],(0,0,.24+.07*i),M((.85,.70,.60),.6));o.parent=tr
        L=str(arg or '18')
        for i,c in enumerate(L):
            x=.15*(i-(len(L)-1)/2);o=text(c,(x,-.02,.60),.26,M((.95,.55,.12),.4),(PI/2,0,0));o.data.extrude=.025;o.data.bevel_depth=.008;o.parent=tr;q=ball((x,-.02,.76),(.022,.022,.05),M((1,.6,.2),.5,em=45,ec=(1,.55,.15)),sub=3);q.parent=tr
        plamp(tr,(0,-.14,.80),16,(1,.55,.22),.06);return tr
    if kind=='torch':
        e=emp((0,-.10,.12),par);o=cyl((0,0,0),.07,.42,M((.05,.05,.06),.4,me=.6),rot=(PI/2,0,0));o.parent=e;o=cyl((0,-.24,0),.11,.10,M((1,.9,.65),.3,em=8,ec=(1,.85,.55)),rot=(PI/2,0,0));o.parent=e
        l=bpy.data.lights.new('t','SPOT');l.energy=420;l.color=(1,.86,.60);l.spot_size=.75;l.spot_blend=.7;l.shadow_soft_size=.05;o=bpy.data.objects.new('t',l);bpy.context.collection.objects.link(o);o.parent=e;o.location=(0,-.34,0);o.rotation_euler=(PI/2+.08,0,0);return e
    if kind=='box':e=emp((0,-.20,.16),par);c=M((.42,.27,.14),.9);pb((.86,.58,.46),(0,0,0),c,e,.01);pb((.12,.60,.47),(0,0,.002),M((.62,.50,.32),.7),e,.004);return e
    if kind=='book':e=emp((0,-.06,.20),par);e.rotation_euler[0]=-.5;pb((.66,.10,.80),(0,0,0),M((.30,.04,.05),.6),e,.02);pb((.60,.104,.74),(.03,.004,0),M((.78,.72,.58),.9),e,.004);o=write(str(arg or ''),(0,-.056,.12),.10,M((.85,.62,.25),.35,me=.8));o.parent=e;return e
    raise SystemExit('unknown thing in hand: '+kind)
def plamp(par,p,e,c,size=.1):
    l=bpy.data.lights.new('p','POINT');l.energy=e;l.color=c;l.shadow_soft_size=size;o=bpy.data.objects.new('p',l);bpy.context.collection.objects.link(o);o.parent=par;o.location=p;return l
def sofa(x,y,c=(.13,.30,.28)):box((x,y,.5),(2.4,1.2,1.0),knit(c,5,.7),None,.15);box((x,y+.5,1.1),(2.4,.45,1.2),knit(c,5,.7),None,.15)
def lamp(x,y,e=65):box((x,y,.55),(.9,.9,1.1),WOOD((.24,.12,.055)),None,.03);cyl((x,y,1.35),.05,.5,M((.7,.5,.25),.3,me=1));lampshade((x,y,1.78),e)
# ---- places. Characters stand near (0, .2) and look to the camera at -y -----------------------------------------
def s_living(o):
    th=dict(pink=((.34,.20,.19),(.44,.28,.22)),green=((.10,.15,.10),(.16,.21,.12)),gold=((.30,.21,.09),(.38,.27,.12)),blue=((.045,.075,.15),(.06,.10,.20)))[o.get('color','green')];room(*th,True,True,o.get('fairy',False));sofa(-2.0,1.7);lamp(2.0,2.0)
def s_bedroom(o):
    room((.045,.075,.15),(.06,.10,.20),True,True,True);w=WOOD((.20,.10,.05));box((0,1.5,.45),(3.0,2.2,.5),w,None,.03);box((0,1.45,.80),(2.9,2.15,.32),M((.50,.47,.42),.9),None,.10);box((0,1.2,.98),(3.0,1.8,.14),knit((.10,.16,.34),5,.7),None,.06)
    for a in(-1,1):box((.85*a,2.35,1.15),(1.1,.5,.45),M((.62,.58,.52),.95),None,.16)
    light('POINT',(-2.3,2.0,1.7),30,(1,.6,.28),.15)
def s_kitchen(o):
    room((.34,.30,.18),(.42,.38,.24),False,True,False);c=M((.10,.22,.22),.5);t=M((.55,.50,.42),.35);br=M((.75,.55,.25),.25,me=1)
    for i in range(5):
        x=-3.0+i*.98;box((x,2.35,.62),(.95,1.0,1.2),c,None,.02);box((x,1.84,.62),(.78,.04,.98),M((.13,.27,.27),.5),None,.03);ball((x+.28,1.79,.85),.035,br)
    box((-1.05,2.33,1.27),(4.95,1.06,.10),t,None,.02);box((2.55,2.35,1.35),(1.0,1.0,2.7),M((.60,.58,.52),.3),None,.10);box((2.55,1.82,1.75),(.92,.05,1.7),M((.64,.62,.56),.3),None,.06);box((2.18,1.76,1.5),(.05,.06,.5),br,None,.01)
    o2=M((.85,.35,.08),.3);cyl((-2.4,2.3,1.52),.20,.36,M((.45,.07,.05),.25),r2=.15);lathe([(0,0),(.16,.0),(.26,.14),(.27,.15)],(-.6,2.2,1.33),M((.7,.66,.58),.3))
    for i in range(3):ball((-.68+.13*i,2.18,1.46),.085,o2)
    cyl((0,.9,4.45),.02,.7,M((.03,.03,.03)));lampshade((0,.9,4.0),70,r=.42)
    if o.get('plates'):dinner(o)
def plate(p,food=True,par=None,k=1.0):
    'a white plate with a blue ring, a fork and, if food, pasta with sauce'
    e=emp(p,par);e.scale=(k,k,k);lathe([(0,.012),(.20,.012),(.31,.045),(.33,.05),(.325,.03),(.21,0),(0,0)],(0,0,0),M((.80,.77,.70),.25)).parent=e;tube([(.285*C(t),.285*S(t),.046) for t in [2*PI*i/40 for i in range(40)]],.010,M((.08,.20,.45),.4),cyc=True).parent=e
    g=M((.70,.68,.62),.25,me=1)
    for o in(pb((.028,.40,.012),(.43,-.02,.012),g,e,.004),pb((.10,.03,.012),(.43,.17,.012),g,e,.004),*[pb((.016,.13,.012),(.43+.035*q,.24,.012),g,e,.003) for q in(-1,0,1)]):o.parent=e
    if food:
        y=M((.85,.55,.16),.5);r_=random.Random(int(p[0]*100)+7)
        for i in range(9):b=r_.uniform(0,6.28);r=r_.uniform(.05,.14);cx,cy=r_.uniform(-.05,.05),r_.uniform(-.05,.05);tube([(cx+r*C(t+b),cy+r*S(t+b),.04+.012*i+.01*S(3*t)) for t in [2*PI*j/20 for j in range(20)]],.020,y,cyc=True).parent=e
        ball((0,0,.155),(.10,.10,.045),M((.55,.05,.02),.35),rough=.25).parent=e
    return e
def chair(x,y,rz=0):
    e=emp((x,y,0));e.rotation_euler[2]=rz;w=WOOD((.30,.14,.06));pb((.85,.80,.10),(0,0,1.0),w,e,.03)
    for a in(-1,1):
        pb((.10,.10,1.0),(.36*a,-.33,.5),w,e,.02);pb((.10,.10,2.5),(.36*a,.34,1.25),w,e,.02)
    for z in(1.5,1.9,2.3):pb((.66,.06,.20),(0,.34,z),w,e,.03)
def dinner(o):
    'opt plates: number, or a list of 1 (food) and 0 (empty); opt chairs: list of [x, turn]'
    P=o['plates'];P=[1]*P if isinstance(P,int) else P;w=WOOD((.28,.13,.055));L=max(3.0,.98*len(P)+.3);box((0,-1.0,1.24),(L,1.25,.12),w,None,.04)
    for a in(-1,1):
        for b in(-1,1):box((a*(L/2-.25),-1.0+b*.45,.6),(.14,.14,1.2),w,None,.02)
    for i,f in enumerate(P):plate(((i-(len(P)-1)/2)*.98-.06,-1.05,1.31),bool(f))
    for x,t in o.get('chairs',[]):chair(x,-.02,math.radians(t))
    if o.get('spot'):
        light('SPOT',(-.9,-2.6,4.3),900*o['spot'],(1,.78,.50),.2,(0,-.3,1.4));q=[z for z in bpy.data.objects if z.type=='LIGHT'][-1].data;q.spot_size=.75;q.spot_blend=.8;light('AREA',(2.6,-.5,3.2),60*o['spot'],(.45,.58,1),.9,(0,.2,1.5))
def s_hall(o):
    d=hall(bool(o.get('door')));d.rotation_euler[2]=1.75 if o.get('door') else 0;sc.view_settings.exposure=.95
    if o.get('table',True):table((1.9,.5,1.35))
    if not o.get('door'):
        light('SPOT',(-.5,4.4,4.3),520,(1,.66,.36),.15,(0,8,1.8));q=[z for z in bpy.data.objects if z.type=='LIGHT'][-1].data;q.spot_size=1.0;q.spot_blend=.9
        if o.get('glow'):box((0,7.86,.03),(1.3,.04,.05),M((1,.1,.05),.5,em=30,ec=(1,.10,.03)),None,0);light('AREA',(0,7.6,.10),40,(1,.12,.05),.9,(0,5,.1))
    return d
def s_clock(o):
    world((.02,.03,.07),.4);box((0,1,2),(9,.1,9),wallpaper((.20,.17,.10),(.30,.20,.09)),None,0);w=WOOD((.22,.10,.045));g=M((.78,.56,.24),.25,me=1);cyl((0,.80,2),.92,.16,w,bev=.05,rot=(PI/2,0,0));bpy.ops.mesh.primitive_torus_add(location=(0,.70,2),rotation=(PI/2,0,0),major_radius=.80,minor_radius=.055,major_segments=64);add(bpy.context.object,g)
    cyl((0,.72,2),.78,.04,M((.85,.76,.58),.6),rot=(PI/2,0,0));K=M((.03,.02,.02),.5)
    for i,n in enumerate(('XII','I','II','III','IIII','V','VI','VII','VIII','IX','X','XI')):t=i*PI/6;text(n,(.60*S(t),.690,2+.60*C(t)),.15,K,(PI/2,0,0))
    for i in range(60):t=i*PI/30;box((.72*S(t),.695,2+.72*C(t)),(.010,.01,.04 if i%5 else .055),K,None,0,rot=(0,t,0))
    hh=emp((0,.675,2));mm=emp((0,.66,2));ss=emp((0,.645,2));pb((.045,.012,.42),(0,0,.17),K,hh,.01);pb((.030,.012,.62),(0,0,.26),K,mm,.01);pb((.010,.010,.68),(0,0,.24),M((.6,.04,.03),.5),ss,.002);cyl((0,.64,2),.045,.05,g,rot=(PI/2,0,0))
    box((0,.75,.75),(.95,.2,.9),w,None,.05);box((0,.64,.72),(.7,.03,.65),M((.02,.015,.01),.2),None,.01);pe=emp((0,.58,1.25));pb((.02,.02,.55),(0,0,-.3),g,pe,.003);b=cyl((0,0,-.62),.12,.03,g,rot=(PI/2,0,0));b.parent=pe
    light('AREA',(-2.2,-2.2,3.6),120,(1,.60,.28),.7,(0,.8,1.9));light('AREA',(2.6,-1.5,1.2),26,(.35,.5,1),.8,(0,.8,2));return hh,mm,ss,pe
def outside(x=7,y0=1.7,y1=7):pines(80,14,40,-26,26,.25,(8,14));grass(-x,x,y0,y1,4200,M((.05,.12,.05),.9))
def s_town(o):
    nightsky();AS=M((.030,.034,.050),.55,c2=(.045,.05,.065),cs=2);SW=M((.20,.20,.22),.85);GR=M((.025,.06,.03),.95,c2=(.018,.045,.03),cs=2);box((0,20,-.12),(90,90,.1),GR,None,0);box((0,8,-.05),(4.2,70,.1),AS,None,0)
    for a in(-1,1):box((2.75*a,8,0),(1.2,70,.14),SW,None,.02)
    for i in range(26):box((0,-16+i*2.4,.005),(.13,1.2,.01),M((.75,.55,.15),.7),None,0)
    for x,y,c,l in((-7.4,6,(.26,.16,.13),(0,1)),(7.6,9,(.14,.20,.26),(0,)),(-7.6,15.5,(.20,.24,.18),(1,)),(7.8,18.5,(.30,.26,.18),(0,1)),(-7.8,25,(.20,.16,.26),(0,1)),(8,28,(.24,.14,.12),(0,1))):houseX(x,y,c,() if o.get('dark') else l,rz=(PI/2 if x<0 else -PI/2))
    if o.get('booth',True):boothX(-3.1,3.0,rz=.5)
    for y,a in((6.5,1),(14,-1),(22,1)):streetlamp(3.2*(1 if a<0 else -1),y,300,a)
    br=M((.24,.11,.08),.85,c2=(.18,.08,.06),cs=5);tr=M((.5,.48,.43),.7);box((0,43,6),(5,5,13),br,None,.05);box((0,43,12.6),(5.8,5.8,.5),tr,None,.05);cyl((0,43,15.2),3.9,4.8,M((.05,.06,.08),.8),r2=.05,v=4,rot=(0,0,PI/4));cyl((0,40.4,9.9),1.75,.12,M((1,.93,.75),.5,em=3.2,ec=(1,.85,.55)),rot=(PI/2,0,0));light('SPOT',(0,31,2),2600,(1,.6,.3),.5,(0,43,8));K=M((.02,.02,.02))
    hr,mi=o.get('time',[12,0]);a=2*PI*mi/60;b=2*PI*((hr%12)+mi/60)/12
    for t,l,w in((b,1.1,.16),(a,1.5,.10)):box((l*.42*S(t),40.3,9.9+l*.42*C(t)),(w,.05,l),K,None,0,rot=(0,t,0))
    for i in range(12):t=i*PI/6;box((1.45*S(t),40.3,9.9+1.45*C(t)),(.10,.05,.3),K,None,0,rot=(0,t,0))
    pines(120,34,60,-42,42,.3,(9,16),lambda x,y:abs(x)<5 and y<50);pines(26,2,32,-22,-12,0,(6,10));pines(26,2,32,12,22,0,(6,10),seed=8);grass(-6,-3.4,-4,8,2200,M((.05,.12,.05),.9));grass(3.4,6,-4,8,1800,M((.05,.12,.05),.9))
def s_booth(o):
    nightsky();SW=M((.20,.20,.22),.85);box((0,20,-.12),(90,60,.1),M((.025,.06,.03),.95),None,0);box((0,-.5,-.05),(30,4.2,.12),SW,None,0)
    for i in range(14):box((-9+i*1.4,-.5,.015),(.02,4.2,.01),M((.05,.05,.06)),None,0)
    boothX(0,0);houseX(-5.4,10,(.26,.16,.13),(0,1));houseX(4.6,12,(.14,.20,.26),(0,1));streetlamp(3.2,2.6,200,-1);outside()
def s_yard(o):
    'in front of a house: the door is at (0, 4.4)'
    nightsky();box((0,20,-.12),(90,60,.1),M((.025,.06,.03),.95,c2=(.018,.045,.03),cs=2),None,0);box((0,-1,-.05),(1.5,8,.12),M((.20,.20,.22),.85),None,.01);houseX(0,6.5,(.26,.16,.13),o.get('lit',(0,)),w=6.4);streetlamp(-3.0,-.6,160,1)
    w=WOOD((.3,.2,.12));box((1.7,-.2,.55),(.12,.12,1.1),w,None,.01);box((1.7,-.2,1.22),(.34,.62,.34),M((.12,.20,.30),.4),None,.08);pines(60,14,34,-24,24,.2,(8,14),lambda x,y:abs(x)<5 and y<12)
    for a in(-1,1):grass(min(.9*a,6*a),max(.9*a,6*a),-3,3,2400,M((.05,.12,.05),.9))
def s_road(o):
    nightsky();box((0,20,-.16),(90,90,.1),M((.025,.05,.03),.95,c2=(.03,.04,.025),cs=1.5),None,0);box((0,8,-.07),(5,60,.1),M((.030,.034,.050),.5,c2=(.045,.05,.065),cs=2),None,0)
    for a in(-1,1):box((2.3*a,8,-.01),(.12,60,.01),M((.55,.55,.52),.8),None,0)
    if o.get('sign',True):
        L=str(o.get('sign') if isinstance(o.get('sign'),str) else 'ROAD|CLOSED').split('|');WTE=M((.78,.75,.68),.6);RDD=M((.60,.05,.03),.5);w=WOOD((.3,.2,.12));K=M((.02,.02,.02))
        for a in(-1,1):tube([(a*.75+.5*S((y+3)*.22),y,0) for y in [(-3+i*.5) for i in range(24)]],.055,M((.008,.008,.010),.7));box((1.55*a,5,.75),(.14,.14,1.6),w,None,.02);box((1.55*a,5,.04),(.3,1.2,.10),w,None,.02);ball((1.55*a,4.95,1.72),.14,M((1,.35,.05),.3,em=6,ec=(1,.20,.02)),sub=3);light('POINT',(1.55*a,4.7,1.8),14,(1,.25,.03),.1);box((.85*a,4.92,1.6),(.09,.06,1.3),w,None,.01)
        for z in(.72,1.25):
            box((0,4.9,z),(3.7,.08,.34),WTE,None,.01)
            for i in range(7):mesh([(-1.75+i*.55,4.85,z-.165),(-1.48+i*.55,4.85,z-.165),(-1.28+i*.55,4.85,z+.165),(-1.55+i*.55,4.85,z+.165)],[(0,1,2,3)],RDD,th=.008)
        box((0,4.82,1.95),(2.3,.08,.80),M((.75,.48,.05),.6),None,.02)
        for i,l in enumerate(L):text(l,(0,4.77,1.95+(.165 if len(L)==2 else 0)-.33*i),.34 if len(l)<8 else 2.6/len(l),K,(PI/2,0,0))
        for s in(-1,1):light('SPOT',(s*.8,-3.6,.9),900,(1,.88,.66),.08,(s*.3,5,1.2))
        for q in bpy.data.objects:
            if q.type=='LIGHT' and q.data.type=='SPOT':q.data.spot_size=.75;q.data.spot_blend=.8
    pines(46,0,34,-16,-3.9,0,(6,11));pines(46,0,34,3.9,16,0,(6,11),seed=9);pines(50,36,55,-30,30,.5,(9,15))
    for a in(-1,1):grass(min(2.5*a,4.5*a),max(2.5*a,4.5*a),-3,9,2500,M((.05,.12,.05),.9))
def s_forest(o):
    nightsky();box((0,20,-.1),(90,90,.1),M((.03,.045,.03),.95,c2=(.04,.035,.022),cs=2),None,0);P=[(x,y) for x,y in((-2.3,2.2),(2.5,1.6),(-3.0,4.6),(3.2,5.2),(-1.9,7.5),(2.0,8.5))]
    for x,y in P:cyl((x,y,2.2),.26,4.6,WOOD((.10,.06,.035)),r2=.2);pine(x,y,1.0,7.5,M((.018,.045,.035),.95),M((.05,.03,.02),.9))
    pines(90,9,40,-20,20,.15,(7,13),lambda x,y:abs(x)<1.5 and y<20);grass(-5,5,-2,8,4200,M((.045,.10,.05),.9));light('SPOT',(-1.5,14,9),2600,(.45,.60,1),.5,(0,1,0))
def s_basement(o):
    world((.02,.03,.06),.25);st=M((.17,.155,.14),.95,c2=(.12,.11,.105),cs=3);mo=M((.05,.045,.045),.95);box((0,3.05,2.2),(9,.1,5),mo,None,0);box((-3.3,0,2.2),(.1,8,5),mo,None,0);box((0,0,-.05),(9,8,.1),M((.10,.09,.085),.9,c2=(.07,.065,.06),cs=2),None,0);box((0,0,4.5),(9,8,.1),M((.07,.045,.03),.9),None,0)
    for j in range(11):
        for i in range(9):box((-4+i*.98+(j%2)*.49,2.98,.21+j*.42),(.94,.10,.385),st,None,.03)
        for i in range(7):box((-3.22,-3.6+i*.98+(j%2)*.49,.21+j*.42),(.10,.94,.385),st,None,.03)
    for i in range(6):box((0,-3+i*1.1,4.3),(9,.16,.26),WOOD((.12,.06,.03)),None,.01)
    w=WOOD((.19,.10,.05))
    for i in range(7):box((2.55,2.5-.0*i+(-.42*i+.9),.2+.4*(6-i)),(1.3,.42,.09),w,None,.01)
    for z in(1.2,2.1,3.0):box((-1.5,2.68,z),(2.6,.5,.07),w,None,.01)
    for a in(-2.75,-.25):box((a,2.68,1.6),(.09,.5,3.2),w,None,.01)
    g=random.Random(4);jar=(.25,.35,.30)
    for z in(1.235,2.135,3.035):
        x=-2.5
        while x<-.5:
            if g.random()<.45:h=g.uniform(.3,.5);box((x+.2,2.66,z+h/2),(.42,.36,h),M((.36,.23,.12),.9),None,.01);x+=.55
            else:cyl((x+.1,2.62,z+.15),.10,.30,M(jar,.15));cyl((x+.1,2.62,z+.32),.105,.05,M((.5,.4,.25),.35,me=.8));x+=.29
    box((-1.9,1.2,.35),(1.0,.8,.7),M((.36,.23,.12),.9),None,.01);box((-1.8,1.15,.95),(.7,.6,.45),M((.40,.26,.14),.9),None,.01,rot=(0,0,.25))
    cyl((.55,1.4,3.9),.012,.9,M((.03,.03,.03)));ball((.55,1.4,3.38),(.09,.09,.13),M((1,.75,.4),.3,em=30,ec=(1,.60,.25)),sub=3);light('POINT',(.55,1.35,3.25),95 if not o.get('dark') else 24,(1,.62,.28),.08);sc.view_settings.exposure=.85
def s_class(o):
    world((.03,.04,.09),.4);floorb(-4,4,-4,3);box((0,3,2.4),(9,.1,5),M((.24,.27,.20),.9),None,0);box((-3.4,0,2.4),(.1,8,5),M((.24,.27,.20),.9),None,0);w=WOOD((.24,.12,.055));box((0,2.9,2.55),(4.6,.10,1.9),w,None,.03);box((0,2.86,2.55),(4.35,.06,1.66),M((.035,.085,.06),.85,c2=(.045,.10,.07),cs=3),None,0);box((0,2.78,1.58),(4.4,.2,.06),w,None,.01);box((0,0,4.8),(9,8,.1),M((.4,.38,.32),.9),None,0)
    for i,l in enumerate(str(o.get('board','')).split('|')):write(l,(0,2.81,2.98-.42*i),.30,M((.80,.80,.74),.9))
    for x in(-2.3,2.3):
        for y in(1.2,-.9):box((x,y,1.02),(1.15,.75,.08),w,None,.02);[box((x+.48*a,y+.28*b,.5),(.06,.06,1.0),M((.1,.1,.11),.4,me=.7),None,0) for a in(-1,1) for b in(-1,1)];box((x,y+.55,.55),(.62,.55,.08),w,None,.02);box((x,y+.82,.98),(.62,.07,.75),w,None,.02)
    light('AREA',(0,-.5,4.6),60,(.75,.85,1),2.2,(0,0,0));cyl((2.9,2.9,3.9),.34,.06,M((.8,.77,.68),.5),rot=(PI/2,0,0))
def s_school(o):
    'school corridor with lockers'
    world((.03,.04,.09),.35);fl=(M((.28,.27,.24),.25),M((.12,.15,.17),.25))
    for i in range(12):
        for j in range(9):box((-4.4+i*.8,-4+j*.8,-.05),(.795,.795,.1),fl[(i+j)%2],None,.004)
    box((0,3,2.4),(10,.1,5),M((.30,.29,.22),.9),None,0);c=M((.07,.17,.27),.35);c2=M((.09,.20,.31),.35);K=M((.02,.03,.04),.6)
    for i in range(12):
        x=-4.1+i*.72;box((x,2.72,1.65),(.70,.5,3.1),c,None,.015);box((x,2.45,1.65),(.60,.05,2.95),c2,None,.02);box((x+.2,2.41,1.6),(.05,.05,.24),M((.6,.58,.5),.3,me=1),None,.01);[box((x,2.418,2.78-.08*k),(.34,.01,.03),K,None,0) for k in range(3)]
    for x in(-2,2):box((x,.5,4.75),(.35,2.6,.06),M((.9,.95,1),.5,em=5,ec=(.80,.92,1)),None,0);light('AREA',(x,.5,4.6),55,(.78,.90,1),1.2,(x*.4,.2,0))
PLACE=dict(living=s_living,bedroom=s_bedroom,kitchen=s_kitchen,hall=s_hall,clock=s_clock,town=s_town,booth=s_booth,yard=s_yard,road=s_road,forest=s_forest,basement=s_basement,classroom=s_class,school=s_school)
# ---- close-ups on a thing lying on a table ------------------------------------------------------------------------
def thing(o):
    'things on a table, seen from above at a slant'
    k=o['thing'];world((.02,.03,.07),.35);box((0,3.2,2),(12,.1,9),wallpaper((.20,.17,.10),(.30,.20,.09)),None,0);w=WOOD((.25,.115,.05))
    for i in range(7):box((0,-2.2+i*.72,-.05),(8,.70,.1),w,None,.012)
    e=emp((0,0,.04));a=o.get('arg')
    if k=='photo':e.rotation_euler[0]=-PI/2+.10;e.location=(0,0,.10);picture((a or {}).get('who',['mom']),e,2.0,1.45,(a or {}).get('old',True),(a or {}).get('text'),(a or {}).get('blank'))
    elif k=='note':
        pb((1.55,2.0,.02),(0,0,.01),M((.80,.74,.60),.95,c2=(.72,.65,.50),cs=2),e,.006);L=str(a or '').split('|');z=min(.34,2.2/max(len(l) for l in L))
        for i,l in enumerate(L):q=write(l,(0,.62-.42*i,.028),z,M((.09,.02,.02),.8),(0,0,0));q.parent=e
    elif k=='key':f=item('key',e);f.location=(0,-.1,.06);f.rotation_euler=(-PI/2,0,.5);f.scale=(2.2,2.2,2.2)
    elif k=='phone':phone((0,.2,.02),.0,True,(a and tuple(a)) or RED)
    elif k=='calendar':
        pb((1.9,2.1,.06),(0,0,.03),M((.80,.77,.68),.9),e,.01);pb((1.9,.5,.07),(0,.82,.032),M((.45,.05,.04),.7),e,.01);a=a or {};q=write(a.get('month','JANUARY'),(0,.82,.075),.28,M((.9,.86,.75)),(0,0,0));q.parent=e
        for i in range((a or {}).get('days',31)):
            x=-.78+(i%7)*.26;y=.42-(i//7)*.30;q=write(str(i+1),(x,y,.065),.13,M((.10,.08,.07)),(0,0,0));q.parent=e
            if i+1==a.get('ring'):q=tube([(x+.13*C(t),y+.13*S(t),.07) for t in [2*PI*j/24 for j in range(24)]],.014,M((.7,.03,.03),.5),cyc=True);q.parent=e
            if i+1 in a.get('cross',[]):[setattr(tube([(x-.09*s,y-.09,.07),(x+.09*s,y+.09,.07)],.012,M((.7,.03,.03),.5)),'parent',e) for s in(-1,1)]
    elif k=='book':f=item('book',e,a);f.location=(0,0,.1);f.rotation_euler=(-PI/2,0,.1);f.scale=(2.1,2.1,2.1)
    elif k=='plates':
        P=a if isinstance(a,list) else [1]*int(a or 5);X={1:[(0,0)],3:[(-.62,.1),(.62,.1),(0,-.75)],4:[(-.52,.55),(.52,.55),(-.52,-.45),(.52,-.45)],5:[(-.52,.85),(.52,.85),(-.52,0),(.52,0),(0,-.85)]}[len(P)]
        for (x,y),f in zip(X,P):plate((x-.05,y,.01),bool(f),e,{1:2.4}.get(len(P),1.12))
    else:raise SystemExit('unknown thing: '+k)
    light('AREA',(-1.9,-1.0,3.0),75,(1,.62,.30),.5,(0,0,0));light('AREA',(2.2,1.8,2.4),22,(.35,.5,1),.7,(0,0,0))
MOOD=dict(warm=((1,.64,.34),72,(.32,.45,1),58),soft=((1,.72,.46),90,(.45,.55,1),45),cool=((.55,.68,1),62,(1,.60,.30),40),dark=((.60,.68,1),20,(.32,.45,1),50),red=((1,.03,.015),62,(1,.06,.03),30),candle=((1,.64,.36),44,(.30,.42,1),60))
def rigm(mood,x,y,rz):
    kc,ke,rc,re_=MOOD[mood];q=lambda a,b:(x+a*C(rz)-b*S(rz),y+a*S(rz)+b*C(rz));L=[]
    for (a,b,z),e,c,s in(((-1.6,-2.8,3.7),ke,kc,.9),((1.8,2.0,3.3),re_,rc,.6),((2.2,-2.4,2.6),ke*.28,kc,1.0)):light('AREA',(*q(a,b),z),e,c,s,(x,y,2.1))
