# Vodní plochy (Vltava, rybníky) z OSM → voda.json: obrysy a hladina
import json,numpy as np,geo,math
from hero import *
N,Wy,R=geo.osm(); D='/home/claude/barrandov/data/'; dmr=np.load(D+'dmr5g_2m.npy'); X0=CORE[0]-O[0]; N1=CORE[3]-O[1]; out=[]
def ring(ws):
    ws=[list(w) for w in ws]; cur=ws.pop(0)
    while ws and cur[0]!=cur[-1]:
        for i,w in enumerate(ws):
            if w[0]==cur[-1]: cur+=w[1:]; ws.pop(i); break
            if w[-1]==cur[-1]: cur+=w[::-1][1:]; ws.pop(i); break
        else: break
    return cur
def add(ids,holes,nm):
    P=[(N[k][0],N[k][1]) for k in ids if k in N]
    if len(P)<4: return
    q=[P[0]]
    for p in P[1:]:
        if math.dist(p,q[-1])>3: q.append(p)
    a=abs(sum(x0*y1-x1*y0 for (x0,y0),(x1,y1) in zip(q,q[1:]+q[:1])))/2
    if a<150: return
    v=[]
    for x,n in q[::max(1,len(q)//60)]:
        i,j=int((x-X0)/2),int((N1-n)/2)
        if 0<=i<dmr.shape[1] and 0<=j<dmr.shape[0]: v.append(dmr[j,i])
    if not v: return
    y=float(np.nanpercentile(v,12))-(300 if np.nanmean(dmr)>100 else 0); out.append({'n':nm,'y':round(y,2),'p':[[round(x,1),round(n,1)] for x,n in q],'h':[[[round(N[k][0],1),round(N[k][1],1)] for k in h if k in N] for h in holes]}); print(nm,'plocha',round(a),'hladina',round(y,1),len(q))
def wat(t): return t.get('natural')=='water' or t.get('waterway')=='riverbank' or t.get('landuse')=='reservoir'
for i,w in Wy.items():
    if wat(w[1]) and w[0][0]==w[0][-1]: add(w[0],[],w[1].get('name',''))
for i,r in R.items():
    t=r[1]
    if wat(t):
        o=[Wy[m[1]][0] for m in r[0] if m[2]=='outer' and m[1] in Wy]; h=[Wy[m[1]][0] for m in r[0] if m[2]=='inner' and m[1] in Wy]
        if o: add(ring(o),[x for x in h if len(x)>3],t.get('name',''))
json.dump(out,open('/home/claude/barrandov/web/data/voda.json','w'),separators=(',',':'),ensure_ascii=False); print(len(out))
