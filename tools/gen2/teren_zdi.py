"""Terén u zdí domů: výškopis se pod domem dopočítává mezi oběma stranami a kde je na jedné straně ulice o patro výš, klesal
trávník posledních pár metrů před zdí do příkopu (vchod pak ležel pod zemí nebo ve svahu). Skutečný povrch tam měření zná.

srovnej(d, p, dumy): d = terén po metru (scéna), p = povrch po půl metru (scéna), oboje od (X0, Z0) → (opravený terén, metrů zdi).
"""
import cv2
import numpy as np
import shapely
from shapely import STRtree

from spolecne import X0, Z0

VZD = np.arange(.9, 9., .8)                              # vzdálenosti od zdi, na kterých se terén srovnává s povrchem


def obvod(dumy):
    """Body po metru na vnějších obvodech domů, normály ven a číslo obvodu."""
    C, N, G = [], [], []
    for g in shapely.get_parts(shapely.union_all(dumy, grid_size=.01)):
        if g.geom_type != "Polygon" or g.area < 30:
            continue
        r = shapely.LineString(g.exterior.coords if g.exterior.is_ccw else g.exterior.coords[::-1])
        n = max(4, int(r.length))
        s = np.arange(n) * r.length / n + .3
        c, e = (shapely.get_coordinates(shapely.line_interpolate_point(r, np.minimum(v, r.length - .01))) for v in (s, s + .2))
        v = (e - c) / np.maximum(np.hypot(*(e - c).T)[:, None], 1e-6)
        C.append(c)
        N.append(np.c_[v[:, 1], -v[:, 0]])
        G.append(np.full(n, len(G)))
    return np.concatenate(C), np.concatenate(N), np.concatenate(G)


def dopln(ok, G, dosah=7):
    """Mezery mezi doloženými body téhož obvodu: (index souseda vlevo, vpravo) pro body, které mají oba do dosahu metrů."""
    i = np.arange(len(ok))
    l = np.maximum.accumulate(np.where(ok, i, -1))
    p = np.minimum.accumulate(np.where(ok, i, len(ok))[::-1])[::-1]
    m = ~ok & (l >= 0) & (p < len(ok))
    m &= (i - l <= dosah) & (p - i <= dosah)
    m[m] &= (G[l[m]] == G[m]) & (G[p[m]] == G[m])
    return m, l, p


def bod(a, q, k):
    """Hodnoty rastru a (k bodů na metr) v bodech q (x, z)."""
    i, j = ((q[:, 0] - X0) * k).astype(int), ((q[:, 1] - Z0) * k).astype(int)
    return a[np.clip(j, 0, a.shape[0] - 1), np.clip(i, 0, a.shape[1] - 1)]


def srovnej(d, p, dumy, prekazky=()):
    C, N, G = obvod(dumy)
    t = STRtree(np.array([*dumy, *prekazky], object))
    T, D, V = (np.stack(v, 1) for v in zip(*((bod(d, C + N * x, 1), bod(p, C + N * x, 2),
                                             ~np.isin(np.arange(len(C)), t.query(shapely.points(C + N * x), predicate="within")[0])) for x in VZD)))
    sedi = (np.abs(D - T) < .28) & V
    ven = np.where(sedi.any(1), sedi.argmax(1), 0)       # první vzdálenost, kde povrch leží na terénu
    y = T[np.arange(len(T)), ven]
    mezi = np.arange(len(VZD))[None] < ven[:, None]
    # povrch až ke zdi pokračuje ve výšce okolí (keř ani auto to není) a terén pod ním chybí
    ok = (ven > 0) & np.where(mezi, V & (np.abs(D - y[:, None]) < .5), True).all(1) & (np.where(mezi, D - T, 0).max(1) > .45)
    # keř nebo násep mezi zdí a okolím: rozhoduje povrch těsně u zdi a venku, leží-li ve stejné výšce a terén mezi nimi pod oběma
    u = np.where(V[:, :2], D[:, :2], np.inf).min(1)
    zd = np.isfinite(u) & (ven > 1) & (np.abs(u - y) < .6) & (np.where(mezi & V, np.minimum(u, y)[:, None] - T, -9).max(1) > .45)
    zd &= np.where(mezi & V, D > np.minimum(u, y)[:, None] - .3, True).all(1) & ~ok
    s = np.clip(VZD[None] / np.maximum(VZD[ven], .1)[:, None], 0, 1)
    D = np.where(zd[:, None], (y + np.clip(u - y, -.6, .25))[:, None] * (1 - s) + y[:, None] * s, D)
    ok |= zd
    ok &= np.convolve(ok, np.ones(3), "same") >= 2
    # mezi doloženými místy stojí před zdí keř nebo schod: příkop v terénu tam pokračuje, výška podle sousedů
    m, l, r = dopln(ok, G)
    y2 = np.minimum(y[np.maximum(l, 0)], y[np.minimum(r, len(y) - 1)])
    m &= T[:, 0] < y2 - .35
    ven = np.where(m, np.minimum(ven[np.maximum(l, 0)], ven[np.minimum(r, len(y) - 1)]), ven)
    D = np.where(m[:, None], y2[:, None], D)
    ok |= m
    S, w = np.zeros(d.shape, np.float32), np.zeros(d.shape, np.float32)
    for x in np.arange(-1.6, 9., .4):
        i = np.flatnonzero(ok & (x < VZD[ven] + .2))
        if not len(i):
            continue
        if x < 0:                                        # pod dům jen tam, kde nějaký stojí (ne dvůr na střeše garáže)
            i = i[bod(p, C[i] + N[i] * x, 2) > y[i] + 1.5]
        q = C[i] + N[i] * x
        k = np.minimum(np.searchsorted(VZD, max(x, VZD[0])), np.maximum(ven[i] - 1, 0))
        a, b = np.clip((q[:, 1] - Z0).astype(int), 0, d.shape[0] - 1), np.clip((q[:, 0] - X0).astype(int), 0, d.shape[1] - 1)
        np.add.at(S, (a, b), D[i, k])
        np.add.at(w, (a, b), 1)
    o = np.where(w > 0, np.maximum(S / np.maximum(w, 1) - d, 0), 0).astype(np.float32)
    o = np.where(w > 0, np.maximum(cv2.GaussianBlur(o, (0, 0), .8), .85 * o), cv2.GaussianBlur(o, (0, 0), .8))
    return d + o, int(ok.sum())
