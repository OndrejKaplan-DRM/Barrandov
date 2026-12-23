"""Zastávky tramvaje: přístřešky, nástupiště, schody, lávka s pylonem a zábradlí mezi kolejemi."""
import numpy as np
import shapely
from shapely import STRtree

from plochy import cary
from spolecne import vystup
from stavby_mosty import MOSTOVKA
from stavby_zaklad import CEDULE, G, POCH, UZ, Trat, zabradli_trubky, zblizka, zem


def prihrada(P, N, w=.55, r=.022, barva=(224, 226, 226)):
    """Trojboký příhradový nosník podél bodů P (n×3), N = vodorovná normála."""
    P = np.asarray(P, float)
    n3 = np.c_[N[:, 0], 0 * N[:, 0], N[:, 1]]
    a, b, c = P + n3 * w / 2, P - n3 * w / 2, P + [0, w * .85, 0]
    G.b(barva, "kov")
    for q in (a, b, c):
        G.trubka(q, r * 1.5, 6)
    for i in range(len(P) - 1):
        for u, v in ((a, c), (b, c), (a, b)):
            G.trubka([u[i], v[i + 1]] if i % 2 else [v[i], u[i + 1]], r, 4)


def stanice_oblouk(T, sa, sb, barva, nosnik=(224, 226, 226), trubka=None, jmeno=""):
    """Zastávka s obloukovými přístřešky: žebra, sklo, příhradové nosníky, velké děrované oblouky nad kolejemi."""
    for strana, sx in ((1, sa), (-1, sb)):
        s0, s1 = sx - 30, sx - 2 if strana > 0 else sx + 28
        if strana < 0:
            s0, s1 = sx + 2, sx + 30
        eb = lambda v: float(np.interp(v, T.s, T.eb))
        def prof(v, u):
            """Tvar žebra: u 0–1 od paty vzadu přes hřbet k okraji nástupiště."""
            th = np.pi * (1.02 - .80 * u)                # od zadní paty nahoru dopředu
            e = 4.25 + 1.75 * -np.cos(th)
            h = .32 + 3.15 * np.sin(np.clip(th, 0, np.pi)) ** .62
            e = 5.55 - 3.35 * u ** 1.25
            h = .32 + 3.05 * np.sin(np.pi / 2 * min(1, u * 1.75)) - .30 * max(0, u - .57) ** 1.4 * 2
            e = e + .45 * np.sin(np.pi * min(1, u * 1.6)) * (1 - u)
            return (e if strana > 0 else eb(v) - e), h
        S = np.arange(s0, s1 + .1, 2.55)
        U = np.linspace(0, 1, 13)
        for v in S:
            q = np.array([T.bod(v, *prof(v, u)) for u in U])
            G.b(barva, "kov").trubka(q, .075, 7)
        q = np.array([[T.bod(v, *prof(v, u)) for u in U] for v in S])
        G.b((176, 200, 204) if barva[2] >= barva[0] else (196, 196, 190), "sklo")
        for a in range(len(S) - 1):
            for k in range(len(U) - 1):
                if k == 0:
                    continue
                A, B, C, D = q[a, k], q[a + 1, k], q[a + 1, k + 1], q[a, k + 1]
                G.ctyr(A, B, C, D)
        for k in (4, 8, 12):
            G.b(trubka if trubka and k == 12 else barva, "kov").trubka(q[:, k], .15 if trubka and k == 12 else .035, 8)
        # lavičky
        for v in np.arange(s0 + 3, s1 - 2, 5.1):
            c = T.bod(v, (4.75 if strana > 0 else eb(v) - 4.75), .72)
            tt = [np.interp(v, T.s, T.t[:, 0]), np.interp(v, T.s, T.t[:, 1])]
            G.b((140, 142, 144), "tahokov").kvadr(c, tt, 2.4, .05, .45, dno=True)
            for u in (-.9, .9):
                G.b((110, 112, 114), "kov").kvadr(c + np.array([tt[0] * u, -.4, tt[1] * u]), tt, .06, .4, .36)
        e = 1.75 if strana > 0 else None
        P = np.array([T.bod(v, (1.9 if strana > 0 else eb(v) - 1.9), 4.55) for v in np.arange(s0 - 3, s1 + 3.1, 1.2)])
        N = np.array([[np.interp(v, T.s, T.n[:, 0]), np.interp(v, T.s, T.n[:, 1])] for v in np.arange(s0 - 3, s1 + 3.1, 1.2)])
        prihrada(P, N, barva=nosnik)
        c = T.bod(s1 - 4 if strana > 0 else s0 + 4, (5.0 if strana > 0 else eb(s0) - 5.0), 0)
        tt = np.array([np.interp(sx, T.s, T.t[:, 0]), np.interp(sx, T.s, T.t[:, 1])]) * strana
        for v in (s0 + 4, (s0 + s1) / 2, s1 - 4):
            c = T.bod(v, (3.1 if strana > 0 else eb(v) - 3.1), 2.92)
            CEDULE.append(dict(t=jmeno, p=c.round(2).tolist(), a=round(float(np.arctan2(-tt[0], -tt[1])), 3), d="zastavka"))
    # velké oblouky přes obě koleje: plnostěnný pás s kruhovými otvory
    m = (sa - 16 + sb + 16) / 2
    for v in np.arange(m - 21, m + 21.1, 10.5):
        eb = float(np.interp(v, T.s, T.eb))
        a, b = eb - 5.9, 5.9
        th = np.linspace(np.pi * 1.0, 0, 27)
        P = np.array([T.bod(v, (a + b) / 2 + (b - a) / 2 * np.cos(t) * (1 + .05 * np.sin(t)), .2 + 6.1 * np.sin(t) ** .72 if np.sin(t) > 0 else .2) for t in th])
        t3 = np.array([np.interp(v, T.s, T.t[:, 0]), 0, np.interp(v, T.s, T.t[:, 1])])
        oblouk_der(P, t3, barva)
        G.b((90, 94, 98), "kov").kvadr(T.bod(v, eb / 2, 5.95), [1, 0], .32, .2, .32, dno=True)


def oblouk_der(P, t3, barva, w=.40, s=.20):
    """Oblouk z plechu: stojina s kruhovými otvory a dvě pásnice."""
    q = np.gradient(P, axis=0)
    q /= np.linalg.norm(q, axis=1, keepdims=True)
    R = np.cross(q, t3)
    R *= np.sign(((P - P.mean(0)) * R).sum(1, keepdims=True))
    a, b = P + R * w / 2, P - R * w / 2
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    z = np.zeros(len(L) - 1)
    uv = np.stack([np.c_[L[:-1], z + w], np.c_[L[1:], z + w], np.c_[L[1:], z], np.c_[L[:-1], z]], 1)
    G.b(barva, "derovana").ctyrky(b[:-1], b[1:], a[1:], a[:-1], uv)
    G.b(barva, "kov")
    for c in (a, b):
        G.ctyrky((c - t3 * s / 2)[:-1], (c - t3 * s / 2)[1:], (c + t3 * s / 2)[1:], (c + t3 * s / 2)[:-1])
        G.ctyrky((c - t3 * s / 2 + R * .018)[1:], (c - t3 * s / 2 + R * .018)[:-1], (c + t3 * s / 2 + R * .018)[:-1], (c + t3 * s / 2 + R * .018)[1:])


def nastupiste(T, sx, strana, e1=5.3, l0=64, l1=2, barva=(196, 190, 176)):
    """Nástupiště 24 cm nad kolejnicí: kamenná hrana, dlažba, rampy na koncích."""
    v = .24
    s = np.r_[np.arange(sx - l0, sx + l1, 2.), sx + l1] if strana > 0 else np.r_[np.arange(sx - l1, sx + l0, 2.), sx + l0]
    eb = np.interp(s, T.s, T.eb)
    E = lambda e: (np.full(len(s), e) if strana > 0 else eb - e)
    h = np.minimum(v, np.minimum(s - s[0], s[-1] - s) / 3.4 * (v + .1) - .1)
    Q = lambda e, dh=0.: np.array([T.bod(a, b, c + dh) for a, b, c in zip(s, E(e), h)])
    A, A0, B, C = Q(1.36), Q(1.36, -.55), Q(1.76), Q(e1)
    o = 1 if strana > 0 else -1
    def pas(p, q):
        G.ctyrky(*((p[1:], q[1:], q[:-1], p[:-1]) if o > 0 else (p[:-1], q[:-1], q[1:], p[1:])))
    G.b(barva, "beton")
    pas(A, B)
    G.ctyrky(*((A0[1:], A0[:-1], A[:-1], A[1:]) if o > 0 else (A0[:-1], A0[1:], A[1:], A[:-1])))
    D = Q(e1, -.8)
    G.ctyrky(*((D[:-1], D[1:], C[1:], C[:-1]) if o > 0 else (D[1:], D[:-1], C[:-1], C[1:])))
    G.b((158, 146, 136), "parketa")
    pas(B, C)
    F, F2 = Q(1.86, .006), Q(2.26, .006)                 # varovný pás
    G.b((142, 66, 56), "hladka")
    pas(F, F2)
    for i in range(len(s) - 1):
        POCH.append(np.array([[A[i], C[i], C[i + 1]], [A[i], C[i + 1], A[i + 1]]]))


def schody(T):
    """Schodiště z technické mapy: každý stupeň jako blok s výškou podle terénu."""
    L, _ = cary({60407: ""})
    U = shapely.union_all(np.array([l for l in L if l.length < 60], object), grid_size=.01)
    F = shapely.get_parts(shapely.polygonize([U]))
    F = F[~shapely.dwithin(shapely.centroid(F), UZ["schody"], .1)]
    dum = STRtree(np.array([s[2] for s in vystup("plochy.pkl") if s[0] == "dum"], object))
    mm = shapely.minimum_rotated_rectangle(F)
    n = 0
    G.b((178, 173, 163), "beton")
    for f, m in zip(F, mm):
        if m.geom_type != "Polygon" or not .12 < f.area < 9:
            continue
        c = np.asarray(m.exterior.coords)
        a, b = sorted((np.hypot(*(c[1] - c[0])), np.hypot(*(c[2] - c[1]))))
        if not .2 < a < .62 or b < .7 or len(dum.query(f.centroid, predicate="within")):
            continue
        x = np.asarray(f.exterior.coords)
        y = zem(x[:, 0], x[:, 1]).max() + .09
        G.deska(f, float(y), .45)
        n += 1
    print("stupňů schodišť", n)


def lavka_pylon():
    """Šikmý bílý pylon zakřivené lávky se závěsy."""
    V = [q for q in MOSTOVKA if q[0] == 1000170]
    if not V:
        return
    U = shapely.union_all([p.buffer(.05) for _, p, _ in V])
    c = shapely.get_coordinates(U)
    pata = np.array([449., -112.])
    y0 = float(zem(*pata))
    j = np.argmin(np.hypot(*(c - pata).T))
    d = c[j] - pata
    d = d / max(np.linalg.norm(d), .1)
    e = np.array([-d[1], d[0]])
    top = pata + d * 1.5
    yt = y0 + 27
    G.b((236, 238, 238), "kov")
    q0, q1 = [], []
    for s in (-1, 1):
        a, b = [pata[0] + e[0] * s * .9, y0 - .3, pata[1] + e[1] * s * .9], [top[0] + e[0] * s * .25, yt, top[1] + e[1] * s * .25]
        P = np.linspace(a, b, 12)
        (q0 if s < 0 else q1).extend(P)
        G.trubka(P, .19, 10)
    for i in range(1, 12):
        G.trubka([q0[i], q1[i]], .09, 7)
        if i < 11:
            G.trubka([q0[i], q1[i + 1]], .05, 6)
    hr = shapely.get_coordinates(shapely.line_interpolate_point(U.geoms[0].exterior if U.geom_type != "Polygon" else U.exterior, np.linspace(0, 1, 60, endpoint=False), normalized=True))
    st = STRtree([p for _, p, _ in V])
    G.b((214, 216, 218), "drat")
    k = 0
    for h in hr:
        r = np.hypot(*(h - pata))
        if 8 < r < 46 and k % 2 == 0:
            f = V[int(st.nearest(shapely.Point(h)))][2]
            G.trubka([[top[0], yt - .4 - .12 * (k % 14), top[1]], [h[0], float(f(h[0], h[1])) + .1, h[1]]], .022, 5)
        k += 1


def mezikolejni(T, s0, s1, barva):
    """Zábradlí mezi kolejemi u zastávky."""
    with zblizka():
        s = np.arange(s0, s1 + .1, 2.4)
        P = np.array([T.bod(v, float(np.interp(v, T.s, T.eb)) / 2, 0.) for v in s])
        for q in P:
            G.b(barva, "kov").trubka([q - [0, .2, 0], q + [0, 1.05, 0]], .055, 7)
        G.b((206, 208, 210), "kov").trubka(P + [0, 1.08, 0], .042, 7)


def stanice_kridla(T, sa, sb, sloup, trm, strecha, jmeno=""):
    """Zastávka se šikmými sloupy, křídlovými střechami a prostředním stožárem s lany."""
    m = (sa - 15 + sb + 15) / 2
    eb = float(np.interp(m, T.s, T.eb))
    vr = T.bod(m, eb / 2, 0)
    G.b(trm, "kov").trubka([vr - [0, .3, 0], vr + [0, 6, 0], vr + [0, 11.5, 0]], .17, 10)
    G.trubka([vr + [0, 11.5, 0], vr + [0, 13.2, 0]], .06, 7)
    for strana, sx in ((1, sa), (-1, sb)):
        s0, s1 = (sx - 27, sx - 3) if strana > 0 else (sx + 3, sx + 27)
        E = lambda v, e: e if strana > 0 else float(np.interp(v, T.s, T.eb)) - e
        c = (s0 + s1) / 2
        for u in (-6.5, 6.5):
            G.b(sloup, "kov")
            a, b = T.bod(c + u * .86, E(c, 3.9), .1), T.bod(c + u, E(c, 3.3), 3.25)
            G.trubka([a, b], .14, 9)
            G.b(trm, "kov").trubka([T.bod(c + u, E(c, 5.6), 3.75), b, T.bod(c + u, E(c, 1.6), 3.0)], .08, 7)
        # deska střechy: mírně prohnuté křídlo
        X = np.linspace(-9.5, 9.5, 11)
        Q = lambda u, e, h: T.bod(c + u, E(c, e), h + .28 * (u / 9.5) ** 2)
        for a, b in zip(X[:-1], X[1:]):
            for (e0, h0), (e1, h1) in (((1.5, 3.08), (3.4, 3.42)), ((3.4, 3.42), (5.8, 3.92))):
                G.b(strecha, "plexi")
                p = [Q(a, e0, h0), Q(b, e0, h0), Q(b, e1, h1), Q(a, e1, h1)]
                G.ctyr(*(p if strana < 0 else p[::-1]))
        for e, h in ((1.5, 3.08), (5.8, 3.92), (3.4, 3.42)):
            G.b(trm, "kov").trubka([Q(u, e, h) for u in X], .06, 7)
        for u in X[::2]:
            G.trubka([Q(u, 1.5, 3.06), Q(u, 3.4, 3.40), Q(u, 5.8, 3.90)], .045, 6)
            G.b((70, 74, 76), "drat").trubka([Q(u, 2.2, 3.25), vr + [0, 11., 0]], .010, 4)
            G.b(trm, "kov")
        # lampy: vodorovná ramena s koulí
        for v in (s0 - 3, s1 + 3):
            a = T.bod(v, E(v, 5.2), 0)
            G.b(trm, "kov").trubka([a, a + [0, 5.2, 0]], .07, 8)
            t_ = T.bod(v, E(v, 1.9), 4.2)
            G.trubka([T.bod(v, E(v, 6.2), 3.95), T.bod(v, E(v, 5.2), 4.0), t_], .05, 6)
            G.b((238, 240, 236), "svitidlo").kvadr(T.bod(v, E(v, 2.6), 3.74), [1, 0], .30, .30, .30, dno=True)
        # zadní stěna a lavička
        P = [T.bod(c + u, E(c, 5.0), .3) for u in (-5, 5)]
        G.b((190, 206, 206), "sklo").ctyr(P[0], P[1], P[1] + [0, 2.1, 0], P[0] + [0, 2.1, 0])
        tt = [np.interp(c, T.s, T.t[:, 0]), np.interp(c, T.s, T.t[:, 1])]
        G.b((120, 84, 52), "drevo").kvadr(T.bod(c, E(c, 4.6), .72), tt, 5.4, .06, .42, dno=True)
        tt = np.array(tt) * strana
        for v in (s0 + 2, s1 - 2):
            CEDULE.append(dict(t=jmeno, p=T.bod(v, E(v, 3.0), 2.75).round(2).tolist(), a=round(float(np.arctan2(-tt[0], -tt[1])), 3), d="zastavka"))


def pristresek(T, c, E, hor, l=12., sirka=2.3):
    """Přístřešek zastávky: tři sloupky, plochá střecha, skleněná zadní stěna a lavice; E(e) = stranová poloha."""
    tt = np.array([np.interp(c, T.s, T.t[:, 0]), np.interp(c, T.s, T.t[:, 1])])
    for u in (-l / 2 + 1, 0, l / 2 - 1):
        G.b((70, 74, 80), "kov").kvadr(T.bod(c + u, E(4.4), hor), tt, .12, 2.6, .12)
    G.b((78, 82, 88), "kov").kvadr(T.bod(c, E(3.7), hor + 2.6), tt, l, .16, sirka, dno=True)
    P = [T.bod(c + u, E(4.5), hor + .15) for u in (-l / 2 + 1, l / 2 - 1)]
    G.b((196, 210, 212), "sklo").ctyr(P[0], P[1], P[1] + [0, 2.2, 0], P[0] + [0, 2.2, 0])
    G.b((128, 90, 56), "drevo").kvadr(T.bod(c, E(4.05), hor + .42), tt, l * .38, .06, .42, dno=True)


class Kolej:
    """Jedna kolej složená z úseků os, třeba příjezd na konečnou; stejné souřadnice jako Trat: e = metry doprava ve směru jízdy."""

    def __init__(self, useky):
        P, y = [], []
        for o, a, b in useky:
            s = np.arange(a, b, 1.)
            P.append(np.c_[np.interp(s, o["s"], o["P"][:, 0]), np.interp(s, o["s"], o["P"][:, 1])])
            y.append(np.interp(s, o["s"], o["y"]))
        self.P = np.concatenate(P)
        self.s = np.r_[0, np.cumsum(np.hypot(*np.diff(self.P, axis=0).T))]
        t = np.gradient(self.P, axis=0)
        self.t = t / np.linalg.norm(t, axis=1, keepdims=True)
        self.n = np.c_[-self.t[:, 1], self.t[:, 0]]
        self.y, self.eb = np.concatenate(y) + .10, np.zeros(len(self.P))

    bod = Trat.bod

    def stan(self, p):
        return float(self.s[np.argmin(np.hypot(*(self.P - np.asarray(p)).T))])


def konecna(T, jmeno="Slivenec", hor=.24):
    """Smyčka Slivenec: příjezdové nástupiště na západní větvi a odjezdové s přístřešky na východní (podle snímku 5 cm)."""
    A, B, L = (T.o[k] for k in ("A", "B", "LS"))
    prij, odj = Kolej([(B, B["s"][-1] - 90, B["s"][-1]), (L, 0, 12)]), Kolej([(L, L["s"][-1] - 80, L["s"][-1]), (A, 0, 40)])
    p, o = prij.stan(B["P"][-1]) + 3, odj.stan(A["P"][0]) + T.stops[jmeno]
    nastupiste(prij, p, 1, 7., 56, 0)
    nastupiste(odj, o, 1, 7., 38, .5)
    for c in (o - 17.5, o - 23.3):
        pristresek(odj, c, lambda e: e + 2., hor, 5.4, 1.7)
    for K, s in ((prij, p - 2), (odj, o)):
        t = -K.t[int(np.argmin(np.abs(K.s - s)))]
        q = K.bod(s, 2.5, hor)
        G.b((196, 200, 204), "kov").trubka([q, q + [0, 3.1, 0]], .035, 7)
        CEDULE.append(dict(t=jmeno, p=K.bod(s - 1, 3.1, hor + 2.42).round(2).tolist(), a=round(float(np.arctan2(t[0], t[1])), 3), d="zastavka"))
    s = np.arange(o - 37, o - 1, 2.)
    R = odj.bod(s, 6.9, hor)
    zabradli_trubky(R[:, [0, 2]], y=lambda x, z: np.interp(z, R[::-1, 2] if R[0, 2] > R[-1, 2] else R[:, 2], R[::-1, 1] if R[0, 2] > R[-1, 2] else R[:, 1]))


def stanice_nova(T, sa, sb, jmeno, hor=.3):
    """Jednoduché nové zastávky (prodloužení do Slivence, most v Hlubočepích)."""
    for strana, sx in ((1, sa), (-1, sb)):
        s0, s1 = (sx - 26, sx - 14) if strana > 0 else (sx + 14, sx + 26)
        E = lambda v, e: e if strana > 0 else float(np.interp(v, T.s, T.eb)) - e
        c = (s0 + s1) / 2
        tt = np.array([np.interp(c, T.s, T.t[:, 0]), np.interp(c, T.s, T.t[:, 1])])
        pristresek(T, c, lambda e: E(c, e), hor)
        q = T.bod(sx - 2 if strana > 0 else sx + 2, E(sx, 2.6), hor)
        G.b((196, 200, 204), "kov").trubka([q, q + [0, 3.1, 0]], .035, 7)
        t2 = tt * strana
        for v in (c - 4, c + 4):
            CEDULE.append(dict(t=jmeno, p=T.bod(v, E(v, 3.6), hor + 2.42).round(2).tolist(), a=round(float(np.arctan2(-t2[0], -t2[1])), 3), d="zastavka"))
