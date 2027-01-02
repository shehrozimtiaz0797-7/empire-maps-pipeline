"""Duskville: voices and the time plan.  python voice.py story.json OUT"""
import sys,json,os,asyncio
V=dict(n=('en-US-BrianMultilingualNeural','+12%','+0Hz'),eli=('en-US-BrianMultilingualNeural','+6%','+6Hz'),call=('en-US-BrianMultilingualNeural','-10%','-8Hz'),mom=('en-US-AvaMultilingualNeural','-8%','+0Hz'),dad=('en-US-AndrewMultilingualNeural','-4%','-6Hz'),ruby=('en-US-EmmaMultilingualNeural','+4%','+14Hz'),man=('en-US-ChristopherNeural','-4%','-8Hz'),behind=('en-US-EmmaMultilingualNeural','-14%','+10Hz'),far=('en-US-ChristopherNeural','-16%','-12Hz'))
def plan(st,W):
    t=0;S=[];words=[]
    for i,(l,w) in enumerate(zip(st['lines'],W)):
        if l.get('wait'):t+=l['wait']
        S.append(t);words+=[dict(i=i,k=k,s=l['s'],t=round(t+a,3),d=b,w=q) for k,(a,b,q) in enumerate(w)]
        n=st['lines'][i+1]['s'] if i+1<len(st['lines']) else '';end=t+w[-1][0]+w[-1][1];t=end+(.16 if n==l['s'] else .34)
    total=round(end+st.get('tail',.75),2);at=[]
    for sh in st['shots']:
        i,k=sh['at'];x=[q for q in words if q['i']==i and q['k']==k]
        if not x:raise SystemExit('shot starts at a word that does not exist: %s'%sh['at'])
        at.append(0 if (i,k)==(0,0) else max(0,x[0]['t']-.07-sh.get('lead',0)))
    assert at==sorted(at),'shots are not in order';at.append(total);fr=[round(x*24) for x in at];return dict(total=fr[-1]/24,frames=fr[-1],lines=S,words=words,shots=[[a/24,b/24] for a,b in zip(fr,fr[1:])],ranges=[[a,b-1] for a,b in zip(fr,fr[1:])])
async def say(st,out):
    import edge_tts;W=[]
    for i,l in enumerate(st['lines']):
        v,r,p=V[l['s']];r=l.get('rate',r)
        for n in range(6):
            try:
                b=b'';w=[]
                async for x in edge_tts.Communicate(l['t'],v,rate=r,pitch=p,boundary='WordBoundary').stream():
                    if x['type']=='audio':b+=x['data']
                    elif x['type']=='WordBoundary':w.append([round(x['offset']/1e7,3),round(x['duration']/1e7,3),x['text']])
                assert b and w;break
            except Exception as e:
                print('try',n,e);await asyncio.sleep(3+4*n)
        else:raise SystemExit('no voice for line %d'%i)
        open(f'{out}/l{i:02d}.mp3','wb').write(b);W.append(w)
    return W
def chunks(pl,size=64):
    J=[];cur=[];n=0
    for i,(a,b) in enumerate(pl['ranges']):
        while a<=b:
            k=min(b-a+1,size-n);cur.append([i,a,a+k-1]);a+=k;n+=k
            if n>=size-6:J.append(cur);cur=[];n=0
    if cur:J.append(cur)
    return J
if __name__=='__main__':
    st=json.load(open(sys.argv[1]));out=sys.argv[2];os.makedirs(out,exist_ok=True)
    W=asyncio.run(say(st,out));json.dump(W,open(out+'/w.json','w'));pl=plan(st,W);json.dump(pl,open(out+'/plan.json','w'));print('SECONDS',pl['total'],'FRAMES',pl['frames'],'SHOTS',len(st['shots']))
    print('LONG SHOTS',[(i,round(b-a,1)) for i,(a,b) in enumerate(pl['shots']) if b-a>3.2]);open(out+'/jobs.json','w').write(json.dumps([dict(n=i,p=' '.join('%d:%d-%d'%tuple(x) for x in c)) for i,c in enumerate(chunks(pl))]))
