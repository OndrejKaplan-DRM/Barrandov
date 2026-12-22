import sys,time; sys.path.insert(0,"/home/claude/barrandov/gen")
import i3s,json
from concurrent.futures import ThreadPoolExecutor
from shapely.geometry import box
from hero import HERO_UTM
b=HERO_UTM.buffer(40); N=i3s.walk(b.bounds); L=[]
for i,d,n in N:
    if "mesh" not in n: continue
    e=i3s.ext(n); x,y=i3s.toutm.transform([e[0],e[2],e[0],e[2]],[e[1],e[1],e[3],e[3]])
    if box(min(x),min(y),max(x),max(y)).intersects(b): L.append((i,d,len(n.get("children",[]))==0,min(x),min(y),max(x),max(y)))
json.dump(L,open("/home/claude/barrandov/data/hero_nodes.json","w")); leaf=[a[0] for a in L if a[2]]; print("uzlů",len(L),"listů",len(leaf),flush=True)
t=time.time(); k=[0]
def f(i):
    i3s.raw("/nodes/%d/geometries/0"%i3s.node(i)["mesh"]["geometry"]["resource"]); i3s.tex(i); k[0]+=1
    if k[0]%1000==0: print(k[0],"%.0f s"%(time.time()-t),flush=True)
with ThreadPoolExecutor(28) as ex: list(ex.map(f,leaf))
print("hotovo %.0f s"%(time.time()-t),flush=True)
