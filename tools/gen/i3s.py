# Čtení texturovaného 3D meshe Prahy (I3S, © IPR Praha, CC BY): strom uzlů, geometrie a textury.
import json,urllib.request as u,gzip,struct,numpy as np,os,pickle,sys,time
from concurrent.futures import ThreadPoolExecutor
from pyproj import Transformer
B="https://tiles.arcgis.com/tiles/SBTXIEUGWbqzUecw/arcgis/rest/services/praha2023_merged_WM/SceneServer/layers/0"
CACHE="/home/claude/barrandov/data/i3s"; os.makedirs(CACHE,exist_ok=True)
to3857=Transformer.from_crs(32633,3857,always_xy=True); toutm=Transformer.from_crs(3857,32633,always_xy=True)
def raw(path,tries=5):
    fn=CACHE+"/"+path.strip("/").replace("/","_")
    if os.path.exists(fn): return open(fn,"rb").read()
    for k in range(tries):
        try:
            d=u.urlopen(u.Request(B+path,headers={"User-Agent":"Mozilla/5.0","Accept-Encoding":"gzip"}),timeout=60).read()
            if d[:2]==b"\x1f\x8b": d=gzip.decompress(d)
            open(fn,"wb").write(d); return d
        except Exception as e:
            if k==tries-1: raise
            time.sleep(1+k*2)
_pages={}
def page(i):
    if i not in _pages: _pages[i]=json.loads(raw("/nodepages/%d"%i))["nodes"]
    return _pages[i]
def node(i): return page(i//64)[i%64]
def qrot(q):
    x,y,z,w=q
    return np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
def ext(n):
    o=n["obb"]; R=np.abs(qrot(o["quaternion"])); h=R@np.array(o["halfSize"]); c=o["center"]; return c[0]-h[0],c[1]-h[1],c[0]+h[0],c[1]+h[1]
def walk(utm):
    a=to3857.transform([utm[0],utm[2],utm[0],utm[2]],[utm[1],utm[1],utm[3],utm[3]]); bb=(min(a[0]),min(a[1]),max(a[0]),max(a[1]))
    out=[]; front=[(0,0)]
    while front:
        pg=sorted({i//64 for i,_ in front}); 
        with ThreadPoolExecutor(12) as ex: list(ex.map(page,[p for p in pg if p not in _pages]))
        nxt=[]
        for i,d in front:
            n=node(i); e=ext(n)
            if e[0]>bb[2] or e[2]<bb[0] or e[1]>bb[3] or e[3]<bb[1]: continue
            out.append((i,d,n)); nxt+=[(c,d+1) for c in n.get("children",[])]
        front=nxt
    return out
def geom(i):
    n=node(i); d=raw("/nodes/%d/geometries/0"%n["mesh"]["geometry"]["resource"]); vc,fc=struct.unpack("<II",d[:8])
    p=np.frombuffer(d,"<f4",vc*3,8).reshape(-1,3).astype(np.float64)+np.array(n["obb"]["center"]); uv=np.frombuffer(d,"<f4",vc*2,8+vc*12).reshape(-1,2)
    x,y=toutm.transform(p[:,0],p[:,1]); return np.stack([x,y,p[:,2]],1),uv
def tex(i): return raw("/nodes/%d/textures/0"%node(i)["mesh"]["material"]["resource"])
if __name__=="__main__":
    U=(454300,5541650,456200,5543100)
    t=time.time(); N=walk(U); print("uzlů",len(N),"%.1fs"%(time.time()-t))
    import collections; C=collections.defaultdict(list)
    for i,d,n in N:
        if "mesh" in n: C[d].append((n["mesh"]["geometry"]["vertexCount"]//3,n["mesh"]["material"].get("texelCountHint",0),len(n.get("children",[]))==0,n["obb"]["halfSize"]))
    for d in sorted(C): 
        v=C[d]; print("hloubka",d,"uzlů",len(v),"△",sum(a[0] for a in v),"texelů %.0f M"%(sum(a[1] for a in v)/1e6),"listů",sum(a[2] for a in v),"velikost",[round(float(np.median([max(a[3][:2]) for a in v])),1)])
