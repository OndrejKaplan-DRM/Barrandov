"""Tramvajová trať a železnice: tunely, kolejnice, pražce, troleje a clony zářezů."""
import numpy as np
import shapely
from shapely.geometry import LineString, Point
from shapely import STRtree
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter1d

from plochy import cary
from povrch_tin import PovrchTin
from smycky import KOLEJE
from spolecne import X0, X1, Z0, Z1, nacti, scena, uloz
from stavby_mosty import MOSTOVKA
from stavby_zaklad import G, prekazka, useky, zabradli_trubky, zblizka, zem
import smycky
import trolejove_vedeni

# --- trať ----------------------------------------------------------------------------
def tunely(T):
    """Tubus z trámových stropů a betonových stěn, portály."""
    L, _ = cary({76430: ""})
    L = shapely.get_parts(shapely.line_merge(shapely.union_all(L, grid_size=.01)))
    t = STRtree(L)
    from koleje import PORTALY
    Tn = []
    for s0, s1, *_ in PORTALY:
        s = np.arange(s0 - 2, s1 + 2.01, 2.)
        ep, el = [], []
        for v in s:                                      # vzdálenost stěn od koleje A
            p, nn = T.bod(v, 0.)[[0, 2]], [np.interp(v, T.s, T.n[:, 0]), np.interp(v, T.s, T.n[:, 1])]
            eb = float(np.interp(v, T.s, T.eb))
            r = LineString([p + np.array(nn) * 1.2, p + np.array(nn) * 9])
            l = LineString([p + np.array(nn) * (eb - 1.2), p + np.array(nn) * (eb - 9)])
            q = [g.distance(Point(p)) for j in t.query(r, predicate="intersects") for g in [shapely.intersection(L[j], r)]]
            ep.append(min(q) if q else np.nan)
            q = [g.distance(Point(p)) for j in t.query(l, predicate="intersects") for g in [shapely.intersection(L[j], l)]]
            el.append(-min(q) if q else np.nan)
        ep, el = np.array(ep), np.array(el)
        eb = np.interp(s, T.s, T.eb)
        ep = np.where(np.isfinite(ep), ep, np.nanmedian(ep) if np.isfinite(ep).any() else 2.6)
        el = np.where(np.isfinite(el), el, eb - (np.nanmedian(eb - el) if np.isfinite(el).any() else 2.6))
        ep, el = gaussian_filter1d(np.clip(ep, 2.1, 6), 2, mode="nearest"), gaussian_filter1d(np.minimum(el, eb - 2.1), 2, mode="nearest")
        Tn.append((s0, s1, s, ep, el))
        O, n = T.bod(s, 0.), np.c_[np.interp(s, T.s, T.n[:, 0]), np.interp(s, T.s, T.n[:, 1])]
        q = lambda e, h: np.c_[O[:, 0] + n[:, 0] * e, O[:, 1] + h, O[:, 2] + n[:, 1] * e]
        vy = 5.35
        G.b((112, 110, 104), "beton")
        G.ctyrky(q(ep, -.35)[:-1], q(ep, -.35)[1:], q(ep, vy)[1:], q(ep, vy)[:-1])
        for u in (ep, el):
            prekazka(q(u, 0)[:, [0, 2]], O[:, 1] - 1, O[:, 1] + vy)
        G.ctyrky(q(el, -.35)[1:], q(el, -.35)[:-1], q(el, vy)[:-1], q(el, vy)[1:])
        G.b((92, 88, 82), "beton").ctyrky(q(el, vy)[:-1], q(ep, vy)[:-1], q(ep, vy)[1:], q(el, vy)[1:])
        G.b((255, 255, 255), "sterk").ctyrky(q(el, -.215)[1:], q(ep, -.215)[1:], q(ep, -.215)[:-1], q(el, -.215)[:-1])
        # chodníčky, trámy stropu, světla, kabelové lávky
        for e, sm in ((ep, -1), (el, 1)):
            G.b((128, 125, 118), "beton")
            G.ctyrky(*(q(e + sm * (.75 if u else 0), .12)[v_] for u, v_ in (((0, slice(1, None)), (1, slice(1, None)), (1, slice(None, -1)), (0, slice(None, -1))) if sm < 0 else ((1, slice(1, None)), (0, slice(1, None)), (0, slice(None, -1)), (1, slice(None, -1))))))
            A_, B_ = q(e + sm * .75, -.2), q(e + sm * .75, .12)
            G.ctyrky(*((A_[1:], A_[:-1], B_[:-1], B_[1:]) if sm < 0 else (A_[:-1], A_[1:], B_[1:], B_[:-1])))
            G.b((60, 62, 64), "kov").trubka(q(e + sm * .09, 3.1), .045, 6)
            G.trubka(q(e + sm * .09, 2.95), .03, 6)
        for v in np.arange(s0 + 1, s1 - 1, 2.4):
            a_, b_ = float(np.interp(v, s, el)), float(np.interp(v, s, ep))
            c = T.bod(v, (a_ + b_) / 2, vy - .42)
            nn = [np.interp(v, T.s, T.n[:, 0]), np.interp(v, T.s, T.n[:, 1])]
            G.b((78, 66, 56), "kov").kvadr(c, nn, b_ - a_, .42, .26, dno=True)
        for v in np.arange(s0 + 4, s1 - 3, 9.):
            for e, sm in ((ep, -1), (el, 1)):
                c = T.bod(v, float(np.interp(v, s, e)) + sm * .12, 3.75)
                tt = [np.interp(v, T.s, T.t[:, 0]), np.interp(v, T.s, T.t[:, 1])]
                G.b((255, 244, 222), "svitidlo").kvadr(c, tt, 1.3, .12, .14, dno=True)
        # vnější portál: čelo nad otvorem a po stranách
        for v, sm in ((s0, -1), (s1, 1)):
            nn = np.array([np.interp(v, T.s, T.n[:, 0]), np.interp(v, T.s, T.n[:, 1])])
            a_, b_ = float(np.interp(v, s, el)), float(np.interp(v, s, ep))
            ex = nn * -sm
            c = T.bod(v, (a_ + b_) / 2, 0)
            hor = max(5.9, float(max(zem(*(c[[0, 2]] - np.array([np.interp(v, T.s, T.t[:, 0]), np.interp(v, T.s, T.t[:, 1])]) * sm * 3 + nn * u)) for u in (-3, 0, 3)) + .5 - c[1]))
            G.b((214, 212, 204), "panel")
            for x_, w_, h0, h1 in ((0, b_ - a_ + .1, vy - .5, hor), (-(b_ - a_) / 2 - .45, .9, -.4, hor), ((b_ - a_) / 2 + .45, .9, -.4, hor)):
                q0 = c + np.array([nn[0], 0, nn[1]]) * x_
                G.kvadr(q0 + [0, h0, 0], nn, w_, h1 - h0, .5, dno=True)
            tn = np.array([np.interp(v, T.s, T.t[:, 0]), np.interp(v, T.s, T.t[:, 1])])
            G.kvadr(c + np.array([-tn[0] * sm * 1.6, hor - .3, -tn[1] * sm * 1.6]), nn, b_ - a_ + 1.8, .28, 3.4, dno=True)
            R = np.array([c[[0, 2]] + nn * u for u in np.linspace(-(b_ - a_) / 2 - .9, (b_ - a_) / 2 + .9, 7)])
            zabradli_trubky(R, 1.05, (120, 126, 128), 2., 2, y=lambda x, z, v=c[1] + hor: np.full(len(x), v))
    return Tn



def tunel_osa(T, s0, s1, s, ep, el):
    """Přímka tunelu pro výpočet šera: konce, výšky, střed a poloviční šířka."""
    a, b = T.bod(s0, 0.), T.bod(s1, 0.)
    d = (b - a)[[0, 2]]
    d /= np.linalg.norm(d)
    n = np.array([-d[1], d[0]])
    Q = [(T.bod(v, e)[[0, 2]] - a[[0, 2]]) @ n for v, p, l in zip(s, ep, el) for e in (p, l)]
    return [round(float(x), 2) for x in (a[0], a[2], b[0], b[2], a[1], b[1], (max(Q) + min(Q)) / 2, (max(Q) - min(Q)) / 2 + .1)]


def vlakove_koleje():
    """Kolejnice a pražce železnice; na mostech leží na mostovce."""
    import zeleznice
    with zblizka():
        O = zeleznice.osy(zem, MOSTOVKA)
        uloz("vlakove_osy.pkl", [(P, y) for P, y, _, _ in O])            # po nich jezdí vlaky (vlaky.py)
        pr = zeleznice.poloz(G, O)
    import nadrazi
    nadrazi.postav(O)
    print("železnice: kolejí", len(O), "%.1f km" % (sum(len(o[0]) for o in O) * zeleznice.KROK / 1000), "pražců", len(pr))
    return pr


SPOJKY = ((558.5, 582.),)                                # dvojitá kolejová spojka před zastávkou Holyně (snímek 5 cm)


def kolejnice(S, n, volna=True):
    """Dvě kolejnice podél osy S (temeno); volna = ve štěrku s viditelnou stojinou, jinak zapuštěná se žlábkem."""
    for e in (.7535, -.7535):
        G.b((150, 150, 150), "kov")
        G.tazeni(S, n, [(e - .036, -.012), (e - .030, 0), (e + .030, 0), (e + .036, -.012)])
        G.b((92, 70, 56), "hladka")
        G.tazeni(S, n, [(e - .075, -.17), (e - .070, -.155), (e - .010, -.13), (e - .010, -.045), (e - .036, -.035), (e - .036, -.012)])
        G.tazeni(S, n, [(e + .036, -.012), (e + .036, -.035), (e + .010, -.045), (e + .010, -.13), (e + .070, -.155), (e + .075, -.17)])
        if not volna:
            G.b((38, 36, 34), "hladka")
            g = -1 if e > 0 else 1
            a, b = sorted((e + g * .036, e + g * .085))
            G.tazeni(S, n, [(a, -.004), (b, -.004)])


def nad_dlazbu(tin, S, n):
    """Zapuštěné kolejnice drží temeno aspoň 6 mm nad hotovým povrchem; jinak v asfaltu a panelech místy zmizí."""
    g = np.nanmax(np.vstack([np.full(len(S), -1e9), *(tin.vyska(S[:, 0] + n[:, 0] * e, S[:, 2] + n[:, 1] * e) for e in (-.79, -.72, .72, .79))]), 0)
    z = np.clip(g + .006 - S[:, 1], 0, .06)
    z = np.max(np.stack([np.r_[z[1:], z[-1]], z, np.r_[z[0], z[:-1]]]), 0)
    return S + np.c_[0 * z, gaussian_filter1d(z, 1, mode="nearest"), 0 * z]


def spojky(T):
    """Kolejové spojky mezi oběma kolejemi: dvě křížící se S-křivky."""
    for s0, s1 in SPOJKY:
        s = np.arange(s0, s1 + .1, .75)
        u = (s - s0) / (s1 - s0)
        f = u * u * (3 - 2 * u)
        for g in (f, 1 - f):
            S = T.bod(s, np.interp(s, T.s, T.eb) * g, -.004)
            t = np.gradient(S[:, [0, 2]], axis=0)
            t /= np.linalg.norm(t, axis=1, keepdims=True)
            kolejnice(S, np.c_[-t[:, 1], t[:, 0]])


def koleje(T):
    """Kolejnice a pražce pro všechny koleje; pražce jen ve štěrku a na mostech."""
    with zblizka():
        from koleje import typ_v
        A = T.o["A"]
        ta = cKDTree(A["P"])
        spojky(T)
        tin = PovrchTin()
        hot = hotove = None
        PR = []
        for k in KOLEJE:
            o = T.o[k]
            s = np.arange(0, o["s"][-1], 1.)
            P = np.c_[np.interp(s, o["s"], o["P"][:, 0]), np.interp(s, o["s"], o["P"][:, 1])]
            y = np.interp(s, o["s"], o["y"]) + .10
            t = np.gradient(P, axis=0)
            t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9)
            n = np.c_[-t[:, 1], t[:, 0]]
            typ = np.array([str(x) for x in o["t"]])[np.clip(np.searchsorted(o["s"], s), 0, len(o["s"]) - 1)]
            sa = A["s"][ta.query(P)[1]]
            pov = np.array(["sterk" if tt != "." else typ_v(v, k) for tt, v in zip(typ, s)])
            S = np.c_[P[:, 0], y, P[:, 1]]
            ote = np.isin(pov, ["sterk"])
            # společný kus u výhybky nakreslila už kolej, ze které tahle odbočuje
            nova = np.ones(len(s), bool) if hotove is None else shapely.distance(shapely.points(P), hotove) > .06
            hotove = LineString(P) if hotove is None else shapely.union(hotove, LineString(P))
            druh = np.where(nova, np.where(ote, 1, 2), 0)
            for od, do, _ in useky(druh):
                do, st = min(do + 1, len(s)), druh[od]
                if st and do - od > 1:
                    kolejnice(S[od:do] if st == 1 else nad_dlazbu(tin, S[od:do], n[od:do]), n[od:do], st == 1)
            # pražce
            ss = np.arange(.3, o["s"][-1] - .3, .61)
            i = np.clip(np.round(ss).astype(int), 0, len(s) - 1)
            ok = ote[i]
            if hot is not None and k[0] == "L":
                ok &= hot.query(P[i])[0] > 1.6
            hot = cKDTree(P) if hot is None else cKDTree(np.vstack([hot.data, P]))
            X = np.c_[np.interp(ss, s, P[:, 0]), np.interp(ss, s, y), np.interp(ss, s, P[:, 1]), np.arctan2(n[i, 0], n[i, 1])]
            PR.append(X[ok])
        return np.concatenate(PR)


# Oblouky na estakádách do Hlubočep, které zaměření nemá: staničení odečtené z narovnaného snímku 10 cm (jaro i léto), záporné = dvojitý příhradový
OBLOUKY = (3758.8, 3807.7, 3851.6, 3895.3, 3941.8, -3986.5, 4032.6, -4076.8, 4164.9, 4208.9, 4257., 4305.7, 4354.3, 4403.1, 4450.3, 4499.4, 4542.9, 4585.1, 4626., -4669.5, 4709.3)


# Stožáry na trati z roku 2025 (Sídliště Barrandov – Slivenec), odečtené z narovnaného snímku 5 cm: staničení, vzdálenost od středu mezi kolejemi (vpravo kladná)
STOZARY = ((128.7, 4.4), (160.1, 4.6), (192.9, 4.6), (226.1, 4.5), (259., 4.6), (291.9, 4.8), (319.7, 4.8), (347.3, 4.4), (374.2, 6.2), (404., 6.2), (425.2, 6.2), (452.3, 5.3),
           (486.8, 5.), (520.8, 4.5), (550., 6.3), (550., -4.3), (579.8, 6.3), (606.5, -6.2), (636.5, -5.9), (636.5, 6.3), (661.4, -4.7), (685.1, -4.8), (716.5, -4.8), (743.9, -4.8),
           (743.9, 4.3), (774.4, -4.8), (774.4, 4.3), (802.4, -4.8), (832., -4.8), (861.5, -4.8), (891., -4.7), (920.6, -4.7), (949.9, -4.9), (949.9, 4.4), (979.8, -4.8), (979.8, 4.6),
           (1006.2, -5.2), (1006.2, 5.8), (1035.3, -6.5), (1062.3, -6.7), (1091.8, 3.8), (1111., -5.7), (1131.6, -5.7), (1152.1, -5.7), (1175.3, -5.2), (1174.8, 5.), (1198.2, -5.2),
           (1227.8, -5.), (1257.8, -5.2), (1287.9, -5.2), (1318.1, -5.3), (1349., -5.3), (1349., 3.9), (1378.6, -5.3), (1378.6, 4.3), (1411.4, -5.3), (1411.4, 4.), (1443.9, -5.5), (1443.9, 4.1), (1461.4, 4.5))


def troleje(T, Tn):
    """Oblouky a stožáry na zaměřených místech, trolejové dráty."""
    S = []
    for f in nacti("dtm/body.pkl"):
        k = f["attributes"]["CTMTP_KOD"]
        if k in (26015, 26010, 76010):                  # druhá pata oblouku bývá vedená jako obyčejný sloup
            g = f["geometry"]
            p = scena([[g["x"], g["y"]]])[0]
            if X0 < p[0] < X1 and Z0 < p[1] < Z1:
                s, e, d = T.stan(p)
                eb = float(np.interp(s, T.s, T.eb))
                if d < 11 and eb - 8.5 < e < 8.5:
                    S.append((s, e, p[0], p[1], k == 26015))
    S = [q for q in S if min(abs(abs(v) - q[0]) for v in OBLOUKY) > 5]
    for v in OBLOUKY:
        for ds in (-.42, .42) if v < 0 else (0.,):
            for e in (-6.35, 6.35):
                e += float(np.interp(abs(v), T.s, T.eb)) / 2
                p = T.bod(abs(v) + ds, e)
                S.append((abs(v) + ds, e, p[0], p[2], True))
    S = [q for q in S if min(np.hypot(v - q[0], e + np.interp(v, T.s, T.eb) / 2 - q[1]) for v, e in STOZARY) > 3]
    for v, e in STOZARY:
        e += float(np.interp(v, T.s, T.eb)) / 2
        p = T.bod(v, e)
        S.append((v, e, p[0], p[2], True))
    S = np.array(sorted(S))
    print("trakčních stožárů u trati", len(S))
    pouz = np.zeros(len(S), bool)
    obl, stoz = [], []
    for i in range(len(S)):
        if pouz[i]:
            continue
        eb = float(np.interp(S[i, 0], T.s, T.eb))
        ven = S[i, 1] > .9 or S[i, 1] < eb - .9
        if not S[i, 4] and not any(S[j, 4] and abs(S[j, 0] - S[i, 0]) < 3.2 for j in range(max(0, i - 6), min(len(S), i + 7))):
            pouz[i] = True
            continue
        j = [j for j in range(len(S)) if j != i and not pouz[j] and abs(S[j, 0] - S[i, 0]) < 3.2 and (S[j, 1] - eb / 2) * (S[i, 1] - eb / 2) < 0 and 6 < abs(S[j, 1] - S[i, 1]) < 17] if ven else []
        if j and S[i, 0] > 1500:
            j = j[0]
            pouz[i] = pouz[j] = True
            obl.append((S[i], S[j]))
        else:
            pouz[i] = True
            if S[i, 4]:
                stoz.append(S[i])
    sed = (134, 138, 142)
    par = None
    for a, b in obl:
        a, b = (a, b) if a[1] < b[1] else (b, a)
        p, q = np.array([a[2], a[3]]), np.array([b[2], b[3]])
        sp = np.linalg.norm(q - p)
        m = (p + q) / 2
        ex = (q - p) / sp
        y = float(T.bod((a[0] + b[0]) / 2, 0.)[1])
        R = sp / 2 * 1.06
        hc = np.sqrt(R * R - (sp / 2) ** 2)
        dy = max(0, 7.3 - (hc + R))
        w = np.linspace(-np.pi / 2 - np.arccos(np.clip((sp / 2) / R, -1, 1)) * 0 - np.pi / 2 * .0, 0, 2)
        f0 = np.arcsin(-hc / R)
        th = np.linspace(np.pi - f0, f0, 33)
        P = np.c_[m[0] + ex[0] * R * np.cos(th), y - .25 + dy + hc + R * np.sin(th), m[1] + ex[1] * R * np.cos(th)]
        if dy > 0:
            P = np.vstack([[P[0, 0], y - .5, P[0, 2]], P, [P[-1, 0], y - .5, P[-1, 2]]])
        G.b(sed, "kov").trubka(P, .115, 10)
        if par is not None and abs(a[0] - par[0]) < 1.2 and len(P) == len(par[1]):       # příčky dvojitého oblouku
            for u in range(1, len(P) - 1, 3):
                G.trubka([par[1][u], P[u]], .05, 6)
        par = a[0], P
        for u in (p, q):
            G.b((150, 147, 140), "beton").kvadr([u[0], y - .4, u[1]], ex, .5, .55, .5)
        # svítidlo ve vrcholu a příčné lano
        G.b((90, 94, 98), "kov").kvadr([m[0], y + dy + hc + R - .62, m[1]], ex, .34, .2, .34, dno=True)
        x = np.sqrt(max(R * R - (6.35 - dy - hc) ** 2, .5))
        G.b((52, 50, 48), "drat").trubka([[m[0] - ex[0] * x, y + 6.35, m[1] - ex[1] * x], [m[0], y + 6.15, m[1]], [m[0] + ex[0] * x, y + 6.35, m[1] + ex[1] * x]], .012, 4)
    for s, e, x, z, _ in stoz:
        y = float(T.bod(s, 0.)[1])
        eb = float(np.interp(s, T.s, T.eb))
        v = 7.6
        G.b((112, 116, 118) if s > 1430 else (84, 90, 96), "kov").trubka([[x, y - .4, z], [x, y + v * .5, z], [x, y + v, z]], .11, 9)
        cile = [0., eb] if eb - 1 < e < 1 else ([0., eb] if e > 0 else [eb, 0.])
        if any(abs(q[0] - s) < 1.5 and (q[1] - eb / 2) * (e - eb / 2) < 0 for q in stoz):      # stožár na každé straně: každý drží svou kolej
            cile = cile[:1]
        G.b((96, 100, 104), "kov")
        for c in cile[:2]:
            if abs(c - e) > 9.5:
                continue
            q = T.bod(s, c + np.sign(e - c) * .0, 6.15)
            G.trubka([[x, y + 6.7, z], q], .03, 6)
            G.trubka([[x, y + v - .1, z], (np.array([x, y + 6.7, z]) + q * 2) / 3 + [0, .02, 0]], .012, 4)
    podpory = [(a[2:4] + b[2:4]) / 2 for i, (a, b) in enumerate(obl) if not i or abs(a[0] - obl[i - 1][0][0]) > 1.2] + [q[2:4] for q in stoz]
    drzaky, ve_smycce = smycky.zavesy(G, T)
    draty = trolejove_vedeni.postav(G, T, np.array(podpory + drzaky, float))
    uloz("troleje.pkl", dict(draty=draty, stozary=[tuple(map(float, u[2:4])) for a, b in obl for u in (a, b)] + [tuple(map(float, q[2:4])) for q in stoz] + ve_smycce))
    print("oblouků", len(obl), "stožárů", len(stoz))
    return obl


def clony(T, s0, s1, strana, barva, h0=.05, h1=4.4, od=None, kop=None, pruh=(1.15, 1.75)):
    """Zakřivené bílé panely zářezu s barevným pruhem a spárami; od = stranová vzdálenost paty od krajní koleje."""
    s, O, n = T.osa(s0, s1, 1.)
    eb = np.interp(s, T.s, T.eb)
    od = 3.0 if od is None else od
    e0 = (od if strana > 0 else eb - od)
    e0 = np.broadcast_to(e0, s.shape).astype(float)
    top = np.full(len(s), h1) if kop is None else np.interp(s, *kop)
    K = 9
    hh = np.linspace(0, 1, K)
    Pt = []
    for q in hh:
        h = h0 + (top - h0) * q
        e = e0 + strana * (.055 * h ** 2 + .02 * h)
        Pt.append(np.c_[O[:, 0] + n[:, 0] * e, O[:, 1] + h, O[:, 2] + n[:, 1] * e])
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(O, axis=0), axis=1))]
    for a in range(K - 1):
        ha, hb = h0 + (top - h0) * hh[a], h0 + (top - h0) * hh[a + 1]
        G.b((226, 226, 222), "panel")
        UV = np.stack([np.c_[L[:-1], ha[:-1]], np.c_[L[1:], ha[1:]], np.c_[L[1:], hb[1:]], np.c_[L[:-1], hb[:-1]]], 1)
        A, B, C, D = Pt[a][:-1], Pt[a][1:], Pt[a + 1][1:], Pt[a + 1][:-1]
        if strana > 0:
            G.ctyrky(A, B, C, D, UV)
            G.ctyrky(B, A, D, C, UV[:, [1, 0, 3, 2]])
        else:
            G.ctyrky(B, A, D, C, UV[:, [1, 0, 3, 2]])
            G.ctyrky(A, B, C, D, UV)
    prekazka(Pt[1][:, [0, 2]], O[:, 1] - 1, O[:, 1] + 3)

    def kr(h, dd=.03):
        e = e0 + strana * (.055 * h ** 2 + .02 * h - dd)
        return np.c_[O[:, 0] + n[:, 0] * e, O[:, 1] + h, O[:, 2] + n[:, 1] * e]
    for a, b in (pruh, (3.35, 3.6)):                     # vodorovné pruhy
        m = top > b + .1
        for i, j, v in useky(m):
            if v and j - i > 1:
                A, B = kr(np.full(len(s), a))[i:j], kr(np.full(len(s), b))[i:j]
                G.b(barva, "hladka")
                G.ctyrky(*((A[:-1], A[1:], B[1:], B[:-1]) if strana > 0 else (A[1:], A[:-1], B[:-1], B[1:])))
    for v in np.arange(s0 + .5, s1, 1.25):               # svislé spáry
        t = float(np.interp(v, s, top))
        o = T.bod(v, 0.)
        nn = [np.interp(v, T.s, T.n[:, 0]), np.interp(v, T.s, T.n[:, 1])]
        e_ = float(np.interp(v, s, e0))
        q = []
        for h in np.linspace(h0, t, 6):
            e = e_ + strana * (.055 * h ** 2 + .02 * h - .02)
            q.append([o[0] + nn[0] * e, o[1] + h, o[2] + nn[1] * e])
        G.b(barva, "hladka").trubka(q, .022, 4)
    # horní lem a zábradlí
    e = e0 + strana * (.055 * top ** 2 + .02 * top)
    R = np.c_[O[:, 0] + n[:, 0] * e, O[:, 1] + top, O[:, 2] + n[:, 1] * e]
    G.b(barva, "kov").trubka(R + [0, .03, 0], .05, 6)
    for i in range(0, len(R), 2):
        G.trubka([R[i], R[i] + [0, .95, 0]], .02, 5)
    G.trubka(R + [0, .95, 0], .026, 6)
