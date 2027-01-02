"""Automaty na jízdenky na zastávkách tramvaje: skříň z nerezu v řadě laviček, zády k přístřešku, čelem ke kolejím (fotka zastávky Geologická).

Mapa má body automatů často u hrany nástupiště nebo až za zdí; bere se z ní jen strana a staničení, příčnou polohu určuje přístřešek.
"""
import numpy as np

import mobiliar
from stanice_foto import OBLOUKY
from stanice_list import LISTY
from stanice_tvary import ROZSAH, SB, VYSKA, zadni_oblouk
from stanice_zebra import ZEBRA, lavicky, otvory
from stavby_zaklad import G, prekazka, zblizka


def mista(V, T):
    """[(zastávka, strana, staničení)] automatů dopravního podniku z mapy."""
    o = []
    for x, n, t in mobiliar.geo.osm()[0].values():
        if not t or t.get("vending") != "public_transport_tickets":
            continue
        s = float(V.st(np.array([x]), np.array([-n]))[0])
        p = T.bod(np.array([s]), np.zeros(1))[0]
        if np.hypot(p[0] - x, p[2] + n) > 22:
            continue
        e = float((np.array([x, -n]) - p[[0, 2]]) @ [np.interp(s, T.s, T.n[:, 0]), np.interp(s, T.s, T.n[:, 1])])
        for st, (a, b) in ROZSAH.items():
            if a - 8 < s < b + 8:
                o.append((st, 1 if e > float(V.eb(np.array([s]))[0]) / 2 else -1, s))
    return o


def volno(a, b, lav, s, l=1.35, w=.40, otv=()):
    """Nejbližší staničení k s, kde se vejde skříň mezi lavičky, průchody ke schodům a kraje přístřešku."""
    K = np.arange(a + .9, b - .9, .1)
    K = K[[all(abs(k - v) > l + w + .12 for v in lav) and all(k < u - w - .3 or k > v + w + .3 for u, v in otv) for k in K]]
    return float(K[np.argmin(np.abs(K - s))])


def poloha(st, strana, s):
    """(staničení, e středu skříně) u zadní strany přístřešku."""
    sm = -1. if strana > 0 else 1.                       # směr od zadní stěny ke kolejím
    if st in ZEBRA:
        a, b, zad, _ = min((z[1:] for z in ZEBRA[st] if z[0] == strana), key=lambda z: max(z[0] - s, s - z[1], 0))
        o = otvory(st, strana, a, b)
        return volno(a, b, lavicky(a, b, o), s, otv=o), zad + sm * .54
    if st in LISTY:
        u = volno(-7.5, 7.5, (-5.2, 5.2), s - LISTY[st]["s"])
        return LISTY[st]["s"] + u, float(zadni_oblouk(st, strana, u)) + sm * .66
    a, b = OBLOUKY[SB][0][0], OBLOUKY[SB][0][-1]
    return (volno(a, b, np.arange(a + 6, b - 4, 11.6), s), 5.98) if strana > 0 else (volno(1544.6, 1553.4, (1549.,), s), -9.02)


def skrin(S, s, e, sm, h=VYSKA):
    """Skříň automatu ve výšce h nad kolejí; sm = směr k trati."""
    t, p = S.smer(s)[[0, 2]], S.T.bod(s, e, h)
    G.b((168, 171, 170), "kov").kvadr(p, t, .80, 1.94, .58)
    with zblizka():
        for y in (.06, 1.62):                            # žebrování
            for k in range(5):
                G.b((132, 136, 135), "kov").kvadr(p + [0, y + k * .06, 0], t, .815, .022, .595)
        # čelo: posun od středu, výška, šířka, výška, barva, materiál, o kolik vystupuje
        for a, y, w, v, barva, druh, o in ((0, 1.49, .70, .10, (224, 166, 42), "kov", .006), (0, .80, .62, .66, (36, 41, 44), "kov", .006), (-.10, 1.20, .30, .20, (120, 158, 176), "sklo", .012),
                                           (.19, 1.21, .14, .18, (206, 209, 208), "kov", .012), (.19, 1.10, .10, .05, (206, 209, 208), "kov", .016), (0, .50, .36, .16, (20, 23, 26), "kov", .008)):
            G.b(barva, druh).kvadr(S.T.bod(s + a, e + sm * (.29 + o / 2), h + y), t, w, v, o)
    n = np.array([-t[1], t[0]])
    c = p[[0, 2]] + np.array([[1, 1], [1, -1], [-1, -1], [-1, 1], [1, 1]]) @ np.array([t * .42, n * .31])
    prekazka(c, np.full(5, p[1] - .5), np.full(5, p[1] + 1.95))


def postav(S, nove=()):
    """Automaty z mapy na pěti barevných zastávkách a po jednom do přístřešků nových zastávek [(staničení tam, staničení zpět)] (stavby_stanice.stanice_nova)."""
    M = mista(S.V, S.T)
    for st, strana, s in M:
        v, e = poloha(st, strana, s)
        skrin(S, v, e, -1. if strana > 0 else 1.)
    for sa, sb in nove:
        skrin(S, sa - 20 + 3.3, 4.05, -1., .3)
        skrin(S, sb + 20 - 3.3, float(np.interp(sb + 20, S.T.s, S.T.eb)) - 4.05, 1., .3)
    print("automatů na jízdenky u tramvaje", len(M) + 2 * len(nove))
