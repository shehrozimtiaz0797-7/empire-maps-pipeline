import json,sys;from voice import plan
# python3 fake.py story.json plan.json : guessed word times, only for looking at stills
st=json.load(open(sys.argv[1]));W=[]
for l in st['lines']:
    t=.06;w=[]
    for q in l['t'].split():d=.10+.045*len(q);w.append([round(t,3),round(d,3),q.strip('.,?!')]);t+=d+.02+(.25 if q[-1] in '.?!,' else 0)
    W.append(w)
p=plan(st,W);json.dump(p,open(sys.argv[2],'w'));print('seconds',p['total'],'shots',[round(b-a,1) for a,b in p['shots']])
