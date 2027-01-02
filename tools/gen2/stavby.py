"""Stavby podle zaměření a fotografií: mosty, lávky, tunely, portály, stanice, oblouky trolejí, zdi, ploty, zábradlí.

Výstup: web/data/stavby.json (seznam buněk, cedule), s_I_J.txt po blocích 2×2 buněk, stavby_hrube.bin (zdálky viditelné části).
"""
import json
import os
import pickle
import sys
from collections import defaultdict

import cv2
import numpy as np
import shapely
from shapely import STRtree
from shapely.geometry import LineString

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "uzly"))
from exp_povrch import sklad  # noqa: E402
from plochy import cary  # noqa: E402
from spolecne import OUT, X0, Z0, uloz, vystup  # noqa: E402
from stanice_foto import ODJEZDY  # noqa: E402
from stavby_mosty import MOSTOVKA, estakady, mosty  # noqa: E402
from stavby_stanice import konecna, lavka_pylon, nastupiste, schody, stanice_nova  # noqa: E402
from stavby_trat import koleje, troleje, tunel_osa, tunely, vlakove_koleje  # noqa: E402
from stavby_zaklad import CEDULE, G, KOL, POCH, Trat, UZ, W, koruna, plot, prekazka, rovna_koruna, zabradli_trubky, zed, zem  # noqa: E402
from stavitel import zabal  # noqa: E402
import brany  # noqa: E402
import drevena_stena  # noqa: E402
import stavby_zaklad  # noqa: E402

GAB = []


def prujezd(T):
    """Průjezdný profil trati: nic z mapy (plot, zeď, clona) nesmí stát v kolejích; u portálů se čistí celá šířka zářezu."""
    from koleje import PORTALY
    P = []
    kraje = [(0., PORTALY[0][0])] + [(a[1], b[0]) for a, b in zip(PORTALY[:-1], PORTALY[1:])] + [(PORTALY[-1][1], T.s[-1])]
    for a, b in kraje:
        a, b = max(0, a - 7), min(T.s[-1], b + 7)
        s = np.r_[np.arange(a, b, 2.), b]
        eb = np.interp(s, T.s, T.eb)
        el, ep = np.minimum(eb, 0) - 1.95, np.maximum(eb, 0) + 1.95
        for s0, s1, l, p in PORTALY:                     # 18 m před portálem až ke stěnám
            m = (s > s0 - 18) & (s <= s0 + 7.1) | (s >= s1 - 7.1) & (s < s1 + 18)
            el[m], ep[m] = l - .9, p + .9
        L, R = T.bod(s, el)[:, [0, 2]], T.bod(s, ep)[:, [0, 2]]
        P += [shapely.Polygon([L[i], L[i + 1], R[i + 1], R[i]]).buffer(.02) for i in range(len(s) - 1)]
    g = shapely.union_all(np.array(P, object))
    shapely.prepare(g)
    GAB[:] = [g]


def mimo_trat(l, nejmin=.8):
    """Části čáry mimo průjezdný profil trati."""
    if not l.intersects(GAB[0]):
        return [l]
    return [q for q in shapely.get_parts(shapely.difference(l, GAB[0])) if q.geom_type == "LineString" and q.length > nejmin]


def zerava_stena(P, y, e, h):
    """Protihluková stěna podél Tréglovy: sokl 0,8 m, sloupky po 3 m, zelenavé sklo s vodorovnými linkami v zeleném rámu.

    Do ulice jsou vidět šedé sloupky, ke koleji bílé ploutve, které se nahoře vyklánějí a špičkou přečnívají přes sklo."""
    zed(P, y - .4, y + .8, .42, (186, 183, 172), rimsa=False)
    l = LineString(P)
    n = max(1, int(round(l.length / 3.)))
    u = np.linspace(0, l.length, n + 1)
    Q = shapely.get_coordinates(shapely.line_interpolate_point(l, u))
    Y = np.interp(u, np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))], y) + .8
    D = np.gradient(Q, axis=0) if n else np.array([[1., 0.]])
    D /= np.maximum(np.linalg.norm(D, axis=1, keepdims=True), 1e-9)
    N = np.c_[-D[:, 1], D[:, 0]]                         # ke koleji
    from koleje import tvary
    s = tvary().st(*Q.T)
    N *= np.sign(((tvary().T.bod(s, 0.)[:, [0, 2]] - Q) * N).sum(1).mean())
    v = h - .8                                           # výška skla nad soklem
    t = np.linspace(0, 1, 7)
    lic = .30 * t ** 2                                   # sklo se nahoře vyklání ke koleji
    bod = lambda i, o, w: np.array([Q[i, 0] + N[i, 0] * o, Y[i] + w, Q[i, 1] + N[i, 1] * o])
    vys = np.r_[v * t, v + .42]
    zad = np.r_[lic + .03, .30 + .16]
    pred = np.r_[lic + .03 + .50 * (1 - t) ** .75 + .10, .30 + .17]
    G.b((228, 230, 226), "hladka")
    for i in range(n + 1):
        for k in range(len(vys) - 1):
            G.ctyr(bod(i, zad[k], vys[k]), bod(i, pred[k], vys[k]), bod(i, pred[k + 1], vys[k + 1]), bod(i, zad[k + 1], vys[k + 1]))
    G.b((176, 180, 178), "kov")                          # sloupky do ulice
    for i in range(n + 1):
        d = np.array([D[i, 0], 0., D[i, 1]]) * .05
        for k in range(len(t) - 1):
            a, b = bod(i, lic[k] - .07, v * t[k]), bod(i, lic[k + 1] - .07, v * t[k + 1])
            G.ctyr(a + d, a - d, b - d, b + d)
            a2, b2 = bod(i, lic[k], v * t[k]), bod(i, lic[k + 1], v * t[k + 1])
            G.ctyr(a2 + d, a + d, b + d, b2 + d)
            G.ctyr(a - d, a2 - d, b2 - d, b - d)
    A = np.array([[bod(i, lic[k], v * t[k]) for k in range(len(t))] for i in range(n + 1)])
    G.b((150, 196, 176), "sklo_linky")
    for k in range(len(t) - 1):
        uv = np.stack([np.c_[u[:-1], np.full(n, v * t[k])], np.c_[u[1:], np.full(n, v * t[k])], np.c_[u[1:], np.full(n, v * t[k + 1])], np.c_[u[:-1], np.full(n, v * t[k + 1])]], 1)
        G.ctyrky(A[:-1, k], A[1:, k], A[1:, k + 1], A[:-1, k + 1], uv)
    G.b((74, 128, 96), "kov")                            # zelený rám dole, uprostřed a nahoře
    for k in (0, 3, 6):
        G.trubka(A[:, k] + [0, .04 if k == 0 else 0, 0], .045, 5)
    prekazka(Q, Y - 1, Y + h)


def hlukove_steny(T):
    """Protihlukové stěny (IPR, výška v datech) podle místa: průsvitné u trati, dřevěné a betonové jinde."""
    O = json.load(open(W + "objekty.json"))
    n = 0
    from koleje import tvary
    from stanice_tvary import ZAREZY
    from velke import podle_snimku
    zar = shapely.union_all([tvary().vnitrek(jm) for jm in ZAREZY]).buffer(3.2)      # tam mapa hluku kreslí obklad zářezu
    for w in O["hluk"]:
        P = np.array(w[2], float) * [1, -1]
        if podle_snimku(stavby_zaklad, P):       # stěny u K Barrandovu mají vlastní tvar
            n += 1
            continue
        h = float(np.clip(w[1] if isinstance(w[1], (int, float)) else 3., 1.5, 6))
        l = LineString(P)
        if l.length < 3:
            continue
        for l in [q for v in shapely.get_parts(shapely.difference(l, zar)) if v.length > 2 for q in mimo_trat(v, 2.)]:
            P = shapely.get_coordinates(shapely.segmentize(l, 4.))
            s, e, d = T.stan(P[len(P) // 2])
            y = zem(P[:, 0], P[:, 1]) + .1
            n += 1
            yk = koruna(P, y, True, .3)
            if d < 12 and 1560 < s < 2130:               # betonový sokl, na něm bílá zahnutá žebra po 1,2 m nakloněná ke koleji a za nimi zelenavé sklo
                zerava_stena(P, y, e, max(h, 3.6))
            elif d < 14 and 2830 < s < 3200:
                drevena_stena.stena(P, h)
            else:
                zed(P, y - .4, yk + h, .22, (176, 172, 162), "lamely")
    print("hlukové stěny", n)


def branky(casti, zed_=False):
    """Plot přes konec schodiště má branku, zeď tam končí: technická mapa kreslí jejich čáry průběžně."""
    if "branky" not in UZ:
        for jm, vule in (("branky", .12), ("u_zdi", -.3)):
            o = []
            for r in vystup("uzly/reseni.pkl")["ramena"]:
                a, b, d, e = (np.asarray(r[j], float) for j in "abde")
                a, b, e = a - d * 1.6, b + d * 1.6, e * (r["w"] / 2 + vule)
                o.append(shapely.Polygon([a - e, b - e, b + e, a + e]))
            UZ[jm] = STRtree(o + brany.vyrezy(brany.nacti()))
    t = UZ["u_zdi" if zed_ else "branky"]
    o = []
    for q in casti:
        j = t.query(q, predicate="intersects")
        if len(j):
            q = shapely.difference(q, shapely.union_all(t.geometries[j]))
        o += [g for g in shapely.get_parts(q) if g.geom_type == "LineString" and g.length > .3]
    return o
_VZ = []


def zidka_vyska(P, nn):
    """Výška volné zídky z modelu povrchu; None, když ji zakrývá zeleň nebo dům (okolí je taky vysoko)."""
    if not _VZ:
        from domy_dnes import povrch
        H, Z = povrch()
        D = H - Z
        _VZ.extend([D, cv2.dilate(D, np.ones((2, 2), np.uint8))])
    D, M = _VZ
    u = np.linspace(0, len(P) - 1, max(3, len(P) * 4))
    i = np.minimum(u.astype(int), len(P) - 2)
    q, m = P[i] + (P[i + 1] - P[i]) * (u - i)[:, None], nn[i]
    f = lambda A, c: A[np.clip(((c[:, 1] - Z0) * 2).astype(int), 0, A.shape[0] - 1), np.clip(((c[:, 0] - X0) * 2).astype(int), 0, A.shape[1] - 1)]
    o = np.minimum(f(D, q + m * 1.6), f(D, q - m * 1.6))
    h = f(M, q)[o < .5]
    return float(np.clip(np.median(h), .25, 3.)) if len(h) > max(3, .3 * len(q)) and np.median(h) < 4 else None


def ploty_a_zdi(T):
    """Ploty, zábradlí, svodidla a volné zdi z technické mapy."""
    L, K = cary({61209: "", 61530: "", 71522: "", 71540: "", 81214: ""})
    dumy = np.array([s[2] for s in vystup("plochy.pkl") if s[0] == "dum"], object)
    td = STRtree(dumy)
    hr = np.array([s[2] for s in vystup("plochy.pkl") if s[0] == "hriste"], object)
    th = STRtree(hr)
    st = defaultdict(float)
    mst = shapely.union_all([p for _, p, _ in MOSTOVKA]).buffer(.7)   # čáry na mostech kreslí zabradli_mostu ve výšce mostovky
    shapely.prepare(mst)
    for l, k in ((q, k) for l, k in zip(L, K) for r in (branky(mimo_trat(l)) if k == 61209 else mimo_trat(l)) for q in mimo_zastavky(r)):
        if l.intersects(UZ["okoli"]) and k in (61530, 61209):  # zábradlí a zídky schodišť a ramp staví stavby_uzly.py
            l = shapely.difference(l, UZ["okoli"])
            l = max(shapely.get_parts(l), key=lambda g: g.length) if not l.is_empty else l
        if l.intersects(mst):
            l = shapely.difference(l, mst)
            l = max(shapely.get_parts(l), key=lambda g: g.length) if not l.is_empty else l
        if l.is_empty or l.length < .8:
            continue
        P = shapely.get_coordinates(l)
        m = P[len(P) // 2]
        s, e, d = T.stan(m)
        if k == 61209:
            j = td.query(shapely.Point(m), predicate="within")
            if len(j):
                continue
            if len(th.query(l, predicate="dwithin", distance=1.2)):
                plot(P, 3.2, "pletivo", (74, 104, 84))
            elif m[0] > 1450 or m[1] < -420 or m[1] > 700 or m[0] < -1200:
                plot(P, 1.5, "pletivo" if int(m[0] * 7 + m[1]) % 3 else "tyce", (92, 100, 94) if int(m[0]) % 2 else (70, 72, 74))
            else:
                plot(P, 1.7, "pletivo", (88, 112, 94))
        elif k == 61530:
            if d < 6.5 and T.eb[T.i(s)] - .5 < e < .5:
                continue
            zabradli_trubky(P, 1.05, (112, 118, 122), 1.9, 2)
        elif k in (71522, 71540):
            Q = shapely.get_coordinates(shapely.segmentize(l, 2.))
            y = zem(Q[:, 0], Q[:, 1])
            dd = np.gradient(Q, axis=0)
            dd /= np.maximum(np.linalg.norm(dd, axis=1, keepdims=True), 1e-9)
            nn = np.c_[-dd[:, 1], dd[:, 0]]
            G.b((168, 172, 174), "kov")
            for o in (1, -1):
                G.tazeni(np.c_[Q[:, 0], y, Q[:, 1]][::o], nn[::o] * o, [(.04, .46), (.10, .52), (.04, .59), (.10, .66), (.04, .74)][::1])
            for q, yy in zip(Q, y):
                G.kvadr([q[0], yy - .2, q[1]], [1, 0], .08, .9, .08)
        elif k == 81214:
            pass
        st[k] += l.length
    print("ploty a zábradlí", {k: round(v) for k, v in st.items()})
    # opěrné zdi: římsa podél horní hrany
    n = 0
    for druh, l in ((d, q) for d, l in vystup("zdi.pkl") for r in branky(mimo_trat(l, .3), True) for q in mimo_zastavky(r)):
        if l.length < 1:
            continue
        if l.intersection(mst).length > .6 * l.length or l.intersection(UZ["okoli"]).length > .5 * l.length:
            continue
        P = shapely.get_coordinates(shapely.segmentize(l, 2.))
        d = np.gradient(P, axis=0)
        d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)
        nn = np.c_[-d[:, 1], d[:, 0]]
        a, b = zem(*(P + nn * 1.4).T), zem(*(P - nn * 1.4).T)
        v = np.abs(a - b)
        s, e, dd = T.stan(P[len(P) // 2])
        if druh == "zed" and np.median(v) < .4:          # volně stojící zídka
            if len(td.query(l, predicate="dwithin", distance=.3)):
                continue
            vz = zidka_vyska(P, nn)
            if vz is None:                               # koruny stromů měření zakrývají: u hřiště podezdívka plotu, jinde běžná zídka
                vz = .3 if len(th.query(l, predicate="dwithin", distance=1.)) else .9
            zed(P, np.minimum(a, b) - .3, rovna_koruna(P, np.maximum(a, b)) + vz, .28 if vz > .5 else .2, (176, 170, 158), "beton", rimsa=vz > .5)
            n += 1
        elif np.median(v) > .35:
            zed(P, np.minimum(a, b) - .3, rovna_koruna(P, np.maximum(a, b)) + .28, .32, (166, 161, 152), "kamen" if P[0][0] > 1380 and P[0][1] < -500 else "beton")
            n += 1
    print("zdí", n)


def uloz_vse(prazce, tun, podchody=()):
    bl, hr, info = defaultdict(list), [], []
    vel, ven, cele = [0, 0], [], defaultdict(list)

    def bunka(bliz, i, j, P, UV, N, C, I):
        o, _, nt = zabal(i, j, P, UV, N, C, I)
        (bl[i >> 1, j >> 1] if bliz else hr).append(("%s_%d_%d" % ("sh"[not bliz], i, j), o))
        info.append([bliz, i, j, *[round(float(x), 1) for x in np.r_[P.min(0), P.max(0)]], nt])
        vel[bliz] += nt
    for i, j, bliz, P, UV, N, C, I in G.bunky():
        ven.append((i, j, bliz, P.astype(np.float32), UV.astype(np.float32), N.astype(np.float16), C.astype(np.uint8), I.astype(np.uint32)))
        cele[i, j].append((P, UV, N, C, I))
        if not bliz:
            bunka(0, i, j, P, UV, N, C, I)
    # zblízka celá stavba bez zjednodušení i s drobnostmi; hrubá úroveň téže buňky se pak nekreslí
    for (i, j), L in cele.items():
        od = np.r_[0, np.cumsum([len(q[0]) for q in L])]
        bunka(1, i, j, *(np.concatenate([q[k] for q in L]) for k in range(4)), np.concatenate([q[4] + o for q, o in zip(L, od)]))
    uloz("stavby_zdi.pkl", stavby_zaklad.ZDI)
    uloz("stavby_sit.pkl", ven)                          # pro vývoz do Unrealu
    B = defaultdict(list)
    for x, y, z, a in prazce:
        B[int(x // 128), int(z // 128)].append((x, y, z, a))
    v = 0
    for k, p in bl.items():
        v += sklad("s_%d_%d" % k, p)
    v2 = sklad("s_hrube", hr)
    json.dump(dict(bunky=info, cedule=CEDULE, odjezdy=ODJEZDY, tunely=tun, podchody=podchody), open(W + "stavby.json", "w"), ensure_ascii=False, separators=(",", ":"))
    np.asarray(prazce, np.float32).tofile(W + "prazce.bin")
    otv = STRtree([LineString(h).buffer(.18, cap_style="flat") for v in vystup("uzly/reseni.pkl")["pruchody"] for h in v["hrany"]])
    for p in vystup("plochy.pkl"):                       # domy podle zaměřeného půdorysu
        if p[0] == "dum":
            for g in shapely.get_parts(p[2]):
                for h in [g.exterior, *g.interiors]:
                    h = h.simplify(.06)
                    if len(h.coords) < 3:
                        continue
                    j = otv.query(h, predicate="intersects")   # v otvoru průchodu dům nestojí, i když z něj zbyl úzký proužek
                    h = shapely.difference(LineString(h.coords), shapely.union_all(otv.geometries[j])) if len(j) else h
                    for q in shapely.get_parts(h):
                        prekazka(shapely.get_coordinates(q), -300., 900.)
    K = np.concatenate(KOL)
    K = K[np.hypot(K[:, 2] - K[:, 0], K[:, 3] - K[:, 1]) > .02]
    K = K[np.lexsort((K[:, 1] // 16, K[:, 0] // 16))]
    np.round(K * 50).clip(-2 ** 31, 2 ** 31 - 1).astype(np.int32).T.tofile(W + "kolize.bin")
    print("překážek", len(K))
    np.round(np.concatenate(POCH) * 100).astype(np.int32).tofile(W + "pochozi.bin")
    print("stavby: buněk", len(info), "trojúhelníků daleko/blízko", vel, "bloků", len(bl), "%.1f + %.1f MB" % (v2 / 1e6, v / 1e6), "pražců", len(prazce))


def nacti_uzly():
    """Řešení víceúrovňových míst a okolí, kde si zábradlí a zdi staví samo."""
    import podchody
    with open(OUT + "uzly/reseni.pkl", "rb") as f:
        R = pickle.load(f)
    sch = [r["obrys"] for r in R["ramena"]]
    zar = [podchody.obrys(z, rozsir=.9) for p in R["podchody"] for k in p["konce"] for z in k.get("zarezy", ())]
    import stanice_tvary
    from koleje import tvary
    TV = tvary()
    sch += [TV.schody(jm)["obrys"].buffer(.3) for jm in stanice_tvary.SCHODY]      # zastávky staví stanice_foto.py
    UZ["schody"] = shapely.union_all(sch + zar)
    UZ["okoli"] = shapely.union_all([g.buffer(.42) for g in sch] + [g.buffer(.42) for g, _ in R["podesty"]] + zar)
    shapely.prepare(UZ["okoli"])
    import uzke
    UZ["zast"] = shapely.union_all([uzke.pasmo_zastavek().buffer(.6)] + [TV.nastupiste(st, k).buffer(.8) for st in stanice_tvary.ROZSAH for k in (1, -1)])
    shapely.prepare(UZ["zast"])
    return R


def mimo_zastavky(l):
    """Čára zdi nebo zábradlí bez kusů, které mají zastávky tramvaje vlastní (stanice_foto.py)."""
    if not l.intersects(UZ["zast"]):
        return [l]
    return [q for q in shapely.get_parts(shapely.difference(l, UZ["zast"])) if q.geom_type == "LineString" and q.length > .8]


def main():
    T = Trat()
    from stavby_uzly import Uzly
    uzly = Uzly(stavby_zaklad, nacti_uzly())
    A, B = T.stops, T.stopsB
    print({k: (round(v), round(B.get(k, 0))) for k, v in A.items()})
    mosty()
    estakady(T)
    # lávka přes Štěpařskou, lávka u stanice Chaplinovo náměstí, lávka přes K Barrandovu u Lidlu
    pr = np.concatenate([koleje(T), vlakove_koleje()])
    Tn = tunely(T)
    print("tunely", [(round(t[0]), round(t[1]), t[3].mean().round(1), t[4].mean().round(1)) for t in Tn])
    troleje(T, Tn)
    st = lambda n: (A[n], B[n])
    import stanice_automaty
    import stanice_foto                                  # pět barevných zastávek na Barrandově podle fotografií
    S = stanice_foto.Stanice(T)
    S.vse()
    stanice_automaty.postav(S, [st("Hlubočepy")])
    konecna(T)
    for n in ("Holyně", "Náměstí Olgy Scheinpflugové", "Hlubočepy"):
        stanice_nova(T, *st(n), n)
    for n in A:
        if n in B and n not in ("Zlíchov", "Slivenec", *stanice_foto.ROZSAH):
            nastupiste(T, A[n], 1, 5.4, 66 if A[n] > 62 else A[n], 2 if A[n] > 5 else 0)
            nastupiste(T, B[n], -1, 5.4, 66, 2 if B[n] > 5 else 0)
    schody(T)
    lavka_pylon()
    prujezd(T)
    hlukove_steny(T)
    ploty_a_zdi(T)
    brany.postav(stavby_zaklad)
    osy = uzly.vse()
    from drobne import Drobne
    from dominanty import Dominanty
    from klin import Klin
    import dopravni_hriste
    import namesti
    from kulisy_film import Kulisy
    from kominy import Kominy
    from stresni_okna import StresniOkna
    from pamatky import Pamatky
    from velke import Velke
    from vlny import Vlny
    dr = Drobne(stavby_zaklad)
    dr.vse()
    Velke(stavby_zaklad, dr).vse()
    Dominanty(stavby_zaklad).vse()
    Klin(stavby_zaklad).vse()
    Pamatky(stavby_zaklad).vse()
    dopravni_hriste.Stavby(stavby_zaklad).vse()
    namesti.Namesti(stavby_zaklad).vse()
    Kulisy(stavby_zaklad).vse()
    print("vlnité domy", Vlny(stavby_zaklad).vse())
    print("komínů", Kominy(stavby_zaklad).vse())
    print("střešních oken a polí panelů", StresniOkna(stavby_zaklad).vse())
    uloz_vse(pr, [tunel_osa(T, *t) for t in Tn], osy)


if __name__ == "__main__":
    sys.exit(main())
