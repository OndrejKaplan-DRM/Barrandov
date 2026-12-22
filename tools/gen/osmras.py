# Rastr tříd povrchu z OSM (0,25 m, hero) – předloha pro zakrytá místa
import numpy as np,cv2,geo,math
from shapely.geometry import LineString,Polygon,MultiPolygon
from shapely.ops import unary_union
W0={"primary":7.6,"primary_link":4.6,"trunk":8,"trunk_link":5,"secondary":7,"tertiary":7,"tertiary_link":4.5,"residential":5.8,"unclassified":5.6,"living_street":5,"service":4.4,"pedestrian":4,"footway":2.1,"path":1.6,"steps":2.2,"cycleway":2.6,"track":2.8,"platform":3,"construction":5,"busway":3.6}
ROAD={"primary","primary_link","trunk","trunk_link","secondary","tertiary","tertiary_link","residential","unclassified","living_street","service","busway"}
def width(t):
    h=t["highway"]; w=W0.get(h,2)
    try: return float(t["width"].replace(",",".").split()[0])
    except Exception: pass
    try:
        n=int(t.get("lanes","0")); 
        if n and h in ROAD and h!="service": w=max(w if n<=2 and h not in("primary","trunk","tertiary") else 0,n*3.4+.5)
    except ValueError: pass
    if t.get("service")=="driveway": w=3.6
    return w
def px(P): return np.round(np.stack([(P[:,0]-geo.HX0)*4-.5,(geo.HN1-P[:,1])*4-.5],1)*16).astype(np.int32)
def fill(A,g,v):
    if g.is_empty: return
    for p in (g.geoms if hasattr(g,"geoms") else [g]):
        if p.geom_type!="Polygon": continue
        cv2.fillPoly(A,[px(np.array(p.exterior.coords))]+[px(np.array(i.coords)) for i in p.interiors],int(v),shift=4)
def areas(N,W,R,sel):
    out=[]
    for i,w in W.items():
        if sel(w[1]) and len(w[0])>3 and w[0][0]==w[0][-1]:
            P=geo.pts(N,w)
            if len(P)>3:
                g=Polygon(P); out.append((g if g.is_valid else g.buffer(0),w[1]))
    for i,r in R.items():
        if r[1].get("type")=="multipolygon" and sel(r[1]):
            from shapely.ops import polygonize
            o=[LineString(geo.pts(N,W[m[1]])) for m in r[0] if m[0]=="w" and m[1] in W and m[2]!="inner" and len(geo.pts(N,W[m[1]]))>1]; n=[LineString(geo.pts(N,W[m[1]])) for m in r[0] if m[0]=="w" and m[1] in W and m[2]=="inner" and len(geo.pts(N,W[m[1]]))>1]
            g=unary_union(list(polygonize(unary_union(o)))) if o else None
            if g is not None and not g.is_empty:
                if n: g=g.difference(unary_union(list(polygonize(unary_union(n)))))
                out.append((g,r[1]))
    return out
# třídy: 0 tráva/jiné 1 vozovka 2 parkoviště 3 chodník 4 písek/hřiště 5 sport 6 kolejiště 7 cesta 8 voda 9 les 10 pole
def build():
    N,W,R=geo.osm(); A=np.zeros((geo.HH,geo.HW),np.uint8)
    for g,t in areas(N,W,R,lambda t:t.get("landuse") in("forest","farmland") or t.get("natural") in("wood","scrub")): fill(A,g,10 if t.get("landuse")=="farmland" else 9)
    for g,t in areas(N,W,R,lambda t:t.get("leisure") in("playground",)): fill(A,g,4)
    for g,t in areas(N,W,R,lambda t:t.get("leisure") in("pitch","track")): fill(A,g,5)
    L=[(W0.get(w[1]["highway"],2),i,w) for i,w in W.items() if "highway" in w[1] and w[1].get("area")!="yes"]
    order=lambda h:{"path":0,"track":0,"footway":1,"steps":1,"cycleway":1,"pedestrian":1,"platform":1}.get(h,2)
    for g,t in areas(N,W,R,lambda t:t.get("highway") in("pedestrian","footway","platform") and (t.get("area")=="yes" or t.get("highway")=="platform") or t.get("place")=="square" or t.get("railway")=="platform" or t.get("public_transport")=="platform"): fill(A,g,3)
    for _,i,w in sorted(L,key=lambda q:order(q[2][1]["highway"])):
        t=w[1]; h=t["highway"]
        if h in("proposed","construction","corridor") or t.get("tunnel") in("yes","building_passage") or t.get("indoor")=="yes": continue
        P=geo.pts(N,w); 
        if len(P)<2: continue
        g=LineString(P).buffer(width(t)/2,cap_style=2 if h in ROAD else 1); fill(A,g,1 if h in ROAD else 7 if h in("path","track") and t.get("surface","") not in("asphalt","paving_stones","concrete","paved") else 3)
    for g,t in areas(N,W,R,lambda t:t.get("amenity") in("parking","parking_space") and t.get("parking") not in("underground","multi-storey")): fill(A,g,2)
    for i,w in W.items():
        if w[1].get("railway")=="tram" and w[1].get("tunnel")!="yes":
            P=geo.pts(N,w)
            if len(P)>1: fill(A,LineString(P).buffer(1.75),6)
    return A
if __name__=="__main__":
    A=build(); np.save(geo.D+"osmcls.npy",A); print(np.bincount(A.ravel())/16/1e4)
