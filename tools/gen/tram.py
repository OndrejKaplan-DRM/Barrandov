# Tramvajová trať: cesty v grafu kolejí OSM podle zastávek GTFS, výškový profil, nástupiště, smyčky
import pickle,math,heapq,numpy as np,cv2,geo,collections
from hero import *
N,W,R=geo.osm(); S,reg,routes,trips,st=pickle.load(open(geo.D+"gtfs_reg.pkl","rb"))
G=collections.defaultdict(list); info={}
for i,w in W.items():
    t=w[1]
    if t.get("railway")!="tram": continue
    P=[k for k in w[0] if k in N]; ow=t.get("oneway","yes")
    for a,b in zip(P[:-1],P[1:]):
        d=math.dist(N[a][:2],N[b][:2]); f=(t.get("bridge","no")!="no",t.get("tunnel","no")!="no",i)
        if ow!="-1": G[a].append((b,d,f))
        if ow in("-1",) : G[b].append((a,d,f))
def near(p,r=9):
    out=[]
    for a in list(G):
        for b,d,f in G[a]:
            A=np.array(N[a][:2]);B=np.array(N[b][:2]); u=B-A; t=np.clip(np.dot(p-A,u)/max(1e-9,u@u),0,1); q=A+u*t; e=math.dist(q,p)
            if e<r: out.append((e,a,b,float(t)))
    return sorted(out)
def route(src,dst,ban=()):
    """nejkratší cesta hrana→hrana bez prudkých zatáček; src/dst = (a,b,t)"""
    a,b,t=src; st0=(a,b); D={st0:0}; pr={}; Q=[(0,st0)]; seen=set(); tgt=(dst[0],dst[1])
    if st0==tgt and dst[2]>=t: return [st0]
    while Q:
        d,e=heapq.heappop(Q)
        if e in seen: continue
        seen.add(e)
        if e==tgt and d>0:
            P=[e]
            while P[-1] in pr: P.append(pr[P[-1]])
            return P[::-1]
        A,B_=np.array(N[e[0]][:2]),np.array(N[e[1]][:2]); u=(B_-A)/max(1e-6,math.dist(A,B_))
        for c,l,f in G[e[1]]:
            if c==e[0]: continue
            v=(np.array(N[c][:2])-B_)/max(1e-6,l)
            if u@v<.82: continue
            q=(e[1],c)
            if q in seen: continue
            nd=d+l
            if nd<D.get(q,1e18): D[q]=nd; pr[q]=e; heapq.heappush(Q,(nd,q))
    return None
def flag(e):
    for c,l,f in G[e[0]]:
        if c==e[1]: return f
    return (False,False,0)
DS=np.load(geo.D+"mesh_dsm_05.npy",mmap_mode="r"); dm=geo.dmr(); X0=CORE[0]-O[0]; N1=CORE[3]-O[1]
def dsm(p,r=1.0):
    c=int((p[0]-X0)*2);q=int((N1-p[1])*2); k=int(r*2); a=np.array(DS[max(0,q-k):q+k+1,max(0,c-k):c+k+1]); return float(np.percentile(a,30)) if a.size else np.nan
def build(stops):
    """stops: seznam (x,n) nástupišť v pořadí → body cesty po 2 m, příznaky, staničení zastávek"""
    C=[near(np.array(p)) for p in stops]; E=[]; pos=[]; cur=None
    best=None
    def rec(k,cur,acc,edges):
        nonlocal best
        if best is not None and acc>=best[0]: return
        if k==len(C): best=(acc,list(edges)); return
        for e,a,b,t in C[k][:4]:
            if cur is None: rec(k+1,(a,b,t),e,[((a,b),t,None)]); continue
            r=route(cur,(a,b,t))
            if r is None: continue
            L=sum(math.dist(N[x][:2],N[y][:2]) for x,y in r); rec(k+1,(a,b,t),acc+L+e*20,edges+[((a,b),t,r)])
    rec(0,None,0,[])
    if best is None: return None
    chain=[]; 
    for (e,t,r) in best[1]:
        if r is None: chain=[e]
        else: chain+=r[1:] if r[0]==chain[-1] else r
    P=[np.array(N[chain[0][0]][:2])]+[np.array(N[e[1]][:2]) for e in chain]; F=[flag(e) for e in chain]; cum=np.concatenate([[0],np.cumsum([math.dist(a,b) for a,b in zip(P[:-1],P[1:])])])
    sp=[]; k=0
    for (e,t,r) in best[1]:
        while chain[k]!=e: k+=1
        sp.append(cum[k]+t*(cum[k+1]-cum[k]))
    s=np.arange(0,cum[-1],2.0); P=np.array(P); x=np.interp(s,cum,P[:,0]); n=np.interp(s,cum,P[:,1]); ei=np.clip(np.searchsorted(cum,s,side="right")-1,0,len(F)-1); br=np.array([F[i][0] for i in ei]); tu=np.array([F[i][1] for i in ei])
    # vyhlazení polohy (oblouky z lomených čar)
    from scipy.ndimage import gaussian_filter1d as gf
    x2,n2=gf(x,2.2,mode="nearest"),gf(n,2.2,mode="nearest")
    return dict(s=s,x=x2,n=n2,br=br,tu=tu,stops=np.array(sp),nodes=chain)
if __name__=="__main__":
    pat=collections.Counter()
    for k,v in st.items():
        if trips[k]["route_id"] in routes and routes[trips[k]["route_id"]]["route_type"]=="0" and any(S[q[1]][0]=="Chaplinovo náměstí" for q in v): pat[tuple(q[1] for q in v)]+=1
    for p,c in pat.most_common(8): print(c,[(S[i][0],S[i][3]) for i in p])
    for p,c in pat.most_common(4):
        r=build([S[i][1:3] for i in p]); print(None if r is None else ("délka %.0f"%r["s"][-1],"zast.",r["stops"].round(0),"most %.0f m tunel %.0f m"%(r["br"].sum()*2,r["tu"].sum()*2)))
        if r is None: continue
        z=dm(r["x"],r["n"]); d=np.array([dsm(q) for q in zip(r["x"],r["n"])]); print("   m: DMR | DSM | most/tunel"); print("  ".join("%d:%.0f|%.0f%s"%(r["s"][i],z[i],d[i],"M" if r["br"][i] else "T" if r["tu"][i] else "") for i in range(0,len(z),30)))
