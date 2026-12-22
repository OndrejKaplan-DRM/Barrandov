# Okolí sídliště: skutečný 3D mesh Prahy (IPR) v hrubších úrovních, vyříznutý o sídliště. Základ + zjemnění u sídliště a podél tramvaje.
import sys,os,json,math,pickle,time,numpy as np,cv2,gzip,collections
sys.path.insert(0,"/home/claude/barrandov/gen"); import i3s,okna,geo
from hero import *
from shapely.geometry import box,Polygon,LineString,Point
from shapely.ops import unary_union
from shapely.prepared import prep
import shapely
from concurrent.futures import ThreadPoolExecutor
OUT="/home/claude/barrandov/web/data"; ox,oy=O
def walk(bb,maxd):
    a=i3s.to3857.transform([bb[0],bb[2],bb[0],bb[2]],[bb[1],bb[1],bb[3],bb[3]]); q=(min(a[0]),min(a[1]),max(a[0]),max(a[1])); out=[];fr=[(0,0)]
    while fr:
        with ThreadPoolExecutor(12) as ex: list(ex.map(i3s.page,sorted({i//64 for i,_ in fr}-set(i3s._pages))))
        nx=[]
        for i,d in fr:
            n=i3s.node(i); e=i3s.ext(n)
            if e[0]>q[2] or e[2]<q[0] or e[1]>q[3] or e[3]<q[1]: continue
            x,y=i3s.toutm.transform([e[0],e[2],e[0],e[2]],[e[1],e[1],e[3],e[3]]); n["_b"]=(min(x),min(y),max(x),max(y)); n["_d"]=d; out.append(i)
            if d<maxd: nx+=[(k,d+1) for k in n.get("children",[])]
        fr=nx
    return out
B,A=pickle.load(open(geo.D+"bud3d.pkl","rb")); import fasady
Hb=HERO.buffer(15); heroB=[k for k in B if Hb.contains(Point(*fasady.center(k)))]
foot=[]
for k in heroB:
    if k in A:
        try: foot.append(fasady.poly([r for a,rr in A[k] for r in rr]).buffer(.9))
        except Exception: pass
CUT=unary_union([HERO_UTM]+[f for f in foot if not f.is_empty]); CUT=CUT.buffer(0); PC=prep(CUT); BD=prep(CUT.boundary.buffer(.01)); print("výřez %.2f km²"%(CUT.area/1e6))
GL=okna.GL
def albedo(im):
    l=okna.lin(im[:,:,::-1])/GL; L=np.maximum(l@okna.LW,.003); g=np.clip((L/.13)**-.30,.62,2.1); return okna.srgb(np.clip(l*g[:,:,None],0,.9))[:,:,::-1]
def geom(i):
    p,uv=i3s.geom(i); T=p.reshape(-1,3,3); U=uv.reshape(-1,3,2); b=i3s.node(i)["_b"]
    if CUT.intersects(box(*b)):
        c=T.mean(1); inn=shapely.contains_xy(CUT,c[:,0],c[:,1]); mn=T[:,:,:2].min(1); mx=T[:,:,:2].max(1); ext=(mx-mn).max(1)
        a2=np.abs((T[:,1,0]-T[:,0,0])*(T[:,2,1]-T[:,0,1])-(T[:,2,0]-T[:,0,0])*(T[:,1,1]-T[:,0,1])); keepT=[];keepU=[]
        any_in=np.stack([shapely.contains_xy(CUT,T[:,k,0],T[:,k,1]) for k in range(3)],1); cross=(any_in.any(1)&~any_in.all(1))|(ext>25)
        for t in np.flatnonzero(cross&(a2>.6)):
            q=Polygon(T[t,:,:2]); 
            if not CUT.intersects(q): inn[t]=False; continue
            r=q.difference(CUT); inn[t]=True
            if r.is_empty: continue
            M=np.linalg.inv(np.stack([T[t,1,:2]-T[t,0,:2],T[t,2,:2]-T[t,0,:2]],1))
            for g in (r.geoms if hasattr(r,"geoms") else [r]):
                if g.geom_type!="Polygon" or g.area<.05: continue
                tri=shapely.constrained_delaunay_triangles(g) if hasattr(shapely,"constrained_delaunay_triangles") else shapely.ops.triangulate(g)
                for h in (tri.geoms if hasattr(tri,"geoms") else tri):
                    x=np.array(h.exterior.coords)[:3,:2]; w=(x-T[t,0,:2])@M.T; z=T[t,0,2]+w[:,0]*(T[t,1,2]-T[t,0,2])+w[:,1]*(T[t,2,2]-T[t,0,2]); u=U[t,0]+w[:,:1]*(U[t,1]-U[t,0])+w[:,1:]*(U[t,2]-U[t,0]); keepT.append(np.concatenate([x,z[:,None]],1)); keepU.append(u)
        T=np.concatenate([T[~inn]]+([np.array(keepT)] if keepT else [])); U=np.concatenate([U[~inn]]+([np.array(keepU)] if keepU else []))
    if not len(T): return None
    # sjednotit orientaci nahoru u víceméně vodorovných, normály ve vrcholech
    N=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]); V=T.reshape(-1,3); key=np.round(V*20).astype(np.int64); _,ip=np.unique(key,axis=0,return_inverse=True); ip=ip.ravel(); NN=np.zeros((ip.max()+1,3)); np.add.at(NN,ip,np.repeat(N,3,0)); NN/=np.maximum(np.linalg.norm(NN,axis=1),1e-9)[:,None]
    kv=np.concatenate([key,np.round(U.reshape(-1,2)*4095).astype(np.int64)],1); _,fi,iv=np.unique(kv,axis=0,return_index=True,return_inverse=True); return V[fi],U.reshape(-1,2)[fi],NN[ip[fi]],iv.ravel().reshape(-1,3)
def enc(ids,scale,name,Q=58,S=512):
    """zapíše geometrii a stránky textur 2048² (4×4 vrstvy S)"""
    with ThreadPoolExecutor(24) as ex: list(ex.map(lambda i:(i3s.raw("/nodes/%d/geometries/0"%i3s.node(i)["mesh"]["geometry"]["resource"]),i3s.tex(i)),ids))
    buf=b"";M=[];L=[]
    for i in ids:
        g=geom(i)
        if g is None: continue
        V,U,N,F=g; c=np.array([round((V[:,0].min()+V[:,0].max())/2-ox),round((V[:,1].min()+V[:,1].max())/2-oy),300]); q=np.round(np.stack([V[:,0]-ox-c[0],V[:,2]-c[2],-(V[:,1]-oy-c[1])],1)/scale); assert np.abs(q).max()<32767; r=np.abs(q).max(0)*scale
        a=np.zeros((len(V),4),"<i2"); a[:,:3]=q; n=np.zeros((len(V),4),np.int8); n[:,:3]=np.round(np.stack([N[:,0],N[:,2],-N[:,1]],1)*127); u=np.clip(np.round(U*65535),0,65535).astype("<u2"); wide=len(V)>65535
        f=F.astype("<u4" if wide else "<u2").tobytes(); f+=b"\0"*(-len(f)%4); M.append([i,len(buf),len(V),F.size,int(wide),int(c[0]),int(-c[1]),len(L),i3s.node(i)["_d"],[round(float(V[:,2].min()-300),1),round(float(V[:,2].max()-300),1)],[round(float(r[0])),round(float(r[2]))]]); buf+=a.tobytes()+n.tobytes()+u.tobytes()+f; L.append(i)
    pg=0
    for s in range(0,len(L),16):
        T=np.zeros((4*S,4*S,3),np.uint8)
        for k,i in enumerate(L[s:s+16]): T[(k//4)*S:(k//4+1)*S,(k%4)*S:(k%4+1)*S]=cv2.resize(albedo(cv2.imdecode(np.frombuffer(i3s.tex(i),np.uint8),1)),(S,S),interpolation=cv2.INTER_AREA)
        cv2.imwrite(OUT+"/%s_%d.webp"%(name,pg),T,[cv2.IMWRITE_WEBP_QUALITY,Q]); pg+=1
    open(OUT+"/%s.bin"%name,"wb").write(buf); nt=sum(m[3] for m in M)//3; print(name,"dlaždic",len(M),"△",nt,"bin %.1f MB gz %.1f"%(len(buf)/1e6,len(gzip.compress(buf,5))/1e6),"stránek",pg,"%.1f MB"%(sum(os.path.getsize(OUT+"/%s_%d.webp"%(name,k)) for k in range(pg))/1e6),flush=True)
    return dict(scale=scale,pages=pg,tiles=M,S=S)
if __name__=="__main__":
    c=HERO_UTM.centroid; R=11500; t=time.time(); ids=walk((c.x-R,c.y-R,c.x+R,c.y+R),13); by=collections.defaultdict(list)
    for i in ids:
        n=i3s.node(i)
        if "mesh" in n: by[n["_d"]].append(i)
    D={i:HERO_UTM.distance(box(*i3s.node(i)["_b"])) for d in (8,9,10,11,12,13) for i in by[d]}
    # řez stromem podle vzdálenosti
    lim={8:9500,9:4200,10:1250}
    def cut(i):
        n=i3s.node(i); d=n["_d"]; ch=[k for k in n.get("children",[]) if k in D]
        if d in lim and D[i]<lim[d] and ch: return [q for k in ch for q in cut(k)]
        return [i]
    base=[q for i in by[8] if D[i]<R for q in cut(i)]; print(collections.Counter(i3s.node(i)["_d"] for i in base),"%.0fs"%(time.time()-t))
    near=[i for i in base if i3s.node(i)["_d"]==11]; far=[i for i in base if i3s.node(i)["_d"]<11]
    out=dict(near=enc(near,.1,"ringN"),far=enc(far,.5,"ringF",52))
    # zjemnění: hloubka 12 do 420 m od sídliště
    r12=[i for i in by[12] if D[i]<420 and not CUT.contains(box(*i3s.node(i)["_b"]))]; ps={i3s.node(i).get("parentIndex") for i in r12}; ps={p for p in ps if p in set(near)}; r12=[k for p in sorted(ps) for k in i3s.node(p).get("children",[]) if k in D and not CUT.contains(box(*i3s.node(k)["_b"]))]; out["fine"]=enc(r12,.05,"ringD",58); par={i:i3s.node(i).get("parentIndex") for i in r12}; out["par"]={str(k):v for k,v in par.items()}
    ch=collections.defaultdict(list); [ch[p].append(k) for k,p in par.items()]
    full=sorted(ch); out["full"]=full; print("plně zjemnitelných rodičů",len(full),"z",len(ch))
    json.dump(out,open(OUT+"/ring.json","w"),separators=(",",":")); print("%.0fs"%(time.time()-t))
