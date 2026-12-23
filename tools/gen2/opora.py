"""Má lodžie nebo balkon za sebou zeď? Ustoupená patra a šikmé štíty nechávaly balkony viset ve vzduchu nad střechou."""
import numpy as np
import shapely
from shapely.strtree import STRtree

from spolecne import O


def v_troj(t, u, v):
    """Leží bod (u, v) v některém z trojúhelníků t (n, 3, 2)?"""
    a, b, c = t[:, 0], t[:, 1], t[:, 2]
    s = lambda p, q: (q[:, 0] - p[:, 0]) * (v - p[:, 1]) - (q[:, 1] - p[:, 1]) * (u - p[:, 0])
    k, m, n = s(a, b), s(b, c), s(c, a)
    e = 1e-4
    return bool(np.any(((k >= -e) & (m >= -e) & (n >= -e)) | ((k <= e) & (m <= e) & (n <= e))))


def na_zdi(t, ex, u0, y1):
    """Zkouška pro jednu stěnu (trojúhelníky ve scéně): drzi(x0, x1, hloubka podlahy pod horní hranou)."""
    q = np.stack([t[..., 0] * ex[0] + t[..., 2] * ex[1] - u0, y1 - t[..., 1]], -1)

    def drzi(x0, x1, fl):
        s, w = (x0 + x1) / 2, (x1 - x0) * .36
        return all(v_troj(q, s + w * k, fl - 1.3) for k in (0, -1, 1))
    return drzi


class Opora:
    """Zdi ze seznamu STENY (budovy.py): (panel, dům, směr doprava, normála, počátek u0, horní hrana, rovina, trojúhelníky (u, hloubka pod hranou))."""

    def __init__(self, steny):
        self.S = steny
        B = []
        for _, _, ex, nv, u0, _, d, t in steny:
            u = u0 + np.array([t[..., 0].min(), t[..., 0].max()])
            q = np.outer(u, ex) + np.outer([d, d], nv)
            B.append([q[:, 0].min() - .7, q[:, 1].min() - .7, q[:, 0].max() + .7, q[:, 1].max() + .7])
        self.T = STRtree(shapely.box(*np.array(B).T))

    def zed(self, x, z, y, uhel, dal=.6):
        """Je v bodě (x, z) ve výšce y zeď s normálou pod tímto úhlem?"""
        n = np.sin(uhel), np.cos(uhel)
        for i in self.T.query(shapely.Point(x, z)):
            _, _, ex, nv, u0, sv, d, t = self.S[i]
            if nv[0] * n[0] + nv[1] * n[1] > .99 and abs(x * nv[0] + z * nv[1] - d) < dal and v_troj(t, x * ex[0] + z * ex[1] - u0, sv - y):
                return True
        return False

    def drzi(self, L):
        """Pro lodžie [x, podlaha, z, úhel, šířka, …]: zeď je za středem a za oběma konci ve výšce prsou."""
        ven = np.zeros(len(L), bool)
        for i, l in enumerate(np.asarray(L, float)):
            e = np.array([np.cos(l[3]), -np.sin(l[3])]) * l[4] * .36
            ven[i] = all(self.zed(l[0] + e[0] * s, l[2] + e[1] * s, l[1] + 1.3, l[3]) for s in (0, -1, 1))
        return ven


def v_jedne_rovine(info, d="d"):
    """Dvojice stěn různých domů, které leží v téže rovině přes sebe a na obrazovce by problikávaly: [(menší, větší)] ze seznamu info."""
    G = {}
    for w in info:
        G.setdefault(round(np.degrees(np.arctan2(*w["n"])) / 1.5), []).append(w)
    out = []
    for L in G.values():
        L.sort(key=lambda w: w.get(d, w["d"]))
        for i, a in enumerate(L):
            for b in L[i + 1:]:
                if b.get(d, b["d"]) - a.get(d, a["d"]) > .03:
                    break
                if a["b"] != b["b"] and np.abs(np.subtract(a["n"], b["n"])).sum() < .01 and min(a["u0"] + a["sir"], b["u0"] + b["sir"]) - max(a["u0"], b["u0"]) > 1.5:
                    out.append(tuple(sorted((a, b), key=lambda w: (w["sir"] * (w["y1"] - w["g"]), w["b"]))))
    return out


def ustupy(info, krok=.04):
    """O kolik má která stěna ustoupit, aby se žádné dvě přes sebe nekreslily v téže rovině: {(dům, stěna): metry}. Největší stěna stojí,
    každá menší je aspoň o krok za všemi většími, které překrývá (ne o krok za svou polohou: mohla stát o dva centimetry před nimi)."""
    S, V, D = {}, {}, {}
    for a, b in v_jedne_rovine(info, "d0"):
        for x, y in ((a, b), (b, a)):
            k = x["b"], x["w"]
            S.setdefault(k, set()).add((y["b"], y["w"]))
            V[k], D[k] = x["sir"] * (x["y1"] - x["g"]), x.get("d0", x["d"])
    novy = {}
    for k in sorted(S, key=lambda k: (-V[k], k)):
        vetsi = [novy[s] - krok for s in S[k] if s in novy]
        novy[k] = min([D[k], *vetsi])
    return {k: D[k] - d for k, d in novy.items() if D[k] - d > 1e-6}


def kryta(z, zd, po):
    """Leží stěna v rovině jiné, už známé stěny? Přečtené průčelí by jinak zakryla prázdná kopie z tvaru domu o decimetry vyššího nebo nižšího."""
    m = np.asarray(z["n"][:2], float)
    e, t = np.array([-m[1], m[0]]), z["tri"] - po
    d = float((t[..., :2] @ m).mean())
    f = lambda r: shapely.union_all(shapely.set_precision(shapely.polygons(np.stack([r[..., :2] @ e, r[..., 2]], -1)), .005), grid_size=.005)
    a = f(t)
    # počítá se skutečný průnik: obálka stěny s ustoupeným patrem by zakryla i díl, který v ní chybí
    b = [f(w["tri"] - po) for w in zd if abs(np.asarray(w["n"][:2], float) @ m) > .9995 and abs(float(((w["tri"] - po)[..., :2] @ m).mean()) - d) < .15]
    return bool(b) and shapely.intersection(a, shapely.union_all(b, grid_size=.005), grid_size=.005).area > .6 * a.area


def chybejici(q, zd, po, p):
    """Úzké díly zaoblených zdí (do 30 cm) a stěny mezi hmotami, které předpočítané stěny vynechaly; bez nich je škvírami vidět skrz dům.
    Normála míří ven z půdorysu p: v modelu města míří dovnitř a stěna by splynula se stěnou sousední hmoty."""
    import walls                                         # rozklad na roviny je ve složce prvního zpracování, zkoušky ho nepotřebují
    N = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])
    a = np.linalg.norm(N, axis=1)
    zn = lambda t: [tuple(v) for v in np.round(t.mean(-2) * 100).astype(np.int64)]
    mam = {v for w in zd for v in zn(w["tri"])}
    t = q[(a > 1e-4) & (np.abs(N[:, 2]) < .12 * a)]
    t = t[[v not in mam for v in zn(t)]] if len(t) else t
    if not len(t):
        return []
    W = [z for w in walls.planes(t - po)[0] for z in walls.split_runs(w) if z["area"] > .4]
    for z in W:
        z["tri"] = z["tri"] + po
        c, n = z["tri"].reshape(-1, 3).mean(0), .2 * np.array([z["n"][0], -z["n"][1]])
        c = np.array([c[0] - O[0], O[1] - c[1]])
        if shapely.contains_xy(p, *(c + n)) and not shapely.contains_xy(p, *(c - n)):
            z["n"], z["ex"] = -z["n"], -z["ex"]
    return [z for z in W if not kryta(z, zd, po)]


def odlehle(zd, po):
    """Díly předpočítané stěny, které leží v jiné rovnoběžné rovině (starší rozklad je sléval): samostatně, aby šly otočit k nižší střeše."""
    out = []
    for w in zd:
        t = w["tri"] - po
        d = (t[..., :2] @ np.asarray(w["n"][:2], float)).mean(1)
        if np.ptp(d) < .3:
            continue
        o = np.argsort(d)
        g = np.empty(len(d), int)
        g[o] = np.r_[0, np.cumsum(np.diff(d[o]) > .25)]
        a = np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1) / 2
        A = np.bincount(g, weights=a)
        out += [dict(w, tri=w["tri"][g == i], area=float(A[i]), odlehla=True) for i in range(len(A)) if i != A.argmax() and A[i] > .4]
    return out
