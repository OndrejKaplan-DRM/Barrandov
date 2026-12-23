"""Druh stavby pro fasádu: skládá RÚIAN a model města, OpenStreetMap, výšku na podlaží a plochu půdorysu.

Samotný RÚIAN nestačí: supermarket je v něm „obchodní zařízení“ stejně jako dvoupatrový dům s krámy a filmový ateliér „drobná výroba“ jako dílna.
Vysoké jediné podlaží a velká plocha znamenají halu – stěnu bez oken, s vraty nebo proskleným vchodem.
"""
import sys

import numpy as np
import shapely

sys.path.insert(0, "/home/claude/barrandov/gen")
import geo  # noqa: E402

Z_OSM = {**dict.fromkeys(("apartments", "residential", "dormitory", "hotel"), "bytovy"), **dict.fromkeys(("house", "detached", "semidetached_house", "terrace", "bungalow", "semi", "villa"), "rd"),
         **dict.fromkeys(("supermarket",), "market"), **dict.fromkeys(("industrial", "warehouse", "hangar", "manufacture", "factory", "sports_hall", "sports_centre", "stable", "barn"), "hala"),
         **dict.fromkeys(("garage", "garages", "carport"), "garaz"), **dict.fromkeys(("school", "kindergarten", "university"), "skola"), **dict.fromkeys(("office", "government", "hospital"), "kancelar"),
         **dict.fromkeys(("shed", "hut", "service", "greenhouse", "roof", "farm_auxiliary", "kiosk", "transformer_tower"), "bouda"), "cabin": "chata"}


def z_ruianu(kod, p, V):
    if "rodinn" in kod:
        return "rd"
    if "rekrea" in kod:
        return "chata"
    if "bytov" in kod or "ubytov" in kod or "sociální" in kod:
        return "bytovy"
    if "garáž" in kod:
        return "garaz"
    if "činžovní" in kod or "polyfunkční" in kod:
        return "cinzovni"
    if "škol" in kod or "klinik" in kod:
        return "skola"
    if "kancel" in kod or "služby" in kod or "obchod" in kod or "strav" in kod:
        return "kancelar"
    if "výrob" in kod or "sklad" in kod or "sport" in kod:
        return "hala"
    return "rd" if p.area > 60 and V > 4.5 else "bouda"


class Druhy:
    def __init__(self):
        N, W, _ = geo.osm()
        P, self.t = [], []
        for n, t in W.values():
            if t.get("building") and len(n) > 3 and n[0] == n[-1]:
                q = [N[k][:2] for k in n if k in N]
                if len(q) > 3:
                    P.append(shapely.Polygon([(x, -y) for x, y in q]).buffer(0))
                    self.t.append(t)
        self.P = np.array(P, object)
        self.tr = shapely.STRtree(self.P)

    def znacky(self, p):
        """Značky domu v OSM, který s půdorysem sdílí aspoň dvě pětiny menší z obou ploch."""
        j = self.tr.query(p, predicate="intersects")
        if not len(j):
            return {}
        a = shapely.area(shapely.intersection(self.P[j], p))
        i = int(a.argmax())
        return self.t[j[i]] if a[i] > .4 * min(p.area, self.P[j[i]].area) else {}

    def __call__(self, kod, p, V, n=None):
        """(druh, značky OSM). V = výška stěn, n = podlaží podle evidence."""
        t = self.znacky(p)
        b, r, a = t.get("building", ""), z_ruianu(kod, p, V), p.area
        d = Z_OSM.get(b, r)
        if b in ("house", "detached") and (V > 11.5 or a > 420) or b == "residential" and a < 200 and V < 9.5:
            d = "bytovy" if V > 9.5 else "rd"
        if d == "rd" and r == "bytovy" and V > 9.5:
            d = "bytovy"
        if d == "chata" and r != "chata":
            d = r
        na_p = V / n if n else V if a > 900 else 3.2     # výška na podlaží; bez evidence je velký půdorys jeden prostor
        if "Ateliér" in t.get("name", "") or t.get("name", "").startswith("Modrá hala"):
            return "hala", t
        if t.get("shop") in ("supermarket", "doityourself", "wholesale") and a > 500:
            return "market", t
        if d == "kancelar" and ("obchod" in kod or b in ("retail", "commercial")) and a > 700 and (n or 1) <= 2 and V < 13:
            return "market", t
        if d == "hala" and n and n >= 2 and 2.7 <= na_p <= 4.7 and a < 2500:
            return "kancelar", t                         # víc běžných podlaží: provozní budova, ne hala
        if d == "kancelar" and a > 900 and na_p > 6.2 and (n or 1) <= 2 and b not in ("office", "hospital"):
            return "hala", t
        return d, t


def main():
    """Přehled: kolik staveb změnilo druh proti samotnému RÚIAN."""
    from collections import Counter

    from budovy0 import nacti_vse
    T, A = nacti_vse()
    D, C, vel = Druhy(), Counter(), []
    for k, q in T.items():
        if k not in A:
            continue
        x, z = q[..., 0] - 455400, 5542500 - q[..., 1]
        S = (x[:, 1] - x[:, 0]) * (z[:, 2] - z[:, 0]) - (x[:, 2] - x[:, 0]) * (z[:, 1] - z[:, 0])
        p = shapely.union_all(shapely.polygons(np.stack([x, z], -1)[np.abs(S) > .02]), grid_size=.01)
        if p.is_empty:
            continue
        at = A[k][0][0]
        kod, V = at.get("KOD_label") or "", float(np.ptp(q[..., 2]))
        a, (b, t) = z_ruianu(kod, p, V), D(kod, p, V, at.get("POCET_PODLAZI"))
        if a != b:
            C[a, b] += 1
            if p.area > 700:
                vel.append((round(p.area), round(p.centroid.x), round(p.centroid.y), a, b, t.get("name", "")[:24]))
    print(C.most_common(40))
    for v in sorted(vel, reverse=True)[:60]:
        print(*v, sep="|")


if __name__ == "__main__":
    main()
