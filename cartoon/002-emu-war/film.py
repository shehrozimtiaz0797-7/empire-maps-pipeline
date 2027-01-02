import sys;sys.path.insert(0,'..')
from engine import *
AU=country('Australia');PA=path(AU);CX,CY=134*K,26.5
OR,OD=0xf08a4b,0xb9572a;SK,SD=0xf7cf9a,0xcfa068
def aus(c,x,y,z,t,eye='open',mouth='smile',brow=0,look=(0,0),tear=0,rot=0,sq=1,seed=0,fu=2.3):
    """Australia as a character; x,y = middle, z = pixels per degree"""
    c.save();c.translate(x,y);c.rotate(rot);c.scale(sq,2-sq);c.save();c.scale(z,z);c.translate(-CX,-CY);blob(c,PA,OR,z,OD,9,12);c.restore();face(c,-5,-1.5*z,z*fu,t,eye,mouth,brow,look,tear,seed=seed);c.restore()
def bushhat(c,x,y,s,rot=-5):
    c.save();c.translate(x,y);c.rotate(rot);c.scale(s,s);poly(c,[(-70,-8),(-78,-95,-20,-88),(0,-76),(22,-92,),(78,-95,70,-8)],0xa9773f,8)
    poly(c,[(-72,-30),(72,-30),(72,-6),(-72,-6)],0x5a3a22,6);poly(c,[(-150,-14),(-60,18,60,18),(150,-14),(120,14,0,26),(-120,14,-150,-14)],0xc08a4e,8);c.restore()
def emu(c,x,y,s,t,ph=0,run=0,eye='smug',mouth=0,flip=False,look=(.5,0),brow=.4):
    """x,y = ground between the feet; faces right"""
    c.save();c.translate(x,y);c.scale(-s if flip else s,s);a=t*15+ph;bob=(abs(math.sin(a))*16 if run else 3*math.sin(t*3+ph));
    for k in(1,0):
        q=a+k*math.pi;fx=(math.cos(q)*62 if run else (-22+44*k));fy=(-max(0,math.sin(q))*46 if run else 0);kx=fx*.45-26;ky=-78-bob*.4+fy*.4
        for col,wd in((INK,23),(0x7c6a58,12)):
            p=skia.Path();p.moveTo(-6+10*k,-165-bob);p.lineTo(kx,ky);p.lineTo(fx,fy-6);p.lineTo(fx+30,fy-2);c.drawPath(p,pt(col,wd))
    c.translate(0,-bob);lean=(14 if run else 0)
    # neck
    nx,ny=92+lean*1.6,-430+lean*2
    for col,wd in((INK,50),(0x8fb3c9,35)):
        p=skia.Path();p.moveTo(56,-238);p.quadTo(118,-320,nx,ny+30);c.drawPath(p,pt(col,wd))
    # body: shaggy
    poly(c,[(-150,-205),(-150,-330,-10,-322),(95,-316,100,-235),(96,-168,10,-150),(-20,-128,-44,-150),(-72,-122,-94,-152),(-128,-130,-136,-164),(-176,-160,-150,-205)],0x6d4f3c,9)
    for i in range(7):
        X=-112+i*29;Y=-262+10*math.sin(i*2.1)+(i%2)*38;q=skia.Path();q.moveTo(X,Y);q.quadTo(X-16,Y+22,X-34,Y+28);c.drawPath(q,pt(0x4b3428,7))
    # head
    c.save();c.translate(nx,ny);c.rotate(4*math.sin(t*4+ph));
    for k,(dx,dy) in enumerate(((-20,-58),(2,-70),(22,-60))):c.drawLine(dx*.5,-34,dx+4*math.sin(t*6+k),dy-10,pt(INK,10))
    op=mouth if isinstance(mouth,(int,float)) else 0
    poly(c,[(26,2),(60,6+op*40),(88,18+op*34),(40,26+op*26)],0xd99a2b,7)
    poly(c,[(22,-18),(70,-16,104,8),(60,16),(24,14)],0xf2b33d,7)
    c.drawOval(skia.Rect.MakeLTRB(-44,-42,46,36),pt(0x8fb3c9));c.drawOval(skia.Rect.MakeLTRB(-44,-42,46,36),pt(INK,8))
    c.drawOval(skia.Rect.MakeLTRB(-10,-30,32,16),pt(0xffffff));c.drawOval(skia.Rect.MakeLTRB(-10,-30,32,16),pt(INK,6));c.drawCircle(13+look[0]*8,-6+look[1]*8,10,pt(INK));c.drawCircle(10+look[0]*8,-10+look[1]*8,3.5,pt(0xffffff))
    if eye=='smug':
        c.save();c.clipRect(skia.Rect.MakeLTRB(-16,-36,38,-11));c.drawOval(skia.Rect.MakeLTRB(-10,-30,32,16),pt(0x8fb3c9));c.restore();c.drawLine(-12,-11,34,-11,pt(INK,7))
    if brow:c.drawLine(-12,-40+brow*-6,32,-32+brow*14-6,pt(INK,8))
    c.restore();c.restore()
def wheat(c,x,y,s,t):
    c.save();c.translate(x,y);c.scale(s,s);c.rotate(4*math.sin(t*2+x))
    c.drawLine(0,0,0,-95,pt(INK,11));c.drawLine(0,0,0,-95,pt(0xd9a52e,5))
    for i in range(4):
        for k in(-1,1):
            c.save();c.translate(k*9,-62-i*16);c.rotate(k*32);c.drawOval(skia.Rect.MakeLTRB(-7,-14,7,12),pt(0xffcf4a));c.drawOval(skia.Rect.MakeLTRB(-7,-14,7,12),pt(INK,4));c.restore()
    c.restore()
def soldier(c,x,y,s,t,ph=0):
    c.save();c.translate(x,y+4*math.sin(t*5+ph));c.scale(s,s);poly(c,[(-52,0),(-60,-92,0,-96),(60,-92,52,0)],0x8b8a52,8);c.drawLine(-50,-34,50,-34,pt(INK,9));c.drawCircle(0,-128,48,pt(SK));c.drawCircle(0,-128,48,pt(INK,8));face(c,3,-132,13,t,'open','small',.2,(.8,0),seed=ph+1);bushhat(c,0,-166,.5,-4);c.restore()
def gun(c,x,y,s,kick=0):
    c.save();c.translate(x-kick,y);c.scale(s,s)
    for a in(-46,46):c.drawLine(0,-50,a,0,pt(INK,13))
    c.drawLine(-70,-58,96,-58,pt(INK,32));c.drawLine(-66,-58,92,-58,pt(0x66707c,18));c.drawOval(skia.Rect.MakeLTRB(-32,-98,34,-66),pt(0x4a525c));c.drawOval(skia.Rect.MakeLTRB(-32,-98,34,-66),pt(INK,7));c.restore()
def truck(c,x,y,s,t,drive=True):
    b=abs(math.sin(t*17))*16;c.save();c.translate(x,y-b);c.scale(s,s);c.rotate(3.2*math.sin(t*13))
    poly(c,[(-250,-60),(-250,-190),(60,-190),(60,-60)],0x7f8a4b,9);poly(c,[(60,-60),(60,-250),(165,-250),(200,-160),(275,-150),(285,-60)],0x93a058,9);poly(c,[(84,-165),(84,-226),(154,-226),(178,-165)],0xc8ecf5,7)
    c.drawLine(-245,-125,55,-125,pt(INK,6));c.drawCircle(262,-110,14,pt(0xfff0a8));c.drawCircle(262,-110,14,pt(INK,6))
    for X in(-165,190):
        c.save();c.translate(X,-46+b*.6);c.rotate(t*420);c.drawCircle(0,0,54,pt(0x3b3b46));c.drawCircle(0,0,54,pt(INK,9));c.drawCircle(0,0,22,pt(0xcfd3da))
        for k in range(4):c.rotate(90);c.drawLine(0,10,0,24,pt(INK,6))
        c.restore()
    c.restore()
def land(c,t,v=0,sky=(0x6fc8ef,0xfbeacb),gr=0xdf9a55,gd=0xc27a3c,hz=1010,sun=True):
    paint(c,*sky,hz)
    if sun:c.drawCircle(850,330,88,pt(0xffe27a))
    for i in range(3):
        X=(i*480-t*(18+v*.05))%1560-240;Y=300+i*120
        for a,b,r in((0,0,52),(56,-22,62),(118,4,48)):c.drawCircle(X+a,Y+b,r,pt(0xffffff,None,235))
    for X,wd,h in((190,330,120),(820,420,90)):poly(c,[(X-wd,hz+8),(X-wd*.6,hz-h),(X+wd*.55,hz-h),(X+wd,hz+8)],0xcf7a4a,0)
    c.drawRect(skia.Rect.MakeLTRB(-200,hz,1300,2100),pt(gr));r=random.Random(7)
    for i in range(46):
        d=r.random();Y=hz+24+d*850;X=(r.uniform(0,1500)-t*v*(.35+.9*d))%1500-200;L=26+46*d;c.drawLine(X,Y,X+L,Y,pt(gd,6+6*d,170))
        if i%6==0:
            for k in(-1,0,1):c.drawLine(X,Y,X+k*16,Y-30-12*d,pt(0x7d8a3c,6+3*d))
def dust(c,x,y,t,n=6,s=1,d=-1):
    for i in range(n):
        q=(t*1.9+i/n)%1;c.drawCircle(x+d*q*190*s,y-34*q*s+8*math.sin(i*9),(16+38*q)*s,pt(0xf6dcae,None,int(220*(1-q))))
def score(c,t,t0):
    k=pop((t-t0)/.32)
    if k<=0:return
    c.save();c.translate(540,390);c.scale(k,k);c.rotate(-2+math.sin(t*2));R=skia.Rect.MakeLTRB(-330,-120,330,110);c.drawRoundRect(R.makeOffset(8,13),34,34,pt(0x12304a,None,90));c.drawRoundRect(R,34,34,pt(0x24324f));c.drawRoundRect(R,34,34,pt(INK,10))
    text(c,'BIRDS',-165,-42,62,0xffffff,0);text(c,'HIM',165,-42,62,0xffffff,0);text(c,'1',-165,82,118,0xffd34d,0);text(c,'0',165,82,118,0xff8a7a,0);c.drawLine(0,-94,0,86,pt(0x6f80a5,6));c.restore()
def scene(c,t):
    if t<S[1]-.06:      # he lost
        land(c,t);z=1.03+.05*ease(t/2);c.translate(540,1000);c.scale(z,z);c.translate(-540,-1000)
        for i in range(5):emu(c,70+i*78,1085+(i%2)*16,.62,t,i*1.7,0,'open',0,look=(.9,.1))
        aus(c,672,1090+5*math.sin(t*4),14.5,t+1,'open','sad',-.7,(-.9,-.25),tear=t>.45,rot=5,fu=2.5)
        # white flag
        c.save();c.translate(915,1190);c.rotate(-5+5*math.sin(t*5));c.drawLine(0,40,0,-300,pt(INK,20));c.drawLine(0,40,0,-300,pt(0xb5713a,10));a=14*math.sin(t*8);poly(c,[(4,-300),(50,-318+a,104,-290-a),(104,-196-a),(50,-224+a,4,-196)],0xffffff,8);c.restore()
        emu(c,265,1330,1.12,t,0,0,'smug',0,look=(.7,.1));score(c,t,wt(0,'lost')-.05)
    elif t<S[3]-.06:    # map
        u=t-S[1];sea(c,t);t1=wt(1,'twenty');sh=(8*math.sin(t*60) if t1<t<S[2] else 0);z=24.5+1.2*ease(u/5);cy=930;c.save();c.translate(540+sh,cy);c.scale(z,z);c.translate(-CX,-CY);c.drawPath(PA,pt(0x8fe0dd,46/z,150));c.restore()
        shock=t>S[2]-.05;k=pop((u+.05)/.35);aus(c,540+sh,cy+4*math.sin(t*4),z*max(.01,k),t,'open',talk(2,t,.5) if shock else ('small' if t>t1 else 'smile'),-.9 if shock else 0,(-.9,.5) if t>t1 else (0,0),fu=2.25)
        XY=lambda lo,la:(540+sh+(lo*K-CX)*z,cy+(-la-CY)*z)
        for i,(lo,la) in enumerate(((116.6,-30.0),(118.3,-31.6),(119.9,-30.4),(117.3,-33.2),(121.0,-32.3))):
            X,Y=XY(lo,la);k2=pop((u-.5-i*.06)/.25);
            if k2>0:
                gone=ease((t-wt(1,'marched')-.5-i*.16)/.3)
                if gone<1:wheat(c,X,Y+22,.95*k2*(1-gone*.75),t)
        r=random.Random(5)
        for i in range(34):
            q=ease((t-t1-r.uniform(0,1.3))/2.1);lo0,la0=r.uniform(119.5,127),r.uniform(-24,-18.5);lo1,la1=r.uniform(115.5,123.5),r.uniform(-33.0,-27.5)
            if t<t1+.0:continue
            a=min(1,(t-t1)*4);X,Y=XY(lo0+(lo1-lo0)*q,la0+(la1-la0)*q);emu(c,X,Y,.2*a,t,i,1 if q<.99 else 0,'open',0,True,brow=0)
        tag(c,'1932',wt(1,'1932')-.1,t,540,330)
        if t>t1+.1:
            k=pop((t-t1-.1)/.3);c.save();c.translate(700,1270);c.scale(k,k);text(c,'20,000',0,0,104,0xffffff,20);c.restore()
    elif t<S[4]-.06:    # soldiers
        u=t-S[3];land(c,t);z=1+.06*ease(u/2);c.translate(540,1000);c.scale(z,z);c.translate(-540,-1000)
        aus(c,330,950+5*math.sin(t*4),12.5,t,'open','smile',.9,(.8,.1),fu=2.5);bushhat(c,330,762+5*math.sin(t*4),1.75,-5)
        g=wt(3,'machine');
        for i,x in enumerate((180,470)):
            e=pop((u-.1-i*.15)/.3)
            if e>0:soldier(c,x-60*(1-e),1290,1.15*e,t,i)
        for i,x in enumerate((300,610)):
            e=pop((t-g+.05-i*.12)/.3)
            if e>0:gun(c,x,1300,1.1*e)
        for i in range(4):emu(c,800+i*85,1075+(i%2)*40,.5,t,i*2,0,'open',0,True,look=(.7,.2),brow=0)
    elif t<S[6]-.06:    # chase
        u=t-S[4];tr=wt(4,'Even');bye=t>S[5]-.08;v=900;land(c,t,v)
        if t<tr-.1:
            for i in range(9):
                x=-250+u*620+i*165-(i%3)*60;y=1090+(i%3)*90;dust(c,x-60,y,t+i*.2,4,.8);emu(c,x-120+30*math.sin(t*3+i),y,.72+.09*(i%3),t,i*1.3,1,'open',0,brow=0,look=(.8,0))
        else:
            q=t-tr+.1;X=-260+500*ease(q/.8)+10*ease((q-1.4)/1.6);zz=ease((t-S[5]+.15)/.25)*.16;c.save();c.translate(800,960);c.scale(1+zz,1+zz);c.translate(-800+240*zz,-960+60*zz)
            for i in range(3):x=880+i*120;dust(c,x-70,1060,t+i*.3,4,.7);emu(c,x+20*math.sin(t*3+i),1060,.6,t,i,1,'open',0,brow=0)
            dust(c,X-260,1290,t,8,1.25);tx,ty=X,1270;aus(c,tx-95,ty-330-abs(math.sin(t*17))*14,8.6,t,'open',.5,-.7,(.9,.1),rot=6*math.sin(t*13),fu=2.6);bushhat(c,tx-95,ty-462-abs(math.sin(t*17))*22,1.2,-5+6*math.sin(t*13));truck(c,tx,ty,1.02,t)
            ex=740+25*math.sin(t*4);dust(c,ex-70,1240,t,6,1);emu(c,ex,1240,1.0,t,0,1,'smug',talk(5,t,0) if bye else 0,look=(-.9,0),brow=.5);c.restore()
    elif t<S[8]-.06:    # home
        u=t-S[6];land(c,t,0,(0x4a3a7c,0xffb07a),0xb56a4a,0x96523a,1010,False);c.drawCircle(540,880,130,pt(0xffdf8a));c.drawRect(skia.Rect.MakeLTRB(-200,1010,1300,1040),pt(0xb56a4a));cl=ease((t-S[7]+.15)/.3)
        for i in range(6):emu(c,130+i*165,1030,.3,t,i*2,0,'open',.3*max(0,math.sin(t*9+i)),i>2,brow=0)
        c.save();c.translate(540,1120);c.scale(1+.35*cl,1+.35*cl);c.translate(-540,-1120);x=420+70*ease(u/2.2);hp=abs(math.sin(t*6))*12*(1-cl)
        aus(c,x,1130-hp,15.5,t,'open',talk(7,t,'sad') if t>S[7]-.05 else 'sad',-.5,(.0,.75) if cl<.5 else (.95,-.1),rot=-4+2*math.sin(t*3),fu=2.45);bushhat(c,x-6,905-hp,2.0,-12);c.restore()
        # empty cartridge boxes: a torn flag
        c.save();c.translate(880,1330);c.rotate(14);poly(c,[(-80,0),(-80,-86),(80,-86),(80,0)],0xa9773f,8);text(c,'0 WINS',0,-26,40,0xfff4d8,8,INK);c.restore()
    else:               # coat of arms
        u=t-S[8];paint(c,0x5b2a45,0x2a1838);c.save();c.translate(540,820)
        for i in range(16):
            c.save();c.rotate(i*22.5+t*9);p=skia.Path();p.moveTo(0,0);p.lineTo(-120,-1500);p.lineTo(120,-1500);p.close();c.drawPath(p,pt(0xffc95a,None,30));c.restore()
        c.restore();k=pop((u+.08)/.4);tk=t>S[9]-.1;zz=1+.05*ease(u/3);c.save();c.translate(540,860);c.scale(k*zz,k*zz)
        # an own, simple shield (not the real drawing)
        poly(c,[(-170,-240),(170,-240),(170,20),(160,170,0,250),(-160,170,-170,20)],0xf3c65a,12);poly(c,[(-130,-202),(130,-202),(130,14),(120,136,0,200),(-120,136,-130,14)],0x2f6fb0,8);c.save();c.translate(0,-20);c.scale(4.6,4.6);c.translate(-CX,-CY);c.drawPath(PA,pt(0xf3c65a));c.drawPath(PA,pt(INK,7/4.6));c.restore()
        poly(c,[(-420,290),(0,350),(420,290),(420,350),(0,412),(-420,350)],0xf3c65a,9)
        # kangaroo, left, sleepy and grey-brown
        c.save();c.translate(-300,290);poly(c,[(-60,-10),(-170,-30,-190,-130),(-130,-70,-90,-110),(-110,-250,-20,-300),(30,-330,30,-270),(70,-200,60,-110),(74,-50,50,-10)],0xb98a5e,9);poly(c,[(-10,-290),(-26,-370,10,-392),(6,-430,30,-440),(40,-410,40,-392),(64,-400,62,-430),(84,-400,70,-370),(120,-350,112,-326),(70,-316,40,-290)],0xb98a5e,9);c.drawCircle(58,-360,7,pt(INK));c.drawLine(40,-200,110,-214,pt(INK,26));c.drawLine(40,-200,110,-214,pt(0xb98a5e,13));c.drawLine(10,-8,86,-8,pt(INK,28));c.drawLine(10,-8,86,-8,pt(0xb98a5e,15));c.restore()
        h=abs(math.sin(t*9))*18 if tk and t<END[9]+.2 else 0;emu(c,315,300-h,1.02,t,0,0,'open' if tk else 'smug',talk(9,t,.25) if tk else 0,True,look=(.6,.1) if not tk else (.1,.2),brow=.2)
        c.restore();e=ease((t-S[9]+.25)/.3)
        if e>0:aus(c,850,1790-420*e,10,t,'open','sad' if t>END[9] else .7,-.8,(-.2,-.95),fu=2.6)
cues=[]
for i in(1,3,4,6,8):cues.append([S[i]-.24,'whoosh',.05])
cues+=[[wt(0,'lost')-.05,'sting',.07],[S[1]+.02,'pop',.14],[wt(1,'1932')-.1,'pop',.12],[wt(1,'twenty')+.1,'pop',.12],[S[2]-.04,'buzz',.05],[S[3]+.1,'pop',.1],[wt(3,'machine'),'clack',.16],[S[5]-.12,'whoosh',.05],[END[5]+.02,'honk',.05],[END[5]+.19,'honk',.05],[S[8]-.05,'fanfare',.05],[S[9]-.1,'boing',.09],[END[9]+.15,'chime',.06]]
cues+=[[wt(1,'twenty')+k*.11,'step',.09] for k in range(int((S[2]-wt(1,'twenty'))/.11))]+[[S[4]+k*.1,'step',.1] for k in range(int((S[6]-S[4]-.1)/.1))]+[[wt(4,'Even'),'motor',.045]]
tunes=[[0,S[1]-.1,'sad'],[S[1]-.06,S[3]-.1,'fun'],[S[3]-.06,S[4]-.1,'march'],[S[4]-.06,S[6]-.15,'chase'],[S[6]-.06,S[8]-.15,'sad'],[S[8]-.06,TEND-.5,'fun']]
run(scene,cues,tunes,[.35,1.5,S[1]+.9,S[1]+3.3,S[2]+.35,wt(3,'machine')+.4,S[4]+.9,wt(4,'Even')+1.1,S[5]+.3,S[6]+1.3,S[7]+.6,S[8]+1.2,S[9]+.25,TEND-.3])
