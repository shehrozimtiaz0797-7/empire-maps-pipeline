"""Makes live/warv.py out of live/war.py: the standing (1080x1920) wars of 70 to 150 seconds for the Shorts feed (owner, 28 Dec 2026). Used by war-vert.yml: python live/make_warv.py
Every change below must be found exactly once in war.py, else it stops."""
import os
D=os.path.dirname(os.path.abspath(__file__));s=open(D+'/war.py',encoding='utf8').read()
def R(a,b):
    global s
    assert s.count(a)==1,(s.count(a),a)
    s=s.replace(a,b)
R("MW,MH=1500,1080;GW,GH=750,540;LON0,LON1=-13.,76.;","MW,MH=1080,1116;GW,GH=540,558;LON0,LON1=-11.,71.;")
R("CY=40.0","CY=41.0")
R("*s.speed*more)","*s.speed*more*.744)")
R("W,H,FPS=1920,1080,30;PWD=W-MW","W,H,FPS=1080,1920,30;PWD=0;Y0=404")
a=s.index("        f=np.empty((H,W,3),np.uint8);f[:,:MW]=mp");b=s.index("        if t<3.4:\n")
top="""        f=np.empty((H,W,3),np.uint8);f[:]=BGV;f[Y0:Y0+MH]=mp;f[Y0-5:Y0]=(255,214,84);f[Y0+MH:Y0+MH+5]=(255,214,84);full=f;n=sum(m.alive)
        put(f,LEFTS[n],34,170,1.12,1,True)
        if s.win is None:
            tm=f'{int(t)//60}:{int(t)%60:02d}';x=W-150
            for ch in tm:d_=DIG[ch];w_=(d_.shape[1]-24);put(f,d_,x+w_/2,170,1.25);x+=w_*1.25+2
        key_=(sum(m.alive),m.t//40)
        if getattr(s,'okey',None)!=key_:s.okey=key_;s.order=sorted(range(12),key=lambda i:(-m.c[i+1] if m.alive[i] else 1e9-[k for k,(_,j) in enumerate(m.fall) if j==i][0]))
        order=s.order
        for r_,i in enumerate(order):s.rowy[i]+=(r_-s.rowy[i])*.16
        sg=m.surge[-1] if getattr(m,'surge',[]) else None
        for r_,i in list(enumerate(order))[::-1]:      # two rows of six: the biggest empire first
            if not hasattr(s,'cxy'):s.cxy={}
            to=np.array([24+(r_%6)*173.,212+(r_//6)*92.]);p=s.cxy.get(i,to);p=p+(to-p)*.16;s.cxy[i]=p;x,y=p;al=m.alive[i]
            rr(f,x,y,x+167,y+84,[v*.78 for v in E[i][4]] if al else (24,30,50),1,14)
            if al and sg and sg[1]==i and 0<m.t-sg[0]<75:cv2.rectangle(f,(int(x),int(y)),(int(x)+167,int(y)+84),(255,236,150),4,cv2.LINE_AA)
            put(f,SHI[i] if al else SHG[i],x+40,y+42,.44)
            if al:put(f,PB[int(round(100*m.c[i+1]/tot))],x+113,y+42,1.0 if m.c[i+1]/tot<.995 else .85)
            else:cv2.line(f,(int(x+92),int(y+28)),(int(x+130),int(y+58)),(214,62,56),6,cv2.LINE_AA);cv2.line(f,(int(x+130),int(y+28)),(int(x+92),int(y+58)),(214,62,56),6,cv2.LINE_AA)
            if order[0]==i and t>4 and al:put(f,CROWN,x+40,y+2,.26)
        pu=.5+.5*math.sin(t*4);rr(f,70-4*pu,1566-3*pu,W-70+4*pu,1660+3*pu,(255,214,84),1,22);put(f,CHAT,W/2,1613,min(1.75,(W-190)/CHAT.shape[1]));put(f,NOTE,W/2,1702,1.15)
        f=full[Y0:Y0+MH]
"""
s=s[:a]+top+s[b:]
i=s.index("        if t<3.4:\n");j=s.index("# --- commentary");o=s[i:j]
def Q(a,b):
    global o
    assert a in o,a
    o=o.replace(a,b)
Q("(i-5.5)*112,760,.62","((i%6)-2.5)*150,740+150*(i//6),.80");Q("put(f,IN1,MW/2,400,","put(f,IN1,MW/2,330,.92*");Q("put(f,IN2,MW/2,580,","put(f,IN2,MW/2,520,1.12*")
Q("1100/sp.shape[1]","820/sp.shape[1]");Q("1150/sp.shape[1]","820/sp.shape[1]")
Q("x0,x1=190,MW-190","x0,x1=118,MW-118")
Q("rr(f,max(0,30+xo),970,max(3,30+xo+wd),1046","rr(f,max(0,30+xo),900,max(3,30+xo+wd),976");Q("76+xo,1008,.50","76+xo,938,.50");Q("116+xo,1008,1,1","116+xo,938,1,1")
Q("mix(900,300,","mix(700,255,");Q("740,.72,a","750,.62,a");Q("put(f,FB,MW/2,300,","put(f,FB,MW/2,290,1.15*")
Q("1300/sp.shape[1]","960/sp.shape[1]");Q("-10<yy_<H","-10<yy_<MH")
Q("if u<.3:f=cv2.addWeighted(f,1,np.full_like(f,255),.6*(1-u/.3),0)\n        return f","if u<.3:f[:]=cv2.addWeighted(f,1,np.full_like(f,255),.6*(1-u/.3),0)\n        return full")
s=s[:i]+o+s[j:]
R("class Film:","BGV=np.linspace([20,28,50],[9,13,26],H)[:,None].astype(np.uint8)\nclass Film:")
R("'1920x1080'","'1080x1920'")
R("rng(seed).integers(5000,5900))","rng(seed).integers(1900,2500))")
R("            if not m.alive[want]:break\n        if sum","            if not m.alive[want] or (m.fall and m.fall[0][0]<165):break\n        if sum")
R("m.t<t2+30*130:m.step()","m.t<t2+30*60:m.step()")
R("(d>14 or m.kind=='plain' and d>9) and m.t<30*330","(d>11 or m.kind=='plain' and d>8) and 30*66<m.t<30*150")
R("for q in range(40):","for q in range(60):")
R("crf='24'","crf='22'")
open(D+'/warv.py','w',encoding='utf8').write(s);print('warv.py',len(s))
