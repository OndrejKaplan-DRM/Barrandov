"""Průčelí odečtená okem ze zvětšených snímků stěn (metrová mřížka, 2026-12-23): školy, obchody a stejné viladomy, jejichž okna
automatické čtení nenašlo, protože nemají pravidelná patra nebo je stěna z velké části zakrytá.

Klíč je (dům, číslo stěny ve fas/<dům>.pkl), u předsazených průčelí z pasy.py (dům, "pás", přibližná šířka). Okna (x od, x do, y horní hrany, y dolní hrany) v metrech od levého horního rohu stěny při pohledu zvenku,
lodžie (x od, x do, první a poslední patro). Patra se počítají od nuly shora; yp je podlaha prvního z nich, P výška patra.
V jednom místě podél stěny smí být v jednom dílu jen jedno okno nebo lodžie; "rezy" jsou výšky, kde se stěna dělí na díly.
Barvy jsou obdélníky (x od, x do, y od, y do, barva) přes sebe, "hlavni" = barva domu.
"""


def viladum_konec(vlevo, obchod=False, W=10.5):
    """Užší čelo viladomu: světlá omítka, řada oken a vedle ní (vlevo, nebo vpravo) lodžie ve čtyřech patrech; u ulice cihlový parter."""
    okna = [(1.9, 3.6, .6, 2.), (6.7, 8.1, .6, 2.), (2., 3.3, 3.6, 5.), (5., 7.6, 3.55, 5.)] + [(1.8, 4., y, y + 1.4) for y in (6.55, 9.53, 12.51, 15.4)]
    okna += [(1.7, 4.2, 19.3, 22.6), (5.2, 7.6, 19.3, 22.6)] if obchod else []
    lod = (4.9, 10.2)
    if vlevo:
        okna, lod = [(W - b, W - a, y0, y1) for a, b, y0, y1 in okna], (W - lod[1], W - lod[0])
    return dict(P=2.98, yp=2.9, rezy=(5.9, 17.9) if obchod else (5.9,), barvy=[(0, 99, -9, 99, KREMOVA)] + ([(0, 99, 17.9, 99, (.42, .15, .08))] if obchod else []), okna=okna, lod=[(*lod, 2, 5)])


BILA, KREMOVA, PISKOVA = (.70, .70, .68), (.66, .62, .50), (.64, .46, .27)       # lineární RGB, odstíny z odstíněných snímků
SEDA, ZLUTA = (.42, .44, .42), (.72, .50, .14)


def rada(X, Y, sirka, vyska):
    """Stejná okna v mřížce: levé kraje × horní hrany."""
    return [(x, x + sirka, y, y + vyska) for y in Y for x in X]


def pas(x0, x1, n, Y, vyska):
    """Okenní pás rozdělený na n křídel."""
    s = (x1 - x0) / n
    return [(x0 + i * s + .04, x0 + (i + 1) * s - .04, y, y + vyska) for y in Y for i in range(n)]


def viladum(vlevo, vpravo, l0, l1, p0, p1, zaskleni=None):
    """Boční průčelí čtyř stejných viladomů: krajní okna, dvě řady hlubokých lodžií, některá v prvním patře zasklená, ustoupené patro nahoře."""
    Y, nahore = (3.45, 6.42, 9.39, 12.36), ((vlevo + .1, vlevo + 1.7), (l0 + 1.2, l1 - .5), (p0 + .4, p1 - .6), (vpravo - .3, vpravo + 1.3))
    return dict(P=2.97, yp=2.65, rezy=(2.65, 5.6), barvy=[(0, 99, -9, 2.4, KREMOVA), (0, 99, 2.4, 99, PISKOVA)],
                okna=[(x, x + 1.45, y, y + 1.3) for x in (vlevo, vpravo) for y in Y] + [(a, b, .45, 1.95) for a, b in nahore]
                + ([(l0 + .3, l1 - .3, 3.3, 4.9)] if zaskleni == 0 else [(p0 + .3, p1 - .3, 3.3, 4.9)] if zaskleni == 1 else []),
                lod=[(l0, l1, 2 if zaskleni == 0 else 1, 4), (p0, p1, 2 if zaskleni == 1 else 1, 4)])


def viladum_nizsi(vlevo, vpravo, l0, l1, p0, p1):
    """Nižší křídlo viladomu: totéž bez ustoupeného patra, nahoře místo lodžií terasy s francouzskými okny."""
    return dict(P=2.96, yp=2.95, rezy=(2.95,), barvy=[(0, 99, -9, 99, PISKOVA)], lod=[(l0, l1, 1, 3), (p0, p1, 1, 3)],
                okna=[(x, x + 1.35, y, y + 1.35) for x in (vlevo, vpravo) for y in (.7, 3.65, 6.6, 9.55)] + [(l0 + .8, l1 - .2, .55, 2.6), (p0 + .3, p1 - .7, .55, 2.6)])


# čela viladomů nad předsazenými lodžiemi: jedno, nebo dvě ustoupená patra
CELO1 = dict(P=3., yp=2.7, rezy=(2.9,), barvy=[(0, 99, -9, 99, KREMOVA)], okna=[(.8, 2.1, .6, 1.9), (4.1, 4.8, .6, 1.), (6.2, 8.1, .4, 1.9), (10.3, 12., .6, 1.9), (12.2, 13.2, .6, 1.9)])
CELO2 = dict(P=3., yp=2.7, rezy=(2.7, 5.9), barvy=[(0, 99, -9, 99, KREMOVA)],
             okna=[(.1, .9, .5, 1.9), (2.2, 4.2, .5, 1.9), (5.8, 6.3, .5, 1.7), (7.5, 8.1, .7, 1.2), (10.2, 12., .5, 1.9), (12.9, 13.6, .5, 1.9),
                   (.1, .9, 3.6, 5.), (2.2, 3.4, 3.6, 5.6), (4.6, 6.2, 3.6, 5.), (8.4, 9.1, 3.6, 5.7), (9.3, 11.2, 3.6, 5.), (12.9, 13.6, 3.6, 5.)])

RUCNI = {
    # základní škola a okolí Chaplinova náměstí: pásová okna, nad nimi vyvýšené světlíky tříd, okénka suterénu
    (171760, 3): dict(P=4.4, yp=4.9, rezy=(9.3,), barvy="hlavni", okna=pas(1., 11.8, 5, (2.25, 6.65), 1.7) + pas(12., 24.8, 6, (2.2, 6.6), .75) + pas(25., 29.8, 2, (2.25, 6.65), 1.7) + pas(4., 11.8, 4, (10.85,), .7)),
    (173022, 7): dict(P=4., yp=4.1, rezy=(4.2,), barvy=[(0, 99, -9, 99, SEDA)], okna=rada((3.8, 6.8, 9.8, 12.8), (1.,), 2.2, 3.) + rada((3.8, 6.8, 9.8, 12.8), (4.7,), 2.2, 1.7)),
    (173022, 11): dict(P=4.25, yp=4.2, barvy=[(0, 99, -9, 99, ZLUTA)], okna=rada((.6, 3.5, 6.4, 9.35, 12.3), (1.1, 5.35), 2.1, 2.5)),
    (173022, 17): dict(P=4.25, yp=4.3, barvy=[(0, 99, -9, 99, ZLUTA)], okna=pas(1.2, 15.9, 7, (1.1, 5.35), 2.9)),
    (173164, 5): dict(P=3.3, yp=3.2, rezy=(6.5,), okna=[(a, b, y, y + 1.2) for y in (1.1, 4.4) for a, b in ((.2, 2.), (2.1, 2.7), (3., 5.5), (6.2, 8.5), (8.6, 9.2), (9.6, 10.4), (10.5, 12.6), (13.3, 14.9), (15., 15.9), (16.1, 16.9), (17., 18.6))]
                      + pas(.3, 5.5, 3, (6.95,), 1.8) + pas(13., 18.6, 3, (6.95,), 1.8) + pas(6.3, 12., 3, (7.1,), 2.65)),
    (174377, 9): dict(P=3.6, yp=4.25, barvy=[(0, 99, -9, 99, (.55, .36, .25))] + [(x, x + 1.2, -9, 99, (.20, .23, .20)) for x in (2., 5., 8., 10.9, 13.9)], okna=rada((2., 5., 8., 10.95, 13.95), (1.9, 5.5), 1.15, 1.45)),
    # ateliéry: pruhy matného skla v dlaždicové stěně a vrata
    (173869, 2): dict(P=9.4, yp=9.3, barvy="hlavni", okna=pas(.8, 5.1, 2, (7.5,), 1.4) + pas(12.4, 17.2, 2, (7.5,), 1.4) + pas(24.4, 29.1, 2, (7.5,), 1.4)),
    (173869, 9): dict(P=8.8, yp=8.6, barvy="hlavni", okna=pas(1.8, 6.5, 2, (5.9,), 1.35) + pas(7.8, 12.4, 2, (5.9,), 1.35)),
    # viladomy: boční průčelí
    (170498, 1): viladum(.3, 12.5, 3.2, 7.5, 8., 12., 1), (170498, 3): viladum(.3, 12.4, 3.1, 7.2, 7.9, 11.9), (170498, 4): viladum(1.1, 13., 2.9, 6.9, 7.4, 11.6, 0),
    (170498, 5): viladum(1.1, 13.1, 2.9, 7.1, 7.8, 11.9), (170499, 1): viladum(.3, 12.5, 3.2, 7.5, 8., 12., 1), (170499, 2): viladum(1.3, 13.2, 3.1, 7.3, 7.8, 12., 0),
    (170499, 3): viladum(1.3, 13.2, 3.1, 7.2, 7.8, 12., 0), (170499, 4): viladum(.2, 12.2, 3., 7.3, 7.6, 11.8, 1), (170500, 2): viladum(.3, 12.4, 3., 7.2, 7.6, 11.9),
    (170500, 3): viladum(1.3, 13.2, 3.2, 7.2, 7.5, 11.7, 0), (170500, 5): viladum(1.1, 13.2, 3.1, 7.3, 7.9, 12.), (170500, 6): viladum(.1, 12., 2.7, 6.9, 7.4, 11.6, 1),
    (170506, 1): viladum(1.2, 13.2, 3., 7.1, 7.8, 11.7), (170506, 2): viladum(.3, 12.3, 2.9, 7.3, 8., 12., 1), (170506, 6): viladum(.3, 12.2, 3.1, 7.3, 7.8, 11.8),
    (170506, 7): viladum(1.1, 13., 2.9, 7.1, 7.4, 11.6, 0),
    (170498, 10): viladum_nizsi(1.1, 12.2, 2.9, 7.2, 7.4, 11.6), (170498, 11): viladum_nizsi(1.3, 12.4, 3.1, 7.2, 8., 11.8), (170499, 8): viladum_nizsi(.9, 12.1, 2.8, 7.1, 7.5, 11.6),
    (170499, 9): viladum_nizsi(1.3, 12.4, 3.2, 7.1, 7.3, 11.8), (170500, 10): viladum_nizsi(.8, 12.1, 2.9, 7., 7.7, 11.4), (170500, 11): viladum_nizsi(1.2, 12.3, 3.2, 7., 7.3, 11.6),
    (170506, 8): viladum_nizsi(1.3, 12.5, 3.1, 7.3, 8., 11.8), (170506, 11): viladum_nizsi(1.2, 12.3, 3.1, 7.1, 7.7, 11.7),
    **{(d, i): viladum_konec(False, (d, i) == (170499, 6)) for d, i in ((170498, 6), (170498, 8), (170499, 6), (170499, 10), (170500, 4), (170500, 9), (170506, 5), (170506, 10))},
    **{(d, i): viladum_konec(True, (d, i) == (170506, 4)) for d, i in ((170498, 7), (170498, 9), (170499, 7), (170499, 11), (170500, 7), (170500, 8), (170506, 4), (170506, 9))},
    (170498, 0): CELO1, (170500, 0): CELO1, (170499, 0): CELO2, (170506, 0): CELO2, (170498, 2): CELO2, (170499, 5): CELO2, (170500, 1): CELO2, (170506, 3): CELO2,
    # Tilleho náměstí, hlavní průčelí: lodžie ve čtyřech polích, červená a bílá část s okny, v parteru výkladce a průchod
    (170483, "pás", 37): dict(P=3., yp=4.7, rezy=(4.7, 19.95), barvy=[(0, 99, -9, 19.95, BILA), (11.9, 18.4, -9, 19.95, (.66, .13, .06)), (0, 99, 19.95, 99, (.12, .11, .11)), (17.8, 30.5, 19.95, 99, (.45, .36, .24)), (35.6, 99, 19.95, 99, (.45, .36, .24))],
                              okna=rada((12.9, 15.9, 30.7, 34.), (2.25, 5.25, 8.25, 11.25, 14.25, 17.25), 1.6, 1.5)
                              + [(1.6, 4.4, 2.25, 3.8), (6.9, 9.6, 2.25, 3.8), (10., 11.1, 2.25, 3.8), (19.4, 21.3, 2.25, 3.8), (21.8, 23.5, 2.25, 3.8), (25., 26.8, 2.25, 3.8), (27.7, 29.4, 2.25, 3.8)]
                              + pas(2., 11.6, 4, (20.9,), 2.9) + pas(12.6, 17.4, 2, (20.6,), 3.) + [(18.7, 20.5, 20.4, 23.6)] + pas(26.9, 29.4, 1, (20.4,), 3.2) + pas(30.6, 35.6, 2, (20.6,), 3.),
                              lod=[(1., 5.95, 1, 5), (6.55, 11.7, 1, 5), (18.7, 23.95, 1, 5), (24.4, 29.7, 1, 5)]),
    # průčelí se samoobsluhou v parteru: lodžie po stranách, uprostřed okna v oranžových polích, prosklené přízemí přes dvě podlaží
    (170325, "pás", 34): dict(P=3., yp=3.7, rezy=(3.7, 9.7, 13.65), barvy=[(0, 99, -9, 13.65, BILA)] + [(a, b, y, y + 2., (.80, .36, .10)) for y in (.7, 3.8, 6.8) for a, b in ((10.1, 11.4), (13.1, 14.4), (16., 17.3), (19., 20.3))]
                              + [(13.5, 25.9, 9.7, 13.65, (.13, .15, .16)), (0, 26., 13.65, 14.8, (.78, .52, .12)), (0, 99, 14.8, 99, (.10, .11, .12))]
                              + [(a, b, 9.7 if a > 13 else 13.65, 99, (.26, .13, .09)) for a, b in ((1.5, 2.1), (7.4, 8.1), (13.4, 14.1), (19.4, 20.1), (25.3, 27.2))], okna=[(a, b, y, y + 1.6) for y in (1.2, 4.2, 7.2) for a, b in ((8.5, 10.), (11.5, 13.), (14.45, 15.95), (17.4, 18.9), (20.4, 21.9))]
                              + [(22.4, 24.1, 1.2, 2.8), (8.45, 10., 10.2, 11.8), (11.45, 13., 10.2, 11.8), (2.6, 4.2, 1.2, 2.8), (5.1, 6.7, 1.2, 2.8), (28., 29.6, 1.2, 2.8), (29.9, 31.7, 1.2, 2.8)]
                              + pas(14.1, 19.2, 3, (10.2,), 2.45) + pas(20.1, 25.3, 3, (10.2,), 2.45) + pas(2.1, 7.2, 3, (15.75,), 2.6) + pas(8.1, 13.3, 3, (15.75,), 2.6) + pas(14.1, 19.2, 3, (15.75,), 2.6) + pas(20.1, 25.3, 3, (15.75,), 2.6),
                              lod=[(.1, 1.45, 1, 3), (2.05, 7., 1, 3), (22.3, 24.2, 1, 2), (26.3, 33.6, 1, 3)]),
}


# Jen barvy (okna přečtená ze snímku platí): stín přes stěnu nebo stěna celá ve stínu dala jinou omítku, než jakou dům má.
CERVENA = (.63, .13, .07)
VEZ = [(0, 99, -9, 24.9, CERVENA), (0, 99, 24.9, 99, (.17, .08, .07)), (8.9, 99, 25.1, 26.9, (.62, .52, .40))]
BARVY = {(170483, 1): VEZ, (170483, 2): VEZ, (170483, 9): [(0, 99, -9, 99, CERVENA)], (170483, 15): [(0, 99, -9, 18.5, CERVENA), (0, 99, 18.5, 99, (.17, .08, .07))]}
PASY_BARVY = {(170483, -625, 262): CERVENA, (170483, -631, 247): CERVENA, (170483, -578, 287): BILA, (170483, -592, 283): BILA}      # předsazená průčelí podle středu
VILADOMY, USTOUPENE = (170498, 170499, 170500, 170506), 40.9      # čtyři stejné domy: písková omítka, nad touto výškou světlé ustoupené patro
