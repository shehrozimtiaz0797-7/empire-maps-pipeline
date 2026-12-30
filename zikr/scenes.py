# Zikr Minute scenes (own designs), Blender as a Python module: python scenes.py SCENE FIRST LAST SAMPLES WIDTH OUTDIR
import bpy,math,sys,random
from mathutils import Vector
S,F0,F1,N,RX=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]),int(sys.argv[5]);OUT=sys.argv[6]
S,_,VAR=S.partition('-')
bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;R=random.Random(4)
sc.render.engine='CYCLES';sc.cycles.samples=N;sc.cycles.use_denoising=True;sc.cycles.max_bounces=6;sc.cycles.caustics_reflective=False;sc.cycles.caustics_refractive=False;sc.render.use_persistent_data=True
sc.render.resolution_x=RX;sc.render.resolution_y=RX*16//9;sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast';sc.render.image_settings.file_format='PNG'
W=bpy.data.worlds.new('w');sc.world=W;W.use_nodes=True
def world(c,s):W.node_tree.nodes['Background'].inputs[0].default_value=(*c,1);W.node_tree.nodes['Background'].inputs[1].default_value=s
def mat(n,c,ro=.5,me=0,em=None,es=0,tr=0,coat=0,sss=0):
    m=bpy.data.materials.new(n);m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF'];b.inputs['Base Color'].default_value=(*c,1);b.inputs['Roughness'].default_value=ro;b.inputs['Metallic'].default_value=me
    b.inputs['Transmission Weight'].default_value=tr;b.inputs['Coat Weight'].default_value=coat
    if sss:b.inputs['Subsurface Weight'].default_value=sss;b.inputs['Subsurface Radius'].default_value=(.3,.12,.04);b.inputs['Subsurface Scale'].default_value=.12
    if em:b.inputs['Emission Color'].default_value=(*em,1);b.inputs['Emission Strength'].default_value=es
    return m
def bump(m,scale,st,kind='ShaderNodeTexNoise'):
    t=m.node_tree;n=t.nodes.new(kind);n.inputs['Scale'].default_value=scale;b=t.nodes.new('ShaderNodeBump');b.inputs['Strength'].default_value=st;t.links.new(n.outputs[0],b.inputs['Height']);t.links.new(b.outputs[0],t.nodes['Principled BSDF'].inputs['Normal'])
def obj(o,m,sm=True):
    o.data.materials.append(m)
    if sm:
        for p in o.data.polygons:p.use_smooth=True
    return o
def sph(p,r,m,s=48):bpy.ops.mesh.primitive_uv_sphere_add(segments=s,ring_count=s//2,radius=r,location=p);return obj(bpy.context.object,m)
def cyl(p,r,d,m,rot=(0,0,0),v=48,bev=0):
    bpy.ops.mesh.primitive_cylinder_add(vertices=v,radius=r,depth=d,location=p,rotation=rot);o=obj(bpy.context.object,m)
    if bev:b=o.modifiers.new('b','BEVEL');b.width=bev;b.segments=3
    return o
def box(p,s,m,bev=.02):
    bpy.ops.mesh.primitive_cube_add(size=1,location=p);o=bpy.context.object;o.scale=s;bpy.ops.object.transform_apply(scale=True);obj(o,m,False);b=o.modifiers.new('b','BEVEL');b.width=bev;b.segments=3;return o
def torus(p,R_,r,m,rot=(0,0,0)):bpy.ops.mesh.primitive_torus_add(major_radius=R_,minor_radius=r,major_segments=96,minor_segments=16,location=p,rotation=rot);return obj(bpy.context.object,m)
def lathe(prof,m,p=(0,0,0),n=64):
    vs=[];fs=[]
    for i in range(n):
        a=2*math.pi*i/n
        for r,z in prof:vs.append((r*math.cos(a),r*math.sin(a),z))
    k=len(prof)
    for i in range(n):
        for j in range(k-1):fs.append((i*k+j,((i+1)%n)*k+j,((i+1)%n)*k+j+1,i*k+j+1))
    me=bpy.data.meshes.new('l');me.from_pydata(vs,[],fs);me.update();o=bpy.data.objects.new('l',me);bpy.context.collection.objects.link(o);o.location=p;return obj(o,m)
def tube(pts,r,m):
    c=bpy.data.curves.new('t','CURVE');c.dimensions='3D';c.bevel_depth=r;s=c.splines.new('POLY');s.points.add(len(pts)-1)
    for q,a in zip(s.points,pts):q.co=(*a,1)
    o=bpy.data.objects.new('t',c);bpy.context.collection.objects.link(o);c.materials.append(m);return o
def light(k,p,e,c,sz=1,to=None):
    l=bpy.data.lights.new('l',k);l.energy=e;l.color=c
    if k=='AREA':l.size=sz
    else:l.shadow_soft_size=sz
    o=bpy.data.objects.new('l',l);bpy.context.collection.objects.link(o);o.location=p
    if to:o.rotation_euler=(Vector(to)-Vector(p)).to_track_quat('-Z','Y').to_euler()
    return o
def cam(p,to,lens,fo=None,fs=2.):
    c=bpy.data.cameras.new('c');c.lens=lens;c.sensor_height=36;c.sensor_fit='VERTICAL';o=bpy.data.objects.new('c',c);bpy.context.collection.objects.link(o);o.location=p;o.rotation_euler=(Vector(to)-Vector(p)).to_track_quat('-Z','Y').to_euler();sc.camera=o
    if fo is not None:c.dof.use_dof=True;c.dof.focus_distance=fo;c.dof.aperture_fstop=fs
    return o
GOLD=mat('g',(.95,.62,.22),.22,1);BR=mat('br',(.62,.36,.12),.32,1);bump(BR,60,.05)
def grad(m,stops,z0,z1):
    # emission colour by height
    t=m.node_tree;g=t.nodes.new('ShaderNodeNewGeometry');x=t.nodes.new('ShaderNodeSeparateXYZ');k=t.nodes.new('ShaderNodeMapRange');k.inputs[1].default_value=z0;k.inputs[2].default_value=z1;c=t.nodes.new('ShaderNodeValToRGB');e=c.color_ramp.elements
    e[0].position,e[0].color=stops[0][0],(*stops[0][1],1);e[1].position,e[1].color=stops[-1][0],(*stops[-1][1],1)
    for p,q in stops[1:-1]:n=e.new(p);n.color=(*q,1)
    t.links.new(g.outputs['Position'],x.inputs[0]);t.links.new(x.outputs[2],k.inputs[0]);t.links.new(k.outputs[0],c.inputs[0]);t.links.new(c.outputs[0],t.nodes['Principled BSDF'].inputs['Emission Color'])
def sky(stops,z0,z1,y=300,stars=0,sz=.25,zr=(5,150)):
    m=mat('sky',(0,0,0),1,0,(1,1,1),1.0);bpy.ops.mesh.primitive_plane_add(size=1400,location=(0,y,0),rotation=(math.pi/2,0,0));obj(bpy.context.object,m,False);grad(m,stops,z0,z1);k=mat('sm',(1,1,1),1,0,(1,1,1),8)
    for i in range(stars):sph((R.uniform(-75,75),y-5,R.uniform(*zr)),R.choice((.6,.8,1.3))*sz,k,8)
def hills(m,f,x0,x1,y0,y1,nx,ny):
    vs=[(x0+(x1-x0)*i/nx,y0+(y1-y0)*(j/ny)**1.7,0) for j in range(ny+1) for i in range(nx+1)];vs=[(x,y,f(x,y)) for x,y,_ in vs];fs=[(j*(nx+1)+i,j*(nx+1)+i+1,(j+1)*(nx+1)+i+1,(j+1)*(nx+1)+i) for j in range(ny) for i in range(nx)]
    me=bpy.data.meshes.new('h');me.from_pydata(vs,[],fs);me.update();o=bpy.data.objects.new('h',me);bpy.context.collection.objects.link(o);return obj(o,m)
def lantern(p,s=1,e=60):
    x,y,z=p;gl=mat('gl',(1,.75,.4),.15,0,(1,.52,.16),2.2,.0)
    lathe([(0,0),(.42*s,0),(.44*s,.05*s),(.34*s,.10*s),(.30*s,.16*s)],BR,p);lathe([(.30*s,1.05*s),(.36*s,1.08*s),(.33*s,1.16*s),(.24*s,1.32*s),(.10*s,1.46*s),(.05*s,1.52*s),(.07*s,1.58*s),(0,1.64*s)],BR,p);torus((x,y,z+1.72*s),.09*s,.018*s,BR,(math.pi/2,0,0))
    for i in range(8):
        a=i*math.pi/4;cyl((x+.30*s*math.cos(a),y+.30*s*math.sin(a),z+.60*s),.022*s,.92*s,BR)
        b=a+math.pi/8
        for h in(.30,.60,.90):
            torus((x+.285*s*math.cos(b),y+.285*s*math.sin(b),z+h*s),.085*s,.012*s,BR,(math.pi/2,0,b+math.pi/2))
    lathe([(.05*s,0),(.055*s,.3*s),(0,.32*s)],mat('wx',(.95,.85,.7),.5,sss=.4),(x,y,z+.12*s));o=lathe([(0,0),(.035*s,.05*s),(.04*s,.10*s),(.015*s,.19*s),(0,.24*s)],mat('fl',(1,.6,.2),.5,0,(1,.45,.10),60),(x,y,z+.46*s))
    light('POINT',(x,y,z+.62*s),e,(1,.50,.18),.06*s)
CB={'':((.50,.10,.018),(.012,.05,.075)),'green':((.02,.22,.10),(.075,.018,.022)),'pearl':((.80,.74,.64),(.012,.055,.035)),'black':((.018,.016,.02),(.07,.045,.02)),'blue':((.02,.09,.38),(.05,.014,.05))}
if S=='beads':
    world((.02,.03,.09),.35)
    # carpet with an eight-pointed star pattern
    c=mat('cp',CB[VAR][1],.95);t=c.node_tree;bump(c,900,.35);bpy.ops.mesh.primitive_plane_add(size=30);obj(bpy.context.object,c,False)
    gt=mat('gt',(.72,.45,.14),.55,.35);bump(gt,700,.3)
    def star(cx,cy,r):
        for k in(0,math.pi/4):
            q=[(cx+r*math.cos(k+math.pi/4+i*math.pi/2),cy+r*math.sin(k+math.pi/4+i*math.pi/2),.004) for i in range(5)];tube(q,.022,gt)
        torus((cx,cy,.002),r*.42,.018,gt)
    for i in range(-4,5):
        for j in range(-3,8):star(i*2.1+(j%2)*1.05,j*1.82,.80)
    for y in(-2.9,):tube([(-14,y,.004),(14,y,.004)],.035,gt)
    # the string: beads move along it by one place in 24 frames (a loop)
    B=mat('bd',CB[VAR][0],.16,0,coat=.8,sss=.25 if VAR!='black' else 0);TH=mat('th',(.35,.05,.03),.8);sp=.56
    P=lambda u:Vector((3.3*math.sin(u*.36+.35)+.35*math.sin(u*.9),-2.3+u*.80,.25))
    us=[-3+.01*i for i in range(1500)];ps=[P(u) for u in us];L=[0]
    for a,b in zip(ps,ps[1:]):L.append(L[-1]+(b-a).length)
    def at(l):
        lo,hi=0,len(L)-1
        while hi-lo>1:
            m=(lo+hi)//2
            if L[m]<l:lo=m
            else:hi=m
        k=(l-L[lo])/(L[hi]-L[lo]);return ps[lo].lerp(ps[hi],k)
    tube([tuple(p) for p in ps[::8]],.022,TH);bs=[sph(at(1+i*sp),.262,B) for i in range(int((L[-1]-3)/sp))]
    lantern((1.5,4.4,0),1.35,560);light('AREA',(-5,1,6),120,(.35,.5,1),4,(0,2,0));light('AREA',(2,-6,4),45,(1,.7,.4),3,(0,1,0))
    cam((-.1,-6.9,5.2),(0,1.2,.2),58,7.0,1.4)
    def upd(f):
        for i,o in enumerate(bs):o.location=at(1+i*sp+sp*(f/16.))
elif S=='scale':
    world((.012,.016,.05),.5);fl=mat('f',(.02,.022,.045),.22,.0,coat=.6);bump(fl,5,.03);bpy.ops.mesh.primitive_plane_add(size=60);obj(bpy.context.object,fl,False)
    lathe([(0,0),(1.25,0),(1.3,.08),(1.15,.16),(.6,.24),(.34,.40),(.22,.7),(.16,1.1),(.22,1.2),(.15,1.3),(.12,2.6),(.17,4.6),(.24,4.75),(.14,4.9),(.14,5.2),(.27,5.34),(.20,5.5),(0,5.75)],GOLD)
    piv=bpy.data.objects.new('p',None);bpy.context.collection.objects.link(piv);piv.location=(0,-.28,5.1);AR=2.15
    pts=[(x*AR/10,0,.16*math.cos(x*.31)-.16*math.cos(3.1)+.02*math.cos(x*1.3)) for x in range(-10,11)];o=tube(pts,.075,GOLD);o.parent=piv;o=sph((0,0,.17),.2,GOLD);o.parent=piv
    pan=[]
    for sx in(-1,1):
        e=sph((sx*AR,0,0),.12,GOLD);e.parent=piv;h=bpy.data.objects.new('h',None);bpy.context.collection.objects.link(h);D=2.5
        for a in(math.pi/2,math.pi*7/6,math.pi*11/6):o=tube([(0,0,0),(.86*math.cos(a),.86*math.sin(a),-D)],.016,GOLD);o.parent=h
        o=lathe([(0,-.20),(.35,-.19),(.70,-.10),(.90,.02),(.93,.04),(.90,.06),(.68,-.04),(.35,-.13),(0,-.14)],GOLD,(0,0,-D));o.parent=h;pan.append((h,sx))
        if sx<0:
            st=mat('st',(.10,.10,.12),.85);bump(st,7,.6)
            for q,r in(((-.28,.1,.13),.33),((.30,.18,.12),.31),((.02,-.32,.12),.30),((0,.06,.52),.30)):
                bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3,radius=r,location=(q[0],q[1],-D+q[2]));o=obj(bpy.context.object,st)
                for v in o.data.vertices:v.co*=1+.16*(R.random()-.5)
                o.parent=h
        else:
            for q in((-.22,-.1),(.24,.05)):
                o=sph((q[0],q[1],-D+.08),.185,mat('or',(1,.8,.45),.3,0,(1,.62,.22),16));o.parent=h;l=light('POINT',(q[0],q[1],-D+.35),75,(1,.66,.28),.15);l.parent=h
    light('AREA',(-3,-5,8),420,(1,.82,.6),2.5,(0,0,3.4));light('AREA',(5,4,7),500,(.35,.5,1),3,(0,0,3));light('AREA',(-6,3,3),160,(.4,.5,1),3,(0,0,3))
    cam((.3,-15.5,3.7),(0,0,2.75),50,15.4,1.6)
    def upd(f):
        x=min(max((f-6)/34,0),1);a=math.radians(3)*(1-x)-math.radians(15)*(1-(1-x)**3*math.cos(x*7)) if f>6 else math.radians(3)
        piv.rotation_euler=(0,-a if False else -a*-1*-1,0)
        ang=-a
        for h,sx in pan:h.location=(sx*AR*math.cos(ang),-.28,5.1-sx*AR*math.sin(ang))
        piv.rotation_euler=(0,ang,0)
elif S=='arch':
    DAWN=VAR=='dawn';world((.10,.06,.06) if DAWN else (.012,.02,.07),.6);wl=mat('w',(.16,.12,.10),.9);bump(wl,14,.25);tr=mat('tr',(.75,.48,.18),.35,.9)
    # wall with a pointed arch: outer rectangle, inner arch
    def arch(w,h,n=40):
        pt=[(-w,0),(-w,h)];r=2*w*.86
        for i in range(1,n):
            x=-w+w*i/n;pt.append((x,h+math.sqrt(max(0,r*r-(x-(r-w))**2))-0))
        base=math.sqrt(max(0,r*r-(-w-(r-w))**2));pt=[(x,z-(base if i>1 else 0)) for i,(x,z) in enumerate(pt)];return pt+[(-x,z) for x,z in pt[::-1]][0:]
    A=arch(1.55,3.3);O=[(-8,-.02),(-8,11),(8,11),(8,-.02)]
    cu=bpy.data.curves.new('wall','CURVE');cu.dimensions='2D';cu.fill_mode='BOTH';cu.extrude=.35;cu.bevel_depth=.03
    for ring in(O,A):
        s=cu.splines.new('POLY');s.points.add(len(ring)-1);s.use_cyclic_u=True
        for q,(x,z) in zip(s.points,ring):q.co=(x,z,0,1)
    o=bpy.data.objects.new('wall',cu);bpy.context.collection.objects.link(o);o.rotation_euler=(math.pi/2,0,0);cu.materials.append(wl)
    for k,r in((1.0,.05),(1.10,.025)):
        q=[(x*k,-.40,z*(1+(k-1)*.55)) for x,z in A];tube(q,r,tr)
    box((0,-.35,-.12),(16,1.7,.24),mat('sl',(.20,.14,.11),.55),.04)
    lantern((-.72,-.62,0),.86,75);B=mat('bd',(.50,.10,.018),.16,0,coat=.8,sss=.25)
    for i in range(26):
        a=i/26*2*math.pi;sph((.62+.44*math.cos(a)*(1+.10*math.sin(3*a)),-.72+.22*math.sin(a),.062),.062,B,24)
    light('AREA',(0,6,7),500,(.35,.5,1),3,(0,0,1.5));light('AREA',(-3,-6,5),35,(1,.75,.5),3,(0,0,3))
    # moon, sky, domes far away
    sph((3.3,60,14.6),1.9,mat('mn',(1,1,1),.9,0,(1,.80,.55) if DAWN else (1,.93,.78),5.5));sk=mat('sk',(0,0,0),1,0,(.012,.028,.12),1.0);bpy.ops.mesh.primitive_plane_add(size=400,location=(0,90,0),rotation=(math.pi/2,0,0));obj(bpy.context.object,sk,False)
    if DAWN:grad(sk,((0,(1.0,.42,.12)),(.35,(.70,.22,.16)),(.62,(.16,.10,.26)),(1,(.03,.05,.17))),-6,34)
    sm=mat('sm',(.9,.9,1),1,0,(1,1,1),9)
    for i in range(0 if DAWN else 150):sph((R.uniform(-22,22),80,R.uniform(6,60)),R.choice((.05,.07,.12)),sm,8)
    dk=mat('dk',(.006,.010,.03),1);win=mat('wn',(1,.6,.2),1,0,(1,.55,.2),5)
    for x,r,h in((-6.5,3.4,5),(5.8,2.3,4),(12,3,4.4)):
        box((x,50,h/2-1),(r*2.1,4,h+2),dk);lathe([(r*(math.cos(q*math.pi/40)**.8)*(1+.06*math.sin(q*math.pi/20)),r*1.35*math.sin(q*math.pi/40)) for q in range(20)]+[(.09,r*1.36),(.06,r*1.8),(0,r*1.85)],dk,(x,50,h))
        for k in range(3):box((x-r*.6+k*r*.6,47.9,h*.55),(.35,.1,.8),win)
    for x,h in((-1.6,13.5),(9.3,12)):
        cyl((x,50,h/2),.42,h,dk);cyl((x,50,h*.8),.75,.35,dk);cyl((x,50,h),.62,.3,dk);lathe([(.45,0),(.48,.4),(.1,1.5),(.03,2.2),(0,2.3)],dk,(x,50,h));box((x,49.5,h*.72),(.16,.1,.5),win)
    box((0,52,-16),(60,3,33.4),dk)
    for i in range(30):x=R.uniform(-14,14);h=R.uniform(1.2,3.4);box((x,46,h/2-1),(R.uniform(1.4,3),3,h+2),dk);box((x+.3,44.4,h*.6),(.22,.1,.35),win)
    cam((0,-9.6,2.9),(0,0,2.75),57,9.0,2.8)
    def upd(f):pass
elif S=='sea':
    # night sea with a path of moonlight: waves move, 24 frames are played forwards and backwards
    world((.01,.02,.06),.5);sky(((0,(.05,.10,.26)),(.3,(.02,.05,.17)),(1,(.006,.012,.06))),0,120,stars=160)
    sph((9,280,62),9,mat('mn',(1,1,1),.9,0,(1,.93,.78),7));w=mat('sea',(.004,.018,.035),.10,0);bump(w,3.0,.10)
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=2,y_subdivisions=2,size=2,location=(0,0,0));o=obj(bpy.context.object,w);oc=o.modifiers.new('o','OCEAN');oc.geometry_mode='GENERATE';oc.resolution=14;oc.spatial_size=60;oc.repeat_x=5;oc.repeat_y=5;oc.wave_scale=.75;oc.choppiness=1.0;oc.wind_velocity=9;oc.wave_alignment=.3;o.location=(-150,-20,0)
    rk=mat('rk',(.02,.018,.02),.7);bump(rk,4,.6)
    for q,z in(((-3.2,7,.1),1.7),((-4.6,8.5,.2),2.2),((-2.0,6.2,-.1),.9),((3.9,6.0,-.2),1.1)):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4,radius=z,location=q);o=obj(bpy.context.object,rk)
        for v in o.data.vertices:v.co*=1+.22*math.sin(v.co.x*2.3+q[0])*math.sin(v.co.y*2.9)+.10*(R.random()-.5);v.co.z*=.62
    lantern((-2.05,5.3,.62),.62,60);light('AREA',(9,60,40),30000,(.75,.85,1),12,(0,8,0));cam((0,-6,3.0),(0,20,4.6),40)
    def upd(f):oc.time=f*.05
elif S=='palm':
    world((.02,.03,.08),.5);sky(((0,(.80,.30,.10)),(.12,(.42,.16,.18)),(.34,(.07,.07,.24)),(1,(.008,.015,.08))),-8,130,stars=120,zr=(55,170));dk=mat('dk',(.012,.010,.016),.9)
    hills(mat('sd',(.16,.09,.05),.9),lambda x,y:.5*math.sin(x*.22+y*.10)+.25*math.sin(x*.5-1)+.012*max(0,y-20),-60,60,-6,150,120,90);tr=mat('tk',(.05,.03,.02),.9);lf=mat('lf',(.02,.05,.02),.6)
    def palm(x,y,h,sd):
        q=random.Random(sd);b=q.uniform(-.8,.8);pt=[(x+b*(i/12)**2,y,h*i/12-.5) for i in range(13)];tube(pt,.10+.008*h,tr)
        for i in range(0,40):z=i/40;tube([(x+b*z*z-.17,y-.05,h*z-.5),(x+b*z*z+.17,y-.05,h*z-.44)],.035,tr)
        for i in range(17):
            a=i/17*2*math.pi+q.uniform(-.15,.15);L=h*.40*q.uniform(.85,1.1);up=q.uniform(.25,1.0);ps=[(x+b+math.cos(a)*L*u,y+math.sin(a)*L*u,h-.5+L*(up*u-1.15*u*u)) for u in [j/14 for j in range(16)]];tube(ps,.03,lf)
            for j0 in range(2,43):
                j=min(13,j0//3);u=j0/3-j;c=tuple(ps[j][q]*(1-u)+ps[j+1][q]*u for q in range(3));j=j0/3;l=L*.30*math.sin(math.pi*min(1,j/14+.12))+.06
                for sg in(-1,1):tube([c,(c[0]-math.sin(a)*sg*l+math.cos(a)*l*.45,c[1]+math.cos(a)*sg*l+math.sin(a)*l*.45,c[2]-l*.55)],.022,lf)
    palm(-3.3,12,8.6,1);palm(3.6,15,10.5,2);palm(5.4,22,9,3);palm(-6.2,24,10,4)
    sph((14,280,70),8,mat('mn',(1,1,1),.9,0,(1,.93,.78),6));lantern((.9,4.2,.12),.8,90);light('AREA',(0,40,10),4000,(1,.5,.25),20,(0,5,2));cam((0,-7,2.2),(0,10,4.7),40,11.4,2.8)
    def upd(f):pass
elif S=='desert':
    world((.02,.03,.09),.6);sky(((0,(.10,.12,.34)),(.25,(.035,.06,.24)),(1,(.006,.012,.07))),0,140,stars=330,zr=(12,175))
    sd=mat('sd',(.36,.20,.10),.85);bump(sd,26,.10);hills(sd,lambda x,y:1.6*abs(math.sin(x*.075+y*.045+.6))**1.6+1.1*math.sin(y*.13+x*.03)+.02*max(0,y-30),-90,90,-8,220,220,220)
    sph((-13,285,92),7,mat('mn',(1,1,1),.9,0,(1,.93,.78),7));light('AREA',(-40,60,50),52000,(.55,.70,1),14,(0,20,0))
    tn=mat('tn',(.22,.05,.04),.9);tg=mat('tg',(.9,.55,.2),.8,0,(1,.55,.2),1.6)
    for x,y,k in((2.6,24,2.2),(6.2,30,2.6),(-6.5,36,2.4)):
        z=1.6*abs(math.sin(x*.075+y*.045+.6))**1.6+1.1*math.sin(y*.13+x*.03);bpy.ops.mesh.primitive_cone_add(vertices=8,radius1=k,radius2=.06,depth=k*1.15,location=(x,y,z+k*.45));obj(bpy.context.object,tn,False);box((x,y-k*.80,z+k*.22),(k*.34,.5,k*.55),tg,.03);light('POINT',(x,y-k-.6,z+.7),420,(1,.55,.22),.3)
    lantern((-1.1,3.2,-.10+1.6*abs(math.sin(-.0825+.144+.6))**1.6+1.1*math.sin(.416-.033)),.72,85);cam((0,-6.5,3.6),(0,20,5.6),40,9.8,2.8)
    def upd(f):pass
elif S=='lamps':
    # hanging lanterns in a dark hall
    world((.015,.02,.05),.4);wl=mat('w',(.11,.10,.17),.9);bump(wl,10,.2);bpy.ops.mesh.primitive_plane_add(size=60,location=(0,9,0),rotation=(math.pi/2,0,0));obj(bpy.context.object,wl,False);tr=mat('tr',(.55,.34,.12),.4,.9)
    for x in(-4.2,0,4.2):
        pt=[(x-1.7,8.8,-3),(x-1.7,8.8,3.0)]+[(x-1.7+1.7*i/20,8.8,3.0+3.0*math.sin(math.acos(max(-1,1-i/20*.86)))*.62) for i in range(1,21)];pt+=[(2*x-a,b,c) for a,b,c in pt[::-1]];tube(pt,.07,tr)
    for x,y,z,k in((-1.25,1.2,4.5,.78),(1.35,.4,5.2,.70),(.15,3.2,6.0,.85),(-2.7,5.2,5.7,.85),(2.9,5.4,4.7,.85)):lantern((x,y,z),k,70);cyl((x,y,z+1.72*k+5),.012,10,tr)
    fl=mat('f',(.02,.02,.04),.12,0,coat=.6);bump(fl,6,.03);bpy.ops.mesh.primitive_plane_add(size=60);obj(bpy.context.object,fl,False);light('AREA',(0,-5,8),900,(.4,.55,1),4,(0,8,3));cam((0,-8.6,3.0),(0,2,3.35),40,10,1.8)
    def upd(f):pass
elif S=='mihrab':
    # warm niche with an open doorway of light
    world((.03,.025,.03),.5);wl=mat('w',(.30,.22,.15),.85);bump(wl,16,.25);tr=mat('tr',(.75,.48,.18),.35,.9);fl=mat('f',(.10,.06,.04),.25,0,coat=.5);bump(fl,8,.05)
    bpy.ops.mesh.primitive_plane_add(size=60);obj(bpy.context.object,fl,False)
    def ring(w,h):
        r=2*w*.86;ba=math.sqrt(max(0,r*r-(-w-(r-w))**2));L=[(-w,0),(-w,h)]+[(-w+w*i/30,h+math.sqrt(max(0,r*r-(-w+w*i/30-(r-w))**2))-ba) for i in range(1,30)];return L+[(-x,z) for x,z in L[::-1]]
    for k,(w,h) in enumerate(((2.2,4.0),(1.85,3.7),(1.5,3.4))):
        y=k*1.1;cu=bpy.data.curves.new('wall','CURVE');cu.dimensions='2D';cu.fill_mode='BOTH';cu.extrude=.25;cu.bevel_depth=.03
        for q in([(-9,-.02),(-9,12),(9,12),(9,-.02)],ring(w,h)):
            s_=cu.splines.new('POLY');s_.points.add(len(q)-1);s_.use_cyclic_u=True
            for a,(x,z) in zip(s_.points,q):a.co=(x,z,0,1)
        o=bpy.data.objects.new('wall',cu);bpy.context.collection.objects.link(o);o.rotation_euler=(math.pi/2,0,0);o.location=(0,y,0);cu.materials.append(wl);tube([(x*1.02,y-.29,z*1.01) for x,z in ring(w,h)],.035,tr)
    bpy.ops.mesh.primitive_plane_add(size=20,location=(0,7,4),rotation=(math.pi/2,0,0));g=mat('gl',(0,0,0),1,0,(1,1,1),.75);obj(bpy.context.object,g,False);grad(g,((0,(.9,.40,.12)),(.4,(.42,.13,.05)),(1,(.06,.02,.05))),0,7);light('AREA',(0,6,3),420,(1,.62,.28),4,(0,-4,0));light('AREA',(-4,-7,6),60,(.5,.6,1),3,(0,0,2))
    lantern((-1.5,-1.1,0),.80,60);lantern((1.55,-.9,0),.62,45);cam((0,-10.5,2.7),(0,0,3.0),42,9.6,2.4)
    def upd(f):pass
import os
for f in range(F0,F1):
    p=os.path.join(OUT,sys.argv[1]+'_%03d.png'%f)
    if os.path.exists(p):continue
    upd(f);sc.render.filepath=p;bpy.ops.render.render(write_still=True)
