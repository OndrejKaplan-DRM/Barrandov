"""Stáhne katastrální mapu a registr z otevřené služby ČÚZK (© ČÚZK, CC BY 4.0), v UTM33N: parcely, katastrální území, body geodetických základů, chráněná území.

Vlastníky služba neobsahuje a do modelu nepatří.
"""
import json
import os
import pickle
import time
import urllib.parse as p
import urllib.request as u
from concurrent.futures import ThreadPoolExecutor

B = "https://ags.cuzk.gov.cz/arcgis/rest/services/RUIAN/MapServer/%d/query"
CIL = "/home/claude/barrandov/data/struktura/"
OKNO = (453200., 5541100., 458000., 5544200.)
VRSTVY = {5: ("parcely", "id,kmenovecislo,poddelenicisla,vymeraparcely,zpusobyvyuzitipozemku,druhpozemkukod,katastralniuzemi,cisloparcely", 14),
          7: ("uzemi", "kod,nazev", 1), 26: ("body", "*", 2), 48: ("npp", "*", 1), 44: ("npr", "*", 1), 52: ("pr", "*", 1), 56: ("pp", "*", 1), 60: ("evl", "*", 1), 63: ("stromy", "*", 1),
          6: ("zsj", "kod,nazev", 1), 4: ("ulice", "kod,nazev", 2)}


def dotaz(i, **k):
    k["f"] = "json"
    for t in range(6):
        try:
            r = json.load(u.urlopen(u.Request(B % i, data=p.urlencode(k).encode(), headers={"User-Agent": "barrandov-sim/2.1"}), timeout=180))
            if "error" in r:
                raise RuntimeError(str(r["error"])[:200])
            return r
        except Exception:
            if t == 5:
                raise
            time.sleep(3 * (t + 1))


def vrstva(i, pole, n):
    x0, y0, x1, y1 = OKNO
    J = [(x0 + (x1 - x0) * a / n, y0 + (y1 - y0) * b / n, x0 + (x1 - x0) * (a + 1) / n, y0 + (y1 - y0) * (b + 1) / n) for a in range(n) for b in range(n)]

    def f(c):
        o, od = [], 0
        while True:
            r = dotaz(i, where="1=1", outFields=pole, geometry="%f,%f,%f,%f" % c, geometryType="esriGeometryEnvelope", inSR=32633, outSR=32633, spatialRel="esriSpatialRelIntersects",
                      resultOffset=od, resultRecordCount=1000, returnGeometry="true")
            o += r["features"]
            od += len(r["features"])
            if not r.get("exceededTransferLimit") or not r["features"]:
                return o
    F = {}
    with ThreadPoolExecutor(4) as ex:
        for r in ex.map(f, J):
            for q in r:
                F[json.dumps(q["attributes"], sort_keys=True)] = q
    return list(F.values())


def main():
    os.makedirs(CIL, exist_ok=True)
    for i, (jm, pole, n) in VRSTVY.items():
        if os.path.exists(CIL + jm + ".pkl"):
            continue
        t = time.time()
        try:
            F = vrstva(i, pole, n)
        except Exception as e:
            print(jm, "nejde:", str(e)[:200], flush=True)
            continue
        pickle.dump(F, open(CIL + jm + ".pkl", "wb"))
        print(jm, len(F), "%.0f s" % (time.time() - t), str(F[0]["attributes"])[:300] if F else "", flush=True)


if __name__ == "__main__":
    main()
