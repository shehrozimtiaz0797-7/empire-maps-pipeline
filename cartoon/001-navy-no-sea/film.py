import json,math,sys,subprocess,random
import numpy as np,skia
from shapely.geometry import shape,box,Point
from shapely.ops import unary_union
W,H,FPS=1080,1920,30
w=json.load(open('v/w.json'))
def dur(i):return float(subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',f'v/{i}.mp3'],capture_output=True,text=True).stdout)
GAP=[.12,.08,.45,.10,.50,.10,.50,.10,1.25];S=[];t=.05
for i in range(9):
    S.append(t);e=w[i][2][-1];t+=e[0]+e[1]+GAP[i]
TEND=t;END=[S[i]+w[i][2][-1][0]+w[i][2][-1][1] for i in range(9)]
def wt(i,s):
    for a,d,q in w[i][2]:
        if s.lower() in q.lower():return S[i]+a
    return S[i]
json.dump(dict(S=S,END=END,T=TEND,beach=wt(1,'beach'),war=wt(3,'war'),took=wt(3,'took'),coast=wt(3,'coast')),open('plan.json','w'))
# ---------- shapes
d=json.load(open('../../data/hb_world_2010.geojson'));G={}
for f in d['features']:
    n=f['properties'].get('NAME')
    if n:
        g=shape(f['geometry']).buffer(0)
        if g.intersects(box(-95,-45,-35,5)):G[n]=g.intersection(box(-95,-45,-35,5)) if n not in G else G[n].union(g.intersection(box(-95,-45,-35,5)))
def soft(g,r=.16):
    g=g.simplify(.03).buffer(r).buffer(-2*r).buffer(r)
    ps=[p for p in (g.geoms if hasattr(g,'geoms') else [g]) if p.geom_type=='Polygon' and p.area>.25];return ps
CL,PE,BO=G['Chile'],G['Peru'],G['Bolivia']
CL79=CL.intersection(box(-90,-45,-60,-24));LIT=CL.intersection(box(-90,-24,-60,-21.45));NOR=CL.intersection(box(-90,-21.45,-60,-15))
BO79=unary_union([BO.buffer(.06),LIT.buffer(.06)]);PE79=unary_union([PE.buffer(.05),NOR.buffer(.05)])
K=.95
def path(ps):
    p=skia.Path()
    for q in ps:
        for c in [q.exterior]:
            for i,(x,y) in enumerate(c.coords):(p.moveTo if i==0 else p.lineTo)(x*K,-y)
            p.close()
    return p
P={n:path(soft(g)) for n,g in G.items()};P.update(CL79=path(soft(CL79)),BO79=path(soft(BO79)),PE79=path(soft(PE79)),LIT=path(soft(LIT.buffer(.1),.05)))
INK=0xFF23233B
def pt(c,st=None,a=255):
    p=skia.Paint(AntiAlias=True,Color=skia.Color((c>>16)&255,(c>>8)&255,c&255,a))
    if st:p.setStyle(skia.Paint.kStroke_Style);p.setStrokeWidth(st);p.setStrokeCap(skia.Paint.kRound_Cap);p.setStrokeJoin(skia.Paint.kRound_Join)
    return p
def ease(x):x=min(1,max(0,x));return x*x*(3-2*x)
def pop(x):
    if x<=0:return 0
    if x>=1:return 1
    return 1+2.7*(x-1)**3+1.7*(x-1)**2
def blob(c,p,col,sc,dark,lw=7,sh=10):
    """p in world units, canvas already scaled by sc"""
    c.save();c.translate(sh*.5/sc,sh/sc);c.drawPath(p,pt(0x12304a,None,70));c.restore()
    c.drawPath(p,pt(col));c.save();c.clipPath(p,skia.ClipOp.kIntersect,True);c.translate(-9/sc,-11/sc);q=pt(dark,26/sc,120);c.drawPath(p,q);c.restore()
    c.drawPath(p,pt(INK,lw/sc))
def face(c,x,y,u,t,eye='open',mouth='smile',brow=0,look=(0,0),tear=0,cheek=True,seed=0):
    bl=(t*1.0+seed*1.7)%2.9;op=1 if bl>.13 else abs(bl-.065)/.065
    for s in(-1,1):
        ex=x+s*u*1.25
        if eye=='open':
            c.save();c.translate(ex,y);c.scale(1,max(.08,op));c.drawOval(skia.Rect.MakeLTRB(-u,-u*1.2,u,u*1.2),pt(0xffffff));c.drawOval(skia.Rect.MakeLTRB(-u,-u*1.2,u,u*1.2),pt(INK,u*.16))
            lx,ly=look[0]*u*.38,look[1]*u*.45;c.drawCircle(lx,ly,u*.56,pt(INK));c.drawCircle(lx-u*.18,ly-u*.22,u*.2,pt(0xffffff));c.drawCircle(lx+u*.2,ly+u*.2,u*.1,pt(0xffffff));c.restore()
        elif eye=='happy':
            p=skia.Path();p.moveTo(ex-u*.8,y+u*.3);p.quadTo(ex,y-u*1.1,ex+u*.8,y+u*.3);c.drawPath(p,pt(INK,u*.3))
        elif eye=='smug':
            c.save();c.clipRect(skia.Rect.MakeLTRB(ex-u*1.2,y-u*.25,ex+u*1.2,y+u*1.4));c.drawOval(skia.Rect.MakeLTRB(ex-u,y-u*1.2,ex+u,y+u*1.2),pt(0xffffff));c.drawOval(skia.Rect.MakeLTRB(ex-u,y-u*1.2,ex+u,y+u*1.2),pt(INK,u*.16));c.drawCircle(ex+look[0]*u*.38,y+u*.3,u*.5,pt(INK));c.restore();c.drawLine(ex-u*1.05,y-u*.25,ex+u*1.05,y-u*.25,pt(INK,u*.24))
        if brow is not None and eye!='happy':
            by=y-u*1.75;c.drawLine(ex-s*u*.75,by+brow*u*.5,ex+s*u*.75,by-brow*u*.5,pt(INK,u*.32))
        if cheek:c.drawOval(skia.Rect.MakeXYWH(x+s*u*2.45-u*.55,y+u*1.05,u*1.1,u*.66),pt(0xff6f61,None,120))
        if tear:
            for k in range(2):
                q=((t*1.25+k*.5+s*.13)%1);yy=y+u*1.1+q*u*3.6;r=u*.34*(1-q*.35);p=skia.Path();p.moveTo(ex+s*u*.35,yy-r*2);p.quadTo(ex+s*u*.35+r*1.3,yy,ex+s*u*.35,yy+r);p.quadTo(ex+s*u*.35-r*1.3,yy,ex+s*u*.35,yy-r*2);c.drawPath(p,pt(0x58c7f3,None,int(255*(1-q)**.5)));c.drawPath(p,pt(0x1d7fb0,u*.08,int(255*(1-q)**.5)))
    my=y+u*2.0;p=skia.Path()
    if mouth=='smile':p.moveTo(x-u*.8,my-u*.1);p.quadTo(x,my+u*.85,x+u*.8,my-u*.1);c.drawPath(p,pt(INK,u*.28))
    elif mouth=='small':p.moveTo(x-u*.4,my);p.quadTo(x,my+u*.35,x+u*.4,my);c.drawPath(p,pt(INK,u*.28))
    elif mouth=='sad':
        j=math.sin(t*26)*u*.07;p.moveTo(x-u*.75,my+u*.45+j);p.quadTo(x,my-u*.5-j,x+u*.75,my+u*.45+j);c.drawPath(p,pt(INK,u*.28))
    elif mouth=='smirk':p.moveTo(x-u*.7,my+u*.15);p.quadTo(x+u*.2,my+u*.5,x+u*.9,my-u*.35);c.drawPath(p,pt(INK,u*.28))
    else: # open amount
        a=mouth;p.moveTo(x-u*.95,my-u*.3);p.quadTo(x,my-u*.05,x+u*.95,my-u*.3);p.cubicTo(x+u*.9,my+u*(.4+1.3*a),x-u*.9,my+u*(.4+1.3*a),x-u*.95,my-u*.3);c.drawPath(p,pt(0x7c1f33));c.save();c.clipPath(p,skia.ClipOp.kIntersect,True);c.drawCircle(x,my+u*(.75+.7*a),u*.6,pt(0xff7c86));c.restore();c.drawPath(p,pt(INK,u*.2))
def talk(i,t,base):
    for a,d,_ in w[i][2]:
        if S[i]+a-.02<t<S[i]+a+d+.03:return .25+.6*abs(math.sin(t*19))
    return base
def hat(c,x,y,s,rot=-6):
    c.save();c.translate(x,y);c.rotate(rot);c.scale(s,s)
    p=skia.Path();p.moveTo(-92,-20);p.cubicTo(-130,-95,-60,-118,0,-112);p.cubicTo(60,-118,130,-95,92,-20);p.close();c.drawPath(p,pt(0xffffff));c.drawPath(p,pt(INK,8))
    c.drawRoundRect(skia.Rect.MakeLTRB(-104,-44,104,6),22,22,pt(0x23527c));c.drawRoundRect(skia.Rect.MakeLTRB(-104,-44,104,6),22,22,pt(INK,8))
    g=pt(0xffd34d,7);c.drawCircle(0,-88,8,g);c.drawLine(0,-80,0,-52,g);c.drawLine(-11,-72,11,-72,g);q=skia.Path();q.moveTo(-18,-64);q.quadTo(0,-42,18,-64);c.drawPath(q,g);c.restore()
def arm(c,x0,y0,x1,y1,b,col,wd=24):
    p=skia.Path();p.moveTo(x0,y0);mx,my=(x0+x1)/2,(y0+y1)/2;L=math.hypot(x1-x0,y1-y0)+1;p.quadTo(mx-(y1-y0)/L*b,my+(x1-x0)/L*b,x1,y1);c.drawPath(p,pt(INK,wd+13));c.drawPath(p,pt(col,wd));c.drawCircle(x1,y1,wd*.85,pt(col));c.drawCircle(x1,y1,wd*.85,pt(INK,7))
TF=skia.Typeface.MakeFromFile('../../dusk/NB.ttf')
def text(c,s,x,y,sz,col=0xffffff,st=14,stc=0x1b2340,a=255,left=False):
    f=skia.Font(TF,sz);f.setEdging(skia.Font.Edging.kAntiAlias);L=f.measureText(s);x0=x if left else x-L/2
    b=skia.TextBlob.MakeFromString(s,f)
    if st:c.drawTextBlob(b,x0,y,pt(stc,st,a))
    c.drawTextBlob(b,x0,y,pt(col,None,a));return L
def tag(c,s,t0,t,x=540,y=300):
    k=pop((t-t0)/.3)
    if k<=0:return
    f=skia.Font(TF,76);L=f.measureText(s);c.save();c.translate(x,y);c.scale(k,k);c.rotate(-3);R=skia.Rect.MakeLTRB(-L/2-44,-62,L/2+44,54);c.save();c.translate(6,10);c.drawRoundRect(R,26,26,pt(0x12304a,None,90));c.restore();c.drawRoundRect(R,26,26,pt(0xfff4d8));c.drawRoundRect(R,26,26,pt(INK,8));text(c,s,0,24,76,INK,0);c.restore()
MUT={'Peru':0xe9c9a0,'PE79':0xe9c9a0,'Argentina':0xdcc7ae,'Brazil':0xd9cfa6,'Paraguay':0xe7d6b8}
YEL,YD,RED,RD=0xffc53d,0xd98e12,0xef5a4c,0xb32f35
def sea(c,t):
    g=skia.GradientShader.MakeLinear([skia.Point(0,0),skia.Point(0,H)],[0xFF3fb7c9,0xFF1f84a8]);c.drawPaint(skia.Paint(Shader=g))
    r=random.Random(4)
    for i in range(60):
        x=r.uniform(-60,W+60);y=r.uniform(0,H);a=10+5*math.sin(t*2+i);x+=14*math.sin(t*.9+i);p=skia.Path();p.moveTo(x,y);p.quadTo(x+17,y-a,x+34,y);p.quadTo(x+51,y-a,x+68,y);c.drawPath(p,pt(0xc9f3f5,6,110))
class Map:
    def __init__(s,c,cx,cy,z,t):
        s.c,s.cx,s.cy,s.z=c,cx,cy,z;sea(c,t);c.save();c.translate(W/2,H/2);c.scale(z,z);c.translate(-cx*K,cy)
    def xy(s,lo,la):return W/2+(lo-s.cx)*K*s.z,H/2-(la-s.cy)*s.z
    def base(s,old):
        # sandy shallow rim
        for n in G:
            if n in P and n not in('Bolivia','Chile') and not(old and n=='Peru'):s.c.drawPath(P[n],pt(0x8fe0dd,46/s.z,150))
        for n in G:
            if n in('Bolivia','Chile') or(old and n=='Peru'):continue
            s.c.drawPath(P[n],pt(MUT.get(n,0xe3d3b0)));s.c.drawPath(P[n],pt(0xa88a66,5/s.z))
        if old:s.c.drawPath(P['PE79'],pt(MUT['Peru']));s.c.drawPath(P['PE79'],pt(0xa88a66,5/s.z))
def badge(c,x,y,kind,ok,t0,t):
    k=pop((t-t0)/.28)
    if k<=0:return
    c.save();c.translate(x,y);c.scale(k,k);c.drawCircle(5,10,104,pt(0x12304a,None,90));c.drawCircle(0,0,104,pt(0xfff4d8));c.drawCircle(0,0,104,pt(INK,9))
    if kind=='anchor':
        g=pt(0x23527c,15);c.drawCircle(0,-52,15,g);c.drawLine(0,-36,0,56,g);c.drawLine(-28,-14,28,-14,g);q=skia.Path();q.moveTo(-54,14);q.quadTo(-44,58,0,58);q.quadTo(44,58,54,14);c.drawPath(q,g)
    else:
        for j,yy in enumerate((-28,6,40)):
            q=skia.Path();q.moveTo(-60,yy)
            for m in range(3):q.quadTo(-50+m*40,yy-26,-20+m*40,yy)
            c.drawPath(q,pt(0x1f9ac0,14))
    c.translate(74,70);c.drawCircle(0,0,46,pt(0x37b24d if ok else 0xe03131));c.drawCircle(0,0,46,pt(INK,7))
    g=pt(0xffffff,13)
    if ok:c.drawLine(-20,2,-5,18,g);c.drawLine(-5,18,21,-15,g)
    else:c.drawLine(-16,-16,16,16,g);c.drawLine(16,-16,-16,16,g)
    c.restore()
def umbrella(c,x,y,s,rot=0,a=1):
    c.save();c.translate(x,y);c.rotate(rot);c.scale(s,s);c.drawLine(0,0,0,-120,pt(INK,16));c.drawLine(0,0,0,-120,pt(0xf5f0e6,7))
    for i in range(4):
        p=skia.Path();A=180+i*45;p.moveTo(0,-112);p.arcTo(skia.Rect.MakeLTRB(-90,-202,90,-22),A,45,False);p.close();c.drawPath(p,pt(0xff5d5d if i%2 else 0xffffff))
    p=skia.Path();p.addArc(skia.Rect.MakeLTRB(-90,-202,90,-22),180,180);p.close();c.drawPath(p,pt(INK,8));c.restore()
def ball(c,x,y,r,rot):
    c.save();c.translate(x,y);c.rotate(rot);c.drawCircle(0,0,r,pt(0xffffff))
    for i in range(3):
        p=skia.Path();p.moveTo(0,0);p.arcTo(skia.Rect.MakeLTRB(-r,-r,r,r),i*120,60,False);p.close();c.drawPath(p,pt((0xff5d5d,0x3b82f6,0xffd34d)[i]))
    c.drawCircle(0,0,r,pt(INK,6));c.restore()
def puff(c,x,y,q):
    if 0<q<1:
        for j in range(6):
            A=j*1.05+x;R=70*ease(q*1.6);r=34*(1-q);c.drawCircle(x+math.cos(A)*R,y+math.sin(A)*R,r,pt(0xffffff));c.drawCircle(x+math.cos(A)*R,y+math.sin(A)*R,r,pt(INK,5))
FB=(-64.3,-16.3)
def scene(c,t):
    wob=math.sin(t*5)*6
    if t<S[1]-.04: # navy, no sea
        k=t/(S[1]);z=70+8*ease(k);m=Map(c,-64.1,-18.2,z,t);m.base(False);blob(c,P['Chile'],0xe89a90,z,RD);c.save();fx,fy=FB[0]*K,-FB[1];b=1+.018*math.sin(t*9);c.translate(fx,fy+6);c.scale(1/b,b);c.translate(-fx,-fy-6);blob(c,P['Bolivia'],YEL,z,YD,10,16);c.restore();c.restore()
        x,y=m.xy(*FB);y+=wob*.5;face(c,x,y,50,t+1,'open',talk(0,t,.2) if t<.0 else 'smile',.15,(.25*math.sin(t*3),.1));hx,hy=m.xy(-65.4,-11.0);hat(c,hx+20,hy+18+wob*.5,2.0,-7)
        
        badge(c,250,1330-60,'anchor',True,wt(0,'navy'),t);badge(c,830,1330-60,'sea',False,wt(0,'sea')-.02,t)
    elif t<S[3]-.05: # beach
        q=t-S[1];z=62+16*ease(q/1.8);m=Map(c,-66.2-.3*ease(q/2),-18.9-.5*ease(q/2),z,t);m.base(True);blob(c,P['CL79'],RED,z,RD,8,12);blob(c,P['BO79'],YEL,z,YD,10,16);c.save();c.clipPath(P['BO79'],skia.ClipOp.kIntersect,True);g=pt(0xfff0bd,70/z);c.clipPath(P['LIT'],skia.ClipOp.kIntersect,True);c.drawPath(P['CL79'],pt(0xfff0bd,1/z));c.drawRect(skia.Rect.MakeLTRB(-71.2*K,21,-69.75*K,24.2),pt(0xffe9a8));c.restore();c.restore()
        hp=abs(math.sin(t*7))*16 if t>S[2]-.05 else 0;x,y=m.xy(-64.6,-16.4);y-=hp;mo=talk(2,t,.45) if t>S[2]-.1 else 'smile'
        face(c,x,y,48,t,'happy' if t>S[2]-.05 else 'open',mo,.1,(-.9,.9))
        ux,uy=m.xy(-69.6,-22.6);k=pop((t-wt(1,'beach')+.1)/.3)
        if k>0:umbrella(c,ux,uy,1.05*k,-8+3*math.sin(t*3));bx,by=m.xy(-67.9,-22.9);ball(c,bx,by-abs(math.sin(t*6))*60,34*min(1,k),t*160)
        sx,sy=m.xy(-68.9,-17.9);e=ease((t-S[2]+.1)/.2);ax,ay=m.xy(-71.6,-19.6)
        if e>0:arm(c,sx,sy,sx+(ax-sx)*e,sy+(ay-sy)*e+math.sin(t*16)*12*e,40,YEL,30)
        x,y=m.xy(-70.2,-26.6);face(c,x,y,19,t,'smug','smirk',None,(.9,0),cheek=False);tag(c,'1878',S[1]+.05,t,540,330)
    elif t<S[5]-.05: # war
        t1=wt(3,'took')-.05;e=ease((t-t1)/.75);cl=t>S[4]-.12;zz=ease((t-S[4]+.12)/.25) if cl else 0
        z=78+34*zz+3*ease((t-S[3])/3);sh=(7 if wt(3,'war')-.05<t<t1+.8 else 0);m=Map(c,-66.5-2.6*zz+random.Random(int(t*30)).uniform(-1,1)*sh/z,-19.4-3.3*zz+random.Random(int(t*30)+9).uniform(-1,1)*sh/z,z,t);m.base(True)
        blob(c,P['BO79'],YEL,z,YD,10,16)
        y0=-24+6.8*e;c.save();c.clipRect(skia.Rect.MakeLTRB(-85*K,-y0-.0,-60*K,50));
        if e>0:blob(c,P['Chile'],RED,z,RD,9,10)
        c.restore();
        if e<=0:blob(c,P['CL79'],RED,z,RD,9,12)
        if e>=1:blob(c,P['Bolivia'],YEL,z,YD,10,14)
        c.restore()
        x,y=m.xy(-64.6,-16.4);war=t>wt(3,'war')-.05
        face(c,x,y,(48 if not cl else 56),t,'open','sad' if e>.5 else ('sad' if war else 'small'),-.75 if war else -.2,(-.9,.9),tear=e>.9)
        fla=-23.9+1.5*e-2.4*(1-e);x,y=m.xy(-70.15+.95*e,fla);u=19+4*e+5*zz;face(c,x,y,u*(z/78 if cl else 1),t,'smug',(talk(4,t,.3) if S[4]-.02<t<END[4]+.05 else 'smirk'),.9,(.9,-.2),cheek=False)
        ux,uy=m.xy(-69.6,-22.6);q=(t-t1)/.9
        if q<=0:umbrella(c,ux,uy,1.05,-8);bx,by=m.xy(-67.9,-22.9);ball(c,bx,by,34,0)
        elif q<1:umbrella(c,ux-420*q,uy-700*q+500*q*q,1.05,-8-500*q);bx,by=m.xy(-67.9,-22.9);ball(c,bx+500*q,by-500*q+700*q*q,34,q*600)
        for j,(lo,la) in enumerate([(-69.2,-23.6),(-70.6,-22.5),(-69.0,-21.6),(-70.0,-20.3)]):
            X,Y=m.xy(lo,la);puff(c,X,Y,(t-wt(3,'war')-.1-j*.32)/.5)
        tag(c,'1879',S[3]+.05,t,540,330)
    elif t<S[7]-.05: # lake
        q=t-S[5];g=skia.GradientShader.MakeLinear([skia.Point(0,0),skia.Point(0,1050)],[0xFF6fc4ee,0xFFe2f6f6]);c.drawPaint(skia.Paint(Shader=g));c.save();zz=1+.07*ease(q/4);c.translate(540,900);c.scale(zz,zz);c.translate(-540,-900)
        c.drawCircle(860,330,90,pt(0xffe27a));
        for i in range(3):
            X=(i*470+q*16)%1500-200;Y=300+i*95
            for a,b,r in((0,0,52),(56,-22,62),(118,4,48)):c.drawCircle(X+a,Y+b,r,pt(0xffffff,None,235))
        for X,Y,wd,col in((150,520,430,0x8fa9c4),(620,430,520,0x7f9abb),(1010,560,380,0x93aec8)):
            p=skia.Path();p.moveTo(X-wd,1050);p.lineTo(X,Y);p.lineTo(X+wd,1050);p.close();c.drawPath(p,pt(col));p2=skia.Path();hh=(1050-Y)*.34;ww=wd*.34;p2.moveTo(X,Y);p2.lineTo(X+ww,Y+hh);p2.lineTo(X+ww*.45,Y+hh*.72);p2.lineTo(X,Y+hh*1.15);p2.lineTo(X-ww*.4,Y+hh*.75);p2.lineTo(X-ww,Y+hh);p2.close();c.drawPath(p2,pt(0xffffff))
        p=skia.Path();p.moveTo(-60,1050);p.cubicTo(200,930,420,990,640,960);p.cubicTo(820,940,980,990,1160,930);p.lineTo(1160,1200);p.lineTo(-60,1200);p.close();c.drawPath(p,pt(0x86b56a))
        c.drawRect(skia.Rect.MakeLTRB(-100,1040,1200,2100),pt(0x2c9ec4))
        bx=540+22*math.sin(t*1.6);by=1120+12*math.sin(t*2.3);rot=4*math.sin(t*2.0);c.save();c.translate(bx,by);c.rotate(rot)
        z=33;c.save();c.translate(0,-205);c.scale(z,z);c.translate(63.6*K,-16.4);blob(c,P['Bolivia'],YEL,z,YD,9,0);c.restore()
        talkb=t>S[6]-.05;face(c,-25,-232,33,t,'open',talk(6,t,'smile') if talkb else 'smile',.35,(.0 if talkb else .7,.1));hat(c,-52,-388,1.3,-7)
        sw=math.sin(t*4.2)
        p=skia.Path();p.moveTo(-250,-60);p.lineTo(250,-60);p.quadTo(215,75,130,80);p.lineTo(-130,80);p.quadTo(-215,75,-250,-60);p.close();c.drawPath(p,pt(0xb5713a));c.save();c.clipPath(p,skia.ClipOp.kIntersect,True);c.drawRect(skia.Rect.MakeLTRB(-260,-62,260,-44),pt(0x8a5228));c.restore();c.drawPath(p,pt(INK,10));text(c,'NAVY',-30,16,50,0xfff4d8,8,INK)
        ox=170+60*sw;c.drawLine(150,-170,ox+120,120,pt(INK,26));c.drawLine(150,-170,ox+120,120,pt(0xe0b070,13));arm(c,110,-190,172+12*sw,-128,20,YEL,24);c.restore()
        for L,(yy,al) in enumerate(((1165,255),(1260,255),(1380,255),(1530,255))):
            p=skia.Path();p.moveTo(-100,2100);p.lineTo(-100,yy)
            for i in range(0,1301,50):p.lineTo(-100+i,yy+13*math.sin(i*.018+t*(2.2+L*.3)+L*1.7))
            p.lineTo(1200,2100);p.close();c.drawPath(p,pt((0x2792ba,0x2085ae,0x1a779f,0x156a90)[L]))
        # rubber duck follows as the fleet
        dx=-120+300*ease((t-S[6]+1.3)/1.5);dy=1225+10*math.sin(t*3);c.save();c.translate(dx,dy);c.rotate(5*math.sin(t*3));
        p=skia.Path();p.moveTo(-70,-10);p.cubicTo(-60,60,60,60,72,0);p.quadTo(30,10,10,-22);p.quadTo(-40,-5,-70,-10);p.close();c.drawPath(p,pt(0xffffff));c.drawPath(p,pt(INK,8));c.drawCircle(38,-50,38,pt(0xffffff));c.drawCircle(38,-50,38,pt(INK,8));c.drawCircle(50,-58,7,pt(INK));p=skia.Path();p.moveTo(74,-54);p.lineTo(108,-42);p.lineTo(72,-32);p.close();c.drawPath(p,pt(0xff9f1c));c.drawPath(p,pt(INK,6));hat(c,34,-76,.42,-4);c.restore();c.restore()
    else: # dusk
        q=t-S[7];g=skia.GradientShader.MakeLinear([skia.Point(0,0),skia.Point(0,1000)],[0xFF2b2a63,0xFFff9e7a]);c.drawPaint(skia.Paint(Shader=g));c.save();zz=1+.10*ease(q/5);c.translate(620,950);c.scale(zz,zz);c.translate(-620,-950)
        r=random.Random(2)
        for i in range(50):c.drawCircle(r.uniform(0,W),r.uniform(0,600),r.uniform(1.5,4),pt(0xffffff,None,int(110+100*math.sin(t*3+i))if True else 0))
        c.drawCircle(270,905,135,pt(0xffe08a));c.drawCircle(270,905,190,pt(0xffe08a,None,50));c.drawRect(skia.Rect.MakeLTRB(-100,930,1200,2100),pt(0x3b4f8f))
        for i in range(26):
            yy=950+i*13;L=(130-i*3)*(0.8+.3*math.sin(t*2.5+i*2));
            if L>4:c.drawLine(270-L,yy,270+L,yy,pt(0xffd58a,6,200))
        p=skia.Path();p.moveTo(330,2100);p.cubicTo(380,1500,420,1260,560,1215);p.lineTo(1200,1180);p.lineTo(1200,2100);p.close();c.drawPath(p,pt(0x4a3b5c));c.drawPath(p,pt(INK,9))
        # bunting
        for i in range(8):
            X=90+i*130;Y=430+70*math.sin((X)/1080*math.pi);p=skia.Path();s=5*math.sin(t*3+i);p.moveTo(X-38,Y);p.lineTo(X+38,Y+2);p.lineTo(X+s,Y+78);p.close();c.drawPath(p,pt((0xe5484d,0xffc53d,0x3aa655)[i%3]));c.drawPath(p,pt(INK,6))
        c.save();c.translate(780,990+4*math.sin(t*2.2));z=37;c.save();c.scale(z,z);c.translate(63.6*K,-16.4);blob(c,P['Bolivia'],0xf7b23a,z,YD,10,12);c.restore()
        last=t>S[8]-.1;face(c,-70,-30,38,t,'open',talk(8,t,'smile') if last else 'small',-.45,(-.95,.0),tear=0);hat(c,-58,-212,1.45,-7);
        # paper boat in hands
        arm(c,-170,70,-262,20+6*math.sin(t*2),30,0xf7b23a,26);c.translate(-285,-30+6*math.sin(t*2));p=skia.Path();p.moveTo(-85,0);p.lineTo(85,0);p.lineTo(50,46);p.lineTo(-50,46);p.close();p2=skia.Path();p2.moveTo(-36,0);p2.lineTo(0,-66);p2.lineTo(36,0);p2.close()
        for P_ in(p2,p):c.drawPath(P_,pt(0xffffff));c.drawPath(P_,pt(INK,7))
        c.restore();c.restore();tag(c,'DAY OF THE SEA',wt(7,'Day')-.05,t,540,330);
        k=pop((t-END[8]-.15)/.3)
        if k>0:c.save();c.translate(540,1560);c.scale(k,k);text(c,'Which country is next?',0,0,70,0xffd34d,16);c.restore()
def groups():
    O=[]
    for i,l in enumerate(w):
        toks=l[1].replace('in 1879','in\u00a01879').split(' ');ws=l[2];g=[];n=0
        if len(toks)!=len(ws):print('tokens differ',i,toks,[x[2] for x in ws])
        for k,x in enumerate(ws):
            s=toks[k] if len(toks)==len(ws) else x[2];g.append((S[i]+x[0],s))
            if len(g)==3 or s[-1] in '.,!' or sum(len(a[1]) for a in g)>13:O.append(g);g=[]
        if g:O.append(g)
    return O
GR=groups()
def caps(c,t):
    for j,g in enumerate(GR):
        e=GR[j+1][0][0] if j+1<len(GR) else END[8]+.3;li=[i for i in range(9) if S[i]<=g[0][0]+.001][-1];e=min(e,END[li]+.28)
        if g[0][0]-.03<=t<e:
            f=skia.Font(TF,92);sp=26;L=[f.measureText(a[1]) for a in g];tot=sum(L)+sp*(len(g)-1);k=.9+.1*ease((t-g[0][0])/.1);c.save();c.translate(540,1450);s=min(1,960/tot)*k;c.scale(s,s);x=-tot/2
            col={'b':0xffd34d,'c':0xff8a7a}.get(w[li][0])
            for i,(a,b) in enumerate(g):
                on=a-.02<=t<(g[i+1][0]-.02 if i+1<len(g) else 99);text(c,b,x,0,92,col or (0xffd34d if on else 0xffffff),22,0x1b2340,left=True);x+=L[i]+sp
            c.restore();break
def grain():
    r=np.random.default_rng(3);n=r.normal(0,1,(H//2,W//2)).astype(np.float32);import cv2;return cv2.resize(cv2.GaussianBlur(n,(0,0),.8),(W,H))[...,None]*7
GN=grain()
def frame(t):
    s=skia.Surface(W,H);c=s.getCanvas();scene(c,t);caps(c,t);a=s.toarray(colorType=skia.kRGBA_8888_ColorType)[...,:3].astype(np.float32);return np.clip(a+GN,0,255).astype(np.uint8)
if __name__=='__main__':
    N=int(TEND*FPS)
    if sys.argv[1]=='still':
        import cv2
        T=[.9,2.0,S[1]+1.6,S[2]+.4,wt(3,'war')+.5,wt(3,'took')+.35,S[4]-.3,S[4]+.4,S[5]+2.5,S[6]+.6,S[7]+2.2,TEND-.3];I=[cv2.resize(frame(t),(405,720),interpolation=cv2.INTER_AREA) for t in T];R=[np.hstack(I[i:i+4]) for i in range(0,12,4)];cv2.imwrite('st.jpg',cv2.cvtColor(np.vstack(R[:]),cv2.COLOR_RGB2BGR));print(TEND,S)
    else:
        a,b=int(sys.argv[2]),int(sys.argv[3]);b=min(b,N);p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-c:v','libx264','-crf','15','-preset','fast','-pix_fmt','yuv420p',sys.argv[1]],stdin=subprocess.PIPE)
        for n in range(a,b):p.stdin.write(frame(n/FPS).tobytes())
        p.stdin.close();p.wait();print('frames',b-a,'of',N)
