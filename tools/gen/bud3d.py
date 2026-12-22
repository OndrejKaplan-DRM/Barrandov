# Stáhne 3D budovy IPR (I3S, CC BY © IPR Praha) pro jádro oblasti, převede do UTM33N a uloží po budovách.
import json,urllib.request as u,urllib.parse as p,gzip,struct,numpy as np,os,time,pickle,collections
from concurrent.futures import ThreadPoolExecutor
from pyproj import Transformer
import i3s
S="https://tiles.arcgis.com/tiles/SBTXIEUGWbqzUecw/arcgis/rest/services/budovy3D_2020_2/SceneServer/layers/0"
C="/home/claude/barrandov/data/i3s_bud"; os.makedirs(C,exist_ok=True)
T=Transformer.from_crs(4326,32633,always_xy=True); Ti=Transformer.from_crs(32633,4326,always_xy=True)
def raw(path,tries=5):
    fn=C+"/"+path.strip("/").replace("/","_")
    if os.path.exists(fn): return open(fn,"rb").read()
    for k in range(tries):
        try:
            d=u.urlopen(u.Request(S+path,headers={"User-Agent":"Mozilla/5.0","Accept-Encoding":"gzip"}),timeout=60).read()
            if d[:2]==b"\x1f\x8b": d=gzip.decompress(d)
            open(fn,"wb").write(d); return d
        except Exception:
            if k==tries-1: raise
            time.sleep(1+2*k)
pages={}
def page(i):
    if i not in pages: pages[i]=json.loads(raw("/nodepages/%d"%i))["nodes"]
    return pages[i]
def node(i): return page(i//64)[i%64]
def rad(n):
    h=n["obb"]["halfSize"]; return float(np.linalg.norm(h))
def run(U):
    lo=Ti.transform([U[0],U[2],U[0],U[2]],[U[1],U[1],U[3],U[3]]); bb=(min(lo[0]),min(lo[1]),max(lo[0]),max(lo[1]))
    leaf=[]; fr=[0]
    while fr:
        with ThreadPoolExecutor(12) as ex: list(ex.map(page,sorted({i//64 for i in fr}-set(pages))))
        nx=[]
        for i in fr:
            n=node(i); c=n["obb"]["center"]; r=rad(n); dx=r/71500; dy=r/111200
            if c[0]-dx>bb[2] or c[0]+dx<bb[0] or c[1]-dy>bb[3] or c[1]+dy<bb[1]: continue
            ch=n.get("children",[]); 
            if ch: nx+=ch
            elif "mesh" in n: leaf.append(i)
        fr=nx
    print("listů",len(leaf)); g={}
    def one(i):
        n=node(i); r=n["mesh"]["geometry"]["resource"]; d=raw("/nodes/%d/geometries/0"%r); ids=raw("/nodes/%d/attributes/f_1/0"%r); return i,d,ids
    with ThreadPoolExecutor(12) as ex: R=list(ex.map(one,leaf))
    B={}
    for i,d,ids in R:
        n=node(i); vc,fc=struct.unpack("<II",d[:8]); o=8
        P=np.frombuffer(d,"<f4",vc*3,o).reshape(-1,3).astype(np.float64)+np.array(n["obb"]["center"]); o+=vc*12
        o+=vc*12+vc*8+vc*4
        fid=np.frombuffer(d,"<u8",fc,o); o+=8*fc; fr=np.frombuffer(d,"<u4",fc*2,o).reshape(-1,2)
        cnt=struct.unpack("<I",ids[:4])[0]; idb=np.frombuffer(ids,"<i4",cnt,4)
        x,y=T.transform(P[:,0],P[:,1]); Q=np.stack([x,y,P[:,2]],1).reshape(-1,3,3)
        for k in range(fc):
            a,b=fr[k]; t=Q[a:b+1]; c=t.reshape(-1,3).mean(0)
            if U[0]<=c[0]<=U[2] and U[1]<=c[1]<=U[3]: B.setdefault(int(idb[k]),[]).append(t)
    return {k:np.concatenate(v) for k,v in B.items()}
def attrs(U):
    H="https://services5.arcgis.com/SBTXIEUGWbqzUecw/arcgis/rest/services/Budovy3D_2020/FeatureServer/0/query?"; out={}; off=0
    while True:
        k=dict(f="json",where="1=1",geometry="%f,%f,%f,%f"%U,geometryType="esriGeometryEnvelope",inSR=32633,outSR=32633,outFields="*",returnZ="false",resultOffset=off,resultRecordCount=1000)
        r=json.load(u.urlopen(u.Request(H+p.urlencode(k),headers={"User-Agent":"Mozilla/5.0"}),timeout=180))
        if "error" in r: print(r); break
        for f in r["features"]: out.setdefault(f["attributes"]["ID_BUD"],[]).append((f["attributes"],f["geometry"]["rings"]))
        off+=len(r["features"])
        if not r.get("exceededTransferLimit") or not r["features"]: break
    return out
if __name__=="__main__":
    U=(453240.,5541060.,457848.,5543940.); B=run(U); A=attrs(U); print("budov s geometrií",len(B),"s atributy",len(A),"společných",len(set(A)&set(B)))
    pickle.dump((B,A),open("/home/claude/barrandov/data/bud3d.pkl","wb"))
    h=[(float(np.ptp(t[:,:,2])),k) for k,t in B.items()]; print("△ celkem",sum(len(t) for t in B.values()),"výšky >20 m:",sum(a>20 for a,_ in h))
    print(collections.Counter(a[0][0]["KOD_label"] for a in A.values()).most_common(25)); print(collections.Counter(a[0][0]["STRECHA"] for a in A.values()))
    t=B.get(167694); print("Machatého 679:",None if t is None else (len(t),t.reshape(-1,3).min(0),t.reshape(-1,3).max(0)))
