"""Domy pro technickou mapu: plochy k zakrytí čar vzadu, hrany stěn a střech, podlahy pater, okna, balkony → vykres_domy.bin.

Hrana se kreslí jen tam, kde se plocha láme: společné svislice i vodorovné spáry dvou panelů v jedné rovině se ruší.
Okna a podlahy se ukládají jako tabulky (stěna × sloupec oken × maska pater), rozepisuje je až aplikace.
"""
import collections
import json
import pickle
import sys

import numpy as np
import shapely
from scipy.spatial import cKDTree
from shapely import STRtree

from vykres import BLOK, FOTKY, ODHAD, OUT, WEB, X0, Z0, Balik, Vysky, rozdil, v_oblasti, vystup

NIC = 65535


def geometrie():
    """Trojúhelníky domů z vydaných dat: (n, 3, 3) souřadnice, druh plochy, číslo stěny nebo barvy."""
    d = json.load(open(WEB + "domy.json"))
    b = np.memmap(WEB + "domy.bin", "u1", "r")
    T, K, C = [], [], []
    for i, j, od, n, ni, wide, *_ in d["bunky"]:
        q = np.frombuffer(b[od:od + 8 * n].tobytes(), "<u2").reshape(-1, 4).astype(float)
        nn = np.frombuffer(b[od + 12 * n:od + 16 * n].tobytes(), "i1").reshape(-1, 4)
        I = np.frombuffer(b[od + 16 * n:od + 16 * n + ni * (4 if wide else 2)].tobytes(), "<u4" if wide else "<u2").reshape(-1, 3)
        v = np.c_[q[:, 0] / 200 - 100 + i * 128, q[:, 1] / 200 - 163.84, q[:, 2] / 200 - 100 + j * 128]
        T.append(v[I])
        K.append(nn[I[:, 0], 3])
        C.append(q[I[:, 0], 3].astype(int))
    return np.concatenate(T), np.concatenate(K), np.concatenate(C)


def odecti(a, b, S):
    """Úsek [a, b] bez úseků S."""
    o = [(a, b)]
    for c, d in S:
        n = []
        for p, q in o:
            if d <= p or c >= q:
                n.append((p, q))
                continue
            if c > p:
                n.append((p, c))
            if d < q:
                n.append((d, q))
        o = n
    return [(p, q) for p, q in o if q - p > .04]


def spoj(U):
    """Sjednocení úseků."""
    o = []
    for a, b in sorted(U):
        if o and a <= o[-1][1] + .02:
            o[-1][1] = max(o[-1][1], b)
        else:
            o.append([a, b])
    return o


def hrany_sten(ST, zem):
    """Hrany stěn: (body (n, 2, 3), dům) a patky na terénu (body (n, 2, 2), dům)."""
    po = collections.defaultdict(list)
    for s in ST:
        po[s[1]].append(s)
    H, HD, Z, ZD = [], [], [], []
    for dum, S in po.items():
        V = []                                           # svislé hrany: x, z, y0, y1, stěna, strana
        R = collections.defaultdict(list)                # vodorovné: (stěna) → u0, u1, y, nahoře?
        for i, (pid, _, ex, n, u0, y1, d, t) in enumerate(S):
            if len(t) == 0:
                continue
            g = shapely.union_all(shapely.polygons(shapely.linearrings(np.round(np.asarray(t, float), 2))), grid_size=.01) if len(t) > 1 else shapely.Polygon(t[0])
            for p in getattr(g, "geoms", [g]):
                if p.geom_type != "Polygon" or p.area < .01:
                    continue
                for r in [p.exterior, *p.interiors]:
                    c = np.asarray(r.coords)
                    ccw = shapely.is_ccw(r)
                    for a, b in zip(c[:-1], c[1:]):
                        if abs(a[0] - b[0]) < .02:       # svislá; vnitřek vlevo nebo vpravo
                            st = (1 if (b[1] > a[1]) else -1) * (1 if ccw else -1)
                            V.append((u0 + a[0], y1 - max(a[1], b[1]), y1 - min(a[1], b[1]), i, st))
                        elif abs(a[1] - b[1]) < .02:
                            st = (1 if (b[0] > a[0]) else -1) * (1 if ccw else -1)      # +1 = vnitřek ve směru hloubky, tedy horní hrana
                            R[i].append((u0 + min(a[0], b[0]), u0 + max(a[0], b[0]), y1 - a[1], st))
                        else:
                            q = [np.array([ex[0] * (u0 + m[0]) + n[0] * d, y1 - m[1], ex[1] * (u0 + m[0]) + n[1] * d]) for m in (a, b)]
                            H.append(q)
                            HD.append(dum)
        # vodorovné spáry v jedné rovině
        for i, E in R.items():
            _, _, ex, n, _, _, d, _ = S[i]
            for a, b, y, st in E:
                C = [(c, e) for j, F in R.items() if j != i and S[j][2] @ ex > .999 and abs(S[j][6] - d) < .06 for c, e, w, s2 in F if s2 == -st and abs(w - y) < .04]
                for p, q in odecti(a, b, C):
                    P = np.array([[ex[0] * u + n[0] * d, y, ex[1] * u + n[1] * d] for u in (p, q)])
                    if st < 0:                           # spodní hrana: pod terénem nahradí patka
                        h = zem(P[:, 0] + n[0] * .3, P[:, 2] + n[1] * .3)
                        if (y < h + .05).any():
                            Z.append(P[:, [0, 2]])
                            ZD.append(dum)
                            continue
                    H.append(P)
                    HD.append(dum)
        # svislé hrany po rozích
        if not V:
            continue
        B = np.array([[S[i][2][0] * u + S[i][3][0] * S[i][6], S[i][2][1] * u + S[i][3][1] * S[i][6]] for u, _, _, i, _ in V])
        t = cKDTree(B)
        sk = np.arange(len(B))
        for a, b in t.query_pairs(.07):
            m, o = min(sk[a], sk[b]), max(sk[a], sk[b])
            sk[sk == o] = m
        for k in np.unique(sk):
            I = np.flatnonzero(sk == k)
            U = []
            for a in I:
                _, y0, y1, i, st = V[a]
                U += odecti(y0, y1, [(V[b][1], V[b][2]) for b in I if b != a and V[b][4] == -st and S[V[b][3]][3] @ S[i][3] > .97])
            x, z = B[I].mean(0)
            h = float(zem(x, z)) - .3
            for a, b in spoj(U):
                if b > h:
                    H.append(np.array([[x, max(a, h), z], [x, b, z]]))
                    HD.append(dum)
    return np.array(H), np.array(HD), np.array(Z), np.array(ZD)


def bez_mirnych(T, n, O, D):
    """Vynechá hrany, po jejichž obou stranách je skoro stejná rovina ve stejné výšce (úhlopříčky mírně zborcených střech)."""
    t = STRtree(shapely.polygons(shapely.linearrings(T[:, :, [0, 2]])))
    m, e = O.mean(1), O[:, 1] - O[:, 0]
    L = np.maximum(np.hypot(e[:, 0], e[:, 2]), 1e-6)
    v = np.c_[-e[:, 2] / L, e[:, 0] / L] * .05
    st = []
    for z in (1, -1):
        q = m[:, [0, 2]] + v * z
        A, B = t.query(shapely.points(q), predicate="within")
        y = ((T[B, 0] * n[B]).sum(1) - q[A, 0] * n[B, 0] - q[A, 1] * n[B, 2]) / n[B, 1]
        k = np.abs(y - m[A, 1]) < .10
        N = np.full((len(O), 3), np.nan)
        N[A[k]] = n[B[k]]
        st.append(N)
    k = (st[0] * st[1]).sum(1) > np.cos(np.radians(9))
    print("mírných lomů střech vynecháno", int(k.sum()))
    return O[~k], D[~k]


def hrany_strech(T, K, dum, steny):
    """Obrysy vodorovných ploch po výškách a šikmých ploch po rovinách, bez hran, které už mají stěny."""
    a, b = T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]
    n = np.cross(a, b)
    L = np.linalg.norm(n, axis=1)
    ok = (L > 1e-4) & np.isin(K, (1, 2, 3, 4, 5, 6))
    n = n / np.maximum(L, 1e-9)[:, None]
    n[n[:, 1] < 0] *= -1
    ok &= n[:, 1] > .08                                  # svislé boky atik dají obrys samy vodorovnými plochami
    T, n, dum = T[ok], n[ok], dum[ok]
    vod = n[:, 1] > .9995
    kl = np.where(vod[:, None], np.c_[np.zeros((len(T), 2)), np.round(T[:, :, 1].mean(1) / .03)], np.c_[np.round(n[:, 0] / n[:, 1] / .02), np.round(n[:, 2] / n[:, 1] / .02), np.round(((n * T[:, 0]).sum(1) / n[:, 1]) / .12)]).astype(int)
    kl = np.c_[kl, dum]
    U, inv = np.unique(kl, axis=0, return_inverse=True)
    inv = inv.ravel()
    po = np.argsort(inv, kind="stable")
    me = np.r_[0, np.flatnonzero(np.diff(inv[po])) + 1, len(po)]
    P2 = shapely.polygons(shapely.linearrings(np.round(T[:, :, [0, 2]], 2)))
    O, D = [], []
    for s, e in zip(me[:-1], me[1:]):
        I = po[s:e]
        g = shapely.union_all(P2[I], grid_size=.01)
        m = n[I].mean(0)
        m /= np.linalg.norm(m)
        c = (T[I] @ m).mean()
        for p in getattr(g, "geoms", [g]):
            if p.geom_type != "Polygon" or p.area < .12:
                continue
            for r in [p.exterior, *p.interiors]:
                q = np.asarray(r.simplify(.03).coords)
                if len(q) < 3:
                    continue
                y = (c - q[:, 0] * m[0] - q[:, 1] * m[2]) / m[1]
                w = np.c_[q[:, 0], y, q[:, 1]]
                O.append(np.stack([w[:-1], w[1:]], 1))
                D.append(np.full(len(w) - 1, dum[I[0]]))
    O, D = np.concatenate(O), np.concatenate(D)
    O, D = bez_mirnych(T, n, O, D)
    # zdvojené hrany dvou rovin a hrany společné se stěnami
    k = np.round(np.where((O[:, 0] > O[:, 1])[:, :1], np.stack([O[:, 1], O[:, 0]], 1).reshape(-1, 6), O.reshape(-1, 6)) / .06).astype(int)
    _, i = np.unique(k, axis=0, return_index=True)
    O, D = O[i], D[i]
    vod = np.abs(steny[:, 0, 1] - steny[:, 1, 1]) < .05
    W = steny[vod]
    t = STRtree(shapely.linestrings(W[:, :, [0, 2]]))
    pryc = np.ones(len(O), bool)
    for f in (.15, .5, .85):
        q = O[:, 0] * (1 - f) + O[:, 1] * f
        A, B = t.query(shapely.points(q[:, [0, 2]]), predicate="dwithin", distance=.08)
        z = np.zeros(len(O), bool)
        blz = np.abs(W[B, 0, 1] - q[A, 1]) < .12
        z[A[blz]] = True
        pryc &= z
    print("hran střech", len(O), "shodných se stěnami", int(pryc.sum()))
    return O[~pryc], D[~pryc]


def sit(T, dum):
    """Plochy po blocích 256 m: vrcholy po 2 cm bez opakování."""
    c = T.mean(1)
    bi, bj = np.floor((c[:, 0] - X0) / BLOK).astype(int), np.floor((c[:, 2] - Z0) / BLOK).astype(int)
    kl = bj * 64 + bi
    V, D, I, B = [], [], [], []
    for k in np.unique(kl):
        s = kl == k
        i, j = k % 64, k // 64
        q = np.round((T[s].reshape(-1, 3) - (X0 + i * BLOK - 100, -200, Z0 + j * BLOK - 100)) / .02).astype(np.int64)
        assert q.min() >= 0 and q.max() < 65536
        u, inv = np.unique(np.c_[q[:, 1], q[:, 0], q[:, 2], np.repeat(dum[s], 3)], axis=0, return_inverse=True)
        t = inv.reshape(-1, 3)
        t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])]
        # nejmenší index napřed, seřadit: rozdíly se dobře komprimují
        r = t.argmin(1)
        t = np.stack([t[np.arange(len(t)), (r + m) % 3] for m in range(3)], 1)
        t = t[np.lexsort((t[:, 2], t[:, 1], t[:, 0]))]
        B.append([int(i), int(j), len(u), len(t)])
        V.append(np.c_[u[:, 1], u[:, 0], u[:, 2]])
        D.append(u[:, 3])
        I.append(t)
    return np.concatenate(V), np.concatenate(D), I, B


def seznam_domu(ST, Bu, zem):
    """Všechny domy oblasti podle čísla v modelu města: půdorys, nejnižší terén, nejvyšší hrana; pořadí v seznamu je číslo domu ve výkresu."""
    PO, V = collections.defaultdict(list), collections.defaultdict(lambda: -1e9)
    for p, y, d, _ in Bu["strechy"]:
        PO[d].append(p)
        V[d] = max(V[d], y)
    for s in ST:
        V[s[1]] = max(V[s[1]], s[5])
    o, D = {}, []
    for d in sorted(V):
        g = shapely.union_all(PO[d]).buffer(.05).buffer(-.05) if PO[d] else shapely.MultiPoint([(s[2] * s[4] + np.array(s[3]) * s[6]).tolist() for s in ST if s[1] == d]).convex_hull
        c = g.representative_point()
        if g.is_empty or not v_oblasti(c.x, c.y):
            continue
        q = np.concatenate([np.asarray(r.exterior.coords) for r in getattr(g, "geoms", [g]) if r.geom_type == "Polygon"] or [[[c.x, c.y]]])
        h = zem(q[:, 0], q[:, 1])
        o[d] = len(D)
        D.append(dict(id=int(d), g=g, zem=float(np.min(h)), zemx=float(np.max(h)), nah=float(V[d])))
    with open(OUT + "vykres_domy.pkl", "wb") as f:
        pickle.dump(D, f)
    print("domů", len(D))
    return o


def main():
    zem = Vysky()
    S, Bu = vystup("steny.pkl"), vystup("budovy.pkl")
    ST = S["steny"]
    poradi = seznam_domu(ST, Bu, zem)
    P, I = np.array(S["P"]), np.array(S["I"])
    dum_steny = np.full(len(P), NIC)
    for s in ST:
        dum_steny[s[0]] = poradi.get(s[1], NIC)
    T, K, C = geometrie()
    dum = np.full(len(T), NIC)
    st = K == 0
    dum[st] = dum_steny[np.minimum(C[st], len(P) - 1)]
    # střechy podle polygonu, ve kterém leží
    PO = np.array([a[0] for a in Bu["strechy"]], object)
    py, pd = np.array([a[1] for a in Bu["strechy"]]), np.array([poradi.get(a[2], NIC) for a in Bu["strechy"]])
    t = STRtree(PO)
    c = T[~st].mean(1)
    A, B = t.query(shapely.points(c[:, [0, 2]]), predicate="dwithin", distance=.4)
    v = np.abs(py[B] - c[A, 1])
    o = np.lexsort((v, A))
    A, B = A[o], B[o]
    pr = np.r_[True, np.diff(A) != 0]
    w = np.full(len(c), NIC)
    w[A[pr]] = pd[B[pr]]
    dum[~st] = w
    print("trojúhelníků", len(T), "bez domu", int((dum == NIC).sum()))
    H, HD, Z, ZD = hrany_sten(ST, zem)
    HD, ZD = np.array([poradi.get(d, NIC) for d in HD]), np.array([poradi.get(d, NIC) for d in ZD])
    print("hran stěn", len(H), "patek", len(Z), flush=True)
    SH, SD = hrany_strech(T, K, dum, H)
    # nad oblastí jen to, co v ní leží
    def orez(a, *b):
        k = v_oblasti(a[:, 0, 0], a[:, 0, -1], -1) & v_oblasti(a[:, 1, 0], a[:, 1, -1], -1)
        return [a[k]] + [q[k] for q in b]
    H, HD = orez(H, HD)
    Z, ZD = orez(Z, ZD)
    SH, SD = orez(SH, SD)
    k = v_oblasti(T[:, :, 0], T[:, :, 2]).all(1)
    V, VD, TI, BL = sit(T[k], dum[k])
    Bk = Balik(x0=X0, z0=Z0, blok=BLOK, krok=.02, y0=-200., bloky=BL)
    Bk.pole("vx", rozdil(V[:, 0])).pole("vy", rozdil(V[:, 1])).pole("vz", rozdil(V[:, 2])).pole("vd", rozdil(VD))
    a = np.concatenate([np.stack([rozdil(t[:, 0], np.uint32), (t[:, 1] - t[:, 0]).astype(np.uint32), (t[:, 2] - t[:, 0]).astype(np.uint32)], 0).ravel() if len(t) else np.zeros(0, np.uint32) for t in TI])
    Bk.pole("ti", a, np.uint32)

    def cary3(jm, a, d):
        """Úsečky v prostoru: počátek a rozdíl v 2 cm."""
        q = np.round((a - (X0, -200., Z0)) / .02).astype(np.int64)
        o = np.lexsort((q[:, 0, 0], q[:, 0, 2] // 6400, d))
        q, d = q[o], d[o]
        Bk.pole(jm + "p", np.stack([rozdil(q[:, 0, m], np.uint32) for m in range(3)]).ravel()).pole(jm + "q", (q[:, 1] - q[:, 0]).T.ravel(), np.int16).pole(jm + "d", rozdil(d))
    cary3("h", H, HD)
    cary3("s", SH, SD)
    q = np.round((Z - (X0, Z0)) / .1).astype(np.int64).reshape(-1, 4)
    q = q[(q[:, :2] != q[:, 2:]).any(1)]
    Bk.pole("z", np.stack([rozdil(q[:, m]) for m in range(4)]).ravel())
    # stěny s patry a okny
    ctene = {i["pid"] for i in Bu["info"] if i["A"]}
    R, OK = [], []
    for pid, d, ex, n, u0, y1, dd, _ in ST:
        p = P[pid]
        if not int(p[7]) and not int(p[5]):
            continue
        a = np.array([ex[0] * u0 + n[0] * dd, ex[1] * u0 + n[1] * dd])
        if not v_oblasti(a[0], a[1], -2):
            continue
        W_ = [I[k] for k in range(int(p[4]), int(p[4]) + int(p[5]))]
        g = float(zem(a[0] + ex[0] * p[2] / 2 + n[0] * .5, a[1] + ex[1] * p[2] / 2 + n[1] * .5))
        nk = int(p[7])
        ji = FOTKY if pid in ctene and p[9] > 0 else FOTKY if pid in ctene else ODHAD
        R.append([a[0], a[1], y1, np.arctan2(ex[1], ex[0]), p[2], p[1], p[0], nk, len(W_), poradi.get(d, NIC), ji, g])
        for w in W_:
            m = int(w[8]) | int(w[9]) << 16
            OK.append([w[0], w[1], w[2] + 0., w[3], int(w[4]), w[7], m & 65535, m >> 16, int(w[6])])
    R, OK = np.array(R), np.array(OK)
    kv = lambda a, k: np.round(a / k).astype(np.int64)
    Bk.pole("wx", rozdil(kv(R[:, 0] - X0, .02), np.uint32)).pole("wz", rozdil(kv(R[:, 1] - Z0, .02), np.uint32)).pole("wy", rozdil(kv(R[:, 2] + 200, .01))).pole("wa", kv(R[:, 3], 1e-4), np.int16)
    Bk.pole("ww", kv(R[:, 4], .01), np.uint16).pole("wp0", kv(R[:, 5], .01), np.int16).pole("wp", kv(R[:, 6], .001), np.uint16).pole("wn", R[:, 7], np.uint8).pole("wo", R[:, 8], np.uint8)
    Bk.pole("wd", rozdil(R[:, 9].astype(np.int64))).pole("wj", R[:, 10], np.uint8).pole("wg", rozdil(kv(R[:, 11] + 200, .01)))
    for i, (jm, kr, ty) in enumerate((("ox0", .01, np.uint16), ("ox1", .01, np.uint16), ("oy", .01, np.int16), ("ov", .01, np.uint16), ("ot", 1, np.uint8), ("op", .01, np.int16), ("om", 1, np.uint16), ("on", 1, np.uint16), ("oc", 1, np.uint8))):
        Bk.pole(jm, kv(OK[:, i], kr), ty)
    L = np.array(S["lodz"])
    L = L[v_oblasti(L[:, 0], L[:, 2], -2)]
    Bk.pole("bx", rozdil(kv(L[:, 0] - X0, .02), np.uint32)).pole("bz", rozdil(kv(L[:, 2] - Z0, .02), np.uint32)).pole("by", rozdil(kv(L[:, 1] + 200, .01))).pole("ba", kv(L[:, 3], 1e-4), np.int16)
    Bk.pole("bw", kv(L[:, 4], .01), np.uint16).pole("bh", kv(L[:, 5], .01), np.uint8)
    Bk.uloz("vykres_domy.bin")
    print("stěn s patry", len(R), "sloupců oken", len(OK), "z fotek", int((R[:, 10] == FOTKY).sum()), "balkonů", len(L))


if __name__ == "__main__":
    sys.exit(main())
