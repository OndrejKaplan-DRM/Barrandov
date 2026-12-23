"""Řady oken a stropy v jedné rovině kolem celého domu.

Odečet fasády počítá podlaží každé stěny zvlášť, a tak se řady sousedních stěn lišily o desítky centimetrů. Podlaha je ale v domě společná:
určí ji lodžie (podlaha lodžie = strop pod ní) a nadpraží běžných oken 2,35 m nad podlahou. Stěny s malou odchylkou se dorovnají, okna
schodiště (o půl podlaží jinde) a stěny, které se liší víc, zůstanou podle odečtu.
"""
import numpy as np

NADPRAZI = 2.35                                          # horní hrana běžného okna nad podlahou
MEZ = .62                                                # větší rozdíl není chyba odečtu


def kruh(v, P):
    """Rozdíl zkrácený na ±P/2."""
    return (v + P / 2) % P - P / 2


def podlaha(F, Y):
    """Společná výška podlahy (fáze v rámci P): F = {stěna: odečet}, Y = {stěna: horní hrana}. Vrací (P, fáze) nebo None."""
    P = np.array([f["P"] for f in F.values()])
    if not len(P):
        return None
    P = float(np.median(P))
    v, w = [], []
    for i, f in F.items():
        if abs(f["P"] - P) > .06:
            continue
        a = Y[i] - f["yp"]
        for l in f["lod"]:
            v.append(a)
            w.append(2. * (l["x1"] - l["x0"]))
        for o in f["okna"]:
            if 1.1 < o["h"] < 2.6 and o["x1"] - o["x0"] > .8:
                v.append(a + f["par"] - o["r"] + o["h"] - NADPRAZI)
                w.append(o["x1"] - o["x0"])
    if len(v) < 2:
        return None
    v, w = np.array(v), np.array(w)
    D = np.abs(kruh(v[:, None] - v[None], P))            # nejhustší místo hlasů, ne průměr: schodiště a chyby by ho posunuly
    s = v[int(np.argmax(((D < .3) * w).sum(1)))]
    for _ in range(3):
        d = kruh(v - s, P)
        k = np.abs(d) < .35
        s = s + float(np.average(d[k], weights=w[k]))
    return (P, s) if w[np.abs(kruh(v - s, P)) < .4].sum() > .45 * w.sum() else None


def srovnej(f, y, rada):
    """Odečet stěny dorovnaný na společnou podlahu (kopie), nebo beze změny."""
    P, s = rada
    if abs(f["P"] - P) > .06:
        return f
    d = float(kruh(s - (y - f["yp"]), P))                # o kolik výš má být podlaha
    if abs(d) > MEZ:
        return f
    g = dict(f, yp=f["yp"] - d, okna=[])
    for o in f["okna"]:
        r = o["r"] + d                                   # naměřené místo okna se zatím nemění
        e = f["par"] - r + o["h"] - NADPRAZI
        if o["h"] < 2.6 and abs(e) < MEZ:
            r = min(r + e, f["par"])                     # nadpraží do společné řady; francouzské okno nejvýš po podlahu
        elif abs(abs(e) - P / 2) < .4:
            r += e - np.sign(e) * P / 2                  # okno na mezipodestě schodiště
        g["okna"].append(dict(o, r=float(r)))
    return g
