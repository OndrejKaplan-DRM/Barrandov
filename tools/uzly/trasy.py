"""Trasy pro zkoušku chodce v uzlech (test/uzly.mjs): schody nahoru a dolů, podchody, průchody domy → test/uzly_trasy.json."""
import json
import os
import sys

import numpy as np
import shapely

sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "gen2"), os.path.dirname(os.path.abspath(__file__))]
from spolecne import vystup  # noqa: E402

KAM = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "test", "uzly_trasy.json")
f = lambda v: [round(float(x), 2) for x in v]


def main():
    R = vystup("uzly/reseni.pkl")
    P1 = R["ramena"]
    dumy = shapely.STRtree([p for d, _, p in vystup("plochy.pkl") if d == "dum"])

    def volno(p, d):
        """Jak daleko za koncem schodiště se dá stát: u domu (schody ke dveřím) jen na posledním stupni."""
        return next((x for x in (.7, .3) if not len(dumy.query(shapely.Point(p + d * x), predicate="dwithin", distance=.4))), -.35)
    o = {"schody": [], "podchody": [], "pruchody": []}
    for r in P1:
        if abs(r["y1"] - r["y0"]) < 1. or not -900 < r["a"][0] < 1200 or r["w"] < 1.1:
            continue
        a, b = np.array(r["a"]), np.array(r["b"])
        d = (b - a) / np.hypot(*(b - a))
        o["schody"].append(dict(z=f(a - d * volno(a, -d)), do=f(b + d * volno(b, d)), y0=round(r["y0"], 2), y1=round(r["y1"], 2), L=round(r["L"], 1)))
    for p in R["podchody"]:
        c = shapely.get_coordinates(shapely.segmentize(p["osa"], 2.))
        if c[:, 0].max() < 1240:
            K = [k for k in p["konce"]]
            z = min(K, key=lambda k: np.hypot(*(np.array(k["bod"]) - c[0])))
            e = np.array(z["smer"]) / np.hypot(*z["smer"])
            e = e if e @ (c[0] - c[1]) > 0 else -e       # ven z podchodu
            o["podchody"].append(dict(id=p["id"], body=[f(c[0] + e * .4)] + [f(q) for q in c], y=round(float(z["y"]), 2), auto=bool(p["auto"]), typ=z["typ"]))
    for j, v in enumerate(R["pruchody"]):
        if v["druh"] not in ("pruchod", "prujezd") or len(v["hrany"]) < 2 or not -1300 < v["plocha"].centroid.x < 1240:
            continue
        H = sorted(v["hrany"], key=lambda h: -shapely.LineString(h).length)
        m = [np.array(shapely.LineString(h).interpolate(.5, normalized=True).coords[0]) for h in H]
        k = max(range(1, len(m)), key=lambda i: np.hypot(*(m[i] - m[0])))
        q = v["plocha"].representative_point()
        o["pruchody"].append(dict(j=j, body=[f(m[0]), f((q.x, q.y)), f(m[k])], strop=round(v["strop"], 2)))
    import koleje
    import stanice_tvary
    TV = koleje.tvary()
    o["zastavky"] = [dict(id=jm, body=[f(q) for q in t], y0=round(a, 2), y1=round(b, 2)) for jm, (t, a, b) in
                     [*((jm, TV.trasa(jm)) for jm in stanice_tvary.SCHODY), ("rampa Chaplinovo náměstí", TV.trasa_rampy())]]
    json.dump(o, open(KAM, "w"), separators=(",", ":"))
    print({k: len(v) for k, v in o.items()}, os.path.getsize(KAM) // 1024, "kB")


if __name__ == "__main__":
    main()
