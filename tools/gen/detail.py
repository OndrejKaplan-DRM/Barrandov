# Detailní povrchy (Poly Haven, CC0): R = jemná světlost kolem 0,5, G,B = normála xy, A = drsnost. 512 px, vrstvy pod sebou.
import json,urllib.request as u,numpy as np,cv2,os
D="/home/claude/barrandov/data/tex"; os.makedirs(D,exist_ok=True); UA={"User-Agent":"barrandov-sim/1.0"}
def get(url,fn):
    if not os.path.exists(fn): open(fn,"wb").write(u.urlopen(u.Request(url,headers=UA),timeout=90).read())
    return fn
def maps(n):
    f=json.load(u.urlopen(u.Request("https://api.polyhaven.com/files/"+n,headers=UA),timeout=60)); o={}
    for k,a in {"diff":("Diffuse","diffuse","col","Color"),"nor":("nor_gl",),"rough":("Rough","rough"),"ao":("AO",)}.items():
        for x in a:
            if x in f and "1k" in f[x]: t=f[x]["1k"]; t=t.get("jpg") or t.get("png"); o[k]=get(t["url"],"%s/%s_%s.%s"%(D,n,k,t["url"].split(".")[-1])); break
    return o
# vrstva: (textura, výřez/zvětšení, síla světlosti)
L=[("asphalt_02",1,1.0),("concrete_pavers_02",1,1.0),("leafy_grass",1,1.0),("forrest_ground_01",1,1.0),("gravel_floor_02",1,1.0),("white_plaster_rough_01",1,1.0),("concrete_floor_02",1,1.0),("bitumen",1,1.0)]
S=512; out=[]
for n,z,k in L:
    m=maps(n); d=cv2.resize(cv2.imread(m["diff"]),(S,S),interpolation=cv2.INTER_AREA).astype(np.float32); l=(d@np.array([.0722,.7152,.2126],np.float32)); b=cv2.GaussianBlur(np.pad(l,S,mode="wrap"),(0,0),60)[S:-S,S:-S]; r=np.clip(l/np.maximum(b,1),.25,1.9); r=(r-r.mean())/max(r.std(),1e-3)*.17+.5
    nn=cv2.resize(cv2.imread(m["nor"]),(S,S),interpolation=cv2.INTER_AREA) if "nor" in m else np.full((S,S,3),128,np.uint8); ro=cv2.resize(cv2.imread(m["rough"],0),(S,S),interpolation=cv2.INTER_AREA) if "rough" in m else np.full((S,S),200,np.uint8)
    out.append(np.dstack([nn[:,:,2],nn[:,:,1],np.clip(r*255,0,255).astype(np.uint8)])); print(n,list(m),"barva",d.mean((0,1))[::-1].round(),"drsnost",ro.mean().round())
A=np.concatenate(out,0); cv2.imwrite("/home/claude/barrandov/web/data/detail.webp",A,[cv2.IMWRITE_WEBP_QUALITY,86]); print(A.shape,os.path.getsize("/home/claude/barrandov/web/data/detail.webp")//1024,"kB")   # OpenCV BGR → soubor R=světlost G=normála y B=normála x
