"""Hrany mostů, zastávek, tunelů, schodišť, zdí a drobných staveb pro technickou mapu → vykres_stavby.bin.

Z hotových sítí staveb (stavby_sit.pkl) zůstávají jen hrany, kde se plocha láme aspoň o 25°, spojené do dlouhých úseček.
"""
import collections
import json
import sys

import numpy as np
import shapely
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

from vrstvy import ID
from vykres import DOPOCET, MERENO, WEB, X0, Z0, Balik, Vysky, rozdil, v_oblasti, vystup
import stavitel  # z tools/gen2

INV = {i: n for n, i in stavitel.DRUH.items()}
VYNECH = {"pletivo", "tyce", "drat", "derovana", "svitidlo", "sterk", "sklo_linky", "kostky"}
MIN = .55                                                # kratší hrany nejsou v tomto měřítku vidět [m]


def hrany(P, I, uhel=25.):
    """Ostré a okrajové hrany sítě bez opakování: (n, 2) indexy do svařených bodů a body."""
    q = np.round(P / .012).astype(np.int64)
    _, i, inv = np.unique(q, axis=0, return_index=True, return_inverse=True)
    inv = inv.ravel()
    V, T = P[i].astype(float), inv[I]
    T = T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])]
    if not len(T):
        return V, np.zeros((0, 2), int)
    n = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    L = np.linalg.norm(n, axis=1)
    k = L > 1e-7
    T, n = T[k], n[k] / L[k][:, None]
    E = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])
    N = np.concatenate([n, n, n])
    E.sort(axis=1)
    o = np.lexsort((E[:, 1], E[:, 0]))
    E, N = E[o], N[o]
    z = np.r_[True, (np.diff(E, axis=0) != 0).any(1)]
    s = np.flatnonzero(z)
    kon = np.r_[s[1:], len(E)]
    c = np.cos(np.radians(uhel))
    # hrana je ostrá, když aspoň jedna sousední plocha svírá s první větší úhel; jediná plocha = okraj
    g = np.cumsum(z) - 1
    d = np.abs((N * N[s][g]).sum(1))
    mi = np.minimum.reduceat(d, s)
    return V, E[s][(kon - s == 1) | (mi < c)]


def tyce(P, I):
    """Tenké díly (sloupky, trubky, nosníky do 0,5 m) nahradí osou; vrátí (osy, trojúhelníky ostatních dílů)."""
    q = np.round(P / .012).astype(np.int64)
    _, i, inv = np.unique(q, axis=0, return_index=True, return_inverse=True)
    V, T = P[i].astype(float), inv.ravel()[I]
    n = len(V)
    _, k = connected_components(coo_matrix((np.ones(len(T) * 2), (np.r_[T[:, 0], T[:, 1]], np.r_[T[:, 1], T[:, 2]])), shape=(n, n)), directed=False)
    m = k.max() + 1
    st = np.stack([np.bincount(k, V[:, a], m) for a in range(3)], 1) / np.maximum(np.bincount(k, minlength=m), 1)[:, None]
    E = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])
    d = V[E[:, 1]] - V[E[:, 0]]
    L = np.linalg.norm(d, axis=1)
    o = np.lexsort((-L, k[E[:, 0]]))
    z = np.r_[True, np.diff(k[E[o, 0]]) != 0]
    sm = np.zeros((m, 3))
    sm[k[E[o[z], 0]]] = d[o[z]] / np.maximum(L[o[z]], 1e-9)[:, None]
    r = V - st[k]
    t = (r * sm[k]).sum(1)
    kolmo = np.linalg.norm(r - sm[k] * t[:, None], axis=1)
    R, a, b = np.zeros(m), np.full(m, 1e9), np.full(m, -1e9)
    np.maximum.at(R, k, kolmo)
    np.minimum.at(a, k, t)
    np.maximum.at(b, k, t)
    # úhlopříčka stěny kvádru ukazuje šikmo: u kvádru vzít směr nejdelší hrany bez úhlopříček by chtělo síť, stačí mez poloměru
    te = (R < .30) & (b - a > .8) & (b - a > 3 * R)
    H = np.stack([st + sm * a[:, None], st + sm * b[:, None]], 1)[te]
    return H, I[~te[k[T[:, 0]]]]


def retez(V, E):
    """Spojí navazující úsečky stejného směru."""
    if not len(E):
        return np.zeros((0, 2, 3))
    d = V[E[:, 1]] - V[E[:, 0]]
    L = np.linalg.norm(d, axis=1)
    k = L > 1e-3
    E, d = E[k], d[k] / L[k][:, None]
    po = collections.defaultdict(list)
    for i, (a, b) in enumerate(E):
        po[a].append(i)
        po[b].append(i)
    byla, o = np.zeros(len(E), bool), []
    for i in range(len(E)):
        if byla[i]:
            continue
        byla[i] = True
        kr = [int(E[i, 0]), int(E[i, 1])]
        for z in (0, 1):
            sm = d[i] if z else -d[i]
            while True:
                nej = None
                for j in po[kr[z]]:
                    if byla[j]:
                        continue
                    e = d[j] if E[j, 0] == kr[z] else -d[j]
                    if e @ sm > .9994:
                        nej = j
                        break
                if nej is None:
                    break
                byla[nej] = True
                kr[z] = int(E[nej, 1] if E[nej, 0] == kr[z] else E[nej, 0])
        o.append((V[kr[0]], V[kr[1]]))
    return np.array(o)


def trat():
    """Trasy tramvají z jízdních dat: {jméno: (n, 3) body x, y, z}, zastávky [(jméno, bod)]."""
    P = json.load(open(WEB + "tram.json", encoding="utf-8"))["paths"]
    T, Z = {}, []
    for k, v in P.items():
        q = np.c_[v["x"], v["y"], -np.array(v["n"], float)]
        T[k] = q
        d = np.r_[0, np.cumsum(np.hypot(*np.diff(q[:, [0, 2]], axis=0).T))]
        for s, j in zip(v["stops"], v["names"]):
            Z.append((j, np.array([np.interp(s, d, q[:, m]) for m in range(3)])))
    return T, Z


def kolejnice(T, zem, ven):
    """Kolejnice (rozchod 1 435 mm), trolej 5,5 m nad temenem a stožáry."""
    vid = set()
    for k, q in T.items():
        q = q[v_oblasti(q[:, 0], q[:, 2], -3)]
        if len(q) < 2:
            continue
        i = np.unique(np.r_[0, np.round(np.asarray([0])).astype(int), np.arange(0, len(q)), len(q) - 1])
        g = shapely.simplify(shapely.linestrings(q[i][:, [0, 2]]), .015)
        z = {tuple(np.round(a, 6)) for a in np.asarray(g.coords)}
        q = q[[n for n, a in enumerate(q) if tuple(np.round(a[[0, 2]], 6)) in z]]
        d = np.gradient(q[:, [0, 2]], axis=0)
        d /= np.maximum(np.hypot(*d.T), 1e-9)[:, None]
        n = np.c_[-d[:, 1], d[:, 0]]
        for a in range(len(q) - 1):
            m = tuple(np.round((q[a] + q[a + 1])[[0, 2]] / 2 / 2.).astype(int))
            if (m, k[0] == "L") in vid:                  # společný úsek dvou tras jednou
                continue
            vid.add((m, k[0] == "L"))
            for o in (-.7175, .7175):
                ven.append((ID["kole"], DOPOCET, np.array([[*(q[b, [0, 2]] + n[b] * o), q[b, 1] + .02] for b in (a, a + 1)])[:, [0, 2, 1]]))
            ven.append((ID["trol"], DOPOCET, np.stack([q[a] + (0, 5.5, 0), q[a + 1] + (0, 5.5, 0)])))


def main():
    S = vystup("stavby_sit.pkl")
    zem = Vysky()
    T, Z = trat()
    os_ = shapely.MultiLineString([q[:, [0, 2]] for q in T.values()])
    shapely.prepare(os_)
    zs = np.array([z[1] for z in Z])
    ven, n = [], collections.Counter()
    for i, j, bl, P, UV, N, C, I in S:
        I = I.reshape(-1, 3)
        dr = N[I[:, 0], 3].astype(int)
        for k in np.unique(dr):
            jm = INV[int(k)]
            if jm in VYNECH or bl and jm in ("kov", "hladka", "drevo"):
                continue
            osy, I_ = tyce(P, I[dr == k])
            H = np.concatenate([osy, retez(*hrany(P, I_))]) if len(I_) else osy
            L = np.linalg.norm(H[:, 1] - H[:, 0], axis=1)
            H = H[L > (.9 if jm == "kov" else MIN)]
            if not len(H):
                continue
            m = H.mean(1)
            H = H[v_oblasti(m[:, 0], m[:, 2], -3)]
            if not len(H):
                continue
            m = H.mean(1)
            hl = zem(m[:, 0], m[:, 2]) - m[:, 1]         # hloubka pod terénem
            do = shapely.distance(shapely.points(m[:, [0, 2]]), os_)
            dz = np.min(np.linalg.norm(m[:, None, [0, 2]] - zs[None, :, [0, 2]], axis=2), axis=1)
            v = np.full(len(H), ID["most" if jm in ("beton", "kamen", "zula", "asfalt", "dlazba", "zamkova", "parketa") else "bude"])
            v[(dz < 62) & (do < 17)] = ID["nast"]
            pod = hl > 1.
            v[pod & (do < 15)] = ID["tune"]
            v[pod & (do >= 15)] = ID["podc"]
            ji = np.where(pod, DOPOCET, MERENO)
            n.update(zip([jm] * len(v), v.tolist()))
            ven += list(zip(v.tolist(), ji.tolist(), H))
    # téměř shodné rovnoběžné hrany (tloušťka plechu, překryté kvádry) jen jednou
    A = np.array([h for _, _, h in ven])
    k = np.round(np.where((A[:, 0] > A[:, 1])[:, :1], np.stack([A[:, 1], A[:, 0]], 1).reshape(-1, 6), A.reshape(-1, 6)) / .09).astype(int)
    _, i = np.unique(np.c_[k, [v for v, _, _ in ven]], axis=0, return_index=True)
    print("hran", len(ven), "po vynechání zdvojených", len(i))
    ven = [ven[a] for a in sorted(i)]
    kolejnice(T, zem, ven)
    J = json.load(open(WEB + "objekty.json", encoding="utf-8"))
    for x, z, *_ in J["stozary"]:
        if v_oblasti(x, z):
            h = float(zem(x, z))
            ven.append((ID["trol"], MERENO, np.array([[x, h, z], [x, h + 8.2, z]])))
    for x, z, y, typ, vys, *_ in J["lampy"]:
        if v_oblasti(x, z):
            ven.append((ID["sosv"], MERENO, np.array([[x, y, z], [x, y + vys, z]])))
    sl = np.array([v | j << 6 for v, j, _ in ven], np.uint8)
    # z rovnoběžných hran do 25 cm (sloupky, tloušťka desek) se zdálky kreslí jen nejdelší
    A = np.array([h for _, _, h in ven])
    L = np.linalg.norm(A[:, 1] - A[:, 0], axis=1)
    k = np.round(np.where((A[:, 0] > A[:, 1])[:, :1], np.stack([A[:, 1], A[:, 0]], 1).reshape(-1, 6), A.reshape(-1, 6)) / .34).astype(int)
    o = np.lexsort((-L, *np.c_[k, sl].T))
    z = np.r_[True, (np.diff(np.c_[k, sl][o], axis=0) != 0).any(1)]
    det = np.ones(len(A), np.uint8)
    det[o[z]] = 0
    det[(L < 1.3) & ~np.isin(sl & 63, (ID["kole"], ID["trol"], ID["sosv"]))] = 1
    # stupně schodů, pražce, lamely: tři a víc rovnoběžných hran po půl metru
    d_ = (A[:, 1] - A[:, 0]) / np.maximum(L, 1e-6)[:, None]
    t = cKDTree(A.mean(1))
    p_ = t.query_pairs(.62, output_type="ndarray")
    p_ = p_[(np.abs((d_[p_[:, 0]] * d_[p_[:, 1]]).sum(1)) > .998) & (np.abs(L[p_[:, 0]] - L[p_[:, 1]]) < .3 * np.maximum(L[p_[:, 0]], L[p_[:, 1]]))]
    ps = np.bincount(p_.ravel(), minlength=len(A))
    det[(ps >= 3) & (L < 9)] = 1
    print("hran jen zblízka", int(det.sum()), "z", len(det))
    q = np.round((np.array([h for _, _, h in ven]) - (X0, -200., Z0)) / .02).astype(np.int64)
    d = q[:, 1] - q[:, 0]
    k = (np.abs(d) < 32767).all(1) & (q >= 0).all((1, 2))
    sl, q, d, det = sl[k], q[k], d[k], det[k]
    o = np.lexsort((q[:, 0, 0], q[:, 0, 2] // 1600, det, sl))
    sl, q, d, det = sl[o], q[o], d[o], det[o]
    B = Balik(x0=X0, z0=Z0, y0=-200., krok=.02, zastavky=[[j, *np.round(p, 1).tolist()] for j, p in Z])
    B.pole("l", sl).pole("d", det).pole("p", np.stack([rozdil(q[:, 0, m], np.uint32) for m in range(3)]).ravel()).pole("q", d.T.ravel(), np.int16)
    B.uloz("vykres_stavby.bin")
    c = collections.Counter(sl & 63)
    inv = {v: k for k, v in ID.items()}
    print({inv[k]: v for k, v in c.items()})


if __name__ == "__main__":
    sys.exit(main())
