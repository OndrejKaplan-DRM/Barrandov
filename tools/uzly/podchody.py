"""Podchody a podjezdy: tubus pod komunikací, zapuštěná rampa nebo schodiště s opěrnými zdmi, portál v náspu.

Osa tubusu je z OpenStreetMap, obrys zářezu ze zaměřených zdí a okrajů chodníku, dno z výškopisu.
Výškopis je u zdí zaoblený (metrová síť), proto se profil skládá z rovných úseků: podesta u tubusu, rampa nebo ramena schodů, povrch.
"""
import numpy as np
import shapely

from zdroje import uroven

ZDI = (61422, 71422, 81422, 61210, 71210, 81210)
SVETLA = 2.5                                             # světlá výška podchodu pro pěší
STROP = .45                                              # tloušťka stropu
PARAPET = 1.05                                           # zeď nad okolním terénem


def osa_cesty(l, od, delka, krok=.5):
    """Body cesty od daného konce po krocích, směr a normála."""
    c = shapely.get_coordinates(l)
    if np.hypot(*(c[0] - od)) > np.hypot(*(c[-1] - od)):
        c = c[::-1]
    l = shapely.LineString(c)
    s = np.arange(0, min(l.length, delka) + 1e-6, krok)
    p = shapely.get_coordinates(shapely.line_interpolate_point(l, s))
    if len(p) < 3:
        return None
    d = np.gradient(p, axis=0)
    d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)
    return s, p, d, np.c_[-d[:, 1], d[:, 0]]


def hloubka(Z, p, n):
    """Dno zářezu a úroveň okolí podél osy."""
    dno = np.min([np.minimum(Z.vyska(*(p + n * v).T), Z.vyska(*(p + n * v).T, True)) for v in (-1.2, -.8, -.4, 0, .4, .8, 1.2)], 0)
    b = [np.median([Z.vyska(*(p + n * v * s).T) for v in (5., 6.5, 8.)], 0) for s in (-1, 1)]
    return dno, np.minimum(*b), b


def paprsek(c, d, L, dal):
    """Vzdálenost od c ve směru d k nejbližší čáře."""
    r = shapely.LineString([c, c + d * dal])
    q = [shapely.Point(c).distance(shapely.intersection(r, l)) for l in L if l.intersects(r)]
    return min(q) if q else np.nan


def zarez(Z, E, t, ramena, sirka):
    """Zapuštěný přístup u konce podchodu. E konec osy tubusu, t směr ven z tubusu. Vrátí seznam zářezů (může vést na dvě strany)."""
    out = []
    V = [(l, a) for l, a in Z.cesty(shapely.Point(E).buffer(1.), lambda a: a.get("highway") and uroven(a) == 0)]
    # navazující cesty mohou být rozdělené (schody + chodník): prodloužit o další úsek
    for l, a in V:
        c = shapely.get_coordinates(l)
        k = c[-1] if np.hypot(*(c[0] - E)) < np.hypot(*(c[-1] - E)) else c[0]
        if l.length < 30:
            dal = [m for m, b in Z.cesty(shapely.Point(k).buffer(.3), lambda b: b.get("highway") and uroven(b) == 0) if b["id"] != a["id"] and m.distance(shapely.Point(E)) > 1.5]
            if dal:
                def odklon(m):
                    q = shapely.get_coordinates(m)
                    q = q if np.hypot(*(q[0] - k)) < np.hypot(*(q[-1] - k)) else q[::-1]
                    w0, w1 = k - E, q[1] - q[0]
                    return -(w0 @ w1) / max(np.linalg.norm(w0) * np.linalg.norm(w1), 1e-9)
                m = min(dal, key=odklon)
                q, c = shapely.get_coordinates(m), (c if np.hypot(*(c[0] - E)) < np.hypot(*(c[-1] - E)) else c[::-1])
                q = q if np.hypot(*(q[0] - k)) < np.hypot(*(q[-1] - k)) else q[::-1]
                l = shapely.LineString(np.vstack([c, q[1:]]))
        o = osa_cesty(l, E, 75)
        if o is None:
            continue
        s, p, d, n = o
        dno, okoli, _ = hloubka(Z, p, n)
        hl = okoli - dno
        deep = np.nonzero(hl > .9)[0]
        if not len(deep) or s[deep[0]] > 7:
            continue
        konec = deep[0]
        while konec + 1 < len(s) and hl[konec + 1] > .35:
            konec += 1
        if s[konec] < 4:
            continue
        m = (s >= 1.5) & (np.arange(len(s)) <= konec)
        q = p[m]
        if len(q) < 6:
            continue
        c0 = q.mean(0)
        e = np.linalg.svd(q - c0)[2][0]
        e = e if e @ (q[-1] - q[0]) > 0 else -e
        if any(abs(z["e"] @ e) > .9 and z["e"] @ e > 0 for z in out):
            continue
        nn = np.array([-e[1], e[0]])
        o0 = c0 + e * ((np.asarray(E) - c0) @ e)          # počátek: pata E na ose zářezu
        umax = float((p[konec] - o0) @ e)
        B = shapely.LineString([o0 - e * 12, o0 + e * (umax + 12)]).buffer(9)
        W = [x for _, x in Z.cary(B, ZDI)]
        S, tS = Z.plochy
        H = [S[i][2].boundary for i in tS.query(B, predicate="intersects") if S[i][0] in ("chodnik", "stavba")]
        kr = {}
        for z_, L in (("zed", W), ("okraj", H)):
            for sm in (-1, 1):
                r = [paprsek(o0 + e * u, nn * sm, L, 6.5) for u in np.arange(2.5, max(4, umax - 2), 1.)]
                r = np.array([x for x in r if np.isfinite(x) and x > .5])
                kr[z_, sm] = float(np.median(r)) if len(r) > .4 * max(1, umax - 4) else np.nan
        # zdi mapa kreslí jako líc nebo osu; okraj chodníku je záloha
        v = {sm: kr["zed", sm] if np.isfinite(kr["zed", sm]) and kr["zed", sm] < 4.5 else kr["okraj", sm] if np.isfinite(kr["okraj", sm]) and kr["okraj", sm] < 4 else sirka / 2 for sm in (-1, 1)}
        if v[-1] + v[1] < 1.8:
            v = {-1: sirka / 2, 1: sirka / 2}
        u0 = paprsek(o0 + e * .5, -e, W, 9.)
        u0 = u0 if np.isfinite(u0) else paprsek(o0 + e * .5, -e, H, 9.)
        u0 = -(u0 - .5) if np.isfinite(u0) and u0 < 7 else -sirka / 2 - .2
        # konec zářezu: kde zdi končí, nejdřív však tam, kde je hloubka pod 35 cm
        wk = [float((np.asarray(c_) - o0) @ e) for w in W for c_ in w.coords if abs((np.asarray(c_) - o0) @ nn) < 5]
        wk = [w for w in wk if umax - 6 < w < umax + 9]
        u1 = max(umax, max(wk)) if wk else umax + .5
        pu = lambda u: o0 + e * np.asarray(u, float)[..., None]
        us = np.arange(max(u0 + .6, -1.5), 3.1, .5)
        y0 = float(np.percentile(hloubka(Z, pu(us), np.tile(nn, (len(us), 1)))[0], 20))
        k = pu(np.array([u1 + .8, u1 + 1.6]))
        y1 = float(np.median(Z.vyska(*k.T)))
        out.append(dict(e=e, n=nn, o=o0, u0=float(u0), u1=float(u1), v0=-v[-1], v1=v[1], y0=y0, y1=y1, zdi=bool(W), osm=a["id"], schody_osm=[x for x in V if x[1].get("highway") == "steps"]))
    return out


def profil(z, um, ramena, schody):
    """Lomený profil dna: [(u, y, druh úseku do dalšího bodu)]."""
    P = lambda q: ((np.asarray(q) - z["o"]) @ z["e"], (np.asarray(q) - z["o"]) @ z["n"])
    R = []
    for r in ramena:
        (a, va), (b, vb) = P(r["a"]), P(r["b"])
        if z["v0"] - .5 < (va + vb) / 2 < z["v1"] + .5 and abs(r["d"] @ z["e"]) > .95 and r["w"] > .5 * (z["v1"] - z["v0"]) and um - .5 < min(a, b) and max(a, b) < z["u1"] + 3:
            R.append((min(a, b), max(a, b)))
    if not R and schody:
        for l, _ in schody:
            u = [P(c)[0] for c in l.coords]
            a, b = max(min(u), um), min(max(u), z["u1"])
            dh = z["y1"] - z["y0"]
            if b - a > 2:
                L = max(b - a, dh / .56)
                R = [(a, a + L)] if dh < 2.4 else [(a, a + (L - 1.4) / 2), (a + (L + 1.4) / 2, a + L)]
    dh = z["y1"] - z["y0"]
    if not R and dh > .16 * (z["u1"] - um):               # na rampu moc příkré: ramena 1 : 2, nad 2,4 m s mezipodestou
        L, a = dh / .5, um + .3
        R = [(a, a + L)] if dh < 2.4 else [(a, a + L / 2), (a + L / 2 + 1.4, a + L + 1.4)]
        z["u1"] = max(z["u1"], R[-1][1])
    if not R:
        return [(z["u0"], z["y0"], "rovina"), (um, z["y0"], "rampa"), (z["u1"], z["y1"], "konec")]
    R.sort()
    L = sum(b - a for a, b in R)
    y, o = z["y0"], [(z["u0"], z["y0"], "rovina")]
    for a, b in R:
        o.append((a, y, "schody"))
        y += (z["y1"] - z["y0"]) * (b - a) / L
        o.append((b, y, "rovina"))
    if z["u1"] - R[-1][1] > .3:
        o.append((z["u1"], z["y1"], "konec"))
    else:
        z["u1"] = R[-1][1]
        o[-1] = (R[-1][1], y, "konec")
    return o


def obrys(z, a=None, b=None, rozsir=0.):
    a, b = z["u0"] if a is None else a, z["u1"] if b is None else b
    q = lambda u, v: z["o"] + z["e"] * u + z["n"] * v
    return shapely.Polygon([q(a - rozsir, z["v0"] - rozsir), q(b + rozsir, z["v0"] - rozsir), q(b + rozsir, z["v1"] + rozsir), q(a - rozsir, z["v1"] + rozsir)])


def res(Z, u, ramena):
    """Podchod jako celek: dict(osa, sirka, vyska, konce=[dict(typ, ...)])."""
    o = Z.osm
    ids = set(u["osm"])
    L = shapely.line_merge(shapely.union_all([l for l, a in Z.cesty(shapely.from_wkt(u["obrys"]).buffer(5), lambda a: a["id"] in ids)]))
    if L.geom_type != "LineString":
        L = max(shapely.get_parts(L), key=lambda g: g.length)
    auto = u["cesta"] in ("residential", "service", "primary_link", "tertiary", "unclassified")
    w = {"residential": 7.2, "service": 5.2, "primary_link": 9.}.get(u["cesta"], 3.4)
    h = 4.3 if auto else SVETLA
    c = shapely.get_coordinates(L)
    K = []
    for E, V in ((c[0], c[1]), (c[-1], c[-2])):
        t = (E - V) / np.linalg.norm(E - V)
        zz = [] if auto else zarez(Z, E, t, ramena, w)
        if zz:
            for z in zz:
                sm = -1 if (-t) @ z["n"] < 0 else 1        # strana zářezu, na které je tubus
                um = 0.
                if t @ z["e"] > .85:                     # přístup pokračuje v ose tubusu: ústí je v čele
                    sm, z["u0"] = 0, max(z["u0"], -.2)
                    um = z["u0"] - w / 2 - .2
                elif len(zz) == 1 and abs(z["u0"] + w / 2) < 1.8:
                    um = z["u0"] + w / 2 + .12
                z["strana"], z["um"] = sm, um
                z["profil"] = profil(z, um + w / 2 + .25, ramena, z.pop("schody_osm"))
            z = zz[0]
            if z["strana"]:
                ust, smer = z["o"] + z["e"] * z["um"] + z["n"] * (z["v1"] if z["strana"] > 0 else z["v0"]), -z["n"] * z["strana"]
            else:
                ust, smer = z["o"] + z["e"] * z["u0"] + z["n"] * (z["v0"] + z["v1"]) / 2, z["e"]
            K.append(dict(typ="zarez", zarezy=zz, bod=ust, smer=smer, y=z["y0"]))
        else:
            # v náspu: úroveň cesty 1–4 m před portálem
            q = E + t * np.array([[1.], [2.], [3.5]])
            y = float(np.median(np.minimum(Z.vyska(*q.T), Z.vyska(*q.T, True))))
            K.append(dict(typ="naspu", bod=np.asarray(E, float), smer=t, y=y))
    return dict(id=u["id"], osa=L, w=w, h=h, auto=auto, konce=K, cesta=u["cesta"])
