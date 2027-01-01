"""Vývoz světa verze 2 pro Unreal Engine: povrch po druzích, domy se skutečnými otvory oken a lodžií, stavby.

Čte mezivýsledky z v2/ (tin/*.npz, steny.pkl, stavby_sit.pkl) a web/data/domy.bin, píše Zdroj/site/*.msh.gz (cm, osy Unrealu X východ, Y jih, Z nahoru).
Podrobně jen jádro (JADRO), dál jednodušší síť povrchu a okna bez ostění.
python3 export_svet2.py [povrch] [domy] [stavby]
"""
import glob
import gzip
import json
import os
import pickle
import re
import struct
import sys
import time

import numpy as np
import shapely

ZDE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(ZDE, "..", "gen2"))
from mat import MAT  # noqa: E402
from spolecne import BUNKA, OUT  # noqa: E402

UE = os.environ.get("BARRANDOV_UE", "/home/claude/ue/BarrandovUE") + "/Zdroj/"
W = os.environ.get("BARRANDOV_WEB", "/home/claude/barrandov/web/data/")
JADRO = (-1280, -448, 960, 896)                          # x0, z0, x1, z1
RODINA = {}
for r, m in dict(trava="trava louka travnata_trat umela", les="les pole hlina dno", asfalt="asfalt chodnik trat_asfalt bila zluta modra",
                 dlazba="ikona parketa dlazdice kostky hmat tvarnice koleje_kostky koleje_cihla ruzova cervena svetla", beton="beton zlab obrubnik lem tartan antuka koleje_panel guma_modra guma_okr guma_zelena", sterk="mlat sterk pisek").items():
    for q in m.split():
        RODINA[MAT.index(q)] = r


def al(n):
    return (n + 3) & ~3


def zapis(jmeno, dily):
    """dily: [(materiál, P m scéna (x, y nahoru, z), UV, I, N scéna, C 0–1 (barva lineární, drsnost))] → .msh.gz; pořadí vrcholů podle normály."""
    H, B, o, tri = dict(dily=[]), [], 0, 0
    for m, P, U, I, N, C in dily:
        I = np.asarray(I, np.uint32).reshape(-1, 3)
        if not len(I):
            continue
        P = np.asarray(P, np.float32)[:, [0, 2, 1]] * 100
        N = np.asarray(N, np.float32)[:, [0, 2, 1]]
        a, b, c = P[I[:, 0]], P[I[:, 1]], P[I[:, 2]]
        n = np.cross(c - a, b - a)
        I = I[(n ** 2).sum(1) > 1e-4]
        n = n[(n ** 2).sum(1) > 1e-4]
        s = (n * (N[I[:, 0]] + N[I[:, 1]] + N[I[:, 2]])).sum(1) < 0
        I[s] = I[s][:, [0, 2, 1]]
        H["dily"].append(dict(m=m, nv=len(P), ni=int(I.size), o=o, e=0))
        for q in (P.astype("<f4"), np.asarray(U, "<f4"), I.astype("<u4"), np.clip(np.round(N * 127), -127, 127).astype("i1"), np.clip(np.round(np.asarray(C) * 255), 0, 255).astype("u1")):
            q = q.tobytes()
            q += b"\0" * (al(len(q)) - len(q))
            B.append(q)
            o += len(q)
        tri += len(I)
    if not tri:
        return 0
    h = json.dumps(H).encode()
    h += b" " * (al(len(h)) - len(h))
    with open(UE + "site/" + jmeno + ".msh.gz", "wb") as f:
        f.write(gzip.compress(struct.pack("<I", len(h)) + h + b"".join(B), 6))
    return tri


def uklid(vzor):
    for f in glob.glob(UE + "site/" + vzor + ".msh.gz"):
        os.remove(f)


def v_jadru(i, j):
    x, z = i * BUNKA + 64, j * BUNKA + 64
    return JADRO[0] < x < JADRO[2] and JADRO[1] < z < JADRO[3]


# --- povrch ----------------------------------------------------------------------------
def barvy_povrchu():
    """Albedo a drsnost materiálů z aplikace (src/povrch.js), ať mají obě verze stejné barvy."""
    s = open(os.path.join(ZDE, "..", "..", "src", "povrch.js"), encoding="utf-8").read()
    T = {}
    for jm, v in re.findall(r"\['(\w+)', ([^\]]+)\]", s[s.index("const MT"):s.index("export const TRIDA")]):
        T[jm] = [float(x) for x in v.split(",")[:4]]
    return np.array([T[m] for m in MAT])


def povrch():
    uklid("teren_*")
    C = barvy_povrchu()
    fam = np.array([sorted(set(RODINA.values())).index(RODINA[k]) for k in range(len(MAT))])
    jm = sorted(set(RODINA.values()))
    n = t = 0
    for f in sorted(glob.glob(OUT + "tin/*.npz")):
        i, j = map(int, re.search(r"(-?\d+)_(-?\d+)\.npz", f).groups())
        z = np.load(f)
        l = 0 if v_jadru(i, j) else 1
        if "v%d" % l not in z:
            l = 2
            if "v2" not in z:
                continue
        v, I = z["v%d" % l].astype(np.float64), z["i%d" % l].reshape(-1, 3)
        if not len(I):
            continue
        P = np.c_[v[:, 0] / 500 + i * BUNKA, v[:, 1] / 200, v[:, 2] / 500 + j * BUNKA]
        nx, nz = v[:, 5] / 127, v[:, 6] / 127
        N = np.c_[nx, np.sqrt(np.maximum(0, 1 - nx * nx - nz * nz)), nz]
        m = v[:, 3].astype(int)
        uhel = v[:, 4] / 256 * 2 * np.pi
        co, si = np.cos(uhel), np.sin(uhel)
        U = np.c_[P[:, 0] * co + P[:, 2] * si, -P[:, 0] * si + P[:, 2] * co]      # dlažba podle směru cesty
        d = []
        g = fam[m[I[:, 0]]]
        for k in np.unique(g):
            u, inv = np.unique(I[g == k], return_inverse=True)
            d.append(("p_" + jm[k], P[u], U[u], inv.reshape(-1, 3), N[u], C[m[u]]))
        t += zapis("teren_%d_%d" % (i, j), d)
        n += 1
    print("povrch: buněk", n, "trojúhelníků", t)


# --- domy ------------------------------------------------------------------------------
class Dil:
    def __init__(self):
        self.d = {}

    def pridej(self, m, P, U, I, n, c):
        k = self.d.setdefault(m, [[], [], [], [], [], 0])
        k[0].append(P)
        k[1].append(U)
        k[2].append(np.asarray(I) + k[5])
        k[3].append(np.broadcast_to(n, (len(P), 3)))
        k[4].append(np.broadcast_to(c, (len(P), 4)))
        k[5] += len(P)

    def ctyr(self, m, p, n, c, uv=((0, 0), (1, 0), (1, 1), (0, 1))):
        self.pridej(m, np.asarray(p, float), np.asarray(uv, float), [[0, 1, 2], [0, 2, 3]], n, c)

    def vse(self):
        return [(m, *(np.concatenate(q) for q in k[:5])) for m, k in self.d.items()]


def obdelniky(F):
    """Mřížka barev (řádky × sloupce) → obdélníky stejné barvy: (sloupec od, do, řádek od, do, barva)."""
    h, w = F.shape
    vol = np.ones((h, w), bool)
    o = []
    for y in range(h):
        x = 0
        while x < w:
            if not vol[y, x]:
                x += 1
                continue
            c, x1 = F[y, x], x
            while x1 < w and vol[y, x1] and F[y, x1] == c:
                x1 += 1
            y1 = y + 1
            while y1 < h and vol[y1, x:x1].all() and (F[y1, x:x1] == c).all():
                y1 += 1
            vol[y:y1, x:x1] = False
            o.append((x, x1, y, y1, int(c)))
            x = x1
    return o


def okna_steny(p, I):
    """Otvory z tabulky panelu: (x0, x1, horní, dolní hloubka pod korunou, druh, hloubka, okno, patro)."""
    P, yp = p[0], p[1]
    i0, n = int(p[4]), int(p[5])
    for q, o in enumerate(I[i0:i0 + n]):
        mk = int(o[8]) | int(o[9]) << 16
        for kk in range(31):
            if mk >> kk & 1:
                s = yp + o[7] + kk * P - o[2]
                yield float(o[0]), float(o[1]), float(s - o[3]), float(s), int(o[4]), float(o[5]), q, kk


def domy():
    uklid("dum_*")
    S = pickle.load(open(OUT + "steny.pkl", "rb"))
    PT, IT, CT, pal = S["P"], S["I"], S["C"], S["pal"]
    B = {}
    t0 = time.time()
    n_ok = 0
    for pid, b, ex, n, u0, sv, d, uv in S["steny"]:
        p = PT[pid]
        n3 = np.array([n[0], 0, n[1]], float)
        bod = lambda u, v, h=0.: np.stack([ex[0] * (u0 + u) + n[0] * (d + h), sv - v, ex[1] * (u0 + u) + n[1] * (d + h)], -1)
        T = shapely.polygons(uv)
        T = T[shapely.area(T) > 1e-4]
        if not len(T):
            continue
        g = shapely.union_all(shapely.set_precision(T, .002), grid_size=.002)
        if g.is_empty or g.area < 1e-3:
            continue
        c = shapely.get_coordinates(g.centroid)[0]
        m = bod(c[0], c[1])
        ij = (int(m[0] // BUNKA), int(m[2] // BUNKA))
        D = B.setdefault(ij, Dil())
        jad = v_jadru(*ij)
        O = [o for o in okna_steny(p, IT) if g.contains(shapely.box(o[0] + .02, o[2] + .02, o[1] - .02, o[3] - .02))]
        for x0, x1, v0, v1, dr, _, q, _ in O:            # barevná výplň mezi okny: deska centimetr před zdí
            if dr == 6:
                D.ctyr("stena", [bod(x0, v1, .012), bod(x1, v1, .012), bod(x1, v0, .012), bod(x0, v0, .012)], n3, [*pal[int(IT[int(p[4]) + q][11])], .6], ((x0, v1), (x1, v1), (x1, v0), (x0, v0)))
        O = [o for o in O if o[4] != 6]
        n_ok += len(O)
        zed = g
        if jad and O:
            zed = shapely.difference(g, shapely.union_all([shapely.box(o[0], o[2], o[1], o[3]) for o in O]), grid_size=.002)
        nx, nr = int(p[9]), int(p[10])
        P, yp = float(p[0]), float(p[1])
        if nx:
            F = CT[int(p[8]):int(p[8]) + nx * nr].reshape(nr, nx)
            if not jad:
                F = F[:, :1] * 0 + int(np.bincount(F.ravel()).argmax())
            # řádek 2k je horní část patra k, 2k+1 parapetní pás 0,9 m nad podlahou
            hr = np.array([yp + (r // 2 - 1) * P if r % 2 == 0 else yp + (r // 2) * P - .9 for r in range(nr)] + [1e3])
            hr[0] = -1e3
            kr = np.r_[-1e3, np.arange(1, F.shape[1]) * .3, 1e3]
            KU = [(kr[x0], hr[y0], kr[x1], hr[y1], pal[c]) for x0, x1, y0, y1, c in obdelniky(F)]
        else:
            KU = [(-1e3, -1e3, 1e3, 1e3, pal[CT[int(p[8])]])]
        for x0, y0, x1, y1, ba in KU:
            q = zed if len(KU) == 1 else shapely.intersection(zed, shapely.box(x0, y0, x1, y1), grid_size=.002)
            for r in shapely.get_parts(q):
                if r.geom_type != "Polygon" or r.area < .003:
                    continue
                a = shapely.get_coordinates(shapely.get_parts(shapely.constrained_delaunay_triangles(r))).reshape(-1, 4, 2)[:, :3].reshape(-1, 2)
                k, inv = np.unique(np.round(a, 3), axis=0, return_inverse=True)
                D.pridej("stena", bod(k[:, 0], k[:, 1]), np.c_[u0 + k[:, 0], sv - k[:, 1]], inv.reshape(-1, 3), n3, [*ba, .86])
        zakl = pal[CT[int(p[8])]] if not nx else np.array(p[12:15])
        e3 = np.array([ex[0], 0, ex[1]], float)
        for x0, x1, v0, v1, dr, hl, q, kk in O:
            w, h = x1 - x0, v1 - v0
            s = ((q * 7919 + kk * 104729 + pid * 15485863) % 251) / 250
            hl = (1.25 if dr == 1 else .13) if jad else -.02
            uvo = ((0, 1), (1, 1), (1, 0), (0, 0))
            if jad:
                bo = [*np.minimum(1, np.array(zakl) * (.95 if dr != 1 else .9)), .88]
                for (a, c0), (a2, c2), nn in (((x0, v0), (x0, v1), e3), ((x1, v1), (x1, v0), -e3), ((x1, v0), (x0, v0), np.array([0, -1., 0])), ((x0, v1), (x1, v1), np.array([0, 1., 0]))):
                    D.ctyr("stena", [bod(a, c0), bod(a2, c2), bod(a2, c2, -hl), bod(a, c0, -hl)], nn, bo, ((a, c0), (a2, c2), (a2 + hl, c2), (a + hl, c0)))
            if dr == 1 and jad:                          # lodžie: zadní stěna, balkonové dveře a okno
                D.ctyr("stena", [bod(x0, v1, -hl), bod(x1, v1, -hl), bod(x1, v0, -hl), bod(x0, v0, -hl)], n3, bo, ((x0, v1), (x1, v1), (x1, v0), (x0, v0)))
                dv = min(.92, w * .42)
                vl = s < .5
                D0 = x0 + .12 if vl else x1 - .12 - dv
                for a, b2, y0, y1 in ((D0, D0 + dv, v1 - .06, v1 - 2.2), *([(D0 + dv + .14, x1 - .2, v1 - .82, v1 - 2.2)] if vl and w > 1.9 else [(x0 + .2, D0 - .14, v1 - .82, v1 - 2.2)] if w > 1.9 else [])):
                    D.ctyr("okna", [bod(a, y0, -hl + .03), bod(b2, y0, -hl + .03), bod(b2, y1, -hl + .03), bod(a, y1, -hl + .03)], n3, [s, 0, min(1, (b2 - a) / 6), min(1, (y0 - y1) / 4)], uvo)
                continue
            D.ctyr("okna", [bod(x0, v1, -hl), bod(x1, v1, -hl), bod(x1, v0, -hl), bod(x0, v0, -hl)], n3, [s, 0, min(1, w / 6), min(1, h / 4)], uvo)
            if jad:                                      # plechový parapet
                k = [bod(x0 - .04, v1 + .0, .05), bod(x1 + .04, v1 + .0, .05), bod(x1 + .04, v1 - .02, -hl), bod(x0 - .04, v1 - .02, -hl)]
                D.ctyr("vrchol", k, np.array([0, 1., 0]), [.55, .56, .57, .45])
                D.ctyr("vrchol", [bod(x0 - .04, v1 + .035, .05), bod(x1 + .04, v1 + .035, .05), k[1], k[0]], n3, [.5, .51, .52, .45])
    # zábradlí lodžií a balkonů: [x, podlaha, z, úhel, šířka, výška plné výplně, barva, náhoda]
    for x, y, z, a, w, pr, zi, _ in S["lodz"]:
        D = B.get((int(x // BUNKA), int(z // BUNKA)))
        if D is None:
            continue
        n = np.array([np.sin(a), 0, np.cos(a)])
        e = np.array([n[2], 0, -n[0]])
        o = np.array([x, y, z]) + n * .04
        r = lambda u, v: o + e * u + np.array([0, v, 0])
        ba = [*np.clip(pal[int(zi)] if 0 <= int(zi) < len(pal) else (.5, .5, .5), 0, 1), .6]
        if pr > .05:
            D.ctyr("vrchol", [r(-w / 2, .06), r(w / 2, .06), r(w / 2, pr + .1), r(-w / 2, pr + .1)], n, ba)
        else:
            D.ctyr("plot", [r(-w / 2, .06), r(w / 2, .06), r(w / 2, 1.), r(-w / 2, 1.)], n, [.45, .47, .48, .5], ((0, 0), (w, 0), (w, .95), (0, .95)))
        D.ctyr("vrchol", [r(-w / 2, 1.), r(w / 2, 1.), r(w / 2, 1.06), r(-w / 2, 1.06)], n, [.42, .43, .44, .45])
    # střechy, atiky a ostatní plochy beze změny z domy.bin
    from budovy import DRUH
    j = json.load(open(W + "domy.json"))
    b = np.fromfile(W + "domy.bin", np.uint8)
    for i, jj, o, nv, ni, wide, *_ in j["bunky"]:
        q = b[o:o + nv * 8].view(np.uint16).reshape(-1, 4)
        uv = b[o + nv * 8:o + nv * 12].view(np.uint16).reshape(-1, 2) / 250.
        nn = b[o + nv * 12:o + nv * 16].view(np.int8).reshape(-1, 4)
        I = b[o + nv * 16:o + nv * 16 + ni * (4 if wide else 2)].view(np.uint32 if wide else np.uint16).reshape(-1, 3).astype(np.int64)
        I = I[nn[I[:, 0], 3] != DRUH["stena"]]
        if not len(I):
            continue
        u, inv = np.unique(I, return_inverse=True)
        P = np.c_[q[u, 0] / 200 - 100 + i * BUNKA, q[u, 1] / 200 - 163.84, q[u, 2] / 200 - 100 + jj * BUNKA]
        c = np.c_[pal[np.minimum(q[u, 3], len(pal) - 1)], np.full(len(u), .9)]
        D = B.setdefault((i, jj), Dil())
        k = D.d.setdefault("krytina", [[], [], [], [], [], 0])
        for a, v in zip(k, (P, uv[u], inv.reshape(-1, 3) + k[5], nn[u, :3] / 127., c)):
            a.append(v)
        k[5] += len(u)
    t = sum(zapis("dum_%d_%d" % k, D.vse()) for k, D in B.items())
    print("domy: buněk", len(B), "otvorů", n_ok, "trojúhelníků", t, "%.0f s" % (time.time() - t0))


# --- stavby ----------------------------------------------------------------------------
def stavby():
    uklid("pevne_*")
    uklid("stavby_*")
    from stavitel import DRUH
    jm = {v: k for k, v in DRUH.items()}
    MA = dict(sklo="sklo", plexi="sklo", pletivo="plot", tyce="plot", tahokov="plot", derovana="plot", svitidlo="svit")
    DRS = dict(kov=.45, sklo=.1, drevo=.8, hladka=.6, trapez=.5)
    B = {}
    for i, j, _, P, U, N, C, I in pickle.load(open(OUT + "stavby_sit.pkl", "rb")):
        D = B.setdefault((i, j), {})
        I = I.reshape(-1, 3)
        dr = N[I[:, 0], 3].astype(int)
        for k in np.unique(dr):
            u, inv = np.unique(I[dr == k], return_inverse=True)
            b = (C[u, :3] / 255.) ** 2.2
            m = MA.get(jm[k], "vrchol")
            q = D.setdefault(m, [[], [], [], [], [], 0])
            for a, v in zip(q, (P[u], U[u], inv.reshape(-1, 3) + q[5], N[u, :3].astype(np.float32), np.c_[b, np.full(len(u), DRS.get(jm[k], .85))])):
                a.append(v)
            q[5] += len(u)
    t = 0
    for k, D in B.items():                               # sklo zvlášť: průhledné materiály nejdou s Nanite
        for pre, vyber in (("pevne_%d_%d", lambda m: m != "sklo"), ("pevne_s_%d_%d", lambda m: m == "sklo")):
            t += zapis(pre % k, [(m, *(np.concatenate(a) for a in q[:5])) for m, q in D.items() if vyber(m)])
    print("stavby: buněk", len(B), "trojúhelníků", t)


if __name__ == "__main__":
    os.makedirs(UE + "site", exist_ok=True)
    for f in (povrch, domy, stavby):
        if len(sys.argv) < 2 or f.__name__ in sys.argv[1:]:
            f()
    F = glob.glob(UE + "site/*.gz")
    print("souborů", len(F), "%.0f MB" % (sum(map(os.path.getsize, F)) / 1e6))
