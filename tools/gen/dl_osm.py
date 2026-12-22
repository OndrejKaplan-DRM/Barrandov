# Stáhne OSM data oblasti (API 0.6) po dlaždicích a sloučí je do jednoho JSON.
import urllib.request as u, xml.etree.ElementTree as ET, json, sys, time
W,S,E,N = 14.3380,50.0150,14.4200,50.0500
nodes,ways,rels={}, {}, {}
def get(b,depth=0):
    url="https://api.openstreetmap.org/api/0.6/map?bbox=%.5f,%.5f,%.5f,%.5f"%b
    try:
        raw=u.urlopen(u.Request(url,headers={"User-Agent":"barrandov-sim/1.0 (osobni projekt)"}),timeout=180).read()
    except u.HTTPError as e:
        if e.code in (400,509) and depth<5:
            w,s,ee,n=b; mx,my=(w+ee)/2,(s+n)/2
            for q in ((w,s,mx,my),(mx,s,ee,my),(w,my,mx,n),(mx,my,ee,n)): get(q,depth+1)
            return
        raise
    r=ET.fromstring(raw)
    for x in r:
        if x.tag not in("node","way","relation"): continue
        t={k.get("k"):k.get("v") for k in x.findall("tag")}
        i=int(x.get("id"))
        if x.tag=="node": nodes[i]=[float(x.get("lon")),float(x.get("lat")),t]
        elif x.tag=="way": ways[i]=[[int(k.get("ref")) for k in x.findall("nd")],t]
        else: rels[i]=[[(m.get("type")[0],int(m.get("ref")),m.get("role")) for m in x.findall("member")],t]
    print("ok",["%.4f"%c for c in b],len(raw)//1024,"kB; celkem",len(nodes),len(ways),len(rels),flush=True); time.sleep(.3)
nx,ny=4,3
for i in range(nx):
    for j in range(ny):
        get((W+(E-W)*i/nx,S+(N-S)*j/ny,W+(E-W)*(i+1)/nx,S+(N-S)*(j+1)/ny))
json.dump({"bbox":[W,S,E,N],"nodes":nodes,"ways":ways,"rels":rels},open("osm.json","w"),ensure_ascii=False)
