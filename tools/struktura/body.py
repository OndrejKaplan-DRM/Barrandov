"""Bodové značky technické mapy: stromy, znaky inženýrských sítí a jejich odhadnuté spojnice, body bodového pole, fotostanoviště → vykres_body.bin.

Znaky sítí (poklopy, šoupata, hydranty, skříně, svítidla) jsou zaměřené v technické mapě Prahy. Průběh potrubí a kabelů v podkladech chybí,
spojnice nejbližších znaků téže sítě jsou proto jen odhad (jistota 3) a tak se i kreslí.
"""
import collections
import pickle
import sys

import numpy as np
import shapely
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import minimum_spanning_tree
from scipy.spatial import cKDTree
from shapely import STRtree

from vrstvy import ID
from vykres import DATA, KATASTR, O, OUT, WEB, X0, Z0, Balik, nacti, rozdil, v_oblasti, vystup

# druh znaku → tvar: 0 šachta, 1 vpusť, 2 šoupátko, 3 hydrant, 4 skříň, 5 svítidlo, 6 stožár, 7 trafostanice, 8 jiný znak, 9 měřický bod, 10 fotka
SIT = {"kanalizace": "skan", "vodovod": "svod", "plynovod": "sply", "silnoproud": "sele", "slaboproud": "ssde", "teplovod": "step", "kolektor": "step", "produktovod": "sply", "neurčené sítě": "ssde"}
# největší rozestup znaků, které ještě spojuje jedno vedení [m]; u kanalizace nejvýš 50 m mezi šachtami (ČSN 75 6101), rezerva pro neznámé poklopy
ROZTEC = {"skan": 62., "svod": 95., "sply": 110., "ssde": 70., "step": 130., "sosv": 48., "sele": 75.}
HLOUBKA = {"skan": 3., "svod": 1.6, "sply": 1., "ssde": .7, "step": 1.6, "sosv": .7, "sele": .8}


def tvar(p):
    for k, t in (("trafostanice", 7), ("vpusť", 1), ("šoupátko", 2), ("hydrant", 3), ("skříň", 4), ("svítidlo", 5), ("stožár", 6), ("sloup", 6), ("šachta", 0), ("regulátor", 4), ("spojka", 8)):
        if k in p:
            return t
    return 8


def znaky():
    """Znaky sítí bez zdvojení povrch / podzemí: (vrstva, tvar, x, z, popis)."""
    V = collections.defaultdict(list)
    for p, e, n in nacti("ipr_body.pkl")["sym"]:
        s = SIT.get(p.split(" - ")[0])
        x, z = e - O[0], O[1] - n
        if not s or not v_oblasti(x, z) or any(k in p for k in ("dopravní značka", "semafor", "majáček", "zastávka MHD", "návěstidlo", "budka", "reproduktor", "geotermální")):
            continue
        t = tvar(p)
        if s == "sele" and t in (5, 6) and "příhradový" not in p or "zapínací bod" in p:
            s = "sosv"
        V[s].append((t, x, z, p.split(" - ")[1]))
    o = []
    for s, L in V.items():
        A = np.array([[a[1], a[2]] for a in L])
        t = cKDTree(A)
        pryc = np.zeros(len(L), bool)
        for a, b in sorted(t.query_pairs(.8)):
            if L[a][0] == L[b][0] and not pryc[a]:
                pryc[b] = True
        o += [(s, *L[i]) for i in np.flatnonzero(~pryc)]
    return o


def spojnice(Z):
    """Odhad průběhu: nejkratší propojení znaků téže sítě, dražší přes domy a napříč parcelami."""
    domy = [d["g"].buffer(-.3) for d in pickle.load(open(OUT + "vykres_domy.pkl", "rb"))]
    td = STRtree(domy)
    P = [p for d, _, p in vystup("plochy.pkl") if d in ("vozovka", "chodnik", "parkoviste")]
    tu = STRtree(P)
    ven = []
    for s, D in ROZTEC.items():
        A = np.array([[x, z] for v, t, x, z, _ in Z if v == s and not (s == "skan" and t == 1) and not (s == "sosv" and t not in (5, 6)) and not (s == "svod" and t == 3)])
        if len(A) < 3:
            continue
        t = cKDTree(A)
        pr = t.query_pairs(D, output_type="ndarray")
        L = shapely.linestrings(np.stack([A[pr[:, 0]], A[pr[:, 1]]], 1))
        d = shapely.length(L)
        i, j = td.query(L, predicate="intersects")
        pres = np.bincount(i, minlength=len(L)) > 0
        # podíl délky po ulici: vedení leží většinou ve vozovce nebo v chodníku
        B = np.stack([A[pr[:, 0]] * (1 - f) + A[pr[:, 1]] * f for f in (.2, .4, .6, .8)], 1)
        q = tu.query(shapely.points(B.reshape(-1, 2)), predicate="within")[0]
        ul = np.zeros(len(L) * 4, bool)
        ul[q] = True
        cena = d * (1.8 - .8 * ul.reshape(-1, 4).mean(1)) + pres * 400 + .01
        T = minimum_spanning_tree(coo_matrix((cena, (pr[:, 0], pr[:, 1])), shape=(len(A), len(A)))).tocoo()
        k = T.data < D * 1.8
        for a, b in zip(T.row[k], T.col[k]):
            ven.append((ID[s], HLOUBKA[s], A[a], A[b]))
        # vpusti a hydranty jako přípojky k nejbližší šachtě nebo řadu
        if s in ("skan", "svod"):
            V = np.array([[x, z] for v, t2, x, z, _ in Z if v == s and t2 == (1 if s == "skan" else 3)])
            if len(V):
                dd, ii = t.query(V)
                for q, a, b in zip(dd, V, ii):
                    if .5 < q < 30:
                        ven.append((ID[s], HLOUBKA[s] - .6, a, A[b]))
        print(s, "znaků", len(A), "spojnic", int(k.sum()), "délka %.1f km" % (sum(np.hypot(*(c - d)) for l, _, c, d in ven if l == ID[s]) / 1000), flush=True)
    return ven


def stromy():
    A = []
    for f in ("stromy.bin", "okolni.bin"):
        b = np.fromfile(WEB + f, dtype=[("x", "<i2"), ("n", "<i2"), ("h", "u1"), ("r", "u1"), ("k", "u1"), ("t", "u1")])
        A.append(np.c_[b["x"] / 10., -b["n"] / 10., b["h"], b["r"], b["k"] & 1])
    A = np.concatenate(A)
    A = A[v_oblasti(A[:, 0], A[:, 1])]
    T = np.array([t[:2] for t in nacti("ipr_body.pkl")["trees"]])
    T = np.c_[T[:, 0] - O[0], O[1] - T[:, 1]]
    d, _ = cKDTree(T).query(A[:, :2])
    print("stromů", len(A), "zaměřených", int((d < 1.3).sum()))
    return A, d < 1.3


def main():
    Z = znaky()
    print("znaků sítí", len(Z), collections.Counter(z[0] for z in Z))
    S = spojnice(Z)
    A, mer = stromy()
    o = np.lexsort((A[:, 0], A[:, 1] // 16))
    A, mer = A[o], mer[o]
    k = lambda a, m: np.round(np.asarray(a, float) / m).astype(np.int64)
    popisy = sorted({z[4] for z in Z})
    pi = {p: i for i, p in enumerate(popisy)}
    Z.sort(key=lambda z: (z[0], z[1], z[3] // 32, z[2]))
    B = Balik(x0=X0, z0=Z0, krok=.1, popisy=popisy)
    B.pole("sx", rozdil(k(A[:, 0] - X0, .1))).pole("sz", rozdil(k(A[:, 1] - Z0, .1))).pole("sh", A[:, 2], np.uint8).pole("sr", A[:, 3], np.uint8).pole("sk", A[:, 4] + 2 * mer, np.uint8)
    B.pole("zl", [ID[z[0]] for z in Z], np.uint8).pole("zt", [z[1] for z in Z], np.uint8).pole("zp", [pi[z[4]] for z in Z], np.uint8).pole("zx", rozdil(k([z[2] - X0 for z in Z], .1))).pole("zz", rozdil(k([z[3] - Z0 for z in Z], .1)))
    B.pole("ll", [s[0] for s in S], np.uint8).pole("lh", k([s[1] for s in S], .1), np.uint8)
    for n, (a, b) in enumerate(((2, 0), (2, 1), (3, 0), (3, 1))):
        B.pole("l%d" % n, k([s[a][b] - (X0, Z0)[b] for s in S], .1), np.uint16)
    # měřické body a fotostanoviště
    M = [(q["geometry"]["points"][0] if "points" in q["geometry"] else (q["geometry"]["x"], q["geometry"]["y"]), q["attributes"]) for q in pickle.load(open(KATASTR + "body.pkl", "rb"))]
    B.u["body"] = [[round(p[0] - O[0], 1), round(O[1] - p[1], 1), "%s %s" % (a["nazev"] or "", a["cislo"] or "")] for p, a in M if v_oblasti(p[0] - O[0], O[1] - p[1])]
    F, fid = foto()
    B.pole("fx", rozdil(k(F[:, 0] - X0, .1))).pole("fz", rozdil(k(F[:, 1] - Z0, .1))).pole("fa", k(F[:, 2] % 360, 2), np.uint8).pole("fr", F[:, 3] - 2000, np.uint8).pole("fi", fid)
    B.uloz("vykres_body.bin")


def foto():
    """Místa uličních snímků z Panoramaxu: x, z, směr od severu [°], rok."""
    P = [p for p in pickle.load(open(DATA + "panoramax/p.pkl", "rb")) if v_oblasti(p[1], p[2])]
    P.sort(key=lambda p: (p[2] // 64, p[1]))
    return np.array([[p[1], p[2], p[3] or 0, int(p[5][:4])] for p in P]), np.frombuffer(b"".join(bytes.fromhex(p[0].replace("-", "")) for p in P), np.uint8)


if __name__ == "__main__":
    sys.exit(main())
