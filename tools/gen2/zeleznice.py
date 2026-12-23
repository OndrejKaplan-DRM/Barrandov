"""Železnice v Prokopském údolí a u Vltavy: osy kolejí z mapy srovnané na zaměřené osy (kód 51100), výška z terénu a z mostovek.

osy(zem, mostovka) a poloz(G, osy) volá stavby.py, až když zná mostovky.
"""
import os
import sys

import numpy as np
import shapely
from scipy.ndimage import gaussian_filter1d
from shapely import STRtree

from spolecne import X0, X1, Z0, Z1

KROK = 1.
TEMENO = .34                                             # temeno kolejnice nad štěrkem (pražec + kolejnice)


def spojite(L):
    """Navazující kusy tratě spojené do dlouhých čar (výhybky zůstanou jako konce)."""
    m = shapely.line_merge(shapely.multilinestrings(list(shapely.set_precision(np.array(L, object), .05))))     # bez uzlů v křížení nad sebou
    return [g for g in shapely.get_parts(m) if g.geom_type == "LineString" and g.length > 12]


def srovnej(P, T):
    """Posune body na zaměřenou osu, když leží do 1,6 m; mezi doklady posun plynule přejde."""
    t = np.gradient(P, axis=0)
    t /= np.maximum(np.hypot(*t.T), 1e-9)[:, None]
    n = np.c_[-t[:, 1], t[:, 0]]
    v = np.full(len(P), np.nan)
    for i in range(0, len(P), 2):
        r = shapely.LineString([P[i] - n[i] * 1.6, P[i] + n[i] * 1.6])
        q = [(np.array([g.x, g.y]) - P[i]) @ n[i] for j in T.query(r, predicate="intersects") for g in shapely.get_parts(shapely.intersection(T.geometries[j], r)) if g.geom_type == "Point"]
        if q:
            v[i] = min(q, key=abs)
    k = np.flatnonzero(np.isfinite(v))
    if not len(k):
        return P
    d = np.abs(np.arange(len(P))[:, None] - k[None]).min(1) if len(k) * len(P) < 4e7 else np.zeros(len(P))
    v = np.interp(np.arange(len(P)), k, v[k]) * np.clip(1.5 - d / 60., 0, 1)
    return P + n * gaussian_filter1d(v, 6, mode="nearest")[:, None]


def _obalka(h, sm, sklon=.028 * KROK):
    """Nejnižší křivka nad h (sm = 1), nebo nejvyšší pod h (sm = -1), která nestoupá víc než o daný sklon."""
    y = sm * np.asarray(h, float)
    for i in range(1, len(y)):
        y[i] = max(y[i], y[i - 1] - sklon)
    for i in range(len(y) - 2, -1, -1):
        y[i] = max(y[i], y[i + 1] - sklon)
    return sm * y


def sklon_trati(h):
    """Trať přemostí prohlubně (most, který výškopis nemá) a podjede vyvýšeniny (silnice nad tratí): sklon nejvýš 28 promile."""
    y = _obalka(_obalka(h, 1), -1)                       # zaplnit prohlubně
    return _obalka(_obalka(y, -1), 1)                    # srazit hrboly


def mostovky_trati(mosty_osm, mostovky):
    """Ke každému mostu, po kterém v mapě vede kolej, díly mostovky toho mostu, ve kterém leží největší část osy; silniční most nad tratí se tak nesplete."""
    t = STRtree([p for _, p, _ in mostovky])
    out = []
    for m in mosty_osm:
        d = {}
        for j in t.query(m, predicate="intersects"):
            d.setdefault(mostovky[j][0], []).append((shapely.length(shapely.intersection(m, mostovky[j][1])), j))
        k = max(d.values(), key=lambda q: sum(v for v, _ in q), default=[])
        out.append((m, [mostovky[j][1:] for _, j in k] if sum(v for v, _ in k) > .5 * m.length else []))
    return out


def osy(zem, mostovky=()):
    """zem(x, z) výška terénu; mostovky [(most, půdorys, funkce výšky)]. Vrátí [(osa, temeno, normály, kde je pod tratí prázdno bez mostu)]."""
    sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "uzly"), "/home/claude/barrandov/gen"]
    from zdroje import Zdroje
    Z = Zdroje()
    B = shapely.box(X0 + 4, Z0 + 4, X1 - 4, Z1 - 4)
    V = [(l, t) for l, t in zip(Z.osm["cesty"], Z.osm["c_vl"]) if t.get("railway") == "rail" and t.get("tunnel") in (None, "no")]
    L = [shapely.intersection(l, B) for l, _ in V]
    M = mostovky_trati([l for l, t in V if t.get("bridge") not in (None, "no") and l.intersects(B)], mostovky) if len(mostovky) else []
    T = STRtree(np.array(Z.linie[51100], object))
    out = []
    for l in spojite([g for q in L for g in shapely.get_parts(q) if g.geom_type == "LineString" and g.length > .1]):
        s = np.linspace(0, l.length, max(4, int(l.length / KROK) + 1))
        body = shapely.line_interpolate_point(l, s)
        P = srovnej(shapely.get_coordinates(body), T)
        P = np.c_[gaussian_filter1d(P[:, 0], 3, mode="nearest"), gaussian_filter1d(P[:, 1], 3, mode="nearest")]
        t = np.gradient(P, axis=0)
        t /= np.maximum(np.hypot(*t.T), 1e-9)[:, None]
        n = np.c_[-t[:, 1], t[:, 0]]
        h = np.median([zem(*(P + n * v).T) for v in (-.9, 0., .9)], 0)
        m = np.full(len(P), np.nan)
        for most, dily in M:
            i = np.flatnonzero(shapely.distance(body, most) < .12) if dily else ()
            if len(i) > 3:                                # kolej, která mostovku jen podchází, má na mostě jediný bod
                for p, f in dily:
                    j = i[shapely.contains_xy(p, *P[i].T)]
                    m[j] = [f(*q) for q in P[j]]
        h0 = np.where(np.isfinite(m), 1e3, h)            # na mostovce nic nechybí
        h = np.where(np.isfinite(m), m, h)
        r = np.pad(h, 8, mode="edge")                    # drobné hrboly a díry výškopisu pryč, pak plynulý sklon
        h = np.median(np.stack([r[i:len(h) + i] for i in range(17)]), 0)
        y = gaussian_filter1d(sklon_trati(h), 9, mode="nearest")
        e = np.maximum(np.where(np.isfinite(m), m, -1e3) - y, 0)                            # mostovka v modelu o kus výš: trať na ni najede zvolna
        r = np.pad(e, 45, mode="edge")
        y = gaussian_filter1d(y + np.max([r[45 + k:len(e) + 45 + k] * np.exp(-(k / 18.) ** 2) for k in range(-45, 46)], 0), 3, mode="nearest")
        out.append((P, y + TEMENO, n, y - h0 > .8))
    return out


def poloz(G, O):
    """Kolejnice (plochá pata jen naznačená) po úsecích, kde se směr a sklon nezmění; vrátí pražce (x, y, z, úhel)."""
    PR = []
    for P, y, n, prazdno in O:
        S = np.c_[P[:, 0], y, P[:, 1]]
        z = np.flatnonzero(prazdno)
        for q in np.split(z, np.flatnonzero(np.diff(z) > 3) + 1) if len(z) else ():        # propustek nebo mostek, který nemá ani jeden zdroj: betonová deska
            a, b = max(q[0] - 2, 0), min(q[-1] + 3, len(S))
            if b - a > 3:
                G.b((158, 155, 148), "beton")
                G.tazeni(S[a:b], n[a:b], [(-2.3, -.30), (2.3, -.30), (2.3, -.95), (-2.3, -.95), (-2.3, -.30)])
        d = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
        k = [0]                                          # stačí body, mezi kterými je osa rovná na 2 cm
        i = 0
        while i < len(S) - 1:
            j = min(i + 2, len(S) - 1)
            while j < len(S) - 1 and j - i < 40:
                q = S[i] + (S[j + 1] - S[i]) * ((d[i:j + 2] - d[i]) / max(d[j + 1] - d[i], 1e-9))[:, None]
                if np.abs(q - S[i:j + 2]).max() > .02:
                    break
                j += 1
            k.append(j)
            i = j
        k = np.unique(k)
        for e in (.7535, -.7535):
            G.b((138, 134, 130), "kov")
            G.tazeni(S[k], n[k], [(e - .036, -.012), (e - .03, 0), (e + .03, 0), (e + .036, -.012)])
            G.b((92, 66, 50), "hladka")
            G.tazeni(S[k], n[k], [(e - .06, -.16), (e - .036, -.012)])
            G.tazeni(S[k], n[k], [(e + .036, -.012), (e + .06, -.16)])
        ss = np.arange(.3, d[-1] - .3, .61)
        PR.append(np.c_[np.interp(ss, d, P[:, 0]), np.interp(ss, d, y), np.interp(ss, d, P[:, 1]), np.arctan2(np.interp(ss, d, n[:, 0]), np.interp(ss, d, n[:, 1]))])
    return np.concatenate(PR)
