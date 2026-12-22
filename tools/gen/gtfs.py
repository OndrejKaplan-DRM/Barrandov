# Vybere z PID GTFS spoje projíždějící Barrandovem a uloží kompaktní jízdní řád.
import csv,json,collections,datetime as dt
from pyproj import Transformer
T=Transformer.from_crs(4326,32633,always_xy=True)
G="gtfs/"
def rd(f): return csv.DictReader(open(G+f,encoding="utf-8-sig"))
stops={}
for s in rd("stops.txt"):
    if s["location_type"] not in("","0"): continue
    x,y=T.transform(float(s["stop_lon"]),float(s["stop_lat"]))
    if 453150<x<458000 and 5541000<y<5544100: stops[s["stop_id"]]=(s["stop_name"],round(x,1),round(y,1),s["platform_code"])
routes={r["route_id"]:r for r in rd("routes.txt")}
trips={t["trip_id"]:t for t in rd("trips.txt")}
st=collections.defaultdict(list)
for r in rd("stop_times.txt"):
    if r["stop_id"] in stops: st[r["trip_id"]].append((int(r["stop_sequence"]),r["stop_id"],r["arrival_time"],r["departure_time"],float(r["shape_dist_traveled"] or 0)))
cal={c["service_id"]:c for c in rd("calendar.txt")}
ex=collections.defaultdict(dict)
for c in rd("calendar_dates.txt"): ex[c["service_id"]][c["date"]]=c["exception_type"]
def runs(sid,d):
    k=d.strftime("%Y%m%d")
    if k in ex.get(sid,{}): return ex[sid][k]=="1"
    c=cal.get(sid)
    return bool(c and c["start_date"]<=k<=c["end_date"] and c[["monday","tuesday","wednesday","thursday","friday","saturday","sunday"][d.weekday()]]=="1")
use=collections.Counter(); 
for k,v in st.items():
    if len(v)>=2:
        r=routes[trips[k]["route_id"]]; use[(r["route_short_name"],r["route_type"])]+=1
print("linky (jméno, typ):počet spojů s ≥2 zastávkami v oblasti")
print(sorted(use.items(),key=lambda x:(x[0][1],x[0][0])))
for d in [dt.date(2026,12,22),dt.date(2026,12,27),dt.date(2027,1,2),dt.date(2027,1,3)]:
    c=collections.Counter()
    for k,v in st.items():
        if len(v)>=2 and runs(trips[k]["service_id"],d):
            r=routes[trips[k]["route_id"]]; 
            if r["route_type"]=="0" or r["route_short_name"] in("105","120","130","230","231","247","248","904","907","910","941"): c[r["route_short_name"]]+=1
    print(d,d.strftime("%a"),dict(c))
names=collections.defaultdict(set)
for s,(n,x,y,p) in stops.items():
    for k in ():pass
print(len(stops),"zastávkových sloupků v oblasti")
