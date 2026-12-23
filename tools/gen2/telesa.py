"""Tělesa domů tak, jak se kreslí. 3D model města bývá o pár metrů větší než půdorys v technické mapě, takže hlídat jen půdorys nestačí:
stromy a lampy pak stojí uvnitř zdí a větve z nich trčí ven (obchodní centrum: 48 stromů)."""
import os
import sys

import numpy as np
import shapely
from shapely.strtree import STRtree

from spolecne import OUT, vystup

sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "uzly"))     # třídy uložené v reseni.pkl

AX, AZ = -2304., -1792.                                  # levý horní roh výškopisu dmr_dnes.npy ve scéně, krok 1 m
NAD_ZEMI = 1.8                                           # nižší střecha je terasa nebo dvůr na garáži, po těch se chodí [m]


class Telesa:
    def __init__(self):
        S = [(p, h) for p, h, *_ in vystup("budovy.pkl")["strechy"]] if os.path.exists(OUT + "budovy.pkl") else []
        self.p, self.h = np.array([p for p, _ in S], object), np.array([h for _, h in S], float)
        self.t, self.zem = STRtree(self.p), np.load(OUT + "dmr_dnes.npy", mmap_mode="r")
        dv = shapely.union_all([d["g"].buffer(.5) for d in vystup("uzly/reseni.pkl").get("dvory", ())])
        shapely.prepare(dv)
        self.dvory = dv

    def vyska(self, x, z):
        """Dnešní terén v soustavě scény (výška nad 300 m)."""
        j, i = np.round(np.asarray(z) - AZ).astype(int), np.round(np.asarray(x) - AX).astype(int)
        return np.asarray(self.zem[np.clip(j, 0, self.zem.shape[0] - 1), np.clip(i, 0, self.zem.shape[1] - 1)], float) - 300

    def polygony(self):
        """Obrysy těles, která opravdu stojí nad zemí (bez teras a dvorů)."""
        c = shapely.get_coordinates(shapely.point_on_surface(self.p))
        return self.p[self.h - self.vyska(c[:, 0], c[:, 1]) > NAD_ZEMI]

    def uvnitr(self, x, z, okraj=.15):
        """Je bod hlouběji než `okraj` uvnitř domu? Vrací masku a pro každý bod pořadí tělesa (−1 = venku)."""
        b = shapely.points(np.c_[x, z])
        i, k = self.t.query(b, predicate="intersects")
        ok = (self.h[k] - self.vyska(np.asarray(x)[i], np.asarray(z)[i]) > NAD_ZEMI) & (shapely.distance(shapely.boundary(self.p[k]), b[i]) > okraj)
        o = np.full(len(b), -1)
        o[i[ok]] = k[ok]
        o[shapely.contains_xy(self.dvory, x, z)] = -1
        return o >= 0, o

    def ven(self, x, z, k, o=.45):
        """Nejbližší místo venku před zdí tělesa k a jak je daleko."""
        q = shapely.get_coordinates(shapely.shortest_line(shapely.Point(x, z), shapely.boundary(self.p[k])))
        d = q[1] - q[0]
        l = max(float(np.hypot(*d)), 1e-6)
        return q[1] + d / l * o, l
