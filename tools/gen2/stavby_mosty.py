"""Mostovky, spodky a zábradlí mostů a lávek z 3D modelu města a z mosty_navic.py."""
import json
from collections import defaultdict

import numpy as np
import shapely
import shapely.ops
from scipy.spatial import cKDTree
from shapely.geometry import LineString, Polygon
from shapely import STRtree

from spolecne import OUT, X0, X1, Z0, Z1, mosty3d, vystup
from stavby_zaklad import G, plot, pochozi, useky, zblizka, zed, zem

# --- mosty ---------------------------------------------------------------------------
MOSTY_PESI = {1000163, 1000172, 1000175, 1000170, 1000131}
LAVKY = {1000163: ((166, 188, 178), (208, 206, 198)), 1000175: ((166, 30, 36), (190, 172, 144)), 1000172: ((226, 228, 226), (206, 206, 200))}      # barva zábradlí a římsy podle snímku 5 cm a fotografií
TRAMVAJ = (1000174, 1000198)                             # estakády tramvaje do Hlubočep
ZLAB, SLUZEBNI = 3.7, -.42                               # zídka žlabu od osy trati, služební chodník proti temeni kolejnice


def mosty():
    B = defaultdict(list)
    kolej = set()
    for i, a, p, q in mosty3d():
        B[a["ID_BUD"]].append((p, q))
        if a.get("DRUH") == "rail":
            kolej.add(a["ID_BUD"])
    pocet = 0
    for k, F in B.items():
        c = np.concatenate([p for p, _ in F])
        if not (X0 + 3 < c[:, 0].min() and c[:, 0].max() < X1 - 3 and Z0 + 3 < c[:, 2].min() and c[:, 2].max() < Z1 - 3):
            continue
        pocet += 1
        pesi = k in MOSTY_PESI or 1200000 <= k < 1300000 or np.ptp(c[:, 0]) * np.ptp(c[:, 2]) < 900 and np.ptp(c[:, 1]) > .5 and False
        for p, q in F:
            for a, b in zip(q, q[1:] + [len(p)]):
                r = p[a:b]
                if len(r) > 1 and np.allclose(r[0], r[-1], atol=.002):
                    r = r[:-1]
                if len(r) < 3:
                    continue
                n = np.zeros(3)
                for i in range(len(r)):                  # Newellova normála
                    u, v = r[i], r[(i + 1) % len(r)]
                    n += [(u[1] - v[1]) * (u[2] + v[2]), (u[2] - v[2]) * (u[0] + v[0]), (u[0] - v[0]) * (u[1] + v[1])]
                l = np.linalg.norm(n)
                if l < .02:
                    continue
                n /= l
                if abs(n[1]) > .35:                      # mostovka nebo spodek
                    pl = Polygon(r[:, [0, 2]]).buffer(0)
                    if pl.is_empty:
                        continue
                    M = np.linalg.lstsq(np.c_[r[:, 0], r[:, 2], np.ones(len(r))], r[:, 1], rcond=None)[0]
                    f = lambda x, z, M=M: M[0] * x + M[1] * z + M[2]
                    # vršek: je v okolí jiná plocha níž?
                    ys = r[:, 1].mean()
                    m = pl.representative_point()
                    vrch = not any(abs(u[1]) > .35 and w_.contains(m) and h_ > ys + .15 for u, w_, h_ in STR.get(k, []))
                    STR.setdefault(k, []).append((n, pl, ys))
                    if vrch:
                        MOSTOVKA.append((k, pl, f))
                        pochozi(pl, f)
                        G.b((150, 146, 138) if pesi else (118, 116, 112), "sterk" if k in kolej else "asfalt").deska(pl, lambda x, z, f=f: f(x, z) + .02)
                    G.b((158, 155, 148), "beton")
                    a_ = shapely.get_parts(shapely.constrained_delaunay_triangles(pl))
                    t_ = shapely.get_coordinates(a_).reshape(-1, 4, 2)[:, :3]
                    ar = (t_[:, 1, 0] - t_[:, 0, 0]) * (t_[:, 2, 1] - t_[:, 0, 1]) - (t_[:, 2, 0] - t_[:, 0, 0]) * (t_[:, 1, 1] - t_[:, 0, 1])
                    t_[ar < 0] = t_[ar < 0][:, ::-1]
                    V = t_.reshape(-1, 2)
                    G.pridej(np.c_[V[:, 0], f(V[:, 0], V[:, 1]) - (.03 if vrch else 0), V[:, 1]], V, [0, -1, 0], np.arange(len(V)).reshape(-1, 3))
                else:                                    # svislá stěna: oboustranně
                    G.b((172, 169, 162), "beton")
                    ex = np.array([-n[2], 0, n[0]]) if np.hypot(n[0], n[2]) > 1e-6 else np.array([1., 0, 0])
                    ex /= np.linalg.norm(ex)
                    U = np.c_[r @ ex, r[:, 1]]
                    pl = Polygon(U)
                    if not pl.is_valid or pl.area < .01:
                        continue
                    t_ = shapely.get_coordinates(shapely.get_parts(shapely.constrained_delaunay_triangles(pl))).reshape(-1, 4, 2)[:, :3].reshape(-1, 2)
                    c0 = float((r @ np.array([n[0], 0, n[2]])).mean() / (n[0] ** 2 + n[2] ** 2))
                    V = np.c_[ex[0] * t_[:, 0] + n[0] * c0, t_[:, 1], ex[2] * t_[:, 0] + n[2] * c0]
                    I = np.arange(len(V)).reshape(-1, 3)
                    o = (np.cross(V[1] - V[0], V[2] - V[0]) @ n) > 0
                    G.pridej(V, np.c_[t_[:, 0], -t_[:, 1]], n, I if o else I[:, ::-1])
        vrsky = [q for q in MOSTOVKA if q[0] == k]
        if vrsky:
            zabradli_mostu(k, vrsky)
    print("mosty", pocet)
STR = {}
MOSTOVKA = []


def nastupy():
    """Hrany schodišť, kterými se vstupuje na mostovku: (pás půl metru na obě strany od prvního a posledního stupně, výška)."""
    P, Y = [], []
    for r in vystup("uzly/reseni.pkl")["ramena"]:
        for q, y in ((r["a"], r["y0"]), (r["b"], r["y1"])):
            e, d = np.asarray(r["e"]) * (r["w"] / 2 + .05), np.asarray(r["d"]) * .5
            P.append(Polygon([q - e - d, q + e - d, q + e + d, q - e + d]))
            Y.append(y)
    return STRtree(P), np.array(Y)


def zem_u_mostu(x, z, Z=[]):
    """Výška země za hranou mostovky i na podestách a nástupištích, která mají přesnou záplatu (u lávky K Barrandovu by jinak zábradlí zavřelo vstup)."""
    import teren
    if not Z:
        P = [q for q in vystup("uzly/reseni.pkl")["zaplaty"] if q.get("id") in ("u lávky", "nástupiště", "podesta", "rampa")]
        Z.append((P, STRtree([q["g"].buffer(.3) for q in P])))
    P, t = Z[0]
    y = np.array(zem(x, z), float)
    i, j = t.query(shapely.points(x, z), predicate="within")
    for a, b in zip(i, j):
        y[a] = max(y[a], float(teren.vyska_zaplaty(P[b], x[a:a + 1], z[a:a + 1])[0]) + .12)
    return y


def zabradli_mostu(k, V, N=[]):
    """Zábradlí po volných okrajích mostovky; kde navazuje chodník nebo silnice, okraj zůstane volný."""
    U = shapely.union_all([p.buffer(.03) for _, p, _ in V]).buffer(-.03)
    st = STRtree([p for _, p, _ in V])

    def vy(x, z):
        j = st.nearest(shapely.points(x, z))
        return np.array([V[a][2](u, w) for a, u, w in zip(np.atleast_1d(j), np.atleast_1d(x), np.atleast_1d(z))])
    if not N:
        N.append(nastupy())
    pesi = k in MOSTY_PESI
    if k in TRAMVAJ:
        return                                           # kraj má podle skutečnosti (estakady)
    if not pesi:
        silnice_na_moste(V, vy)
    for g in shapely.get_parts(U):
        if g.geom_type != "Polygon" or g.area < 6:
            continue
        for h in [g.exterior, *g.interiors]:
            c = shapely.get_coordinates(shapely.segmentize(h, 1.))
            m = (c[:-1] + c[1:]) / 2
            d = np.diff(c, axis=0)
            n = np.c_[d[:, 1], -d[:, 0]] / np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)
            n *= -np.where(shapely.contains_xy(g, *(m + n * .1).T), 1, -1)[:, None]
            volno = vy(*m.T) - zem_u_mostu(*(m + n * .9).T) > .55
            i, j = N[0][0].query(shapely.points(m), predicate="within")       # kde na hranu navazují schody, tam zábradlí není
            volno[i[np.abs(vy(*m[i].T) - N[0][1][j]) < .4]] = False
            for a, b, v in useky(volno):
                if not v or b - a < 2:
                    continue
                Q = c[a:b + 1] - np.r_[n[a:b], n[b - 1:b]] * (.2 if k in LAVKY else .10 if pesi else .16)
                if k in LAVKY:                           # široká betonová římsa, zábradlí stojí na ní
                    Y = vy(*Q.T)
                    zed(Q, Y - .3, Y + .1, .36, LAVKY[k][1], "beton", rimsa=False)
                with zblizka():
                    if k == 1000170:                     # zakřivená lávka: bílé ohnuté sloupky a vodorovné trubky
                        l = LineString(Q)
                        s = np.linspace(0, l.length, max(2, int(l.length / 1.9) + 1))
                        R = shapely.get_coordinates(shapely.line_interpolate_point(l, s))
                        Y = vy(*R.T)
                        for q, y in zip(R, Y):
                            G.b((226, 228, 228), "kov").trubka([[q[0], y - .25, q[1]], [q[0], y + .6, q[1]], [q[0], y + 1.15, q[1]]], .04, 7)
                        for hh, rr in ((1.16, .035), (.95, .014), (.74, .014), (.53, .014), (.32, .014), (.12, .014)):
                            G.trubka(np.c_[R[:, 0], Y + hh, R[:, 1]], rr, 6)
                    elif k in (1000175, 1000172):
                        zabradli_lavky(Q, vy(*Q.T) + .10, LAVKY[k][0], sklo=k == 1000172)
                    else:
                        ba = LAVKY[k][0] if k in LAVKY else (128, 140, 148) if pesi else (112, 124, 134)
                        plot(Q, 1.1, "tyce", ba, y=lambda x, z: vy(x, z))
                        Y = vy(*Q.T)
                        G.b(ba if k in LAVKY else (136, 146, 152), "kov").trubka(np.c_[Q[:, 0], Y + 1.12, Q[:, 1]], .035, 7)


def zabradli_lavky(Q, y, barva, sklo=False):
    """Zábradlí z ploché oceli podle fotografií: sloupky po 2,4 m s náběhem, silná horní trubka, svislé tyče (Chaplinovo náměstí) nebo sklo a pruty (K Barrandovu)."""
    l = LineString(Q)
    n = max(1, int(round(l.length / (1.9 if sklo else 2.4))))
    R = shapely.get_coordinates(shapely.line_interpolate_point(l, np.linspace(0, l.length, n + 1)))
    Y = np.interp(np.linspace(0, l.length, n + 1), np.r_[0, np.cumsum(np.hypot(*np.diff(Q, axis=0).T))], y)
    G.b(barva, "kov")
    for i, (q, v) in enumerate(zip(R, Y)):
        d = R[min(i + 1, n)] - R[max(i - 1, 0)]
        d = d / max(np.hypot(*d), 1e-9)
        G.kvadr([q[0], v - .05, q[1]], d, .05, 1.22, .11)
        G.kvadr([q[0], v - .05, q[1]], d, .05, .34, .17)
    T = lambda h, r, b=barva: G.b(b, "kov").trubka(np.c_[R[:, 0], Y + h, R[:, 1]], r, 8)
    if sklo:
        T(1.16, .034, (196, 198, 200))
        for h in (.16, .36, .56, .76, .96):
            T(h, .010)
        G.b((150, 190, 186), "sklo").ctyrky(*(np.c_[R[a, 0], Y[a] + h, R[a, 1]] for a, h in ((slice(0, -1), .10), (slice(1, None), .10), (slice(1, None), .88), (slice(0, -1), .88))))
        return
    for h, r in ((1.17, .045), (.66, .024), (.10, .024)):
        T(h, r)
    plot(Q, 1.08, "tyce", barva, y=lambda x, z: np.interp(shapely.line_locate_point(l, shapely.points(x, z)), np.r_[0, np.cumsum(np.hypot(*np.diff(Q, axis=0).T))], y) + .05)


def estakady(T):
    """Vršek tramvajových estakád podle narovnaného snímku 10 cm a naměřeného povrchu: štěrkové lože ve žlabu mezi zídkami,
    po stranách služební chodníky z betonu, na krajích nízká římsa a červené zábradlí. Mostovka 3D modelu je jen spodní deska."""
    strom = cKDTree(T.P)
    osa = T.bod(T.s, T.eb / 2)
    for k in TRAMVAJ:
        V = [q for q in MOSTOVKA if q[0] == k]
        U = shapely.union_all([p.buffer(.03) for _, p, _ in V]).buffer(-.03)
        for a, b, je in useky(shapely.contains_xy(U, osa[:, 0], osa[:, 2])):
            if not je or b - a < 20:
                continue
            i = np.unique(np.r_[np.arange(a, b, 4), b - 1])
            S, N = osa[i], T.n[i]
            G.b((110, 103, 95), "sterk").tazeni(S, N, [(-ZLAB, -.2), (ZLAB, -.2)])
            f = lambda x, z, h=SLUZEBNI: T.y[strom.query(np.c_[x, z])[1]] + h
            for st in (-1, 1):
                p = S[:, [0, 2]]
                w = np.array([shapely.intersection(LineString([q, q + n * st * 11]), U).length for q, n in zip(p, N)])
                w = np.median(np.stack([np.r_[w[0], w[:-1]], w, np.r_[w[1:], w[-1]]]), 0).clip(5.2, 7.6)
                bod = lambda e, h: np.c_[p[:, 0] + N[:, 0] * e, S[:, 1] + h, p[:, 1] + N[:, 1] * e]
                u, v = bod(np.full(len(p), st * (ZLAB + .08)), SLUZEBNI), bod(st * (w - .1), SLUZEBNI)
                l, r = (u, v) if st > 0 else (v, u)
                G.b((184, 178, 166), "beton").ctyrky(l[:-1], r[:-1], r[1:], l[1:])
                pochozi(Polygon(np.r_[u, v[::-1]][:, [0, 2]]).buffer(0), f)
                z = bod(np.full(len(p), st * ZLAB), 0)[:, [0, 2]]
                zed(z, S[:, 1] - .8, S[:, 1] + .12, .2, (214, 211, 203), "beton", rimsa=False)
                kr = bod(st * (w - .14), 0)[:, [0, 2]]
                zed(kr, S[:, 1] - 1., S[:, 1] + SLUZEBNI + .13, .28, (190, 186, 176), "beton", rimsa=False)
                plot(kr, 1.12, "tyce", (178, 62, 54), y=lambda x, z: f(x, z, SLUZEBNI + .12))
                G.b((172, 50, 44), "kov").trubka(np.c_[kr[:, 0], S[:, 1] + SLUZEBNI + 1.25, kr[:, 1]], .035, 7)
            print("estakáda", k, "délka %.0f m" % (b - a), "šířka %.1f m" % (2 * w.mean()))


def pasy_na_moste(U):
    """Jízdní pásy vedené po mostech mimo snímek 5 cm: [(osa, pruhů, jednosměrný, rychlost)] z mapy, oříznuté na mostovku U."""
    with open(OUT + "site0.json", encoding="utf-8") as f:
        E = json.load(f)["edges"]
    out = []
    for e in E:
        if e[10] and len(e[7]) > 1 and e[2] > 2:
            l = LineString([(p[0], -p[1]) for p in e[7]])
            if l.intersects(U):
                out += [(shapely.segmentize(g, 4.), e[3], e[4], e[5]) for g in shapely.get_parts(shapely.intersection(l, U.buffer(-.3))) if g.geom_type == "LineString" and g.length > 6]
    return out


def silnice_na_moste(V, vy, od=1240.):
    """Vodorovné značení (krajní čára 0,25 m, mezi pruhy čárky 6/12 nebo 3/6 m) a svodidlo mezi protisměrnými pásy. Západně od od je nátěr ze snímku."""
    U = shapely.union_all([p.buffer(.03) for _, p, _ in V]).buffer(-.03)
    P = [q for q in pasy_na_moste(U) if q[0].centroid.x > od]
    for l, n, jedno, v in P:
        for i in range(n + 1):
            c = shapely.offset_curve(l, (i - n / 2) * 3.5)
            if c.is_empty or c.geom_type != "LineString":
                continue
            kraj, stred = i in (0, n), not jedno and i * 2 == n
            car, mez = (0, 0) if kraj else (3., 1.5) if stred else (6., 12.) if v >= 70 else (3., 6.)
            kusy = [c] if not car else [shapely.ops.substring(c, s, min(s + car, c.length)) for s in np.arange(0, c.length - 1, car + mez)]
            pr = shapely.union_all([shapely.segmentize(k, 4.).buffer(.125 if kraj else .07, cap_style="flat") for k in kusy])
            for g in shapely.get_parts(shapely.intersection(pr, U)):
                if g.geom_type == "Polygon" and g.area > .1:
                    G.b((226, 226, 220), "hladka").deska(g, lambda x, z: vy(x, z) + .034)
    for i, a in enumerate(P):
        for b in P[i + 1:]:
            s = np.arange(2., a[0].length - 1, 4.)
            if not (a[2] and b[2]) or len(s) < 3:
                continue
            A = shapely.line_interpolate_point(a[0], s)
            d = shapely.distance(A, b[0])
            smer = lambda l: np.subtract(l.coords[-1], l.coords[0]) / max(np.hypot(*np.subtract(l.coords[-1], l.coords[0])), 1e-6)
            if smer(a[0]) @ smer(b[0]) > -.8 or np.median(d) > 16 or np.median(d) < 7.2:
                continue
            Q = (shapely.get_coordinates(A) + shapely.get_coordinates(shapely.line_interpolate_point(b[0], shapely.line_locate_point(b[0], A)))) / 2
            Q = Q[(d > 7) & (d < 17)]
            if len(Q) > 2:
                Y = vy(*Q.T)
                zed(Q, Y + .44, Y + .76, .12, (176, 182, 186), "kov", rimsa=False)
                with zblizka():
                    for q in shapely.get_coordinates(shapely.line_interpolate_point(LineString(Q), np.arange(0, LineString(Q).length, 4.))):
                        y = float(vy(q[:1], q[1:])[0])
                        G.b((150, 156, 160), "kov").trubka([[q[0], y, q[1]], [q[0], y + .72, q[1]]], .05, 5)


def lavka(osy, sirka, y, zabr=(150, 154, 156), sloupy=()):
    """Zábradlí lávky po obou stranách: osa [(x, z)…], y(x, z) výška mostovky."""
    P = shapely.get_coordinates(shapely.segmentize(LineString(osy), 2.))
    d = np.gradient(P, axis=0)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    n = np.c_[-d[:, 1], d[:, 0]]
    for s in (-1, 1):
        Q = P + n * s * (sirka / 2 - .06)
        plot(Q, 1.1, "tyce", zabr, y=y, sloupky=True)
        Y = y(Q[:, 0], Q[:, 1])
        G.b(zabr, "kov").trubka(np.c_[Q[:, 0], Y + 1.12, Q[:, 1]], .032, 7)
