"""Má lodžie nebo balkon za sebou zeď? Ustoupená patra a šikmé štíty nechávaly balkony viset ve vzduchu nad střechou."""
import numpy as np
import shapely
from shapely.strtree import STRtree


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
