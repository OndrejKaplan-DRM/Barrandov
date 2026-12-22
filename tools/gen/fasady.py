# Pro každou budovu: stěny (orientované ven), narovnaná fotografie stěny z meshe a hloubka od roviny stěny.
import sys,pickle,json,os,time,numpy as np,cv2
sys.path.insert(0,"/home/claude/barrandov/gen")
import meshview as mv,walls,geo
from shapely.geometry import Polygon,Point
from shapely.ops import unary_union
from concurrent.futures import ProcessPoolExecutor
B,A=pickle.load(open(geo.D+"bud3d.pkl","rb")); OUT=geo.D+"fas"; os.makedirs(OUT,exist_ok=True)
def poly(rings):
    ext=[];hol=[]
    for r in rings:
        p=Polygon(r); 
        if not p.is_valid: p=p.buffer(0)
        a=sum(x0*y1-x1*y0 for (x0,y0,*_),(x1,y1,*_) in zip(r[:-1],r[1:])); (ext if a<0 else hol).append(p)
    if not ext: ext,hol=hol,[]
    P=unary_union(ext); 
    return P.difference(unary_union(hol)) if hol else P
_idx=None
def nodes(mn,mx,which):
    global _idx
    if _idx is None:
        L=json.load(open(geo.D+which)); L=[a for a in L if a[2]]; _idx=(np.array([a[0] for a in L]),np.array([a[3:7] for a in L]))
    I,E=_idx; m=(E[:,0]<=mx[0])&(E[:,2]>=mn[0])&(E[:,1]<=mx[1])&(E[:,3]>=mn[1]); return I[m].tolist()
_H=None
def strechy():
    """výškový rastr střech celého sídliště (0,25 m): podle něj se pozná, na které straně stěny je vnitřek domu"""
    global _H
    if _H is None:
        f=geo.D+"strechy_25.npz"
        if not os.path.exists(f):
            import ctypes; L=ctypes.CDLL("/home/claude/barrandov/gen/ue/steny.so"); fp=np.ctypeslib.ndpointer(np.float32,flags="C"); L.rastr.argtypes=[fp,ctypes.c_int,fp,ctypes.c_int,ctypes.c_int,ctypes.c_float,ctypes.c_float,ctypes.c_float]
            H=geo.HERO.buffer(40); x0,y0,x1,y1=H.bounds; T=np.concatenate([t for b,t in B.items() if H.contains(Point(*center(b)))]); N=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]); T=T[np.abs(N[:,2])>.3*np.linalg.norm(N,axis=1)]-np.array([geo.O[0],geo.O[1],0]); s=.25; w,h=int((x1-x0)/s)+1,int((y1-y0)/s)+1; R=np.full((h,w),-1e3,np.float32); L.rastr(np.ascontiguousarray(T.reshape(-1,9).astype(np.float32)),len(T),R,w,h,x0,y0,s); np.savez(f,H=R,x0=x0,y0=y0,s=s)
        z=np.load(f); _H=(z["H"],float(z["x0"]),float(z["y0"]),float(z["s"]))
    return _H
def strana(r):
    """kladné = normála míří ven, záporné = dovnitř domu, 0 = nejde poznat"""
    H,x0,y0,s=strechy(); T=r["tri"]; q=np.array([[1/3,1/3,1/3],[.8,.1,.1],[.1,.8,.1],[.1,.1,.8],[.45,.45,.1],[.1,.45,.45],[.45,.1,.45]]); P=(T[:,None,:,:]*q[None,:,:,None]).sum(2).reshape(-1,3); w=np.repeat(np.linalg.norm(np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]),axis=1),7)
    def nad(p,z): i=np.clip(((p[:,0]-geo.O[0]-x0)/s).astype(int),0,H.shape[1]-1); j=np.clip(((p[:,1]-geo.O[1]-y0)/s).astype(int),0,H.shape[0]-1); return (H[j,i]>z+.05).astype(float)
    return sum(float((w*(nad(P-r["n"]*e,P[:,2])-nad(P+r["n"]*e,P[:,2]))).sum()) for e in (.4,.8,1.4,2.2))/max(1e-6,w.sum())
def oriented(bid):
    T=B[bid]; W,R,RN=walls.planes(T); P=poly([r for a,rr in A[bid] for r in rr]) if bid in A else None; out=[]
    for w in W:
        for r in walls.split_runs(w):
            if r["area"]<1.5 or r["u1"]-r["u0"]<.3: continue
            c=r["ex"]*(r["u0"]+r["u1"])/2+r["n"]*r["d"]
            if P is not None and not P.is_empty:
                e=.35; a=P.contains(Point(c[0]+r["n"][0]*e,c[1]+r["n"][1]*e)); b=P.contains(Point(c[0]-r["n"][0]*e,c[1]-r["n"][1]*e))
                if a and not b:
                    r=dict(r); r["n"]=-r["n"]; r["d"]=-r["d"]; r["ex"]=-r["ex"]; r["u0"],r["u1"]=-r["u1"],-r["u0"]
            if strana(r)<-.2:                                              # ustupující patra a dvory: půdorys nestačí, rozhodne výška střech po obou stranách
                r=dict(r); r["n"]=-r["n"]; r["d"]=-r["d"]; r["ex"]=-r["ex"]; r["u0"],r["u1"]=-r["u1"],-r["u0"]; r["otoc"]=1
            out.append(r)
    return out,R,RN
def job(a):
    bid,res,which=a
    try:
        ws,R,RN=oriented(bid); T=B[bid]; mn=T.reshape(-1,3).min(0)-3; mx=T.reshape(-1,3).max(0)+3; ids=nodes(mn,mx,which); out=[]
        for r in ws:
            W=max(2,int(round((r["u1"]-r["u0"])/res))); H=max(2,int(round((r["z1"]-r["z0"])/res)))
            org=r["ex"]*r["u0"]+r["n"]*r["d"]+np.array([0,0,r["z1"]])
            im,Z=mv.view(ids,org,r["ex"],(0,0,-1),r["n"],W,H,res,-2.6,1.6)
            zq=np.where(Z<-100,0,np.clip((Z+2.6)/4.2*254+1,1,255)).astype(np.uint8)
            out.append(dict(n=r["n"],d=r["d"],ex=r["ex"],u0=r["u0"],u1=r["u1"],z0=r["z0"],z1=r["z1"],area=r["area"],tri=r["tri"],W=W,H=H,
              im=cv2.imencode(".jpg",im,[1,96])[1],z=cv2.imencode(".png",zq,[cv2.IMWRITE_PNG_COMPRESSION,3])[1]))
        pickle.dump(dict(id=bid,res=res,walls=out,roof=R,roofn=RN),open(OUT+"/%d.pkl"%bid,"wb")); mv.load.cache_clear(); return bid,len(out)
    except Exception as e: return bid,repr(e)[:160]
def center(b): P=B[b].reshape(-1,3); return P[:,0].mean()-geo.O[0],P[:,1].mean()-geo.O[1]
if __name__=="__main__":
    H=geo.HERO.buffer(15); J=[b for b in B if H.contains(Point(*center(b)))]; J.sort(key=lambda b:(int(center(b)[0]//64),int(center(b)[1]//64)))
    J=[(b,.08,"hero_nodes.json") for b in J if not os.path.exists(OUT+"/%d.pkl"%b)]; print(len(J),"budov",flush=True); t=time.time(); bad=0
    with ProcessPoolExecutor(2) as ex:
        for k,r in enumerate(ex.map(job,J,chunksize=4)):
            if isinstance(r[1],str): bad+=1; print("CHYBA",r,flush=True)
            if k%100==0: print(k,"%.0f s"%(time.time()-t),flush=True)
    print("hotovo %.0f s, chyb %d"%(time.time()-t,bad),flush=True)
