"""Tabulky a síť domů: panely stěn s okny, barvy polí, geometrie buněk a jejich zápis pro prohlížeč (domy.bin, domy.json) i pro Unreal (steny.pkl)."""
import json

import numpy as np

from spolecne import BUNKA, uloz

W_ = "/home/claude/barrandov/web/data/"


class Tab:
    """Tabulky pro shader."""

    def __init__(self):
        self.P, self.I, self.B, self.C, self.pal, self.npan = [], [], [], [], [], 0
        self.nb = self.nc = 0
        self.klic = {}

    def barva(self, c):
        c = np.clip(np.asarray(c, float), .004, .95)
        k = tuple(np.round(np.log(c) * 14).astype(int))
        if k not in self.klic:
            self.klic[k] = len(self.pal)
            self.pal.append(c)
        return self.klic[k]

    def stred(self, pole):
        """Průměrná barva pole panelu."""
        return np.array(self.pal)[pole].mean((0, 1))

    def panel(self, W, V, P, yp, nk, styl, okna, pole=None, zakl=(.6, .6, .6), spary=()):
        """okna: [x0, x1, dole, výška, druh, hloubka, příčky, posun, maska, rám, výplň]; pole: indexy palety (řádky × pásky 0,3 m)."""
        n = int(np.ceil(W / .1)) + 1
        b = np.zeros(n, np.uint8)
        for s in spary:
            if 0 <= int(s / .1) < n:
                b[int(s / .1)] = 255
        sklo = 0.
        for q, o in enumerate(okna[:250]):
            b[max(0, int(np.floor(o[0] / .1 + 1e-6))):min(n, int(np.ceil(o[1] / .1 - 1e-6)))] = q + 1
            sklo += (o[1] - o[0]) * o[3] * bin(int(o[8])).count("1") * (0 if o[4] == 6 else .85 if o[4] != 1 else .35)
        i0 = len(self.I)
        for o in okna[:250]:
            m = int(o[8])
            self.I.append([o[0], o[1], o[2], o[3], o[4], o[5], o[6], o[7], m & 65535, m >> 16, o[9], o[10]])
        if pole is None:
            pole = np.array([[self.barva(zakl)]], int)
            nx, nr = 0, 0
            pr = np.asarray(zakl, float)
        else:
            nx, nr = pole.shape[1], pole.shape[0]
            pr = self.stred(pole)
        for o in okna[:250]:                             # barevné vložky mezi okny jsou vidět i z dálky, kde se okna nekreslí
            if o[4] == 6:
                a = min(.5, (o[1] - o[0]) * o[3] * bin(int(o[8])).count("1") / max(W * V, .1))
                pr = pr * (1 - a) + np.array(self.pal[int(o[10])]) * a
        self.P.append([P, yp, W, V, i0, len(okna[:250]), self.nb, nk, self.nc, nx, nr, styl, *pr, min(.8, sklo / max(W * V, .1))])
        self.B.append(b)
        self.nb += n
        self.C.append(pole.astype(np.int32).ravel())
        self.nc += pole.size
        self.npan += 1
        return self.npan - 1


class Sit:
    """Vrcholy buňky: x, y, z, panel/barva | podél, dolů | normála, druh."""

    def __init__(self):
        self.v, self.f, self.n, self.i, self.k = [], [], [], [], 0

    def pridej(self, xyz, uv, n, druh, pid, tri):
        m = len(xyz)
        self.v.append(np.c_[xyz, np.full(m, pid)])
        self.f.append(uv)
        self.n.append(np.c_[np.broadcast_to(n, (m, 3)), np.full(m, druh)])
        self.i.append(np.asarray(tri).reshape(-1) + self.k)
        self.k += m


# --- B, C: rozvržení podle druhu domu -------------------------------------------------


def vyvoz(T, cell, lodz, STENY):
    """Binární soubor: tabulky + geometrie buněk."""
    uloz("steny.pkl", dict(steny=STENY, P=np.array(T.P, np.float32), I=np.array(T.I, np.float32), C=np.concatenate(T.C).astype(np.uint16), pal=np.array(T.pal, np.float32), lodz=np.array(lodz, np.float32)))
    pal = np.array(T.pal, np.float32)
    # paleta na nejvýš 1024 barev (index 16 bitů)
    o = b""
    adr = {}

    def blok(jm, a):
        nonlocal o
        while len(o) % 4:
            o += b"\0"
        adr[jm] = [len(o), int(a.size)]
        o += a.tobytes()
    blok("P", np.array(T.P, np.float32).ravel())
    blok("I", np.array(T.I, np.float32).ravel())
    blok("B", np.concatenate(T.B))
    blok("C", np.concatenate(T.C).astype(np.uint16))
    blok("pal", pal.ravel())
    blok("L", np.array(lodz, np.float32).ravel())
    B = []
    for (i, j), s in sorted(cell.items()):
        if not s.k:
            continue
        v, f, n, I = np.concatenate(s.v), np.concatenate(s.f), np.concatenate(s.n), np.concatenate(s.i)
        q = np.c_[(v[:, 0] - i * BUNKA + 100) * 200, (v[:, 1] + 163.84) * 200, (v[:, 2] - j * BUNKA + 100) * 200, v[:, 3]]
        q = np.round(q).astype(np.int64)
        assert q.min() >= 0 and q.max() < 65536, (i, j, q.min(0), q.max(0))
        uv = np.clip(np.round(f * 250), 0, 65535).astype(np.uint16)
        nn = np.round(np.c_[n[:, :3] * 127, n[:, 3]]).astype(np.int8)
        while len(o) % 4:
            o += b"\0"
        od = len(o)
        o += q.astype(np.uint16).tobytes() + uv.tobytes() + nn.tobytes()
        wide = len(v) > 65535
        o += I.astype(np.uint32 if wide else np.uint16).tobytes()
        B.append([i, j, od, len(v), len(I), int(wide), *[round(float(x), 2) for x in np.r_[v[:, :3].min(0), v[:, :3].max(0)]]])
    open(W_ + "domy.bin", "wb").write(o)
    json.dump(dict(t=adr, bunky=B, npan=T.npan, nit=len(T.I), nl=len(lodz)), open(W_ + "domy.json", "w"))
    print("domy.bin %.1f MB, vrcholů %d, trojúhelníků %d, barev %d, lodžií %d" % (len(o) / 1e6, sum(b[3] for b in B), sum(b[4] for b in B) // 3, len(pal), len(lodz)))
