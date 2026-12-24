"""Schodiště z technické mapy: stupně → ramena → podesty → výšky.

Mapa kreslí každý stupeň čarou, často řidčeji, než ve skutečnosti jsou. Počet stupňů proto nevychází z čar, ale z převýšení:
ramena jedné soustavy mají stejný sklon a konce leží na známých výškách (terén, mostovka, nástupiště).
"""
import collections
import itertools

import numpy as np
import shapely
from scipy.spatial import cKDTree
from shapely import STRtree

DRUHY = (60407, 60408, 60409, 60410, 61810)
SKLON = .53                                                  # 16,5 cm výšky na 31 cm hloubky


def usecky(L):
    c = [shapely.get_coordinates(l) for l in L]
    S = np.concatenate([np.stack([q[:-1], q[1:]], 1) for q in c if len(q) > 1])
    S = S[np.hypot(*(S[:, 1] - S[:, 0]).T) > .05]
    return np.unique(np.round(S.reshape(-1, 4), 3), axis=0).reshape(-1, 2, 2)


def ramena(L, nej=3):
    """Skupiny rovnoběžných čar se stejným rozestupem = ramena: [dict(d, n, p0, L, w, hrany, obrys)]."""
    S = usecky(L)
    l = np.hypot(*(S[:, 1] - S[:, 0]).T)
    S, l = S[(l > .75) & (l < 16)], l[(l > .75) & (l < 16)]
    if not len(S):
        return []
    m, e = S.mean(1), (S[:, 1] - S[:, 0]) / l[:, None]
    e = np.where((e[:, :1] < 0) | (e[:, :1] == 0) & (e[:, 1:] < 0), -e, e)
    # totožné čáry (kreslené dvakrát) vynechat
    _, u = np.unique(np.round(np.c_[m, l], 2), axis=0, return_index=True)
    S, l, m, e = S[u], l[u], m[u], e[u]
    t = cKDTree(m)
    otec = np.arange(len(S))

    def kor(i):
        while otec[i] != i:
            otec[i] = otec[otec[i]]
            i = otec[i]
        return i
    for i, j in t.query_pairs(.72):
        if abs(e[i] @ e[j]) < .996 or min(l[i], l[j]) < .72 * max(l[i], l[j]):
            continue
        n = np.array([-e[i][1], e[i][0]])
        q = m[j] - m[i]
        if .17 < abs(q @ n) < .64 and abs(q @ e[i]) < .22 * max(l[i], 1.2):
            otec[kor(i)] = kor(j)
    sk = collections.defaultdict(list)
    for i in range(len(S)):
        sk[kor(i)].append(i)
    out = []
    for I in sk.values():
        if len(I) < nej:
            continue
        I = np.array(I)
        d = e[I[np.argmax(l[I])]]
        n = np.array([-d[1], d[0]])
        z = m[I[0]]
        s = (m[I] - z) @ n
        o = np.argsort(s)
        I, s = I[o], s[o]
        r = np.diff(s)
        r = r[r > .1]
        if not len(r) or r.std() > .30 * r.mean():
            continue
        a = np.median([min((p - z) @ d for p in S[i]) for i in I])
        b = np.median([max((p - z) @ d for p in S[i]) for i in I])
        q = lambda u, v: z + d * u + n * v
        k = np.median(r)
        s0, s1 = s[0], s[-1]
        out.append(dict(d=n, e=d, krok=float(k), car=len(I), a=q((a + b) / 2, s0), b=q((a + b) / 2, s1), w=float(b - a), L=float(s1 - s0),
                        obrys=shapely.Polygon([q(a, s0), q(b, s0), q(b, s1), q(a, s1)])))
    return out


def _vyres(n, hr, Z, h0, pevne):
    """Výšky n uzlů a společný sklon nejmenšími čtverci; vrátí řešení a zbytek."""
    A, b, W = np.zeros((len(hr) + 1 + n, n + 1)), np.zeros(len(hr) + 1 + n), np.ones(len(hr) + 1 + n)
    for k, ((u, v, l), z) in enumerate(zip(hr, Z)):
        A[k, v], A[k, u], A[k, n] = 1, -1, -z * l
    k = len(hr)
    A[k, n], b[k], W[k] = 1, SKLON, .5 if pevne.sum() > 1 else 3.
    for i in range(n):
        A[k + 1 + i, i], b[k + 1 + i], W[k + 1 + i] = 1, h0[i], 8. if pevne[i] else .06
    x = np.linalg.lstsq(A * W[:, None], b * W, rcond=None)[0]
    return x, float((((A @ x - b) * W) ** 2).sum())


def soustavy(R, F, vyska):
    """Spojí ramena přes podesty do soustav a spočítá výšky konců.

    R ramena, F uzavřené plochy z čar (kandidáti na podesty), vyska(x, z) výška okolního povrchu.
    Doplní každému rameni y0 (u konce a) a y1 (u konce b); vrátí podesty [(polygon, výška)].
    """
    if not R:
        return []
    obr = [r["obrys"] for r in R]
    U = STRtree(obr)
    F = np.array([f for f in F if f.area > .5], object)
    # podesta: plocha, která není stupněm ani bočnicí a hranou navazuje na konec ramene
    pod, konce = {}, {}
    tF = STRtree(F) if len(F) else None
    for i, r in enumerate(R):
        for k, (p, s) in enumerate(((r["a"], -1), (r["b"], 1))):
            c = shapely.Point(p + r["d"] * s * .30)
            uz = ("zem", i, k)
            if tF is not None:
                for j in tF.query(c, predicate="within"):
                    f = F[j]
                    if f.area < 14 and f.area / max(f.length, 1e-6) > .24 and f.area > .55 * r["w"] * .6:
                        uz = ("pod", int(j))
                        pod[int(j)] = f
            if uz[0] == "zem":                           # rameno přímo na rameno bez uzavřené podesty
                for j in U.query(c, predicate="within"):
                    if j != i:
                        uz = ("ram", min(i, int(j)), max(i, int(j)))
            konce[i, k] = uz
    G = collections.defaultdict(list)
    for (i, k), uz in konce.items():
        G[uz].append((i, k))
    uzly = {u: n for n, u in enumerate(G)}
    otec = list(range(len(uzly)))

    def kor(i):
        while otec[i] != i:
            i = otec[i]
        return i
    for i in range(len(R)):
        a, b = kor(uzly[konce[i, 0]]), kor(uzly[konce[i, 1]])
        if a != b:
            otec[a] = b
    sou = collections.defaultdict(list)
    for i in range(len(R)):
        sou[kor(uzly[konce[i, 0]])].append(i)
    podesty = []
    for I in sou.values():
        V = sorted({konce[i, k] for i in I for k in (0, 1)}, key=str)
        c = {v: n for n, v in enumerate(V)}
        h0 = np.zeros(len(V))
        pevne = np.zeros(len(V), bool)
        for v in V:
            if v[0] == "zem":
                r = R[v[1]]
                p, s = (r["a"], -1) if v[2] == 0 else (r["b"], 1)
                q = np.array([p + r["d"] * s * o + r["e"] * w * r["w"] for o in (.4, .9, 1.4, 1.9) for w in (-.25, 0, .25)])
                h = np.median(vyska(q[:, 0], q[:, 1]).reshape(4, 3), 1)
                pr = float(np.median(vyska(*np.array([(r["a"] + r["b"]) / 2]).T)))
                h0[c[v]] = float(h.max() if h[0] > pr else h.min())     # hrana svahu je ve výškách zaoblená
                pevne[c[v]] = True
            else:
                g = pod[v[1]] if v[0] == "pod" else R[v[1]]["obrys"]
                w = g.centroid
                h0[c[v]] = float(vyska(np.array([w.x]), np.array([w.y]))[0])
        n = len(V)
        hr = [(c[konce[i, 0]], c[konce[i, 1]], R[i]["L"]) for i in I]
        zk = [np.sign(h0[v] - h0[u]) or 1. for u, v, _ in hr]
        moz = itertools.product((1., -1.), repeat=len(I)) if len(I) <= 7 else [zk]
        nej = None
        for Z in moz:                                    # směr stoupání ramen: ten, který nejlíp sedí na známé výšky
            x, zb = _vyres(n, hr, Z, h0, pevne)
            zb += .02 * sum(abs(h0[v] - h0[u]) for (u, v, _), z in zip(hr, Z) if (h0[v] - h0[u]) * z < 0)
            if x[n] > .05 and (nej is None or zb < nej[0]):
                nej = (zb, x, Z)
        x = nej[1] if nej else _vyres(n, hr, zk, h0, pevne)[0]
        for i in I:
            R[i]["y0"], R[i]["y1"] = float(x[c[konce[i, 0]]]), float(x[c[konce[i, 1]]])
            R[i]["soustava"] = min(I)
            R[i]["teren"] = abs(h0[c[konce[i, 1]]] - h0[c[konce[i, 0]]])                  # převýšení podle samotného výškopisu
        podesty += [(pod[v[1]], float(x[c[v]])) for v in V if v[0] == "pod"]
    return podesty


def mezipodesty(R, podesty, stavby, dumy):
    """Podesty mezi dvěma rameny jednoho běhu, které mapa překryla střechou nebo pergolou (kód stavby).

    Jinde mezeru mezi rameny vyplní terén ve výšce jejich konců; pod stavbou se terén nekreslí a na nástupišti zbyla díra.
    """
    K = []
    for i, r in enumerate(R):
        d = np.asarray(r["b"], float) - r["a"]
        d /= max(np.hypot(*d), 1e-9)
        K += [(i, np.asarray(r["a"], float), -d, r["w"], r["y0"]), (i, np.asarray(r["b"], float), d, r["w"], r["y1"])]
    if not K:
        return []
    ts, td, hot = STRtree(stavby), STRtree(dumy), shapely.union_all([g for g, _ in podesty])
    podil = lambda t, P, g: sum(P[k].intersection(g).area for k in t.query(g, predicate="intersects")) / g.area
    out = []
    for a, b in cKDTree(np.array([k[1] for k in K])).query_pairs(4.8):
        (i, p, d, w, y), (j, q, e, v, u) = K[a], K[b]
        g = q - p
        n = np.array([-d[1], d[0]])
        if i == j or d @ e > -.95 or abs(y - u) > .3 or not .25 < g @ d < 4.6 or abs(g @ n) > .8:
            continue
        n *= min(w, v) / 2
        g = shapely.Polygon([p - n, p + n, q + n, q - n]).buffer(0)
        if g.area > .3 and podil(ts, stavby, g) > .2 and podil(td, dumy, g) < .2 and g.intersection(hot).area < .3 * g.area:
            out.append((g, (y + u) / 2))
    return out


def pocet(L, dh):
    """Kolik stupňů má rameno délky L s převýšením dh: 16,3 cm na výšku, aspoň 24 cm na hloubku."""
    return max(1, min(int(round(dh / .163)), int(L / .24)))


def uzavrene(L):
    """Plochy uzavřené čarami."""
    return shapely.get_parts(shapely.polygonize([shapely.union_all(np.array(L, object), grid_size=.01)]))
