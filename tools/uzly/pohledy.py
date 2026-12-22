"""Pohledy na všechny uzly pro kontrolu očima: python3 pohledy.py pruchody vystup.json; pak node test/v.mjs a složit do mřížky.

U každého otvoru se postaví kamera ven před jeho nejdelší otevřenou hranu (mimo domy) a slunce se dá za její záda.
"""
import json
import math
import os
import sys

import numpy as np
import shapely
from shapely import STRtree

sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "gen2"), os.path.dirname(os.path.abspath(__file__))]
from spolecne import vystup  # noqa: E402


def slunce(n):
    """Hodina, kdy v květnu svítí zepředu na stěnu s normálou n (x východ, z jih)."""
    az = math.degrees(math.atan2(n[0], -n[1])) % 360                  # azimut normály od severu
    return float(np.clip(13 + (az - 180) / 15, 7.5, 18.5)) if 60 < az < 300 else (8.0 if az <= 60 else 18.5)


def pruchody():
    R = vystup("uzly/reseni.pkl")["pruchody"]
    domy = [np.asarray(p) for p in vystup("budovy.pkl").get("obrysy", [])] or None
    D = [p for d, _, p in vystup("plochy0.pkl") if d == "dum"]
    t = STRtree(D)
    o = {}
    for j, v in enumerate(R):
        f = max(shapely.get_parts(v["plocha"]), key=lambda g: g.area)
        nej = None
        for h in v["hrany"]:
            a, b = np.array(h[0]), np.array(h[-1])
            L = float(np.hypot(*(b - a)))
            if L < .5:
                continue
            d = (b - a) / L
            n = np.array([-d[1], d[0]])
            m = shapely.get_coordinates(shapely.LineString(h).interpolate(.5, normalized=True))[0]
            if f.contains(shapely.Point(m + n * .25)):
                n = -n
            for od in (7.5, 6, 4.5, 3.2):
                e = m + n * od + d * min(2.2, od * .3)
                ray = shapely.LineString([m + n * .4, e])
                if not len(t.query(ray, predicate="intersects")):
                    break
            sk = L + od * 2
            if nej is None or sk > nej[0]:
                nej = (sk, e, m, n, L)
        if nej is None:
            continue
        _, e, m, n, L = nej
        o["x%d" % j] = dict(eye=[round(float(e[0]), 2), round(float(e[1]), 2), 1.7], look=[round(float(m[0]), 2), 1.5, round(float(m[1]), 2)],
                            fov=62, time=[2026, 5, 18, round(slunce(n), 1)], w="polojasno", n=2, druh=v["druh"], xz=[round(float(m[0])), round(float(m[1]))])
    return o


if __name__ == "__main__":
    o = globals()[sys.argv[1]]()
    json.dump(o, open(sys.argv[2], "w"))
    print(len(o), "pohledů", {k: sum(q["druh"] == k for q in o.values()) for k in {q["druh"] for q in o.values()}})
