# Sítě: tramvaje (cesty, smyčky, jízdní řád), silnice, chodníky, autobusy; výškové profily
import pickle,math,json,heapq,collections,numpy as np,datetime as dt,csv,re
import geo,tram,osmras
from hero import *
from shapely.geometry import LineString,Point,box
from shapely import contains_xy
from scipy.ndimage import gaussian_filter1d as gf, median_filter
OUT="/home/claude/barrandov/web/data/"
N,W=tram.N,tram.W; S,reg,routes,trips,st=tram.S,tram.reg,tram.routes,tram.trips,tram.st
T1=np.load(geo.D+"hero_dtm1.npy"); import cv2
def ground(x,n):
    z=tram.dm(x,n); r=np.float32((geo.HN1-np.asarray(n))-.5).reshape(-1,1); c=np.float32((np.asarray(x)-geo.HX0)-.5).reshape(-1,1); h=cv2.remap(cv2.GaussianBlur(T1,(0,0),.6),c,r,cv2.INTER_LINEAR,borderValue=float("nan")).reshape(-1); return np.where(np.isfinite(h),h,z)
def profile(x,n,br,tu,sm=4.):
    z=ground(x,n).astype(float); d=np.array([tram.dsm(p,.75) for p in zip(x,n)]); z=np.where(br,np.where(np.isfinite(d),d,z),z)
    if br.any(): b=median_filter(z,9); z=np.where(br,b,z)
    if tu.any():
        good=~tu; k=np.arange(len(z)); z=np.interp(k,k[good],z[good]) if good.any() else z
    return gf(z,sm,mode="nearest")
R1=lambda a,k=2:[round(float(v),k) for v in a]
# ---------------- tramvaje
pats={"A":["Slivenec","Holyně","Náměstí Olgy Scheinpflugové","Sídliště Barrandov","Poliklinika Barrandov","Chaplinovo náměstí","K Barrandovu","Geologická","Hlubočepy","Zlíchov"]}
def find(first,last,nn):
    c=collections.Counter()
    for k,v in st.items():
        r=routes.get(trips[k]["route_id"]); 
        if r and r["route_type"]=="0" and len(v)==nn and S[v[0][1]][0]==first and S[v[-1][1]][0]==last: c[tuple(q[1] for q in v)]+=1
    return c.most_common(1)[0][0]
P={"A":find("Slivenec","Zlíchov",10),"B":find("Zlíchov","Slivenec",10),"C":find("Sídliště Barrandov","Zlíchov",7),"D":find("Zlíchov","Sídliště Barrandov",7)}
paths={}
for k,p in P.items():
    r=tram.build([S[i][1:3] for i in p]); z=profile(r["x"],r["n"],r["br"],r["tu"]); r["z"]=z; r["names"]=[S[i][0] for i in p]; paths[k]=r
# smyčky na konečných: z příjezdové zastávky na odjezdovou
for k,(a,b) in {"LS":("B","A"),"LB":("D","C")}.items():
    e=paths[a]; s=paths[b]; p0=(e["x"][-1],e["n"][-1]); p1=S[P[b][0]][1:3]; r=tram.build([S[P[a][-1]][1:3],p1]); print(k,None if r is None else round(r["s"][-1]))
    if r is not None: r["z"]=profile(r["x"],r["n"],r["br"],r["tu"]); r["names"]=[S[P[a][-1]][0],S[P[b][0]][0]]; paths[k]=r
print({k:(round(r["s"][-1]),R1(r["stops"],0)) for k,r in paths.items()})
tr=dict(paths={k:dict(x=R1(r["x"]),n=R1(r["n"]),y=R1(r["z"]-300),t="".join("T" if t else "M" if b else "." for t,b in zip(r["tu"],r["br"])),stops=R1(r["stops"],1),names=r["names"]) for k,r in paths.items()})
cal={c["service_id"]:c for c in tram.csv_cal} if hasattr(tram,"csv_cal") else {c["service_id"]:c for c in csv.DictReader(open(geo.D+"gtfs/calendar.txt",encoding="utf-8-sig"))}
ex=collections.defaultdict(dict)
for c in csv.DictReader(open(geo.D+"gtfs/calendar_dates.txt",encoding="utf-8-sig")): ex[c["service_id"]][c["date"]]=c["exception_type"]
def runs(sid,d):
    k=d.strftime("%Y%m%d")
    if k in ex.get(sid,{}): return ex[sid][k]=="1"
    c=cal.get(sid); return bool(c and c["start_date"]<=k<=c["end_date"] and c[["monday","tuesday","wednesday","thursday","friday","saturday","sunday"][d.weekday()]]=="1")
sec=lambda s:(lambda a:int(a[0])*3600+int(a[1])*60+int(a[2]))(s.split(":"))
DAYS={"prac":dt.date(2026,12,22),"so":dt.date(2027,1,2),"ne":dt.date(2027,1,3)}; rev={v:k for k,v in P.items()}; tt={}
for dn,d in DAYS.items():
    L=[]
    for k,v in st.items():
        q=rev.get(tuple(a[1] for a in v))
        if q and runs(trips[k]["service_id"],d):
            a=[sec(x[2]) for x in v]; b=[sec(x[3]) for x in v]; L.append([routes[trips[k]["route_id"]]["route_short_name"],q,a[0],[t-a[0] for t in b],trips[k]["trip_headsign"],trips[k].get("block_id","")])
    L.sort(key=lambda t:t[2]); tt[dn]=L; print(dn,len(L),collections.Counter(t[0] for t in L),"bloky",len({t[5] for t in L}),L[0][:3])
hs=sorted({t[4] for L in tt.values() for t in L}); tr["cile"]=hs; tr["jr"]={k:[[t[0],t[1],t[2],t[3],hs.index(t[4])] for t in L] for k,L in tt.items()}; tr["platnost"]={k:d.isoformat() for k,d in DAYS.items()}
json.dump(tr,open(OUT+"tram.json","w"),ensure_ascii=False,separators=(",",":"))
# ---------------- silnice
CORR=HERO.buffer(70).union(LineString([(900,380),(1250,290),(1500,330),(1750,470),(1950,640),(2080,720),(2250,480),(2330,200)]).buffer(75)).union(LineString([(-1500,-830),(-1750,-1010),(-2000,-1210)]).buffer(60))
def flat(v,d): 
    try: return float(re.findall(r"[\d.]+",v)[0])
    except Exception: return d
use=collections.Counter(); ways=[]
for i,w in W.items():
    t=w[1]; h=t.get("highway")
    if h not in osmras.ROAD or t.get("access") in("no",) and h=="service" or t.get("area")=="yes": continue
    Q=[k for k in w[0] if k in N]; 
    if len(Q)<2: continue
    p=np.array([N[k][:2] for k in Q]); m=contains_xy(CORR,p[:,0],p[:,1])
    if not m.any(): continue
    # ponechat souvislé úseky uvnitř
    seg=[];cur=[]
    for a,k in enumerate(Q):
        if m[a] or (a and m[a-1]) or (a+1<len(Q) and m[a+1]): cur.append(k)
        else:
            if len(cur)>1: seg.append(cur)
            cur=[]
    if len(cur)>1: seg.append(cur)
    for s in seg: ways.append((i,t,s)); use.update(s[1:-1]+s[1:-1] if False else s); use.update([s[0],s[-1]])
RK={"motorway":6,"trunk":6,"trunk_link":5,"primary":5,"primary_link":4,"secondary":4,"tertiary":3,"tertiary_link":3,"unclassified":2,"residential":2,"living_street":1,"service":0,"busway":0}
nid={}; nodes=[]; edges=[]; names=[]; nmi={}
def nn(k):
    if k not in nid: nid[k]=len(nodes); nodes.append([round(N[k][0],2),round(N[k][1],2),1 if N[k][2].get("highway")=="traffic_signals" else 0])
    return nid[k]
sig=set();cross=[]
for i,t,s in ways:
    cut=[0]+[a for a in range(1,len(s)-1) if use[s[a]]>1]+[len(s)-1]; h=t["highway"]; ow=1 if t.get("oneway")=="yes" or t.get("junction")=="roundabout" or h in("motorway","trunk","motorway_link","trunk_link") else -1 if t.get("oneway")=="-1" else 0; ln=int(flat(t.get("lanes","0"),0)) or (2 if not ow else (2 if h in("trunk","primary") else 1)); sp=flat(t.get("maxspeed","0"),0) or {"service":20,"living_street":20,"residential":30,"primary":50,"trunk":70,"tertiary":50}.get(h,40)
    nm=t.get("name",""); 
    if nm not in nmi: nmi[nm]=len(names); names.append(nm)
    br=t.get("bridge","no")!="no"; tu=t.get("tunnel","no") not in("no",)
    for a,b in zip(cut[:-1],cut[1:]):
        Q=s[a:b+1]; p=np.array([N[k][:2] for k in Q])
        if ow==-1: p=p[::-1]; Q=Q[::-1]
        L=LineString(p); 
        if L.length<.5: continue
        k=max(1,int(math.ceil(L.length/7))); g=np.array([L.interpolate(q/k,normalized=True).coords[0] for q in range(k+1)]); g=np.unique(np.round(np.concatenate([g]),2),axis=0,return_index=True); 
        ds=sorted(set([L.project(Point(*q)) for q in p]+[L.length*q/k for q in range(k+1)])); d2=[ds[0]]; [d2.append(v) for v in ds[1:] if v-d2[-1]>1.2]; d2=d2 if len(d2)>1 else [0,L.length]; d2[-1]=L.length; g=np.array([L.interpolate(v).coords[0] for v in d2]); z=profile(g[:,0],g[:,1],np.full(len(g),br),np.full(len(g),False),.8)
        c=[round(L.project(Point(*N[q][:2])),1) for q in Q if N[q][2].get("highway")=="crossing"]; sg=[round(L.project(Point(*N[q][:2])),1) for q in Q if N[q][2].get("highway")=="traffic_signals" or N[q][2].get("crossing")=="traffic_signals"]
        edges.append([nn(Q[0]),nn(Q[-1]),RK[h],ln,1 if ow else 0,int(sp),nmi[nm],[[round(q[0],1),round(q[1],1),round(float(y)-300,1)] for q,y in zip(g,z)],c,sg,1 if br else 2 if tu else 0,round(osmras.width(t),1),1 if t.get("service") in("driveway","parking_aisle") or t.get("access") in("private",) else 0])
print("silnice: uzlů",len(nodes),"hran",len(edges),"km %.1f"%(sum(LineString([q[:2] for q in e[7]]).length for e in edges)/1000))
# ---------------- chodci
FW={"footway","path","steps","pedestrian","cycleway","living_street","residential","service","track","tertiary","unclassified","platform"}; use=collections.Counter(); W2=[]
for i,w in W.items():
    t=w[1]; h=t.get("highway")
    if h not in FW or t.get("foot")=="no" or t.get("indoor")=="yes" or (t.get("tunnel") in("yes",) ): continue
    if h=="tertiary": continue
    Q=[k for k in w[0] if k in N]; p=np.array([N[k][:2] for k in Q]) if Q else np.zeros((0,2))
    if len(Q)<2 or not contains_xy(HERO.buffer(25),p[:,0],p[:,1]).all(): continue
    W2.append((t,Q)); use.update(Q); use.update([Q[0],Q[-1]])
pid={};pn=[];pe=[]
def pp(k):
    if k not in pid: pid[k]=len(pn); t=N[k][2]; pn.append([round(N[k][0],1),round(N[k][1],1),1 if t.get("highway")=="crossing" else 0])
    return pid[k]
for t,Q in W2:
    cut=[0]+[a for a in range(1,len(Q)-1) if use[Q[a]]>1]+[len(Q)-1]; h=t["highway"]; ty={"steps":1,"residential":2,"living_street":2,"service":2,"unclassified":2}.get(h,0)
    if t.get("footway")=="crossing": ty=3
    for a,b in zip(cut[:-1],cut[1:]):
        q=Q[a:b+1]; g=[[round(N[k][0],1),round(N[k][1],1)] for k in q]; pe.append([pp(q[0]),pp(q[-1]),ty,g,round(osmras.width(t)/2,1)])
# největší souvislá část
adj=collections.defaultdict(list); [ (adj[e[0]].append(e[1]),adj[e[1]].append(e[0])) for e in pe]; comp={}; best=None
for s in range(len(pn)):
    if s in comp: continue
    Q=[s]; comp[s]=s; k=0
    while k<len(Q):
        for v in adj[Q[k]]:
            if v not in comp: comp[v]=s; Q.append(v)
        k+=1
    if best is None or len(Q)>best[1]: best=(s,len(Q))
pe=[e for e in pe if comp[e[0]]==best[0]]; print("chodníky: uzlů",len(pn),"v souvislé síti",best[1],"hran",len(pe))
# cíle chodců: vchody, zastávky, obchody, školy
poi=[]
for k,(x,n,t) in N.items():
    if not HERO.contains(Point(x,n)): continue
    if "entrance" in t: poi.append(["vchod",round(x,1),round(n,1),t.get("name","")])
    elif "shop" in t: poi.append(["obchod",round(x,1),round(n,1),t.get("name","")])
    elif t.get("amenity") in("restaurant","cafe","pub","fast_food","pharmacy","post_office","bank","doctors","dentist"): poi.append(["sluzba",round(x,1),round(n,1),t.get("name","")])
for i,w in W.items():
    t=w[1]
    if ("shop" in t or t.get("amenity") in("school","kindergarten","place_of_worship","community_centre") ) and len(w[0])>2:
        p=geo.pts(N,w).mean(0)
        if HERO.contains(Point(*p)): poi.append(["skola" if t.get("amenity") in("school","kindergarten") else "obchod",round(float(p[0]),1),round(float(p[1]),1),t.get("name","")])
Rx=pickle.load(open(geo.D+"ipr_dalsi.pkl","rb")); print("cílů",collections.Counter(p[0] for p in poi),"vstupy IPR",len(Rx["URK_CUR_URK_SS_VSTUPY_B"]))
json.dump(dict(nodes=nodes,edges=edges,names=names,pn=pn,pe=pe,poi=poi),open(OUT+"site.json","w"),ensure_ascii=False,separators=(",",":"))
import os; print({f:os.path.getsize(OUT+f)//1024 for f in("tram.json","site.json")},"kB")
