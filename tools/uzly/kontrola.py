"""Kontrola hotového světa ve víceúrovňových místech. Nic neopravuje, jen měří a vypíše, co nedává smysl.

python3 kontrola.py [-v]   návratový kód 1, když je některé pravidlo porušené
"""
import json
import os
import pickle
import sys

import numpy as np
import shapely
from shapely import STRtree

import podchody
import schodiste
from spolecne import vystup
from zdroje import OUT, UZLY, X0, X1, Z0, Z1, Zdroje, uroven

W = os.environ.get("BARRANDOV_WEB", "/home/claude/barrandov/web/data/")
JEZDI = ("vozovka", "parkoviste", "zpevnena", "chodnik", "trat", "zeleznice", "stavba")


class Kontrola:
    def __init__(self):
        self.Z = Zdroje()
        self.R = pickle.load(open(UZLY + "reseni.pkl", "rb"))
        self.S = vystup("plochy.pkl")
        self.P = np.array([s[2] for s in self.S], object)
        self.t = STRtree(self.P)
        self.H = np.load(OUT + "vyska.npy", mmap_mode="r")
        self.site = json.load(open(W + "site.json", encoding="utf-8"))
        self.v = []

    def zapis(self, pravidlo, celkem, vady, mez=0, okoli=()):
        """Vady v kulisách (okoli) se vypíšou, ale pravidlo neporuší."""
        self.v.append((pravidlo, celkem, vady, mez, list(okoli)))

    @staticmethod
    def jadro(x, z):
        """Barrandov a trať k jeho hranici; východně od Hlubočep a za řekou jsou kulisy."""
        return x < 1240

    def druh(self, x, z):
        j = self.t.query(shapely.Point(x, z), predicate="intersects")
        return self.S[j[0]][0] if len(j) else None

    def zem(self, x, z):
        return float(self.H[int(np.clip(z - Z0, 0, self.H.shape[0] - 1)), int(np.clip(x - X0, 0, self.H.shape[1] - 1))])

    def silnice_pod_mosty(self):
        """Vozovka pod mostem musí na kraji mostu pokračovat dál, a to na dvou místech."""
        vady, okoli, n = [], [], 0
        for m in self.R["mosty"]:
            if m["oblast"].is_empty:
                continue
            U = shapely.union_all([g.buffer(.02) for d, g in m["plochy"] if d == "vozovka"])
            for g in shapely.get_parts(U):
                if g.is_empty or g.area < 6:
                    continue
                n += 1
                h = shapely.union_all([p.intersection(g.boundary.buffer(.1)) for d, p in m["okoli"] if d in ("vozovka", "parkoviste")])
                k = [q for q in shapely.get_parts(shapely.union_all([h.buffer(.25)])) if not q.is_empty and q.length > 3]
                if len(k) < 2:
                    (vady if self.jadro(g.centroid.x, g.centroid.y) else okoli).append("most %s: vozovka %.0f m2 u [%.0f, %.0f] má jen %d napojení" % (m["id"], g.area, g.centroid.x, g.centroid.y, len(k)))
        self.zapis("vozovka pod mostem navazuje na obou stranách", n, vady, 2, okoli)

    def svetla_vyska(self):
        vady, okoli, n = [], [], 0
        for m in self.R["mosty"]:
            for d, g in m["plochy"]:
                if d not in ("vozovka", "chodnik") or g.area < 4:
                    continue
                n += 1
                c = shapely.get_coordinates(shapely.segmentize(g.buffer(-.3).exterior, 2.)) if g.buffer(-.3).geom_type == "Polygon" and not g.buffer(-.3).is_empty else shapely.get_coordinates(g.centroid)
                lo = m["vyska"].rozsah(c[:, 0], c[:, 1])[0]
                v = float(np.percentile(lo - self.Z.vyska(c[:, 0], c[:, 1]), 25))
                if v < (3.4 if d == "vozovka" else 1.75):
                    (vady if self.jadro(g.centroid.x, g.centroid.y) else okoli).append("most %s: %s má pod mostem jen %.1f m [%.0f, %.0f]" % (m["id"], d, v, g.centroid.x, g.centroid.y))
        for p in self.R["podchody"]:
            n += 1
            l = shapely.LineString([p["konce"][0]["bod"], p["konce"][1]["bod"]])
            c = shapely.get_coordinates(shapely.line_interpolate_point(l, np.linspace(.3, .7, 5), normalized=True))
            y = np.interp(np.linspace(.3, .7, 5), [0, 1], [k["y"] for k in p["konce"]])
            v = float(np.min(self.Z.vyska(c[:, 0], c[:, 1]) - y)) - p["h"]
            if v < .2:
                vady.append("%s: strop podchodu %.1f m pod povrchem [%.0f, %.0f]" % (p["id"], v, *c[2]))
        self.zapis("světlá výška pod mosty a nad podchody", n, vady, 4, okoli)

    def schody(self):
        vady = []
        for r in self.R["ramena"]:
            dh = abs(r["y1"] - r["y0"])
            k = schodiste.pocet(r["L"], dh)
            h, v = r["L"] / k, dh / k
            if not (.125 < v < .205 and .2 < h < .62):
                vady.append("rameno [%.0f, %.0f]: stupeň %.2f × %.2f m" % (*r["a"], v, h))
        self.zapis("rozměry stupňů schodišť", len(self.R["ramena"]), vady, 12)

    def cesty(self):
        """Auta jezdí po zpevněném povrchu a bez skoků ve výšce."""
        vady, n = [], 0
        for e in self.site["edges"]:
            q = np.array([[x, -z, y] for x, z, y, *_ in e[7]])
            m = (q[:, 0] > X0 + 5) & (q[:, 0] < X1 - 5) & (q[:, 1] > Z0 + 5) & (q[:, 1] < Z1 - 5)
            if not m.all() or len(e) > 13:
                continue
            n += 1
            l = np.hypot(*np.diff(q[:, :2], axis=0).T)
            s = np.abs(np.diff(q[:, 2])) / np.maximum(l, .5)
            if e[10] and (s[l > 2] > .22).any():
                vady.append("hrana u [%.0f, %.0f] (most/tunel): sklon %.0f %%" % (*q[len(q) // 2, :2], s.max() * 100))
            if not e[10]:
                L = shapely.LineString(q[:, :2])
                c = shapely.get_coordinates(shapely.line_interpolate_point(L, np.arange(1.5, max(L.length - 1.5, 1.6), 3.)))
                d = [self.druh(*p) for p in c]
                zle = np.mean([k not in JEZDI for k in d]) if d else 0
                if zle > .34 and len(d) > 3:
                    vady.append("hrana u [%.0f, %.0f]: %.0f %% mimo vozovku (%s)" % (*c[len(c) // 2], zle * 100, max(set(d), key=d.count)))
        self.zapis("auta jedou po vozovce a plynule", n, vady, 40)

    def predmety(self):
        """Lampy, lavičky a koše nesmí stát na schodech, v rampách a průchodech."""
        O = json.load(open(W + "objekty.json", encoding="utf-8"))
        z = json.load(open(W + "uzly.json", encoding="utf-8"))["zakaz"]
        t = STRtree([shapely.Polygon(np.reshape(p, (-1, 2))) for p in z])
        vady, n = [], 0
        for k in ("lampy", "lavicky", "kose", "trideny", "skrine", "busstop"):
            for o in O[k]:
                n += 1
                if len(t.query(shapely.Point(o[0], -o[1]), predicate="intersects")):
                    vady.append("%s [%.0f, %.0f]" % (k, o[0], -o[1]))
        self.zapis("předměty mimo schody, rampy a průchody", n, vady, 0)

    def dvere(self):
        V = json.load(open(W + "vchody.json", encoding="utf-8"))["v"]
        t = STRtree([v["plocha"].buffer(-.2) for v in self.R["pruchody"]])
        vady = ["vchod [%.0f, %.0f] stojí v otvoru průchodu" % (v[0], v[1]) for v in V if len(t.query(shapely.Point(v[0], v[1]), predicate="intersects"))]
        for v in V:
            if X0 < v[0] < X1 and Z0 < v[1] < Z1:
                n = np.array([np.sin(v[3]), np.cos(v[3])])
                g = self.zem(v[0] + n[0] * 3.2, v[1] + n[1] * 3.2) + .12
                if abs(v[2] - g) > 2.6:
                    vady.append("vchod [%.0f, %.0f]: práh %.1f m od terénu" % (v[0], v[1], v[2] - g))
        self.zapis("vchody dosažitelné z terénu", len(V), vady, 40)

    def podchod_cely(self):
        """Podchod: dno obou ramp navazuje na tubus a rampa vychází na povrch."""
        vady = []
        for p in self.R["podchody"]:
            for k in p["konce"]:
                for z in k.get("zarezy", ()):
                    q = z["o"] + z["e"] * (z["u1"] + 1.5) + z["n"] * (z["v0"] + z["v1"]) / 2
                    d = abs(self.zem(*q) - z["y1"])
                    if d > .6:
                        vady.append("%s: rampa končí %.1f m od povrchu [%.0f, %.0f]" % (p["id"], d, *q))
                    s = (z["y1"] - z["y0"]) / max(z["u1"] - z["um"], 1)
                    if s > .2 and not any(b[2] == "schody" for b in z["profil"]):
                        vady.append("%s: rampa se sklonem %.0f %% bez schodů" % (p["id"], s * 100))
                    if podchody.obrys(z).area < 8:
                        vady.append("%s: zářez jen %.0f m2" % (p["id"], podchody.obrys(z).area))
        self.zapis("rampy podchodů", len(self.R["podchody"]), vady, 3)

    def domy(self):
        """Stěny domů musí mířit ven, jinak je vidět skrz dům dovnitř."""
        B = vystup("budovy.pkl")
        U = {}
        for s in B["strechy"]:
            U.setdefault(s[2], []).append(s[0])
        ven, dov, W_ = {}, {}, {}
        for w in B["info"]:
            W_.setdefault(w["b"], []).append(w)
        vady = []
        for b, ws in W_.items():
            if b not in U:
                continue
            g = shapely.union_all([shapely.make_valid(p) for p in U[b]]).buffer(.02)
            q = np.array([np.array(w["ex"]) * (w["u0"] + w["sir"] / 2) + np.array(w["n"]) * w["d"] for w in ws])
            n = np.array([w["n"] for w in ws])
            a = np.array([w["sir"] * max(.1, w["y1"] - w["g"]) for w in ws])
            i, o = (shapely.contains_xy(g, *(q + n * s).T) for s in (.25, -.25))
            if a[i & ~o].sum() > a[o & ~i].sum() + 3:
                vady.append("dům %s [%.0f, %.0f] je naruby" % (b, *q.mean(0)))
        self.zapis("stěny domů míří ven", len(W_), vady, 8)

    def dvojite(self):
        """Dvě stěny různých hmot v téže rovině přes sebe na obrazovce problikávají."""
        G = {}
        for w in vystup("budovy.pkl")["info"]:
            G.setdefault(round(np.degrees(np.arctan2(*w["n"])) / 1.5), []).append(w)
        vady, n = [], 0
        for L in G.values():
            L.sort(key=lambda w: w["d"])
            n += len(L)
            for i, a in enumerate(L):
                for b in L[i + 1:]:
                    if b["d"] - a["d"] > .03:
                        break
                    if a["b"] != b["b"] and np.abs(np.subtract(a["n"], b["n"])).sum() < .01 and min(a["u0"] + a["sir"], b["u0"] + b["sir"]) - max(a["u0"], b["u0"]) > 1.5:
                        q = np.array(a["ex"]) * (a["u0"] + a["sir"] / 2) + np.array(a["n"]) * a["d"]
                        vady.append("stěny domů %s a %s přes sebe [%.0f, %.0f]" % (a["b"], b["b"], *q))
        self.zapis("stěny dvou hmot v jedné rovině", n, vady, 5)

    def koruny(self):
        """Na mostovkách nerostou stromy."""
        b = np.fromfile(W + "stromy.bin", np.dtype([("x", "<i2"), ("n", "<i2"), ("h", "u1"), ("r", "u1"), ("k", "u1"), ("t", "u1")]))
        M = shapely.union_all([m["mostovka"].buffer(-.5) for m in self.R["mosty"]])
        n, q = len(b), np.c_[b["x"], b["n"]] / 10.
        z = shapely.contains_xy(M, q[:, 0], -q[:, 1])
        self.zapis("na mostech nerostou stromy", n, ["strom na mostovce [%.0f, %.0f]" % (x, -y) for x, y in q[z]], 3)

    def vse(self, ukaz=False):
        for f in (self.silnice_pod_mosty, self.svetla_vyska, self.schody, self.cesty, self.predmety, self.dvere, self.podchod_cely, self.domy, self.dvojite, self.koruny):
            f()
        zle = 0
        for p, n, v, mez, ok_ in self.v:
            ok = len(v) <= mez
            zle += not ok
            print("%s %-48s %5d míst, %3d vad (mez %d)%s" % ("✓" if ok else "✗", p, n, len(v), mez, ", v kulisách %d" % len(ok_) if ok_ else ""))
            for r in v[:None if ukaz else 4]:
                print("      ", r)
        json.dump([dict(pravidlo=p, mist=n, vady=v, mez=m, kulisy=k) for p, n, v, m, k in self.v], open(UZLY + "kontrola.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        return zle


if __name__ == "__main__":
    sys.exit(1 if Kontrola().vse("-v" in sys.argv) else 0)
