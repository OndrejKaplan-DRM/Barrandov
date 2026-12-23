"""Tramvajová trať a železnice: tunely, kolejnice, pražce, troleje a clony zářezů."""
import numpy as np
import shapely
from shapely.geometry import LineString, Point
from shapely import STRtree
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter1d

from plochy import cary
from spolecne import X0, X1, Z0, Z1, nacti, scena, uloz
from stavby_mosty import MOSTOVKA
from stavby_zaklad import G, prekazka, useky, zabradli_trubky, zblizka, zem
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
    st = STRtree([p for _, p, _ in MOSTOVKA])

    def mostovka(x, z):
        v = np.full(len(x), np.nan)
        i, j = st.query(shapely.points(x, z), predicate="within")
        for a, b in zip(i, j):
            v[a] = MOSTOVKA[b][2](x[a], z[a])
        return v
    with zblizka():
        O = zeleznice.osy(zem, mostovka)
        pr = zeleznice.poloz(G, O)
    print("železnice: kolejí", len(O), "%.1f km" % (sum(len(o[0]) for o in O) * zeleznice.KROK / 1000), "pražců", len(pr))
    return pr


def koleje(T):
    """Kolejnice a pražce pro všechny koleje; pražce jen ve štěrku a na mostech."""
    with zblizka():
        from koleje import typ_v
        A = T.o["A"]
        ta = cKDTree(A["P"])
        hot = None
        PR = []
        for k in ("A", "B", "LS", "LB"):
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
            for e in (.7535, -.7535):
                for od, do, st in useky(ote):
                    do = min(do + 1, len(s))
                    if do - od < 2:
                        continue
                    G.b((150, 150, 150), "kov")
                    G.tazeni(S[od:do], n[od:do], [(e - .036, -.012), (e - .030, 0), (e + .030, 0), (e + .036, -.012)])
                    G.b((92, 70, 56), "hladka")
                    G.tazeni(S[od:do], n[od:do], [(e - .075, -.17), (e - .070, -.155), (e - .010, -.13), (e - .010, -.045), (e - .036, -.035), (e - .036, -.012)])
                    G.tazeni(S[od:do], n[od:do], [(e + .036, -.012), (e + .036, -.035), (e + .010, -.045), (e + .010, -.13), (e + .070, -.155), (e + .075, -.17)])
                    if not st:                               # žlábek v zapuštěné koleji
                        G.b((38, 36, 34), "hladka")
                        g = -1 if e > 0 else 1
                        a, b = sorted((e + g * .036, e + g * .085))
                        G.tazeni(S[od:do], n[od:do], [(a, -.004), (b, -.004)])
            # pražce
            ss = np.arange(.3, o["s"][-1] - .3, .61)
            i = np.clip(np.round(ss).astype(int), 0, len(s) - 1)
            ok = ote[i]
            if hot is not None and k in ("LS", "LB"):
                ok &= hot.query(P[i])[0] > 1.6
            hot = cKDTree(P) if hot is None else cKDTree(np.vstack([hot.data, P]))
            X = np.c_[np.interp(ss, s, P[:, 0]), np.interp(ss, s, y), np.interp(ss, s, P[:, 1]), np.arctan2(n[i, 0], n[i, 1])]
            PR.append(X[ok])
        return np.concatenate(PR)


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
        if j and S[i, 0] > 1430:
            j = j[0]
            pouz[i] = pouz[j] = True
            obl.append((S[i], S[j]))
        else:
            pouz[i] = True
            if S[i, 4]:
                stoz.append(S[i])
    sed = (134, 138, 142)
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
        for u in (p, q):
            G.b((150, 147, 140), "beton").kvadr([u[0], y - .4, u[1]], ex, .5, .55, .5)
        # svítidlo ve vrcholu a příčné lano
        G.b((90, 94, 98), "kov").kvadr([m[0], y + dy + hc + R - .62, m[1]], ex, .34, .2, .34, dno=True)
        x = np.sqrt(max(R * R - (6.35 - dy - hc) ** 2, .5))
        G.b((52, 50, 48), "kov").trubka([[m[0] - ex[0] * x, y + 6.35, m[1] - ex[1] * x], [m[0], y + 6.15, m[1]], [m[0] + ex[0] * x, y + 6.35, m[1] + ex[1] * x]], .012, 4)
    for s, e, x, z, _ in stoz:
        y = float(T.bod(s, 0.)[1])
        eb = float(np.interp(s, T.s, T.eb))
        v = 7.6
        G.b((112, 116, 118) if s > 1430 else (84, 90, 96), "kov").trubka([[x, y - .4, z], [x, y + v * .5, z], [x, y + v, z]], .11, 9)
        cile = [0., eb] if eb - 1 < e < 1 else ([0., eb] if e > 0 else [eb, 0.])
        G.b((96, 100, 104), "kov")
        for c in cile[:2]:
            if abs(c - e) > 9.5:
                continue
            q = T.bod(s, c + np.sign(e - c) * .0, 6.15)
            G.trubka([[x, y + 6.7, z], q], .03, 6)
            G.trubka([[x, y + v - .1, z], (np.array([x, y + 6.7, z]) + q * 2) / 3 + [0, .02, 0]], .012, 4)
    podpory = [(a[2:4] + b[2:4]) / 2 for a, b in obl] + [q[2:4] for q in stoz]
    draty = trolejove_vedeni.postav(G, T, np.array(podpory, float))
    uloz("troleje.pkl", dict(draty=draty, stozary=[tuple(map(float, u[2:4])) for a, b in obl for u in (a, b)] + [tuple(map(float, q[2:4])) for q in stoz]))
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
