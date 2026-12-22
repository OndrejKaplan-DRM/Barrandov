# Export budov: geometrie + atlasy fasád (základní 0,25 m/px pro celé sídliště, podrobné 0,08 m/px po buňkách 128 m) + tabulka oken
import sys,pickle,glob,os,math,json,struct,time,numpy as np,cv2
sys.path.insert(0,"/home/claude/barrandov/gen"); import geo,okna
from concurrent.futures import ThreadPoolExecutor
OUT="/home/claude/barrandov/web/data"; os.makedirs(OUT,exist_ok=True); C=128
B0,A0=pickle.load(open(geo.D+"bud3d.pkl","rb")); ox,oy=geo.O
BUD=[]; 
for f in sorted(glob.glob(geo.D+"fas3/*.pkl")): BUD.append(pickle.load(open(f,"rb")))
print("budov",len(BUD))
class Shelf:
    def __init__(s,w): s.w=w; s.x=s.y=s.h=0
    def put(s,w,h):
        if s.x+w>s.w: s.y+=s.h; s.x=0; s.h=0
        r=(s.x,s.y); s.x+=w; s.h=max(s.h,h); return r
def pack(sizes,pad,wmin=256,mult=128,wmax=4096):
    """vrátí šířku, výšku a pozice; vybere šířku s nejmenší plochou"""
    o=sorted(range(len(sizes)),key=lambda i:(-sizes[i][1],-sizes[i][0])); tot=sum((a+2*pad)*(b+2*pad) for a,b in sizes); mw=max(a+2*pad for a,b in sizes); best=None
    W=max(wmin,(mw+mult-1)//mult*mult)
    while W<=wmax:
        s=Shelf(W); P={}
        for i in o:
            a,b=sizes[i]; x,y=s.put(a+2*pad,b+2*pad); P[i]=(x+pad,y+pad)
        H=(s.y+s.h+mult-1)//mult*mult; q=W*H*(1+.03*abs(math.log(W/H)))
        if H<=wmax*2 and (best is None or q<best[0]): best=(q,W,H,P)
        W+=mult
    return best[1:]
# --- seznam stěn
walls=[]; cells={}
for bi,b in enumerate(BUD):
    P=np.concatenate([w["tri"].reshape(-1,3) for w in b["walls"]]+[b["roof"].reshape(-1,3)]); c=((P[:,0].min()+P[:,0].max())/2-ox,(P[:,1].min()+P[:,1].max())/2-oy); b["cell"]=(math.floor(c[0]/C),math.floor(c[1]/C)); b["zmin"]=float(P[:,2].min()); b["zmax"]=float(P[:,2].max()); b["cx"],b["cy"]=c
    cols=[w["col"] for w in b["walls"] if not w["hid"]]; b["col"]=np.median(np.array(cols),0) if cols else np.array([.4,.4,.38])
    for w in b["walls"]:
        w["b"]=bi; w["i"]=len(walls); walls.append(w)
        if not w["hid"] and w["W"]>3 and w["H"]>3: cells.setdefault(b["cell"],[]).append(w)
vis=[w for w in walls if not w["hid"] and w["W"]>3 and w["H"]>3]; print("viditelných stěn",len(vis),"m²",round(sum(w["area"] for w in vis)))
KA=.32   # 0,08 → 0,25 m
def szA(w): return max(2,round(w["W"]*KA)),max(2,round(w["H"]*KA))
WA,HA,PA=pack([szA(w) for w in vis]+[(6,6)]*0,1,2048,512,8192); print("základní atlas",WA,HA)
A=np.zeros((HA,WA,3),np.uint8)
def dec(w): return cv2.imdecode(w["alb"],1)
def pad_put(T,im,x,y,p):
    q=cv2.copyMakeBorder(im,p,p,p,p,cv2.BORDER_REPLICATE); T[y-p:y+im.shape[0]+p,x-p:x+im.shape[1]+p]=q
for k,w in enumerate(vis): w["pa"]=PA[k]; w["sa"]=szA(w); pad_put(A,cv2.resize(dec(w),w["sa"],interpolation=cv2.INTER_AREA),*PA[k],1)
# plochy barev pro stěny bez fotografie: poslední řádek atlasu nestačí → vlastní proužek
cv2.imwrite(OUT+"/fasA.webp",A,[cv2.IMWRITE_WEBP_QUALITY,78]); print("fasA.webp",os.path.getsize(OUT+"/fasA.webp")//1024,"kB")
# --- podrobné atlasy po buňkách
meta={}; tot=0
for c,L in sorted(cells.items()):
    w0,h0,P=pack([(w["W"],w["H"]) for w in L],3); T=np.zeros((h0,w0,3),np.uint8)
    for k,w in enumerate(L): w["pb"]=P[k]; pad_put(T,dec(w),*P[k],3)
    fn="f_%d_%d.webp"%c; cv2.imwrite(OUT+"/"+fn,T,[cv2.IMWRITE_WEBP_QUALITY,72]); s=os.path.getsize(OUT+"/"+fn); tot+=s; meta[c]=[w0,h0]
print("podrobných atlasů",len(meta),"celkem %.1f MB"%(tot/1e6),"Mpx %.1f"%(sum(a*b for a,b in meta.values())/1e6),"největší",max(meta.values(),key=lambda a:a[0]*a[1]))
# --- geometrie po buňkách
def oct_(n): return np.clip(np.round(n*127),-127,127).astype(np.int8)
geoms={}; boxes=[]; info=[]
for bi,b in enumerate(BUD):
    c=b["cell"]; g=geoms.setdefault(c,dict(p=[],n=[],ua=[],ub=[],m=[])); seed=(b["id"]*2654435761&0xffffffff)>>24
    for w in b["walls"]:
        t=w["tri"].copy(); N=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]); fl=(N@w["n"])<0; t[fl]=t[fl][:,::-1]
        u=(t@w["ex"]-w["u0"])/.08; v=(w["z1"]-t[:,:,2])/.08; has="pa" in w and "pb" in w
        if has:
            ua=np.stack([(w["pa"][0]+np.clip(u*w["sa"][0]/w["W"],.5,w["sa"][0]-.5))/WA,(w["pa"][1]+np.clip(v*w["sa"][1]/w["H"],.5,w["sa"][1]-.5))/HA],-1); ub=np.stack([w["pb"][0]+np.clip(u,0,w["W"]),w["pb"][1]+np.clip(v,0,w["H"])],-1); ty=1
        else:
            s=okna.srgb(b["col"][None,None].astype(np.float32))[0,0]; ua=np.zeros(t.shape[:2]+(2,)); ub=np.zeros_like(ua); ub[...,0]=int(s[0])*256+int(s[1]); ub[...,1]=int(s[2]); ty=0
        k=len(t)*3; g["p"].append(np.stack([t[:,:,0]-ox,t[:,:,2]-300,-(t[:,:,1]-oy)],-1).reshape(-1,3)); g["n"].append(np.repeat(np.array([[w["n"][0],0,-w["n"][1]]]),k,0)); g["ua"].append(ua.reshape(-1,2)); g["ub"].append(ub.reshape(-1,2)); g["m"].append(np.repeat(np.array([[ty,seed,min(255,int((w["z1"]-w["z0"])*4)),bi&255]]),k,0))
        if has:
            for (x0,y0,x1,y1,tp) in w["win"]:
                if y1*1.0>(w["z1"]-w["z0"])-.2 and tp!=0: continue
                boxes.append((c,w["pb"][0]+x0/.08,w["pb"][1]+y0/.08,w["pb"][0]+x1/.08,w["pb"][1]+y1/.08,tp,w["pa"][0]+x0/.08*w["sa"][0]/w["W"],w["pa"][1]+y0/.08*w["sa"][1]/w["H"],w["pa"][0]+x1/.08*w["sa"][0]/w["W"],w["pa"][1]+y1/.08*w["sa"][1]/w["H"],bi))
    R=b["roof"]; Rn=b["roofn"]
    if len(R):
        zc=R[:,:,2].mean(1); flat=np.abs(Rn[:,2])>.97; keep=~(flat&(zc<b["zmin"]+.6)&(b["zmax"]-b["zmin"]>1.5)); R=R[keep].copy(); N=np.cross(R[:,1]-R[:,0],R[:,2]-R[:,0]); fl=N[:,2]<0; R[fl]=R[fl][:,::-1]; N=np.cross(R[:,1]-R[:,0],R[:,2]-R[:,0]); N/=np.maximum(np.linalg.norm(N,axis=1),1e-9)[:,None]
        k=len(R)*3; g["p"].append(np.stack([R[:,:,0]-ox,R[:,:,2]-300,-(R[:,:,1]-oy)],-1).reshape(-1,3)); g["n"].append(np.repeat(np.stack([N[:,0],N[:,2],-N[:,1]],1),3,0)); g["ua"].append(np.zeros((k,2))); g["ub"].append(np.zeros((k,2))); g["m"].append(np.repeat(np.array([[2,seed,0,bi&255]]),k,0))
    at=A0.get(b["id"],[({},[])])[0][0]; info.append([b["id"],round(b["cx"],1),round(b["cy"],1),round(b["zmin"]-300,1),round(b["zmax"]-300,1),at.get("POCET_PODLAZI") or 0,at.get("KOD_label") or "",c[0],c[1]])
buf=b""; idx=[]; nt=0
for c in sorted(geoms):
    g=geoms[c]; p=np.concatenate(g["p"]).astype("<f4"); n=oct_(np.concatenate(g["n"])); ua=np.clip(np.round(np.concatenate(g["ua"])*65535),0,65535).astype("<u2"); ub=np.clip(np.round(np.concatenate(g["ub"])*(1 if False else 1)),0,65535).astype("<u2"); m=np.concatenate(g["m"]).astype(np.uint8); nv=len(p); nt+=nv//3
    n4=np.zeros((nv,4),np.int8); n4[:,:3]=n; bb=[float(x) for x in np.concatenate([p.min(0),p.max(0)])]; a=p.tobytes()+n4.tobytes()+ua.tobytes()+ub.tobytes()+m.tobytes(); bx=[q for q in boxes if q[0]==c]; ba=np.array([[round(q[1]),round(q[2]),round(q[3]),round(q[4]),q[5],q[10]&65535] for q in bx],dtype="<u2").reshape(-1,6); bA=np.array([[round(q[6]*4),round(q[7]*4),round(q[8]*4),round(q[9]*4)] for q in bx],dtype="<u2").reshape(-1,4)
    idx.append(dict(c=list(c),o=len(buf),v=nv,b=len(ba),bb=[round(x,2) for x in bb],f=meta.get(c))); buf+=a+ba.tobytes()+bA.tobytes()
open(OUT+"/budovy.bin","wb").write(buf); json.dump(dict(atlasA=[WA,HA],cells=idx,info=info),open(OUT+"/budovy.json","w"),ensure_ascii=False,separators=(",",":"))
import gzip; print("△",nt,"oken",len(boxes),"bin %.1f MB, gz %.1f MB"%(len(buf)/1e6,len(gzip.compress(buf,6))/1e6))
