"""Přechody pro chodce: jeden přechod z kousků, které snímek ukázal, od obrubníku k obrubníku.

Zebru přeruší stín, auto nebo sjetý nátěr; pravidla ji spojí po společné ose, dotáhnou ke krajům vozovky a ověří na snímku 5 cm.
Přechod q = dict(c střed, t směr ulice, n směr chůze, a a b rozsah podél n, k rozteč, L délka pruhů, sk zešikmení, m je v mapě, …).
"""
import cv2
import numpy as np
import shapely
import znaceni5 as Z5
from shapely.geometry import LineString, Polygon


def je_na_snimku(c, t, n, lo, hi, L):
    """Střídají se na snímku světlé pruhy s asfaltem? (medián rozdílu jasu pruh − mezera, podíl pruhů světlejších než mezera)"""
    m = max(1, int(round((hi - lo) / 1.)))
    f = lambda u, v: Z5.orto5(*(c + n * u + t * v - .1), 4).reshape(-1, 3).mean(0)
    jas = lambda B: np.array(B) @ (.114, .587, .299)
    kr, V = (hi - lo) / m, (-L * .3, 0, L * .3)
    B = jas([f(lo + i * kr, v) for i in range(m + 1) for v in V]).reshape(-1, 3)
    G = jas([f(lo + (i + .5) * kr, v) for i in range(m) for v in V]).reshape(-1, 3)
    return float(np.median(B) - np.median(G)), float((B[:-1] - G > 14).mean())


def pruh(q, u):
    """Pruh zebry (V 7a, šířka 0,5 m) ve vzdálenosti u od středu napříč ulicí."""
    c, n, t = q["c"] + q["n"] * u + q["t"] * q["sk"] * u, q["n"] * .25, q["t"] * q["L"] / 2
    return Polygon([c + t + n, c + t - n, c - t - n, c - t + n])


def spoj_zebry(Q, R):
    """Kousky jedné zebry (mezi nimi stín, auto nebo sjetý nátěr) spojí do jedné od kraje ke kraji."""
    Q = sorted(Q, key=lambda q: q["a"] - q["b"])
    n0 = len(Q)
    zmena = True
    while zmena:
        zmena = False
        for i in range(len(Q)):
            for j in range(i + 1, len(Q)):
                p, q = Q[i], Q[j]
                if abs(q["c"] - p["c"]).max() > 45 or abs(p["t"] @ q["t"]) < .965:
                    continue
                f = lambda z, v: z["c"] + z["n"] * v + z["t"] * z["sk"] * v
                sp, sq = f(p, (p["a"] + p["b"]) / 2), f(q, (q["a"] + q["b"]) / 2)
                du, dw = (sq - sp) @ p["n"], (sq - sp) @ p["t"]
                E = np.array([f(p, p["a"]), f(p, p["b"]), f(q, q["a"]), f(q, q["b"])]) - sp
                u = E @ p["n"]
                if max(u[2:].min() - u[1], u[0] - u[2:].max()) > 7.5:
                    continue
                sk = dw / du if abs(du) > 3 else p["sk"]  # společná osa obou kousků
                if abs(sk) > .75 or abs(E @ p["t"] - sk * u).max() > 1.3:
                    continue
                x = LineString([sp + p["n"] * v + p["t"] * sk * v for v in (u.min() + .6, u.max() - .6)])
                if shapely.length(shapely.intersection(R, x)) < (.93 if x.length > 6 else .985) * x.length:
                    continue                             # mezi kousky je ostrůvek: dva přechody
                p.update(c=sp, sk=float(sk), a=float(u.min()), b=float(u.max()), L=max(p["L"], q["L"]), m=p["m"] or q["m"], j=p["j"] or q["j"], v=max(p["v"], q["v"]))
                Q.pop(j)
                zmena = True
                break
            if zmena:
                break
    print("zeber z kousků", n0, "→", len(Q))
    return Q


def cisto(q, u):
    """Osvětlená plocha bez nátěru v místě, kde by měl být další pruh."""
    c = q["c"] + q["n"] * u + q["t"] * q["sk"] * u
    b, g1, g2 = (np.array([Z5.orto5(*(c + q["n"] * w + q["t"] * v - .1), 4).reshape(-1, 3).mean(0) @ (.114, .587, .299) for v in (-1., -.4, .4, 1.)]) for w in (0., -.5, .5))
    return min(np.median(g1), np.median(g2)) > 100 and np.median(b - (g1 + g2) / 2) < 6


def dotahni(q, R, Ch):
    """Zebra vede od obrubníku k obrubníku: chybějící konec dotáhne ke kraji vozovky, za kterým je chodník nebo ostrůvek."""
    for sm in (-1, 1):
        e = q["a"] if sm < 0 else q["b"]
        f = lambda u: q["c"] + q["n"] * u + q["t"] * q["sk"] * u
        z = shapely.intersection(LineString([f(e), f(e + sm * 14)]), R)
        z = [g.length for g in shapely.get_parts(z) if g.distance(shapely.Point(f(e))) < .3]
        d = max(z) if z else 0.
        cil = d < 13.9 and len(Ch.query(shapely.Point(f(e + sm * (d + .3))), predicate="dwithin", distance=1.2)) > 0
        if d < 3.4 or cil and d < (13.9 if q["m"] else 6.5):
            m = int((d - .15) / q["k"] + .35)            # poslední pruh končí nejdál 0,6 m od obrubníku
            if d >= 3.4:                                 # daleko jen tam, kde to snímek nevyvrací (stín, koruna, auto)
                m = next((i for i in range(m) if cisto(q, e + sm * (i + 1) * q["k"])), m)
            while m > 0 and shapely.area(shapely.intersection(R, pruh(q, e + sm * m * q["k"]))) < .8 * .5 * q["L"]:
                m -= 1
            if m > 0:
                q["a" if sm < 0 else "b"] = e + sm * m * q["k"]


def ctverce(q):
    """V 7b místo pro přecházení: dvě řady čtverců 0,5 × 0,5 m po metru na krajích pásu."""
    o = []
    for s in (-1, 1):
        for u in np.arange(q["a"], q["b"] + .01, 1.):
            c = q["c"] + q["n"] * u + q["t"] * (q["sk"] * u + s * (q["L"] / 2 - .25))
            n, t = q["n"] * .25, q["t"] * .25
            o.append(Polygon([c + t + n, c + t - n, c - t - n, c - t + n]))
    return o


def srovnej(c, d, n, st, nk):
    """Posun (podél ulice, napříč), při kterém pruhy z mapy sednou na nátěr; None, když na čistém asfaltu žádný nátěr není."""
    a = Z5.orto5(*(c - 12.8), 512).astype(np.float32) @ np.array((.114, .587, .299), np.float32)
    if (a > 0).mean() < .9:
        return 0., 0.                                    # mimo snímek platí mapa
    a = cv2.blur(a, (5, 5))
    V, K = np.arange(-1.4, 1.5, .4), np.arange(nk)
    nej = (-1e9, 0., 0.)
    for u in np.arange(-3.6, 3.7, .4):
        for w in np.arange(-.5, .5, .1):
            q = c + n * (st + w + (K - (nk - 1) / 2))[:, None, None] + d * (u + V)[None, :, None]
            f = lambda q: a[np.clip(((q[..., 1] - c[1] + 12.8) / .05).astype(int), 0, 511), np.clip(((q[..., 0] - c[0] + 12.8) / .05).astype(int), 0, 511)]
            r = np.median(f(q) - (f(q + n * .5) + f(q - n * .5)) / 2, 1)            # rozdíl pruh − mezery, po pruzích
            nej = max(nej, (float(np.median(r) + .3 * r.mean() - .8 * abs(u)), float(u), float(w)))
    if nej[0] > 9:
        return nej[1:]
    return None if np.median(a[156:356, 156:356]) > 95 and nej[0] < 4 else (0., 0.)    # ve stínu nebo pod korunami platí mapa
