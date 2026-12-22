"""Společný základ sond: data světa, hlášení nálezů se srovnáním proti minulému běhu, pohledy na nálezy.

Sonda = skript, který projede celou oblast, změří odchylky od pravidel a vypíše místa. Nálezy ukládá do v2/sondy/<jméno>.json,
souhrn (počty podle druhu) do docs/sondy/<jméno>.json, aby bylo v gitu vidět, kolik vad která verze měla.
"""
import json
import math
import os
import sys
import time
from functools import cached_property

import numpy as np
import shapely
from shapely import STRtree

ZDE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(ZDE, "..", "gen2"), os.path.join(ZDE, "..", "uzly")]
from spolecne import DATA, O, OUT, T, X0, X1, Z0, Z1, nacti, vystup  # noqa: E402, F401

WEB = os.environ.get("BARRANDOV_WEB", "/home/claude/barrandov/web/data/")
SONDY = OUT + "sondy/"
HRANICE = 1240                                           # dál na východ jsou kulisy (Hlubočepy, řeka, Braník)


class Svet:
    """Líně načtená data světa (souřadnice scény: x východ, z jih, metry)."""

    @cached_property
    def plochy(self):
        return vystup("plochy.pkl")

    def druh(self, *d):
        return np.array([p for k, _, p in self.plochy if k in d], object)

    @cached_property
    def trida_r(self):
        return np.load(OUT + "trida.npy", mmap_mode="r")

    def trida(self, x, z):
        """Druh povrchu (jméno) v bodech; rastr po půl metru."""
        i, j = ((np.asarray(x) - X0) * 2).astype(int), ((np.asarray(z) - Z0) * 2).astype(int)
        r = self.trida_r
        m = (i >= 0) & (j >= 0) & (i < r.shape[1]) & (j < r.shape[0])
        k = np.where(m, r[np.clip(j, 0, r.shape[0] - 1), np.clip(i, 0, r.shape[1] - 1)], 0).astype(int) - 1
        return JMENA[k]

    @cached_property
    def H(self):
        return np.load(OUT + "vyska.npy")

    def vyska(self, x, z):
        H = self.H
        a, b = np.clip(np.asarray(x, float) - X0 - .5, 0, H.shape[1] - 1.001), np.clip(np.asarray(z, float) - Z0 - .5, 0, H.shape[0] - 1.001)
        i, j = a.astype(int), b.astype(int)
        f, g = a - i, b - j
        return (H[j, i] * (1 - f) + H[j, i + 1] * f) * (1 - g) + (H[j + 1, i] * (1 - f) + H[j + 1, i + 1] * f) * g

    def json(self, jm):
        with open(WEB + jm + ".json", encoding="utf-8") as f:
            return json.load(f)

    @cached_property
    def sit(self):
        return self.json("site")

    @cached_property
    def objekty(self):
        return self.json("objekty")

    @cached_property
    def vchody(self):
        return self.json("vchody")

    @cached_property
    def stromy(self):
        """Pole x, z, h (výška), r (koruna), k (jehličnan) podle web/data/stromy.bin."""
        d = np.fromfile(WEB + "stromy.bin", np.dtype([("x", "<i2"), ("n", "<i2"), ("h", "u1"), ("r", "u1"), ("k", "u1"), ("t", "u1")]))
        return dict(x=d["x"] / 10., z=-d["n"] / 10., h=d["h"] / 8., r=d["r"] / 20., k=d["k"], t=d["t"])

    @cached_property
    def orto(self):
        """Letní a mimovegetační letecký snímek po 10 cm (dlaždice): orto(x0, z0, x1, z1, 'z'|'l') → BGR."""
        import cv2

        def vyrez(x0, z0, x1, z1, v="z"):
            a0, a1, b0, b1 = int((x0 + 1843.2) * 10), int((x1 + 1843.2) * 10), int((z0 + 1228.8) * 10), int((z1 + 1228.8) * 10)
            o = np.zeros((b1 - b0, a1 - a0, 3), np.uint8)
            for i in range(a0 // 2048, (a1 - 1) // 2048 + 1):
                for j in range(b0 // 2048, (b1 - 1) // 2048 + 1):
                    f = DATA + "orto10/%s_%d_%d.jpg" % (v, i, j)
                    if not os.path.exists(f):
                        continue
                    if f not in self._dl:
                        if len(self._dl) > 24:
                            self._dl.pop(next(iter(self._dl)))
                        self._dl[f] = cv2.imread(f)
                    im = self._dl[f]
                    u0, u1, v0, v1 = max(a0, i * 2048), min(a1, i * 2048 + 2048), max(b0, j * 2048), min(b1, j * 2048 + 2048)
                    o[v0 - b0:v1 - b0, u0 - a0:u1 - a0] = im[v0 - j * 2048:v1 - j * 2048, u0 - i * 2048:u1 - i * 2048]
            return o
        self._dl = {}
        return vyrez


JMENA = np.array([k for k, _ in sorted(T.items(), key=lambda q: q[1])] + ["mimo"], object)
JMENA = np.r_[JMENA[:-1], ["mimo"] * 2] if len(JMENA) < 2 else JMENA


class Zprava:
    """Nálezy jedné sondy."""

    def __init__(self, jmeno):
        self.jmeno, self.N, self.M, self.t = jmeno, [], {}, time.time()
        os.makedirs(SONDY, exist_ok=True)

    def nalez(self, druh, x, z, hodnota=0., popis="", smer=None, **k):
        self.N.append(dict(druh=druh, x=round(float(x), 1), z=round(float(z), 1), hodnota=round(float(hodnota), 2), popis=popis, smer=None if smer is None else [round(float(v), 2) for v in smer], **k))

    def mira(self, jm, hodnota, jednotka="", pravidlo=""):
        self.M[jm] = dict(hodnota=round(float(hodnota), 3), jednotka=jednotka, pravidlo=pravidlo)

    def uloz(self, kolik=6):
        f = SONDY + self.jmeno + ".json"
        s = os.path.join(ZDE, "..", "..", "docs", "sondy")
        os.makedirs(s, exist_ok=True)
        s = os.path.join(s, self.jmeno + ".json")
        pred = json.load(open(s, encoding="utf-8")) if os.path.exists(s) else {}
        D = {}
        for n in self.N:
            D.setdefault(n["druh"], []).append(n)
        print("== sonda %s · %.0f s" % (self.jmeno, time.time() - self.t))
        for k, v in self.M.items():
            p = pred.get("miry", {}).get(k, {}).get("hodnota")
            print("   %-46s %10s %s%s   %s" % (k, v["hodnota"], v["jednotka"], "" if p is None or p == v["hodnota"] else "  (bylo %s)" % p, v["pravidlo"]))
        souhrn = {}
        for d, L in D.items():
            u = [n for n in L if n["x"] < HRANICE]
            souhrn[d] = [len(u), len(L) - len(u)]
        for d in {**pred.get("nalezy", {}), **souhrn}:
            a, p = souhrn.get(d, [0, 0]), pred.get("nalezy", {}).get(d)
            print(" %s %-46s %5d%s   v kulisách %d" % ("·" if a[0] else "✓", d, a[0], "" if p is None or p[0] == a[0] else " (bylo %d)" % p[0], a[1]))
            for n in sorted((n for n in D.get(d, []) if n["x"] < HRANICE), key=lambda n: -abs(n["hodnota"]))[:kolik]:
                print("       [%.0f, %.0f] %s %s" % (n["x"], n["z"], n["hodnota"], n["popis"]))
        zapis(self.jmeno, pred.get("nalezy", {}), souhrn)
        json.dump(self.N, open(f, "w", encoding="utf-8"), ensure_ascii=False)
        json.dump(dict(miry=self.M, nalezy=souhrn), open(s, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        return D


def zapis(sonda, pred, ted):
    """Změnu počtu nálezů zapíše sonda do deníku sama; na paměť člověka ani AI se nespoléhá."""
    import subprocess
    std = os.environ.get("STD", "/home/claude/standards/scripts/std.py")
    zm = ["%s %d → %d" % (d, pred.get(d, [0])[0], ted.get(d, [0])[0]) for d in {**pred, **ted} if pred.get(d, [0])[0] != ted.get(d, [0])[0]]
    if zm and os.path.exists(std):
        hor = sum(ted.get(d, [0])[0] for d in {**pred, **ted}) > sum(q[0] for q in pred.values()) if pred else False
        subprocess.run([sys.executable, std, "log", "test", "Sonda %s: %s" % (sonda, "; ".join(zm)[:170]), "--res", "mixed" if hor else "ok", "--tags", "sondy,auto-zapis", "--repo", os.path.join(ZDE, "..", "..")],
                       stdout=subprocess.DEVNULL, check=False)


def pohled(x, z, smer=None, dal=9., vys=1.7, fov=64, hod=13., bok=0., dolu=.4, n=2):
    """Pohled chodce nebo řidiče na nález: stojí dal metrů před ním proti směru."""
    s = np.array(smer if smer is not None else (0., -1.), float)
    s /= max(np.hypot(*s), 1e-6)
    e = np.array([x, z]) - s * dal + np.array([-s[1], s[0]]) * bok
    return dict(eye=[round(float(e[0]), 2), round(float(e[1]), 2), vys], look=[round(float(x), 2), dolu, round(float(z), 2)], fov=fov, time=[2026, 5, 18, hod], w="polojasno", n=n)


def shora(x, z, vys=34., n=2, hod=13.):
    """Pohled dronu kolmo dolů (nepatrně zešikma kvůli orientaci: nahoře sever)."""
    return dict(pos=[round(float(x), 1), None, round(float(z) + .5, 1)], vysnad=vys, look=[round(float(x), 1), 0, round(float(z), 1)], fov=60, time=[2026, 5, 18, hod], w="jasno", n=n)


def smer_osy(P, i, okno=2):
    a, b = P[max(0, i - okno)], P[min(len(P) - 1, i + okno)]
    d = np.asarray(b[:2], float) - np.asarray(a[:2], float)
    return d / max(np.hypot(*d), 1e-6)


def uhel(a, b):
    """Nejmenší úhel mezi dvěma přímkami ve stupních (0–90)."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    c = abs(float(a @ b)) / max(np.hypot(*a) * np.hypot(*b), 1e-9)
    return math.degrees(math.acos(min(1., c)))
