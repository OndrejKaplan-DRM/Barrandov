"""Lampy, lavičky, koše, skříně a označníky, které by stály na schodech, v rampě nebo v průchodu, posune k nejbližšímu okraji.

v2/objekty0.json (původní zaměření) → web/data/objekty.json
"""
import json
import os
import shutil

import numpy as np
import shapely

from zdroje import OUT

W = os.environ.get("BARRANDOV_WEB", "/home/claude/barrandov/web/data/")
DRUHY = ("lampy", "lavicky", "kose", "trideny", "skrine", "busstop")


def main():
    if not os.path.exists(OUT + "objekty0.json"):
        shutil.copy(W + "objekty.json", OUT + "objekty0.json")
    O = json.load(open(OUT + "objekty0.json", encoding="utf-8"))
    Z = shapely.union_all([shapely.Polygon(np.reshape(p, (-1, 2))).buffer(.05) for p in json.load(open(W + "uzly.json", encoding="utf-8"))["zakaz"]])
    n = pryc = 0
    for k in DRUHY:
        L = []
        for o in O[k]:
            p = shapely.Point(o[0], -o[1])
            if Z.contains(p):
                q = shapely.get_coordinates(shapely.shortest_line(p, Z.boundary))
                d = q[1] - q[0]
                q = q[1] + d / max(np.hypot(*d), 1e-6) * .45
                if np.hypot(*d) > 6 or Z.contains(shapely.Point(q)):
                    pryc += 1
                    continue
                o = [round(float(q[0]), 1), round(float(-q[1]), 1), *o[2:]]
                n += 1
            L.append(o)
        O[k] = L
    json.dump(O, open(W + "objekty.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print("posunuto", n, "vynecháno", pryc)


if __name__ == "__main__":
    main()
