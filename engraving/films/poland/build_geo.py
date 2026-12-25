"""Shapes + timeline of the hand-made Poland film. Run in this folder: CACHE=<folder with world_*.geojson> python build_geo.py (needs v.json, the recorded voice)."""
import os
CACHE=os.environ.get("CACHE",".")
import json,math
from shapely.geometry import shape,box,Polygon,LineString,MultiPolygon,Point
from shapely.ops import unary_union,split
import shapely,pyproj
P=pyproj.Transformer.from_crs(4326,'+proj=laea +lat_0=52 +lon_0=24',always_xy=True)
def pj(g): return shapely.transform(g,lambda x,y:P.transform(x,y),interleaved=False)
B=box(2,40,46,66)
def load(y):
    r={}
    for f in json.load(open(f'{CACHE}/world_{y}.geojson'))['features']:
        if f.get('geometry'):
            g=shape(f['geometry']).buffer(0).intersection(B)
            if not g.is_empty: r.setdefault(f['properties'].get('NAME'),[]).append(shapely.segmentize(g,.1))
    return {k:pj(unary_union(v)).buffer(0) for k,v in r.items()}
w0,w83,w00,w20=load(1700),load(1783),load(1800),load(1920)
land=unary_union(list(w83.values())+list(w20.values())+list(w0.values())).buffer(4000).buffer(-4000)
P0=w0['Polish–Lithuanian Commonwealth']; P83=w83['Poland'].intersection(P0)
A,R,Pr=w83['Austrian Empire'],w83['Russian Empire'],w83['Prussia']
def poly(c): return pj(shapely.segmentize(Polygon(c),.1))
def area(g): return round(g.area/1e9)
first=P0.difference(P83)
def near(parts):
    o={'A':[],'R':[],'P':[]}
    for q in (parts.geoms if hasattr(parts,'geoms') else [parts]):
        if q.area<1: continue
        d={k:q.intersection(g).area for k,g in (('A',A),('R',R),('P',Pr))}
        if max(d.values())>.3*q.area and sum(v>.1*q.area for v in d.values())>1:
            rest=q
            for k,g in (('A',A),('R',R),('P',Pr)): o[k].append(rest.intersection(g)); rest=rest.difference(g)
            if rest.area>1:o['R'].append(rest)
        else: o[max(d,key=d.get)].append(q)
    return {k:unary_union(v) for k,v in o.items()}
p1=near(first)
print('P0',area(P0),'P83',area(P83),'1st',{k:area(v) for k,v in p1.items()},'real A83 R92 P36')
east=poly([(27.45,57.5),(27.45,55.79),(26.9,54.5),(26.6,53.2),(26.1,52.1),(26.0,51),(26.1,50.3),(26.2,49.4),(26.3,48.4),(26.3,46),(45,46),(45,57.5)])
west=poly([(19.1,50.2),(19.1,50.8),(19.7,51.3),(20.25,51.77),(20.2,52.3),(20.15,52.75),(20.17,53.23),(20.2,55),(12,55),(12,50.2)])
R2=P83.intersection(east); Pr2=P83.intersection(west); rest=P83.difference(east).difference(west)
print('2nd R',area(R2),'P',area(Pr2),'real 250/58; rest',area(rest),'real ~215')
# 1795: Pilica -> Vistula -> Bug -> Niemen
prus=poly([(19.6,51.1),(20.2,51.45),(20.9,51.7),(21.3,51.87),(21.25,52.15),(21.6,52.5),(22.3,52.65),(23.0,52.4),(23.4,52.3),(23.6,52.9),(23.85,53.65),(24.0,54.0),(23.95,54.9),(23.3,55.05),(22.5,55.07),(21,55.2),(18,55),(18,51.1)])
aus=poly([(18,49),(18,51.1),(19.6,51.1),(20.2,51.45),(20.9,51.7),(21.3,51.87),(21.25,52.15),(21.6,52.5),(22.3,52.65),(23.0,52.4),(23.4,52.3),(23.65,52.08),(23.6,51.5),(24.0,50.8),(24.1,50.5),(24.1,49)])
P3=rest.intersection(prus);A3=rest.difference(prus).intersection(aus);R3=rest.difference(prus).difference(aus)
R3=unary_union([R3,P0.difference(unary_union([p1['A'],p1['R'],p1['P'],R2,Pr2,P3,A3,R3])).buffer(1)])
print('3rd P',area(P3),'A',area(A3),'R',area(R3),'real 55/47/120')
P20=w20['Poland']; print('1920',area(P20))
S=1080/1750e3   # frame width = 1750 km at zoom 1
def rings(g,tol=1500,mina=2e8):
    o=[]
    g=g.simplify(tol)
    for q in (g.geoms if hasattr(g,'geoms') else [g]):
        if q.geom_type!='Polygon' or q.area<mina: continue
        for r in [q.exterior]+[i for i in q.interiors if Polygon(i).area>mina]:
            o.append([[round(x*S,1),round(-y*S,1)] for x,y in r.coords])
    return o
def lines(g,tol=1500):
    o=[]; g=g.simplify(tol)
    for q in (g.geoms if hasattr(g,'geoms') else [g]):
        if q.geom_type in('LineString','LinearRing') and q.length>25000: o.append([[round(x*S,1),round(-y*S,1)] for x,y in q.coords])
    return o
fr=box(-1500e3,-1700e3,1500e3,1700e3)
land=land.intersection(fr)
sea=[]
d=0
for i in range(16):
    d+=3200*1.16**i
    sea.append(lines(land.buffer(d,quad_segs=4).boundary.intersection(fr.buffer(-1000)),700))
nb={k:v.intersection(fr) for k,v in {'R':w0['Tsardom of Muscovy'].union(R.difference(P0)),'A':A.difference(P0),'P':Pr.difference(P0)}.items()}
D=dict(land=rings(land,1200),sea=sea,P0=rings(P0),P83=rings(P83),rest=rings(rest),P20=rings(P20),
 A1=rings(p1['A']),R1=rings(p1['R']),Pr1=rings(p1['P']),R2=rings(R2),Pr2=rings(Pr2),A3=rings(A3),R3=rings(R3),Pr3=rings(P3),
 nA=rings(nb['A']),nR=rings(nb['R']),nP=rings(nb['P']),
 cities={n:[round(v*S,1) for v in (lambda q:(q[0],-q[1]))(P.transform(*c))] for n,c in {'Warsaw':(21.01,52.23),'Kraków':(19.94,50.06),'Vilnius':(25.28,54.69),'Gdańsk':(18.65,54.35),'Lwów':(24.03,49.84),'Kyiv':(30.52,50.45),'Minsk':(27.56,53.9)}.items()})

# --- hatching, cuts, bands
from shapely.affinity import rotate
from shapely.ops import linemerge
import random
random.seed(4)
def hatch(g,ang,sp,mn=6000):
    """parallel lines clipped to g, in sweep order; [x0,y0,x1,y1]"""
    if g.is_empty: return []
    r=rotate(g,-ang,origin=(0,0)); x0,y0,x1,y1=r.bounds; o=[]; y=y0+sp/2
    while y<y1:
        c=r.intersection(LineString([(x0-1,y+random.uniform(-.06,.06)*sp),(x1+1,y+random.uniform(-.06,.06)*sp)]))
        for s in (c.geoms if hasattr(c,'geoms') else [c]):
            if s.geom_type=='LineString' and s.length>mn:
                (a,b),(c1,d1)=s.coords[0],s.coords[-1]; q=rotate(LineString([(a,b),(c1,d1)]),ang,origin=(0,0)).coords
                o.append([round(v*S*(1 if i%2==0 else -1),1) for i,v in enumerate([*q[0],*q[-1]])])
        y+=sp
    return o
def band(g,w): return g.difference(g.buffer(-w))
view=box(-1050e3,-1500e3,1050e3,1500e3)
H=dict(P0a=hatch(P0,38,9000),P0b=hatch(band(P0,42e3),-40,9000),P20a=hatch(P20,38,9000),P20b=hatch(band(P20,36e3),-40,9000),
 landa=hatch(land.difference(P0).intersection(view).difference(unary_union(list(nb.values()))),12,21000,15000))
for k,a in (('R',64),('A',-22),('P',90)): H['n'+k]=hatch(nb[k].intersection(view),a,15000,12000); H['b'+k]=hatch(band(nb[k].intersection(view),30e3),a+70,11000)
for k,g,a in (('R1',p1['R'],64),('A1',p1['A'],-22),('Pr1',p1['P'],90),('R2',R2,64),('Pr2',Pr2,90),('A3',A3,-22),('R3',R3,64),('Pr3',P3,90)): H['h'+k]=hatch(g,a,9500)
def cut(g,inside):
    m=g.simplify(1500).intersection(inside.buffer(-9000)); m=linemerge(m) if m.geom_type=='MultiLineString' else m
    L=sorted((m.geoms if hasattr(m,'geoms') else [m]),key=lambda l:-l.length)
    return [[[round(x*S,1),round(-y*S,1)] for x,y in l.coords] for l in L if l.length>25e3]
C=dict(c1=cut(P83.boundary,P0),c2=cut(rest.boundary,P83),c3=cut(unary_union([A3.boundary,P3.boundary,R3.boundary]),rest))
D.update(H=H,C=C); json.dump(D,open('geo.json','w')); print({k:len(v) for k,v in H.items()},{k:len(v) for k,v in C.items()},os.path.getsize('geo.json')//1024,'KB')
# --- voice track + timeline
import base64,subprocess
V=json.load(open('v.json')); t=.1; gaps=[.35,.2,.3,.25,.25,.35,.45,.35,.45,.0]; T=[]
for i,l in enumerate(V):

    w0_=l['words'][0][1]; T.append(dict(t=round(t,3),off=round(t-w0_+.03,3),text=l['text'],words=[[w,round(a+t-w0_+.03,3),round(d,3)] for w,a,d in l['words']]))
    t=T[-1]['words'][-1][1]+T[-1]['words'][-1][2]+gaps[i]
DUR=round(t+1.5,2); json.dump(dict(lines=T,DUR=DUR),open('tl.json','w'),ensure_ascii=False)
print('DUR',DUR); [print(i,x['t'],x['text']) for i,x in enumerate(T)]
print([w for w in T[2]['words']]); print(T[7]['words'])
