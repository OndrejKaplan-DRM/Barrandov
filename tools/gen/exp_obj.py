# Export předmětů: stromy, keře, auta, lampy, šachty, vpusti, lavičky, koše, zdi, ploty, stožáry trolejí, zastávky, semafory
import pickle,json,math,os,numpy as np,collections
import geo,tram,osmras
from hero import *
from shapely.geometry import LineString,Point
from shapely.strtree import STRtree
from shapely import contains_xy
from scipy.spatial import cKDTree
OUT="/home/claude/barrandov/web/data/"; N,W=tram.N,tram.W; HB=HERO.buffer(20)
T=np.load(geo.D+"trees.npy"); B=np.load(geo.D+"bushes.npy"); C=np.load(geo.D+"cars.npy"); rng=np.random.default_rng(7)
def u8(v): return np.clip(np.round(v),0,255).astype(np.uint8)
def srgb(l): l=np.clip(l,0,1); return np.where(l<=.0031308,l*12.92,1.055*l**(1/2.4)-.055)
# strom: x,n (dm ×10 int16), výška dm u8.., poloměr dm, druh, odstín
k=T[:,2]>2.3; T=T[k]; lum=T[:,5:8]@np.array([.2126,.7152,.0722]); q=np.argsort(np.argsort(lum))/len(lum)
a=np.zeros(len(T),dtype=[("x","<i2"),("n","<i2"),("h","u1"),("r","u1"),("k","u1"),("t","u1")]); a["x"]=np.round(T[:,0]*10);a["n"]=np.round(T[:,1]*10);a["h"]=u8(T[:,2]*8);a["r"]=u8(T[:,3]*20);a["k"]=T[:,4];a["t"]=u8(q*255); a=a[np.lexsort((a["x"]//1280,a["n"]//1280))]; a.tofile(OUT+"stromy.bin")
k=(B[:,2]>.8)|(rng.random(len(B))<.4); B=B[k]; b=np.zeros(len(B),dtype=[("x","<i2"),("n","<i2"),("h","u1"),("t","u1")]); b["x"]=np.round(B[:,0]*10);b["n"]=np.round(B[:,1]*10);b["h"]=u8(B[:,2]*100);b["t"]=rng.integers(0,256,len(B)); b.tofile(OUT+"kere.bin")
c=np.zeros(len(C),dtype=[("x","<i2"),("n","<i2"),("a","u1"),("L","u1"),("h","u1"),("r","u1"),("g","u1"),("b","u1")]); c["x"]=np.round(C[:,0]*10);c["n"]=np.round(C[:,1]*10);c["a"]=np.round((C[:,2]%(2*math.pi))/(2*math.pi)*255);c["L"]=u8(C[:,3]*20);c["h"]=u8(C[:,5]*50); s=srgb(np.clip(C[:,6:9]*1.15,0,1)); c["r"],c["g"],c["b"]=u8(s[:,0]*255),u8(s[:,1]*255),u8(s[:,2]*255); c.tofile(OUT+"auta.bin"); print("stromů",len(a),"keřů",len(b),"aut",len(c))
P=pickle.load(open(geo.D+"ipr_body.pkl","rb"))["sym"]; sy=collections.defaultdict(list)
for t,x,y in P: sy[t].append((x-O[0],y-O[1]))
inn=lambda L: [p for p in L if HB.contains(Point(*p))]
roads=[];cls=[]
for i,w in W.items():
    h=w[1].get("highway")
    if h in osmras.ROAD:
        p=geo.pts(N,w)
        if len(p)>1: roads.append(LineString(p)); cls.append((h,osmras.width(w[1])))
ST=STRtree(roads); foot=[LineString(geo.pts(N,w)) for w in W.values() if w[1].get("highway") in("footway","path","pedestrian","steps") and len(geo.pts(N,w))>1]; SF=STRtree(foot)
L=inn(sy["silnoproud - svítidlo na stožáru - povrch. znak"]); K=[]
for p in L:
    if all(math.dist(p,q)>2.5 for q in K[-400:]): K.append(p)
tr=cKDTree(np.array(K)); 
for n in N.values():
    if n[2].get("highway")=="street_lamp" and HB.contains(Point(n[0],n[1])) and tr.query((n[0],n[1]))[0]>9: K.append((n[0],n[1]))
lamps=[]
for p in K:
    q=Point(*p); r=ST.nearest(q); d=roads[r].distance(q); h,wd=cls[r]; e=roads[r].interpolate(roads[r].project(q)); an=math.atan2(e.y-p[1],e.x-p[0]); f=foot[SF.nearest(q)]; df=f.distance(q)
    if h in("primary","trunk","primary_link","secondary") and d<16: t=(3,10.5)
    elif h in("tertiary","tertiary_link") and d<12: t=(2,9.5)
    elif d<8.5: t=(1,7.5)
    else: t=(0,4.6); g=f.interpolate(f.project(q)); an=math.atan2(g.y-p[1],g.x-p[0])
    lamps.append([round(p[0],1),round(p[1],1),round(an,2),t[0]])
print("lamp",len(lamps),collections.Counter(l[3] for l in lamps))
R=lambda L:[[round(p[0],1),round(p[1],1)] for p in L]
def nod(f): return [(n[0],n[1],n[2]) for n in N.values() if HB.contains(Point(n[0],n[1])) and f(n[2])]
def ang(x,n,default=None):
    q=Point(x,n); r=foot[SF.nearest(q)]; e=r.interpolate(r.project(q)); return round(math.atan2(e.y-n,e.x-x),2)
bench=[[round(x,1),round(n,1),(round(math.radians(90-float(t["direction"])),2) if t.get("direction","").replace(".","").isdigit() else ang(x,n))] for x,n,t in nod(lambda t:t.get("amenity")=="bench")]
def lines(f,tagsel):
    o=[]
    for w in W.values():
        if f(w[1]):
            p=geo.pts(N,w)
            if len(p)>1 and contains_xy(HB,p[:,0],p[:,1]).any(): o.append(tagsel(w[1])+[[[round(float(a),1),round(float(b),1)] for a,b in p]])
    return o
fl=lambda v,d:(lambda s:float(s) if s.replace(".","",1).isdigit() else d)(str(v).split()[0].replace(",",".")) if v else d
walls=lines(lambda t:t.get("barrier") in("wall","retaining_wall"),lambda t:[0 if t["barrier"]=="wall" else 1,fl(t.get("height"),1.6 if t["barrier"]=="wall" else 1.2)])
fences=lines(lambda t:t.get("barrier")=="fence",lambda t:[2,fl(t.get("height"),1.7)]); hedges=lines(lambda t:t.get("barrier")=="hedge",lambda t:[3,fl(t.get("height"),1.4)]); rails=lines(lambda t:t.get("barrier") in("handrail","guard_rail"),lambda t:[4,.95 if t["barrier"]=="handrail" else .75])
D=pickle.load(open(geo.D+"ipr_dalsi.pkl","rb")); noise=[]
for f in D["HM_CUR_HM_HLUKOCHR_BARIERY_L"]:
    for p in f["geometry"]["paths"]:
        q=np.array(p)[:,:2]-np.array(O); 
        if contains_xy(HERO.buffer(900),q[:,0],q[:,1]).any() and (q[:,0]<2100).any() and q[:,1].min()>-1300: noise.append([5,round(f["attributes"]["vyska"] or 2,1),[[round(float(a),1),round(float(b),1)] for a,b in q],f["attributes"]["popis"].strip()])
print("lavičky",len(bench),"zdi",len(walls),"ploty",len(fences),"ploty živé",len(hedges),"protihlukové",len(noise),[ (n[1],n[3][:28],len(n[2])) for n in noise][:16])
mast=[[round(n[0],1),round(n[1],1)] for n in N.values() if n[2].get("power")=="catenary_mast" and -2300<n[0]<2350 and -1400<n[1]<1500]
plat=lines(lambda t:t.get("railway")=="platform" or t.get("public_transport")=="platform",lambda t:[t.get("name",""),t.get("local_ref",t.get("ref","")),1 if t.get("tram")=="yes" or t.get("railway")=="platform" else 0])
sh=[[round(float(geo.pts(N,w)[:,0].mean()),1),round(float(geo.pts(N,w)[:,1].mean()),1)] for w in W.values() if w[1].get("amenity")=="shelter" and HB.contains(Point(*geo.pts(N,w).mean(0)))]
O_={"lampy":lamps,"sachty":R(inn(sy["kanalizace - kanalizační šachta - povrch. znak"])),"vpusti":R(inn(sy["kanalizace - vpusť - povrch. znak"])),"hydranty":R(inn(sy["vodovod - hydrant podzemní - povrch. znak"])),"skrine":R(inn(sy["silnoproud - rozděl. skříň - povrch. znak"])),"lavicky":bench,"kose":R(nod(lambda t:t.get("amenity")=="waste_basket")),"trideny":R(nod(lambda t:t.get("amenity")=="recycling")),"prechody":[[round(x,1),round(n,1),1 if t.get("crossing")=="traffic_signals" else 0] for x,n,t in nod(lambda t:t.get("highway")=="crossing")],"semafory":R(nod(lambda t:t.get("highway")=="traffic_signals")),"zdi":walls+fences+hedges+rails,"hluk":noise,"stozary":mast,"nastupiste":plat,"pristresky":sh+R(nod(lambda t:t.get("amenity")=="shelter")),"busstop":[[round(x,1),round(n,1),t.get("name",""),t.get("shelter","")] for x,n,t in nod(lambda t:t.get("highway")=="bus_stop")],"hriste":[[round(float(a),1) for a in geo.pts(N,w).mean(0)] for w in W.values() if w[1].get("leisure")=="playground" and HB.contains(Point(*geo.pts(N,w).mean(0)))],
"vchody":[[round(f["geometry"]["x"]-O[0],1),round(f["geometry"]["y"]-O[1],1)] for f in D["URK_CUR_URK_SS_VSTUPY_B"] if HB.contains(Point(f["geometry"]["x"]-O[0],f["geometry"]["y"]-O[1]))]}
# popisky ulic: nejdelší souvislý úsek každé ulice
lab={}
for w in W.values():
    t=w[1]
    if t.get("highway") and t.get("name"):
        p=geo.pts(N,w)
        if len(p)>1 and HB.contains(Point(*p.mean(0))):
            g=LineString(p)
            if t["name"] not in lab or g.length>lab[t["name"]][0]: m=g.interpolate(.5,normalized=True); lab[t["name"]]=(g.length,round(m.x,1),round(m.y,1))
O_["ulice"]=[[k,v[1],v[2],round(v[0])] for k,v in sorted(lab.items())]
json.dump(O_,open(OUT+"objekty.json","w"),ensure_ascii=False,separators=(",",":")); print({k:len(v) for k,v in O_.items()},os.path.getsize(OUT+"objekty.json")//1024,"kB")
