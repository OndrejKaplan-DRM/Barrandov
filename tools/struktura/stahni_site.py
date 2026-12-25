"""Stáhne inženýrské sítě z Digitální technické mapy Prahy (© IPR Praha, CC BY 4.0): průběh vedení i povrchové znaky, v UTM33N.

Server IPR v noci odpovídá jen občas: skript zkouší znovu, dokud neuspěje. python3 stahni_site.py [kolik minut nejdéle zkoušet]
"""
import json
import os
import pickle
import sys
import time
import urllib.parse as p
import urllib.request as u
from concurrent.futures import ThreadPoolExecutor

B = "https://gs-pub.praha.eu/arcgis/rest/services/dtmp/dtmp/MapServer"
CIL = "/home/claude/barrandov/data/struktura/"
OKNO = (453200., 5541100., 458000., 5544200.)            # oblast modelu s okrajem
VYNECH = {9, 10, 14, 15}                                 # povrchová situace, budovy a využití ploch: stahuje gen/dl_dtm.py


def dotaz(cesta="", pokusu=6, **k):
    k["f"] = "json"
    for t in range(pokusu):
        try:
            r = json.load(u.urlopen(u.Request(B + cesta, data=p.urlencode(k).encode(), headers={"User-Agent": "barrandov-sim/2.1"}), timeout=120))
            if "error" in r:
                raise RuntimeError(str(r["error"])[:160])
            return r
        except Exception:
            if t == pokusu - 1:
                raise
            time.sleep(3 * (t + 1))


def ctverce(n=8):
    x0, y0, x1, y1 = OKNO
    return [(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * j / n, x0 + (x1 - x0) * (i + 1) / n, y0 + (y1 - y0) * (j + 1) / n) for i in range(n) for j in range(n)]


def vrstva(i):
    F = {}

    def f(c):
        g = dict(where="1=1", geometry="%f,%f,%f,%f" % c, geometryType="esriGeometryEnvelope", inSR=32633, spatialRel="esriSpatialRelIntersects")
        ids = dotaz("/%d/query" % i, returnIdsOnly="true", **g).get("objectIds") or []
        o = []
        for k in range(0, len(ids), 300):
            o += dotaz("/%d/query" % i, objectIds=",".join(map(str, ids[k:k + 300])), outFields="*", outSR=32633, returnGeometry="true")["features"]
        return ids, o
    with ThreadPoolExecutor(4) as ex:
        for ids, o in ex.map(f, ctverce()):
            for q in o:
                a = q["attributes"]
                F[a.get("OBJECTID") or a.get("objectid") or json.dumps(a, sort_keys=True)] = q
    return list(F.values())


def main():
    konec = time.time() + 60 * float(sys.argv[1] if len(sys.argv) > 1 else 5)
    os.makedirs(CIL, exist_ok=True)
    while True:
        try:
            M = dotaz(pokusu=1)
            break
        except Exception as e:
            if time.time() > konec:
                raise SystemExit("server IPR neodpovídá: %s" % e)
            time.sleep(60)
    L = M["layers"]
    json.dump(M, open(CIL + "dtmp_vrstvy.json", "w"), ensure_ascii=False)
    print("vrstvy:", " | ".join("%d %s" % (v["id"], v["name"]) for v in L), flush=True)
    for v in L:
        soub = CIL + "dtmp_%d.pkl" % v["id"]
        if v.get("subLayerIds") or v["id"] in VYNECH or os.path.exists(soub):
            continue
        try:
            F = vrstva(v["id"])
        except Exception as e:
            print("  ", v["id"], v["name"], "nejde:", str(e)[:120], flush=True)
            continue
        pickle.dump(dict(nazev=v["name"], prvky=F), open(soub, "wb"))
        print("  ", v["id"], v["name"], len(F), str(F[0]["attributes"])[:260] if F else "", flush=True)


if __name__ == "__main__":
    main()
