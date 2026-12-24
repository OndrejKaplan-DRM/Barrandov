"""Trnkovo náměstí: kruhové stupně s vodním kanálem kolem písčitého kruhu, kruhová terasa s hvězdou v dlažbě a schody, kašna, sedátka kolem stromů.

Rozměry jsou odečtené ze snímku 5 cm, výšky z měření povrchu (pod náměstím je sever o metr níž než jih). Úhly ve stupních od východu k jihu.
plochy(S) volá rucne_plochy.py, teren(H) uzly/teren.py, voda() potoky.py a Namesti(...) stavby.py.
"""
import numpy as np
import shapely
from scipy.spatial import cKDTree
from shapely.geometry import Point, Polygon

from spolecne import X0, Z0

C, L = np.array([-644.35, 304.35]), np.array([-666.1, 307.76])          # střed stupňů s kanálem, střed terasy
DNO, TERASA, JIH, SEVER = 23.56, 24.63, 24.55, 23.52                    # písčitý kruh, terasa, horní a dolní náměstí
R_DNO, STUPEN, R_KAN, R_TER = 4.6, .29, (7.15, 8.9), 10.45
OD, DO = -11., 258.                                                     # kde začíná a končí prstenec
PRSTENEC = np.array([(-11, 24.5), (20, 24.5), (45, 24.46), (70, 24.38), (90, 24.28), (120, 24.16), (150, 24.05), (180, 23.83), (210, 23.62), (240, 23.54), (258, 23.54)])
VNEJSI = np.array([(-11, 12.5), (55, 12.4), (70, 11.6), (90, 11.5), (110, 11.4), (130, 11.25), (150, 10.95), (165, 10.6), (183, 10.35), (200, 10.9), (204, 10.6), (212, 9.4), (258, 9.1)])
SCHODY = .17                                                            # výška stupně terasy; dvanáctina metru chybí, protože spodní stupně mizí v dlažbě
MUSTKY = ((166, 13), (114, 13), (52, 13), (2, 11))                       # dřevěné mostky přes kanál: úhel, šířka ve stupních
STROMY = ((-645.41, 319.35), (-639.35, 318.59), (-633.47, 317.82), (-627.47, 317.06), (-621.71, 316.24))
ZAHON = (np.array([-655.7, 290.41]), 3.9, 23.95)
KASNA = np.array([(-650.3, 293.06), (-644.4, 292.2), (-644., 296.1), (-650.06, 296.7)])
V_TERASE = ((-671.15, 302.15), (-673.3, 308.2), (-669.7, 313.45))       # kruhy trávy se stromy v terase
ZED = ((-639.7, 303.1), (-615.4, 300.))                                 # opěrná zeď mezi horním a dolním náměstím
SVETLA, MLAT, TMAVA, DREVO, BETON = (206, 199, 186), (190, 172, 138), (74, 78, 84), (142, 112, 82), (184, 180, 172)


def prstenec(f):
    return np.interp(f, PRSTENEC[:, 0], PRSTENEC[:, 1])


def vnejsi(f):
    return np.interp(f, VNEJSI[:, 0], VNEJSI[:, 1])


def bod(c, r, f):
    """Bod na kružnici; r a f se rozprostřou."""
    f = np.radians(np.asarray(f, float))
    return np.stack([c[0] + r * np.cos(f), c[1] + r * np.sin(f)], -1)


def vysec(c, r0, r1, a, b, krok=3.):
    f = np.linspace(a, b, max(2, int(abs(b - a) / krok) + 1))
    r0, r1 = (np.broadcast_to(r(f) if callable(r) else r, f.shape) for r in (r0, r1))
    return Polygon(np.r_[bod(c, r1, f), bod(c, r0, f)[::-1]]).buffer(0)


def schodiste():
    """Hrana schodů terasy zdola: (body, směr nahoru, výška nahoře); nejdřív kolem terasy, pak plynule kolem stupňů s kanálem."""
    a, b = np.arange(212., 351., 3.), np.arange(182., 54., -3.)
    P = np.r_[bod(L, R_TER + 1.65, a), bod(C, vnejsi(b), b)]
    N = np.r_[-bod((0, 0), 1., a), bod((0, 0), 1., b)]
    return P, N, np.r_[np.full(len(a), TERASA), np.linspace(TERASA, JIH, len(b))], np.r_[a, b], len(a)


def kruhy():
    return shapely.union_all([Point(p).buffer(2., quad_segs=16) for p in V_TERASE])


def pudorys():
    """Místo, které celé nakreslí stavba (stupně, kanál, terasa se schody): terén tam není a na jeho kraji má přesně výšku stavby."""
    P, N, _, _, _ = schodiste()
    f = np.arange(OD, DO + .1, 3.)
    g = shapely.union_all([Point(L).buffer(R_TER, quad_segs=24), Polygon(np.r_[P, (P + N * 1.75)[::-1]]).buffer(0), Point(C).buffer(R_DNO, quad_segs=16),
                           Polygon(np.r_[[C], bod(C, vnejsi(f), f)]).buffer(0)])
    g = max(shapely.get_parts(g), key=lambda p: p.area)
    return shapely.difference(Polygon(g.exterior), kruhy())


def plochy(S):
    """Kanál, kruh i terasu nakreslí stavby (kód 1999 = povrch bez terénu); zůstanou jen tři kruhy trávy se stromy."""
    F, o = pudorys(), []
    for t, k, p in S:
        if not p.intersects(F) or t in ("dum", "stavba"):
            o.append((t, k, p))
            continue
        for druh, kod, g in ((t, k, shapely.difference(p, F, grid_size=.001)), ("zpevnena", 1999, shapely.intersection(p, F, grid_size=.001))):
            o += [(druh, kod, q) for q in shapely.get_parts(g) if q.geom_type == "Polygon" and q.area > .01]
    return o


def rastr(S):
    """Světlé pásy v červené dlažbě náměstí: síť po 3,91 m pootočená o 7,5° (změřeno na snímku); pro stani.py jako [("svetla", polygon, "rastr")]."""
    pole = [p for t, k, p in S if k == 1003 and p.intersects(Point(-640, 283))]
    if not pole:
        return []
    volno = shapely.difference(shapely.union_all(pole), shapely.union_all([pudorys(), Point(ZAHON[0]).buffer(ZAHON[1] + .2), Polygon(KASNA).buffer(1.2)]))
    volno = shapely.intersection(volno, shapely.box(-694, 262, -603, 331))
    f = np.radians(-7.5)
    c, s = np.cos(f), np.sin(f)
    o = []
    for k in range(-6, 17):
        u = -692.1 + 3.908 * k
        o.append(shapely.LineString([(u * c - v * s, u * s + v * c) for v in (150., 260.)]).buffer(.15, cap_style="flat"))
    for v in [183. + 3.91 * k for k in range(-2, 11)] + [225.2 + 3.91 * k for k in range(8)]:
        o.append(shapely.LineString([(u * c - v * s, u * s + v * c) for u in (-740., -610.)]).buffer(.15, cap_style="flat"))
    g = shapely.intersection(shapely.union_all(o), volno)
    # sjednocená síť by byla jeden polygon se stovkami děr: rozřezat po čtvercích
    d = [shapely.intersection(g, shapely.box(x, z, x + 8, z + 8)) for x in range(-696, -600, 8) for z in range(260, 336, 8)]
    return [("svetla", p, "rastr") for q in d for p in shapely.get_parts(q) if p.geom_type == "Polygon" and p.area > .05]


def u_zdi(x, z):
    """Vzdálenost na jih od opěrné zdi mezi horním a dolním náměstím."""
    a, b = np.array(ZED[0]), np.array(ZED[1])
    t = (b - a) / np.hypot(*(b - a))
    return (z - a[1]) * t[0] - (x - a[0]) * t[1]


def okraj(H):
    """Body na kraji půdorysu a výška, ve které na něj terén navazuje: [x, z, y]."""
    P, N, vrch, _, na = schodiste()
    r = lambda c, a, b, R, y: np.c_[bod(c, R(np.arange(a, b, 1.5)) if callable(R) else R, np.arange(a, b, 1.5)), np.broadcast_to(y(np.arange(a, b, 1.5)) if callable(y) else y, len(np.arange(a, b, 1.5)))]
    q = P[:na] - N[:na] * 1.4                            # dolní náměstí před schody terasy: výška, jaká tam je
    dole = H[(q[:, 1] - Z0).astype(int), (q[:, 0] - X0).astype(int)]
    dole = np.array([np.median(dole[max(0, i - 3):i + 4]) for i in range(na)])
    t = np.linspace(0, 1, 28)[:, None]
    cela = [np.c_[bod(C, R_DNO, f) * (1 - t) + bod(C, vnejsi(f), f) * t, np.full(28, y)] for f, y in ((OD, SEVER), (DO, 23.54))]
    return np.concatenate([r(L, -9, 212, R_TER, TERASA), np.c_[P[:na], dole], np.c_[P[na:] + N[na:] * 1.75, vrch[na:]], r(C, OD, 54, vnejsi, prstenec), r(C, 183, DO, vnejsi, prstenec), r(C, DO, 349, R_DNO, DNO), *cela])


def teren(H):
    """Rovné plošiny kolem stavby a pás po obou stranách jejího kraje ve výšce, ve které na ni dlažba navazuje; uvnitř půdorysu se terén nekreslí
    a leží pod díly, které kreslí stavby (podle něj se stíní pata předmětů)."""
    i0, i1, j0, j1 = int(280 - Z0), int(326 - Z0), int(-684 - X0), int(-624 - X0)
    z, x = np.mgrid[i0:i1, j0:j1].astype(float)
    x, z = x + X0 + .5, z + Z0 + .5                        # hodnota rastru platí pro střed čtverce
    h = H[i0:i1, j0:j1]
    rc, rl = np.hypot(x - C[0], z - C[1]), np.hypot(x - L[0], z - L[1])
    f = np.degrees(np.arctan2(z - C[1], x - C[0]))
    f = np.where(f < OD, f + 360, f)
    g = np.degrees(np.arctan2(z - L[1], x - L[0])) % 360
    v, w = f <= DO, u_zdi(x, z)
    r_v, R, r_t = vnejsi(f), prstenec(f), R_TER + 1.65
    h[(w < .2) & (z < 304) & (x > -656) & (x < -629) & (rl > r_t) & ~(v & (rc < r_v))] = SEVER                   # dolní náměstí
    h[(rl > r_t) & (rl < r_t + 3.6) & (g > 245) & (g < 345) & (z < 304)] = SEVER + .05
    h[v & (f > 20) & (f < 170) & (rc > r_v) & (rc < r_v + 4.5) & (rl > r_t)] = JIH - .02
    h[v & (f <= 50) & (rc > r_v - .3) & (rc < r_v + 2.) & (w > 1.)] = JIH - .04
    m = v & (rc >= R_DNO) & (rc < r_v + np.where(f > 184, .7, -.1)) & ((w > .2) | (f > 120))
    h[m] = np.where((w < 1.8) & (f < 60) | (rc < 7.1), DNO - .12, R - .42)[m]             # pod vnitřními stupni až na dno
    m = v & (rc >= r_v - .1) & (rc < r_v + 1.75) & (f > 55) & (f < 184)
    h[m] = (R - .35)[m]
    m = (rl >= R_TER - .2) & (rl < r_t + .1) & (g > 211) & (g < 352)
    h[m] = np.minimum(h, np.where(g > 245, SEVER - .15, 24.))[m] - .1
    rk = np.min([np.hypot(x - a, z - b) for a, b in V_TERASE], 0)
    h[rl < R_TER - .2] = np.where(rk < 3.2, TERASA, TERASA - .16)[rl < R_TER - .2]
    h[rc < R_DNO] = DNO - .1
    c, r, y = ZAHON
    rz = np.hypot(x - c[0], z - c[1])
    h[(rz < r + 4) & (rz > r) & (rl > 14)] = SEVER + .03
    h[rz < r - .4] = y
    H[i0:i1, j0:j1] = h
    K = okraj(H)
    F = pudorys()
    b = shapely.points(x, z)
    d, i = cKDTree(K[:, :2]).query(np.stack([x, z], -1))
    uvnitr = shapely.contains(Polygon(F.exterior), b)
    v = np.where(uvnitr, (d < 1.25).astype(float), np.clip((2.9 - d) / 1.5, 0, 1))
    v = np.where(shapely.contains(kruhy(), b), 0, v)
    h += (K[i, 2] - h) * v
    H[i0:i1, j0:j1] = h
    return int(h.size)


def voda():
    """Hladina v kanálu po úsecích mezi mostky a v kašně: [(polygon, výšky bodů obvodu)]."""
    o = []
    k = sorted((u - w / 2, u + w / 2) for u, w in MUSTKY)
    for (_, a), (b, _) in zip(k, k[1:] + [(DO - 2, 0)]):
        q = shapely.segmentize(vysec(C, R_KAN[0] + .1, R_KAN[1] - .1, a - 2.5, b + 2.5), 2.)
        c = shapely.get_coordinates(q.exterior)[:-1]
        f = np.degrees(np.arctan2(c[:, 1] - C[1], c[:, 0] - C[0]))
        o.append((q, prstenec(np.where(f < OD, f + 360, f)) - .13))
    q = Polygon(KASNA).buffer(-.3, join_style="mitre")
    o.append((q, np.full(len(q.exterior.coords) - 1, SEVER + .34)))
    return o


# lavičky: poloha a kam jsou čelem (střed stupňů, sever, jih, východ)
LAVICKY = [(-654.4, 312.1, "C"), (-651.8, 314.6, "C"), (-648.9, 316.3, "C"), (-637.2, 315.4, "C"), (-634.5, 313.2, "C"), (-632.4, 310.4, "C"), (-631.2, 307.3, "C"),
           (-645.5, 307.6, "C"), (-642.4, 307.4, "C"), (-640.6, 304.7, "C"), (-630.9, 301.2, "S"), (-627.1, 300.7, "S"), (-623., 300.2, "S"), (-619.2, 299.7, "S"), (-615.3, 299.1, "S"),
           (-618.5, 305.4, "J"), (-614.6, 304.9, "J"), (-610.8, 304.4, "J"), (-618.4, 307.3, "S"), (-614.4, 306.8, "S"), (-610.5, 306.2, "S"), (-677.7, 281.8, "V"), (-677.2, 286.1, "V"), (-676.6, 290.3, "V")]


def lavicky():
    """[(x, z, úhel čela)] pro mobiliar.py."""
    d = dict(S=(.12, -1), J=(-.12, 1), V=(1, 0))
    return [(x, z, float(np.arctan2(*(C - [x, z] if k == "C" else d[k])))) for x, z, k in LAVICKY]


class Namesti:
    def __init__(self, S):
        self.S, self.G, self.zem = S, S.G, S.zem

    def pas(self, c, r0, r1, y0, y1, f):
        """Pás prstence mezi poloměry r0 a r1 s výškami y0 a y1 (vodorovný nebo svislý), líc nahoru nebo ke středu."""
        p = lambda r, y: np.c_[bod(c, r, f)[:, 0], np.broadcast_to(y, f.shape), bod(c, r, f)[:, 1]]
        A, B = p(r0, y0), p(r1, y1)
        self.G.ctyrky(A[:-1], A[1:], B[1:], B[:-1])
        self.G.ctyrky(A[:-1], B[:-1], B[1:], A[1:])

    def prstence(self):
        f = np.arange(OD, DO + .1, 3.)
        R = prstenec(f)
        G = self.G
        G.b(MLAT, "sterk").deska(Point(C).buffer(R_DNO, quad_segs=16), DNO)
        self.S.pochozi(Point(C).buffer(R_DNO), lambda x, z: np.full(np.shape(x), DNO))
        G.b(SVETLA, "dlazba")
        dole = np.full(len(f), DNO)                      # vnitřní stupně: vodorovné, směrem k severu mizí v klesající dlažbě
        for i in range(1, 6):
            y = np.minimum(DNO + i * .17, R)
            r = R_DNO + (i - 1) * STUPEN
            self.pas(C, r, r, dole, y, f)
            self.pas(C, r, r + STUPEN, y, y, f)
            dole = y
        self.pas(C, R_DNO + 5 * STUPEN, R_KAN[0], R, R, f)
        self.pas(C, R_KAN[1], vnejsi(f), R, R, f)
        G.b(BETON, "beton")                              # stěny a hrany kanálu
        for r, s in ((R_KAN[0], 1), (R_KAN[1], -1)):
            self.pas(C, r, r + s * .14, R + .02, R + .02, f)
            self.pas(C, r, r, R - .02, R + .02, f)
            self.pas(C, r + s * .14, r + s * .14, R - .4, R + .02, f)
        G.b(TMAVA, "dlazba")
        self.pas(C, R_KAN[0] + .1, R_KAN[1] - .1, R - .34, R - .34, f)
        q = shapely.union_all([vysec(C, R_DNO, R_KAN[0] + .15, OD, DO), vysec(C, R_KAN[1] - .15, vnejsi, OD, DO), *(vysec(C, R_KAN[0], R_KAN[1], u - w / 2, u + w / 2) for u, w in MUSTKY)])
        for a in np.arange(OD, DO, 8.):                  # pochozí povrch po výsečích
            v = shapely.intersection(q, vysec(C, R_DNO, 13., a, min(a + 8.2, DO)))
            self.S.pochozi(v, self.vyska)
        for u, w in MUSTKY:
            a = np.arange(u - w / 2, u + w / 2 + .1, 1.)
            y = float(prstenec(u)) + .06
            G.b(DREVO, "drevo")
            self.pas(C, R_KAN[0] - .12, R_KAN[1] + .12, y, y, a)
            for r in (R_KAN[0] - .12, R_KAN[1] + .12):
                self.pas(C, r, r, y - .08, y, a)

    @staticmethod
    def vyska(x, z):
        x, z = np.asarray(x, float), np.asarray(z, float)
        f = np.degrees(np.arctan2(z - C[1], x - C[0]))
        R = prstenec(np.where(f < OD - 4, f + 360, f))
        r = np.hypot(x - C[0], z - C[1])
        return np.minimum(R, DNO + np.clip(np.floor((r - R_DNO) / STUPEN) + 1, 0, 9) * .17)

    def terasa(self):
        P, N, vrch, _, na = schodiste()
        G = self.G
        G.b(SVETLA, "dlazba")
        n = 6
        konec = np.full(len(P), 1.78)                    # nahoře navazuje terasa, na jihu dlažba náměstí
        f = np.degrees(np.arctan2(P[:, 1] - C[1], P[:, 0] - C[0])) % 360
        T = lambda a, y: np.c_[P[:, 0] + N[:, 0] * a, y, P[:, 1] + N[:, 1] * a]
        q = P - N * .3                                   # co leží pod schody: dolní náměstí, nebo dlažba prstence
        fq = np.degrees(np.arctan2(q[:, 1] - C[1], q[:, 0] - C[0])) % 360
        u_c = (np.hypot(*(q - C).T) < vnejsi(fq) + .3) | (np.arange(len(P)) >= na)
        dole = np.where(u_c, prstenec(np.where(f > 300, f - 360, f)) - .06, self.zem(*q.T) - .03)
        G.deska(shapely.difference(Point(L).buffer(R_TER, quad_segs=24), kruhy()), TERASA)
        self.S.pochozi(Point(L).buffer(R_TER), lambda x, z: np.full(np.shape(x), TERASA))
        spod = dole
        for i in range(n):
            y = np.maximum(vrch - SCHODY * (n - 1 - i), dole)
            a = i * .33
            for A, B in ((T(a, spod), T(a, y)), (T(a, y), T(a + .33 if i < n - 1 else konec, y))):
                G.ctyrky(A[:-1], A[1:], B[1:], B[:-1])
                G.ctyrky(A[:-1], B[:-1], B[1:], A[1:])
            A, B = T(a, y), T(a + .33 if i < n - 1 else konec, y)
            for k in range(len(P) - 1):
                self.S.POCH.append(np.array([[A[k], B[k], B[k + 1]], [A[k], B[k + 1], A[k + 1]]]))
            spod = y
        V = bod(L, 9.95, -95.5 + 45 * np.arange(8))      # osmicípá hvězda v dlažbě: každý cíp spojený s třetím dalším
        with self.S.zblizka():
            G.b((172, 160, 150), "kostky")
            t = [shapely.LineString([V[i], V[(i + 3) % 8]]).buffer(.17, cap_style="flat") for i in range(8)]
            G.deska(shapely.difference(shapely.union_all(t), shapely.union_all([Point(p).buffer(2.02) for p in V_TERASE])), TERASA + .008)
            for a in (302.5, 303.5):                     # zábradlí napříč schody
                q = [np.array([*bod(L, r, a), 0.])[[0, 2, 1]] + [0, y, 0] for r, y in ((R_TER + 1.7, SEVER + .95), (R_TER - .1, TERASA + .95))]
                G.b((92, 96, 100), "kov").trubka(q, .022, 6)
                for w in q:
                    G.trubka([w - [0, .95, 0], w], .02, 6)

    def okraje(self):
        """Obruby mezi stavbou a terénem: terén začíná až na kraji půdorysu a leží o pár centimetrů výš; bez svislé plochy je tou spárou vidět obloha."""
        G = self.G.b(BETON, "beton")
        f = np.arange(0., 360.1, 7.5)
        for p in V_TERASE:                               # trávník se stromem v terase
            for r, y0 in ((2.03, TERASA - .1), (1.90, TERASA)):
                self.pas(p, r, r, y0, TERASA + .15, f)
            self.pas(p, 1.90, 2.03, TERASA + .15, TERASA + .15, f)
        kraj = ((L, lambda a: np.full(len(a), R_TER), -9., 212., lambda a: np.full(len(a), TERASA)), (C, vnejsi, OD, 54., prstenec), (C, vnejsi, 183., DO, prstenec))
        for c, R, a0, a1, vy in kraj:
            a = np.linspace(a0, a1, int((a1 - a0) / 3) + 1)
            self.lem(bod(c, R(a), a), bod(c, R(a) + 1, a) - bod(c, R(a), a), vy(a))
        a = np.linspace(OD, DO, 91)                      # prstenec končí svislou hranou: schody pod ním začínají o 6 cm níž
        self.pas(C, vnejsi(a), vnejsi(a), prstenec(a) - .3, prstenec(a), a)
        P, N, vrch, _, na = schodiste()
        self.lem(P[na:] + N[na:] * 1.75, N[na:], vrch[na:])      # nad schody mezi oběma náměstími

    def lem(self, P, ven, dole):
        """Nízká obruba podél kraje stavby; dlažba terénu za ní leží až o 14 cm výš, než je výška terénu."""
        nahore = np.maximum(dole, self.zem(*(P + ven * .45).T) + .135) + .012
        b = lambda d, y: np.c_[P[:, 0] + ven[:, 0] * d, y, P[:, 1] + ven[:, 1] * d]
        self.G.b(SVETLA, "beton")
        for A, B in ((b(-.02, dole - .1), b(-.02, nahore)), (b(-.02, nahore), b(.16, nahore)), (b(.16, nahore), b(.16, nahore - .2))):
            self.G.ctyrky(A[:-1], A[1:], B[1:], B[:-1])
            self.G.ctyrky(A[:-1], B[:-1], B[1:], A[1:])

    def kasna(self):
        """Nádrž s tmavým rámem a světlou přepadovou hranou na jihu."""
        G, a = self.G, KASNA
        for p, q, w, h, b in ((a[0], a[1], .5, .46, TMAVA), (a[3], a[0], .5, .46, TMAVA), (a[1], a[2], .5, .46, TMAVA), (a[3], a[2], .5, .38, (222, 220, 214))):
            e = (q - p) / np.hypot(*(q - p))
            m = (p + q) / 2
            G.b(b, "hladka").kvadr([m[0], SEVER - .1, m[1]], e, float(np.hypot(*(q - p))) + .5, h + .1, w)
        G.b(TMAVA, "dlazba").deska(Polygon(a), SEVER + .12)

    def drobnosti(self):
        G = self.G
        for x, z in STROMY:                              # betonová sedátka obepínající kruhy trávy ze severu
            self.zidka((x, z), 1.66, 2.04, 150, 342, JIH - .1, JIH + .45, BETON)
        c, r, y = ZAHON
        self.zidka(c, r - .18, r, 0, 360, SEVER - .15, y + .10, BETON)
        P, N, *_ = schodiste()
        with self.S.zblizka():                           # zábradlí na zdi mezi náměstím a rampou
            for (x0, z0), (x1, z1), y0, y1 in (((-639.5, 303.), (-615.6, 300.05), 24.62, 23.9), ((-624.7, 305.45), (-607.7, 303.25), 24.62, 24.62)):
                n = int(np.hypot(x1 - x0, z1 - z0) / 2)
                t = np.linspace(0, 1, n + 1)[:, None]
                q = np.array([x0, y0, z0]) * (1 - t) + np.array([x1, y1, z1]) * t
                G.b((92, 96, 100), "kov")
                for h in (1.02, .55):
                    G.trubka(q + [0, h, 0], .022, 6)
                for w in q:
                    G.trubka([w, w + [0, 1.02, 0]], .02, 6)
        a = np.array([-640.2, 303.27])                   # konec stupňů u opěrné zdi
        b = np.array([-631., 302.1])
        G.b(SVETLA, "beton").kvadr([*((a + b) / 2)[:1], SEVER - .2, ((a + b) / 2)[1]], (b - a) / np.hypot(*(b - a)), float(np.hypot(*(b - a))), 24.62 - SEVER + .2, .5)

    def zidka(self, c, r0, r1, a, b, dole, nahore, barva):
        f = np.linspace(a, b, int((b - a) / 7) + 1)
        self.G.b(barva, "beton")
        for r in (r0, r1):
            self.pas(c, r, r, dole, nahore, f)
        self.pas(c, r0, r1, nahore, nahore, f)
        if b - a < 359:
            for u in (a, b):
                p, q = bod(c, r0, u), bod(c, r1, u)
                self.G.ctyr([p[0], dole, p[1]], [q[0], dole, q[1]], [q[0], nahore, q[1]], [p[0], nahore, p[1]])
        self.S.prekazka(bod(c, (r0 + r1) / 2, f), dole, nahore)

    def vse(self):
        self.prstence()
        self.terasa()
        self.okraje()
        self.kasna()
        self.drobnosti()
        print("Trnkovo náměstí: stupně, kanál, terasa, kašna")
