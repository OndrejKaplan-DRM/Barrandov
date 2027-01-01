"""Průčelí odečtená okem ze zvětšených snímků stěn (metrová mřížka, 2026-12-23): školy, obchody a stejné viladomy, jejichž okna
automatické čtení nenašlo, protože nemají pravidelná patra nebo je stěna z velké části zakrytá.

Klíč je (dům, číslo stěny ve fas/<dům>.pkl), u předsazených průčelí z pasy.py (dům, "pás", přibližná šířka). Okna (x od, x do, y horní hrany, y dolní hrany) v metrech od levého horního rohu stěny při pohledu zvenku,
lodžie (x od, x do, první a poslední patro). Patra se počítají od nuly shora; yp je podlaha prvního z nich, P výška patra.
V jednom místě podél stěny smí být v jednom dílu jen jedno okno nebo lodžie; "rezy" jsou výšky, kde se stěna dělí na díly.
Barvy jsou obdélníky (x od, x do, y od, y do, barva) přes sebe, "hlavni" = barva domu.
"""

import numpy as np

import kaskady
import pruceli_dalsi
import vlny
from pruceli import barva_steny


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

KREM_Z, MODRA = (.70, .66, .52), (.26, .40, .62)


def KROKY_M(sloupce):
    """Modrý dům, jehož krémový vršek sahá v každém sloupci jinak hluboko: ((x od, x do, y konce krémové), …)."""
    return [(0, 99, -9, 99, MODRA), (0, 99, -9, 2.6, KREM_Z)] + [(a, b, -9, y, KREM_Z) for a, b, y in sloupce]


def kaskada(yp, okna, nahore, balkony, pole, W, pater, schody=()):
    """Nové domy Kaskády Barrandov: bílé boky s balkony, uprostřed barevné pole, v něm bílé okenní pásy a barevné parapety.
    pole = (x od, x do, barva), schody = (levá okna, pravá okna, barva pruhu od–do) malá okna schodiště na podestách."""
    P, Y = 3., [yp - 2.3 + 3. * k for k in range(pater)]
    o = [(a, b, y, y + 1.4) for a, b in okna for y in Y] + [(a, b, Y[0], Y[0] + 1.4) for a, b in nahore]
    B = [(0, 99, -9, 99, BILA), (pole[0], pole[1], -9, 99, pole[2])] + [(pole[0] + .5, pole[1] - .4, y - .3, y + 1.6, BILA) for y in Y]
    if schody:
        (l, lp), (r, rp), (x0, x1, c) = schody
        B.append((x0, x1, -9, 99, c))
        o += [(l, l + .85, lp + 3. * k, lp + .8 + 3. * k) for k in range(pater)] + [(r, r + .85, rp + 3. * k, rp + .8 + 3. * k) for k in range(pater)]
    return dict(P=P, yp=yp, rezy=(yp,), barvy=B, okna=o, lod=[(a, b, 1, pater - 1, c) for a, b, c in balkony])


KREM_K, ORANZ_K = (.66, .60, .50), (.55, .23, .07)
CIHLA, BEZ, SEDY, BETON, ZLUTA_R = (.36, .10, .08), (.66, .50, .34), (.33, .35, .37), (.42, .43, .45), (.74, .52, .13)
RUCNI = {
    (332778, 0): kaskada(3.7, ((9.55, 11.), (12.9, 14.3), (18.2, 19.6), (21.25, 22.6), (26.6, 28.), (32.6, 33.9)), ((7.1, 8.6), (15.3, 17.6), (23.1, 25.4), (30., 31.4)),
                         ((6.1, 9.3, BILA), (14.9, 18.1, KREM_K), (22.7, 26., BILA), (29., 32.3, KREM_K)), (12.2, 28.6, (.33, .09, .05)), 34.3, 8, ((.6, 3.), (4.7, 1.5), (0, 6., (.66, .55, .38)))),
    (332778, 1): kaskada(3.65, ((3.9, 5.1), (7.1, 8.6), (9.85, 11.3), (18.05, 19.45), (20.4, 21.9)), ((1.2, 2.7), (12.2, 14.4), (15.1, 17.3), (24.9, 27.4)),
                         ((.2, 3.5, ORANZ_K), (11.7, 14.7, BILA), (14.8, 17.8, BILA), (23.6, 28.4, ORANZ_K)), (6.5, 23., ORANZ_K), 29.3, 8),
    (332777, 1): kaskada(3.65, ((.6, 1.95), (6.4, 7.9), (9.3, 10.7), (17.3, 18.7), (20.1, 21.6), (23.4, 24.7)), ((3., 4.4), (11.8, 13.6), (14.4, 16.2), (25.9, 27.4)),
                         ((2.1, 5.4, KREM_K), (10.8, 13.9, BILA), (14., 17.1, BILA), (25.2, 28.3, KREM_K)), (5.7, 22.2, (.36, .33, .30)), 34.3, 8, ((28.7, 1.6), (32.7, 3.1), (28.3, 34.3, (.62, .55, .44)))),
    (332777, 2): kaskada(4.05, ((7.2, 9.2), (9.9, 11.3), (18.1, 19.5), (20.9, 22.4), (24.3, 25.5)), ((1.2, 2.7), (3.4, 4.7), (12.2, 14.4), (15.1, 17.3)),
                         ((.7, 5.6, KREM_K), (11.7, 14.7, BILA), (14.8, 17.8, BILA), (25.9, 29., KREM_K)), (6.5, 22.9, (.33, .24, .20)), 29.3, 6),
    (332732, 0): dict(P=3., yp=3.75, rezy=(3.75, 18.9), barvy=[(0, 99, -9, 18.9, BILA), (0, 99, 18.9, 99, (.16, .16, .17))],
                      okna=[(a, b, y, y + 1.45) for a, b in ((3.3, 5.2), (9.7, 10.9), (19.6, 21.3), (22.7, 24.1)) for y in (1.4, 4.4, 7.4, 10.4, 13.4, 16.4)]
                      + [(a, b, 1.4, 2.85) for a, b in ((.4, 2.3), (6.2, 7.6), (11.4, 12.4), (13.2, 14.9), (16.1, 18.6), (25.6, 27.3))],
                      lod=[(a, b, 1, 5, (.20, .22, .25)) for a, b in ((.1, 2.8), (5.5, 9.2), (11., 14.3), (15.5, 19.2), (24.6, 27.9))]),
    (332729, 0): dict(P=3., yp=3.8, rezy=(3.8, 18.8), barvy=[(0, 99, -9, 18.8, BILA), (0, 99, 18.8, 99, (.14, .15, .17)), (9.6, 13.7, 19.4, 99, ORANZ_K)],
                      okna=[(8.3, 9.7, y, y + 1.45) for y in (4.45, 7.45, 10.45, 13.45)] + [(10.6, 11.4, y, y + 1.3) for y in (3.6, 6.6, 9.6, 12.6, 15.6)]
                      + [(a, b, 1.4, 2.9) for a, b in ((.6, 2.6), (3.2, 4.8), (7.1, 9.2), (13.4, 14.8), (15., 16.2))] + pas(9.9, 13.5, 2, (20.2,), 2.),
                      lod=[(a, b, 1, 5, (.20, .22, .25)) for a, b in ((.2, 3.9), (4.1, 7.9), (13.1, 16.4))]),
    # terasový dům: průběžné terasy s bílým zábradlím, prosklený parter
    (332675, 0): dict(P=3.05, yp=3.35, rezy=(12.7,), barvy=[(0, 99, -9, 12.7, BILA), (0, 99, 12.7, 99, (.12, .13, .15))],
                      okna=[(a, b, y, y + 1.6) for y in (.85, 3.9, 6.95, 10.) for a, b in ((.4, 2.1), (2.2, 3.9), (4.7, 6.1), (8.1, 9.5), (9.9, 11.2), (12.1, 13.7), (15.2, 16.6), (17.5, 18.8), (19.8, 20.9), (22.4, 24.), (25.2, 26.3), (27.2, 29.2), (31.2, 32.5))]
                      + [(34.2, 35.7, 10., 11.6), (36.7, 38.2, 10., 11.6)] + pas(.5, 14.5, 6, (13.05,), 1.5) + pas(29.8, 39.6, 4, (13.05,), 2.5)),
    # poliklinika: okenní pásy, tmavý pás žaluzií techniky a prosklený vstup
    (173164, 0): dict(P=3.25, yp=7.9, rezy=(10.9,), barvy=[(0, 99, -9, 99, BILA), (17.8, 99, 2.6, 4.3, (.12, .13, .14))],
                      okna=pas(9.8, 16.2, 3, (5.7, 8.95, 12.15, 15.45), 1.3) + pas(23., 28.3, 2, (5.7, 8.95), 1.3) + pas(29., 35.5, 3, (5.7, 8.95), 1.3) + pas(36.2, 41.4, 2, (5.7, 8.95), 1.3)
                      + pas(43., 47.2, 2, (5.7, 8.95, 12.15, 15.45), 1.3) + pas(48.2, 54.7, 3, (5.7, 8.95, 12.15, 15.45), 1.3) + pas(17.8, 22., 2, (8.95, 15.45), 1.3) + pas(22.8, 41.8, 9, (11.5,), 2.8)),
    # výrobní a kancelářský areál u K Barrandovu: světlíky pod střechou haly; věž s proskleným schodištěm a okenní pásy
    (172402, 0): dict(P=7., yp=2.1, barvy=[(0, 99, -9, 99, BILA)], okna=[(a, b, .06, 1.2) for a, b in ((.3, 1.1), (2.7, 3.5), (4.5, 5.3), (6.1, 6.9), (51.5, 52.4), (53.4, 54.2), (55.1, 55.9), (57., 57.8))]
                      + [(7.9 + 2.56 * i, 9.8 + 2.56 * i, .06, 1.2) for i in range(17)]),
    (172402, 48): dict(P=3.45, yp=3.5, rezy=(6.98, 24.25), barvy=[(0, 99, -9, 99, BILA), (0, 4., 23.2, 99, (.10, .11, .13))],
                       okna=[(.35, 3.15, 5.9, 6.9)] + [(.35, 3.15, 7.05 + 3.45 * i, 10.35 + 3.45 * i) for i in range(5)]
                       + [(a, b, y, y + 1.5) for y in (14.9, 18.35, 21.8) for a, b in ((4.2, 6.), (6.5, 8.2), (8.9, 10.6), (11.35, 13.1), (13.75, 15.5), (16.25, 18.), (18.65, 20.4), (21., 22.7), (23.1, 24.))]
                       + [(4.4 + 2.42 * i, 5.6 + 2.42 * i, 25.3, 26.1) for i in range(6)]),
    # dlouhé pavilony: dvojice oken a světlé vložky mezi nimi
    (166921, 0): dict(P=3.58, yp=3.35, barvy=[(0, 99, -9, 99, (.42, .44, .42))] + [(.6, 72.4, y, y + 1.9, (.62, .68, .70)) for y in (.8, 4.4, 8.)],
                      okna=[(1.1 + 3.58 * i, 3.7 + 3.58 * i, y, y + 1.5) for y in (.95, 4.55, 8.1) for i in range(20)]),
    (173692, 0): dict(P=4., yp=2.9, barvy=[(0, 99, -9, 99, BILA)], okna=pas(2.6, 43.2, 17, (1., 5.), 1.)),
    (173692, 9): dict(P=4., yp=2.9, barvy=[(0, 99, -9, 99, BILA)], okna=pas(2.6, 43.2, 17, (1., 5.), 1.)),
    # dlouhý bílý dům s barevnými boxy kolem okenních pásů
    (169856, 0): dict(P=3., yp=3.4, rezy=(12.55,), barvy=[(0, 99, -9, 99, BILA)] + [(a, b, y, y + 3.8, c) for a, b, y, c in (
                          (5., 11.7, 2.8, CIHLA), (5., 11.7, 8.6, BEZ), (16.2, 24.4, 5.7, SEDY), (28.4, 36.4, 2.8, BEZ), (36.2, 44.5, 8.6, CIHLA), (48.3, 56.6, 5.7, BEZ), (60.9, 67.8, 2.8, CIHLA), (60.9, 67.8, 8.6, SEDY))],
                      okna=[o for a, b, n in ((2.8, 11.2, 6), (12.5, 15.4, 2), (17.3, 24.6, 5), (28.9, 35.8, 5), (37., 44.3, 5), (48.8, 56., 5), (57.3, 60.2, 2), (61.5, 69.4, 5), (70., 71.9, 1)) for o in pas(a, b, n, (1., 4., 7., 10.), 1.)]
                      + pas(3., 66., 24, (12.8,), .6), lod=[(0, 1.8, 0, 3), (27.3, 28.6, 0, 3), (45., 46.3, 0, 3), (72.2, 73.9, 0, 3)]),
    # kancelářský dům: okenní pásy a prosklené schodiště
    (169644, 1): dict(P=3.58, yp=3.35, barvy=[(0, 99, -9, 99, BILA)], okna=pas(.6, 6.1, 4, [.9 + 3.58 * k for k in range(7)], 1.5) + pas(12.6, 36.2, 16, [.9 + 3.58 * k for k in range(6)], 1.5)
                      + pas(8., 10.7, 2, [.95 + 3.58 * k for k in range(5)], 3.)),
    # závěsová fasáda: tmavé sklo a parapety mezi světlými sloupky
    (163922, 0): dict(P=2.53, yp=2.6, barvy=[(0, 99, -9, 99, (.11, .13, .20))] + [(x, x + .6, -9, 99, (.62, .56, .52)) for x in (6.8, 11.8, 18.9, 25.2, 30.1, 37.3)],
                      okna=[o for a, b, n in ((.2, 6.7, 4), (7.5, 11.7, 3), (12.5, 18.8, 4), (19.6, 25.1, 4), (25.9, 30., 3), (30.8, 37.2, 4), (38., 43.8, 4)) for o in pas(a, b, n, [.3 + 2.53 * k for k in range(6)], 1.55)]),
    # Kaskády, zadní průčelí: červený dům se světlým středem, oranžový se středem z balkonů
    (332778, 3): dict(P=2.95, yp=4., rezy=(3.9, 16.6), barvy=[(0, 99, -9, 16.6, (.30, .09, .06)), (6.8, 12.4, 1.6, 16., KREM_K), (0, 99, 16.6, 99, (.30, .30, .28))],
                      okna=rada((7.3, 10.6), (1.9, 4.85, 7.8, 10.75, 13.7), 1.35, 1.25) + rada((4.7, 13.8), (2., 4.95, 7.9, 10.85, 13.8), .7, .7) + rada((1.2, 16.1), (1.9,), 1.4, 1.25),
                      lod=[(.1, 3.5, 1, 4, BILA), (15.8, 19., 1, 4, BILA)]),
    (332778, 4): dict(P=2.95, yp=3.9, barvy=[(0, 99, -9, 99, (.55, .19, .08)), (5.6, 12.7, -9, 99, BILA)],
                      okna=rada((1.6, 15.3), [1.6 + 2.95 * k for k in range(5)], 1.4, 1.3) + rada((4.2, 13.2), [1.7 + 2.95 * k for k in range(5)], .7, .7), lod=[(6.2, 12.2, 0, 4, BILA)]),
    # škola: velká okna v řadách, žluté rámy kolem skupin
    (173022, 1): dict(P=3.6, yp=4.1, rezy=(14.6,), barvy=[(0, 99, -9, 99, BETON)] + [(a, b, y, y + 2.2, ZLUTA_R) for a, b, y in (
                          (1., 15.6, .9), (18.7, 27.9, .9), (30.8, 39.8, .9), (4.2, 18.4, 4.5), (25.2, 42.6, 4.5), (1., 6.5, 8.1), (10., 25., 8.1), (28., 42.6, 8.1), (1., 12.5, 11.7), (16., 33.6, 11.7), (1., 3.8, 15.3), (31., 39., 15.3))],
                      okna=[(1.25 + 3.02 * i, 3.45 + 3.02 * i, y, y + 2.2) for y in (.9, 4.5, 8.1, 11.7, 15.3) for i in range(14)]),
    (173022, 0): dict(P=3.6, yp=4., rezy=(14.4,), barvy=[(0, 99, -9, 99, BETON)] + [(a, b, y, y + 2.2, ZLUTA_R) for a, b, y in (
                          (8.6, 14.4, .9), (17.6, 23.4, .9), (26.6, 32.3, .9), (.8, 2.4, 4.5), (5.4, 8.4, 4.5), (11.6, 20.4, 4.5), (23.6, 32.3, 4.5), (43.2, 46., 4.5), (2.6, 5.4, 8.1), (8.6, 14.4, 8.1), (17.6, 23.4, 8.1), (26.6, 35.3, 8.1), (43.2, 46., 8.1), (11.6, 14.4, 11.7), (20.6, 26.4, 11.7))],
                      okna=[(x, x + .85, y, y + 2.1) for y in (.9, 4.5, 8.1, 11.7) for x in (1.2, 2.8, 4.4, 5.9, 7.4)] + [(8.9 + 3. * i, 11.1 + 3. * i, y, y + 2.1) for y in (.9, 4.5, 8.1, 11.7) for i in range(9)]
                      + rada((43.5,), (.9, 4.5, 8.1, 11.7), 2.2, 2.1) + pas(36.2, 40.4, 3, (2.8, 6.4, 10.), 2.9) + pas(6.2, 13., 3, (15.5,), 3.2) + pas(25.5, 34.6, 4, (15.5,), 3.2)),
    (173022, 5): dict(P=3.6, yp=4.4, rezy=(7.7,), barvy=[(0, 99, -9, 99, (.62, .56, .42))], okna=rada((3.4, 6.4, 9.5, 12.5, 15.3, 18.4), (.9,), 2.2, 2.7) + rada((3.4, 6.4, 9.5, 12.5, 15.3, 18.4), (4.5,), 2.2, 1.8)
                      + rada((.3, 6.4, 12.2, 18.1), (8.3,), 5.4, 5.4)),
    (173022, 13): dict(P=3.6, yp=4.1, rezy=(4.1, 7.8), barvy=[(0, 99, -9, 99, (.36, .12, .08))], okna=rada((1.9, 4.9, 7.9, 10.8), (.9,), 2.2, 2.4) + rada((4.9, 7.9, 10.8), (4.4,), 2.2, 2.4) + pas(.2, 3.8, 2, (4.5,), 3.) + pas(.7, 7.2, 3, (8.2,), 3.6) + pas(8., 13.5, 3, (8.2,), 3.6)),
    (173022, 18): dict(P=4.1, yp=4.6, barvy=[(0, 99, -9, 99, (.66, .33, .08))], okna=pas(.2, 15.6, 9, (1.2, 5.3), 2.6)),
    # sedmipodlažní domy se zasklenými lodžiemi ve dvojicích
    (172161, 0): dict(P=2.95, yp=2.95, barvy=[(0, 99, -9, 99, (.66, .56, .46))], okna=rada((2.2, 14.4, 26.5, 39.3, 42.6), [.8 + 2.95 * k for k in range(6)], 1.6, 1.3) + rada((4.6,), [.8 + 2.95 * k for k in range(6)], 1.2, 1.3),
                      lod=[(a, b, 0, 5, SEDY) for a, b in ((6., 9.4), (10.4, 13.8), (16.4, 20.3), (21., 24.7), (29.9, 33.3), (34.7, 38.))]),
    (172161, 1): dict(P=2.95, yp=3., barvy=[(0, 99, -9, 99, (.68, .60, .52))], okna=rada((10.3, 12.3), [.9 + 2.95 * k for k in range(6)], 1.4, 1.3) + rada((22.4,), [.9 + 2.95 * k for k in range(6)], 1.5, 1.3),
                      lod=[(a, b, 0, 5, KREM_K) for a, b in ((1.9, 5.2), (5.7, 9.1), (14.3, 17.6), (18., 21.6), (24.8, 28.), (29., 32.4))]),
    (165679, 1): dict(P=2.85, yp=2.95, barvy=KROKY_M(((2.4, 5., 11.), (5., 8.1, 2.6), (8.1, 10.5, 8.2), (10.5, 14.5, 13.9), (14.5, 17.8, 8.2))),
                      okna=rada((3.1,), [.75 + 2.85 * k for k in range(8)], 1.4, 1.35) + rada((5.4,), [.75 + 2.85 * k for k in range(8)], 2.1, 1.35) + rada((8.7,), [.75 + 2.85 * k for k in range(8)], 1.1, 1.35)
                      + rada((11.1,), [.75 + 2.85 * k for k in range(8)], 2.8, 1.35) + rada((15.1,), [.75 + 2.85 * k for k in range(8)], 1.8, 1.35), lod=[(.1, 2.3, 0, 7), (17.9, 20.7, 0, 7)]),
    (170567, 0): dict(P=2.8, yp=2.9, rezy=(16.6,), barvy=[(0, 99, -9, 16.1, (.74, .43, .20)), (0, 99, 16.1, 24.6, BILA), (0, 99, 24.6, 99, (.36, .37, .38))]
                      + [(a, b, y, y + 1.4, BILA) for a, b, y in ((0, 5.7, 2.2), (5.8, 11.6, 5.), (11.7, 17.6, 5.), (0, 5.7, 7.8), (5.8, 11.6, 10.6), (11.7, 17.6, 10.6), (5.8, 11.6, 13.4))],
                      okna=[o for a in (.7, 6.4, 12.2) for o in pas(a, a + 4.5, 5, [.8 + 2.8 * k for k in range(6)], 1.25)] + rada((.8, 3.5, 6.3, 9., 12., 14.7), (17.6, 21.2), 2.1, 1.5)),
    # týž dům jako 170325/1, kratší průčelí
    (170325, 5): dict(P=3., yp=3.4, rezy=(9.4, 12.9), barvy=[(0, 99, -9, 12.9, BILA)] + [(a, b, y, y + 2.1, (.80, .36, .10)) for y in (.6, 3.6, 6.6) for a, b in ((4.7, 6.), (7.9, 9.8), (11.7, 12.9), (14.8, 15.9))]
                      + [(0, 12.5, 9.4, 99, (.13, .15, .16)), (0, 99, 12.9, 99, (.10, .11, .12)), (5.9, 6.5, 9.4, 99, (.26, .13, .09)), (12., 12.6, 9.4, 99, (.26, .13, .09))],
                      okna=rada((6.2, 10., 13., 16.1), (.9, 3.9, 6.9), 1.5, 1.6) + rada((12.95, 16.1), (9.9,), 1.5, 1.5) + pas(.5, 5.7, 3, (9.8,), 2.5) + pas(6.7, 11.8, 3, (9.8,), 2.5) + pas(.5, 5.7, 3, (13.3,), 2.6) + pas(6.7, 11.8, 3, (13.3,), 2.6) + pas(12.9, 18., 3, (13.3,), 2.6),
                      lod=[(1.1, 4.4, 0, 2)]),
    (170325, 1): dict(P=3., yp=3.45, rezy=(9.45, 13.2), barvy=[(0, 99, -9, 13.2, BILA)] + [(a, b, y, y + 2.1, (.80, .36, .10)) for y in (.6, 3.6, 6.6) for a, b in ((2.9, 4.), (5.8, 7.1), (8.9, 10.1), (20.8, 22.), (23.8, 24.9), (26.8, 28.))]
                      + [(6.3, 24.9, 9.6, 99, (.13, .15, .16)), (0, 99, 13.2, 99, (.10, .11, .12))] + [(a, a + .65, 9.6, 99, (.26, .13, .09)) for a in (6.2, 12.25, 18.25, 24.25)],
                      okna=[(a, b, y, y + 1.6) for y in (.95, 3.95, 6.95) for a, b in ((1.2, 2.8), (4.1, 5.7), (7.2, 8.8), (10.2, 11.8), (19.1, 20.7), (22.1, 23.7), (25., 26.6), (28.1, 29.6))]
                      + [(a, b, 9.95, 11.5) for a, b in ((1.2, 2.8), (4.2, 5.8), (25.2, 26.8), (28.1, 29.6))] + pas(6.95, 12.2, 3, (9.75,), 2.5) + pas(12.95, 18.2, 3, (9.75,), 2.5) + pas(18.95, 24.2, 3, (9.75,), 2.5)
                      + pas(.6, 6., 3, (13.6,), 2.6) + pas(7., 12.1, 3, (13.6,), 2.6) + pas(13., 18.1, 3, (13.6,), 2.6) + pas(19., 24.1, 3, (13.6,), 2.6) + pas(25., 29.8, 3, (13.6,), 2.6),
                      lod=[(12.9, 15.1, 0, 2), (15.5, 17.9, 0, 2)]),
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
    # Trnkovo náměstí, hlavní průčelí: lodžie ve čtyřech polích, červená a bílá část s okny, v parteru výkladce a průchod
    (170483, "pás", 37): dict(P=3., yp=4.7, rezy=(4.7, 19.95), barvy=[(0, 99, -9, 19.95, BILA), (11.9, 18.4, -9, 19.95, (.47, .085, .042)), (0, 99, 19.95, 99, (.12, .11, .11)), (17.8, 30.5, 19.95, 99, (.45, .36, .24)), (35.6, 99, 19.95, 99, (.45, .36, .24))],
                              okna=rada((12.9, 15.9, 30.7, 34.), (2.25, 5.25, 8.25, 11.25, 14.25, 17.25), 1.6, 1.5)
                              + [(1.6, 4.4, 2.25, 3.8), (6.9, 9.6, 2.25, 3.8), (10., 11.1, 2.25, 3.8), (19.4, 21.3, 2.25, 3.8), (21.8, 23.5, 2.25, 3.8), (25., 26.8, 2.25, 3.8), (27.7, 29.4, 2.25, 3.8)]
                              + pas(2., 11.6, 4, (20.9,), 2.9) + pas(12.6, 17.4, 2, (20.6,), 3.) + [(18.7, 20.5, 20.4, 23.6)] + pas(26.9, 29.4, 1, (20.4,), 3.2) + pas(30.6, 35.6, 2, (20.6,), 3.),
                              lod=[(1., 5.95, 1, 5), (6.55, 11.7, 1, 5), (18.7, 23.95, 1, 5), (24.4, 29.7, 1, 5)]),
    # průčelí se samoobsluhou v parteru: lodžie po stranách, uprostřed okna v oranžových polích, prosklené přízemí přes dvě podlaží
    (170325, "pás", 34): dict(P=3., yp=3.7, rezy=(3.7, 9.7, 13.65), barvy=[(0, 99, -9, 13.65, BILA)] + [(a, b, y, y + 2., (.80, .36, .10)) for y in (.7, 3.8, 6.8) for a, b in ((10.1, 11.4), (13.1, 14.4), (16., 17.3), (19., 20.3))]
                              + [(0, 99, 14.8, 99, (.10, .11, .12))], okna=[(a, b, y, y + 1.6) for y in (1.2, 4.2, 7.2) for a, b in ((8.5, 10.), (11.5, 13.), (14.45, 15.95), (17.4, 18.9), (20.4, 21.9))]
                              + [(22.4, 24.1, 1.2, 2.8), (8.45, 10., 10.2, 11.8), (11.45, 13., 10.2, 11.8), (2.6, 4.2, 1.2, 2.8), (5.1, 6.7, 1.2, 2.8), (28., 29.6, 1.2, 2.8), (29.9, 31.7, 1.2, 2.8)]
                              ,   # výlohy kreslí vylohy.py
                              lod=[(.1, 1.45, 1, 3), (2.05, 7., 1, 3), (22.3, 24.2, 1, 2), (26.3, 33.6, 1, 3)]),
}


# Jen barvy (okna přečtená ze snímku platí): stín přes stěnu nebo stěna celá ve stínu dala jinou omítku, než jakou dům má.
CERVENA = (.47, .085, .042)                             # poměr k bílé omítce vedle, na slunci i ve stínu stejný
VEZ = [(0, 99, -9, 24.9, CERVENA), (0, 99, 24.9, 99, (.17, .08, .07)), (8.9, 99, 25.1, 26.9, (.62, .52, .40))]
CERV_P, SEDE_B, PARTER = (.42, .08, .06), (.55, .55, .59), (.33, .30, .27)
VEZAK, VEZAK_Z = ([(0, 99, -9, 99, BILA)] + [(0, 99, y, z, c) for y, z in ((-9, 4.7), (6., 11.7), (18.6, 20.2))] for c in (CERV_P, (.78, .65, .28)))      # barevné rohy věže, uprostřed bílý sloupec balkonů
SCHODY_ZL = lambda a, b, c, y2: [(0, 99, -9, 99, SEDE_B), (c, b, 5.7, y2, (.70, .57, .22)), (a, c, 11.2, 99, (.70, .57, .22)), (c, b, y2, 99, (.46, .33, .27))]
OKR, OKR_T = (.74, .55, .24), (.72, .42, .13)
BARVY = {(164758, 0): VEZAK + [(7.6, 15.9, -9, 99, BILA)], (164758, 1): VEZAK + [(6.9, 14.9, -9, 99, BILA)], **{(164758, i): VEZAK for i in range(2, 10)},
         (166651, 0): [(0, 99, -9, 99, BILA), (11.3, 12.1, -9, 99, KREM_Z), (0, 99, 14.7, 15.9, (.72, .56, .26))], (166651, 1): [(0, 99, -9, 99, BILA), (10.8, 11.7, -9, 99, KREM_Z)],
         (165435, 0): [(0, 99, -9, 5.7, KREM_Z)] + KROKY_M(((0, 99, 5.7), (2.9, 5.6, 11.), (8.3, 10.7, 8.4), (10.7, 14.7, 13.9), (14.7, 18., 11.))),
         (164885, 0): VEZAK_Z + [(7.6, 15.9, -9, 99, BILA)], (164885, 1): VEZAK_Z + [(6.9, 14.9, -9, 99, BILA)], **{(164885, i): VEZAK_Z for i in range(2, 10)},
         (169317, 0): [(0, 99, -9, 99, (.66, .54, .32)), (3.4, 4.7, -9, 99, (.38, .12, .09)), (15.2, 17.7, -9, 99, (.38, .12, .09))],
         **{(171878, i): [(0, 99, -9, 99, (.60, .55, .56)), (0, 6.5, -9, 8.6, (.55, .16, .11)), (0, 6.5, 14., 19.8, (.66, .50, .36)), (0, 99, 19.8, 99, (.40, .20, .16))] for i in (0, 4)},
         (165433, 0): [(0, 99, -9, 20., (.46, .42, .40)), (11.7, 15.3, -9, 20., (.34, .13, .11)), (0, 99, 20., 99, (.33, .31, .30))], (165467, 1): [(0, 99, -9, 99, (.43, .39, .37)), (8.3, 12.2, -9, 99, (.36, .28, .25))],
         (169652, 0): SCHODY_ZL(4., 14.5, 10.9, 14.), (169753, 0): SCHODY_ZL(4., 14.5, 10.9, 14.), (169841, 0): SCHODY_ZL(4., 14.5, 10.9, 13.9),
         (169212, 1): [(0, 99, -9, 99, (.62, .55, .36)), (11.7, 99, -9, 99, (.34, .12, .10))], (172687, 0): [(0, 99, -9, 99, (.70, .59, .33)), (0, 4.3, -9, 99, (.42, .13, .08)), (14.2, 99, -9, 99, (.42, .13, .08))],
         (173492, 0): [(0, 99, -9, 99, BILA), (9.1, 13.5, -9, 99, (.52, .11, .07))] + [(a, b, .6 + 2.8 * k, 2.6 + 2.8 * k, (.52, .11, .07)) for k in range(5) for a, b in ((4., 6.), (16.2, 18.2))],
         **{(171455, i): [(0, 99, -9, 99, c), (0, 99, 12.6 if i in (0, 1, 4) else 15.4, 99, (.52, .20, .12))] for i, c in enumerate((SEDE_B, SEDE_B, (.60, .56, .50), BILA, BILA, (.60, .55, .49), (.72, .57, .27), (.60, .54, .50), (.62, .58, .56)))}, (171937, 0): [(0, 99, -9, 99, BILA)],
         (172230, 1): [(0, 99, -9, 99, OKR), (0, 99, 2.3, 3.6, OKR_T), (0, 99, 5.6, 8.5, OKR_T), (0, 99, 12.4, 99, PARTER)], (172230, 4): [(0, 99, -9, 99, OKR), (0, 99, 2.4, 3.6, OKR_T), (0, 99, 5.6, 7., OKR_T), (0, 99, 9.9, 99, PARTER)],
         (172230, 6): [(0, 99, -9, 99, OKR), (0, 99, 5.9, 8.5, OKR_T), (9.2, 99, -9, 99, KREM_Z), (0, 99, -9, 3.6, (.06, .065, .075)), (0, 99, 13., 99, PARTER)],
         (172230, 9): [(0, 99, -9, 99, KREM_Z), (8., 99, -9, 99, OKR), (8., 99, 5.5, 8.5, OKR_T), (0, 99, -9, 2.9, (.06, .065, .075)), (0, 99, 12.2, 99, PARTER)],
         (170483, 1): VEZ, (170483, 2): VEZ, (170483, 9): [(0, 99, -9, 99, CERVENA)], (170483, 15): [(0, 99, -9, 18.5, CERVENA), (0, 99, 18.5, 99, (.17, .08, .07))]}
# čtyři věžáky u kotelny: východní stěny byly na leteckém snímku ve stínu a vyšly šedé; na uliční fotce (Panoramax 2025-10) je dům lososový se starorůžovými ústupky
LOSOS, STAROR, ZLUTOR = (.46, .205, .12), (.25, .105, .09), (.74, .39, .06)
for d_ in (170613, 170181, 169609, 169075):
    BARVY.update({(d_, i): [(0, 99, -9, 99, LOSOS if i in (0, 1, 2, 3, 4, 7, 14, 15) else STAROR)] for i in range(19)})
BARVY.update({(171243, i): [(0, 99, -9, 99, ZLUTOR)] for i in range(12)})      # dům s malovaným štítem vedle kotelny: na snímku přesvícený
# věžáky u Lamačovy ulice podle uliční fotky (Panoramax 2025-09): jeden má pásy limetkové, bílé a šedé kolem celého domu (výšky ze snímku stěn), druhý je nově zateplený
LIMET, SVETLA, SEDA_F = (.42, .55, .285), (.57, .58, .54), (.33, .32, .35)
PRUHY = [(0, 99, -9, 99, SEDA_F), (0, 99, -9, 4.9, LIMET), (0, 99, 4.9, 6.4, SVETLA), (0, 99, 6.4, 11.8, LIMET), (0, 99, 19., 23.1, LIMET)]
BARVY.update({(169720, i): PRUHY if i < 5 or i == 6 else [(0, 99, -9, 99, SVETLA)] for i in range(16)})
BARVY.update({(168427, i): [(0, 99, -9, 99, SEDA_F if i in (5, 7) else (.66, .64, .61))] for i in range(16)})
# dva domy na začátku Lamačovy: stinná strana má na snímku stěn barvy slité do šedé, uliční fotka ukazuje vínovou atiku, sokl a pole s dvojitými okny
SEDA_L, VINOVA = (.36, .355, .345), (.155, .036, .035)
for k_, v_ in {(169841, 3): [(0, 3.1, 16.8), (3.1, 99, 19.6)], (169841, 4): [(0, 3., 19.6), (3., 99, 16.8)], (169841, 5): [(0, 99, 19.6)], (169841, 6): [], (169841, 7): [(0, 99, 16.8)],
               (169940, 3): [(0, 2.6, 19.4)], (169940, 4): [(0, 4.85, 3.), (4.85, 99, 16.5)], (169940, 5): [(0, 3.6, 19.4), (3.6, 99, 16.5)], (169940, 6): [(0, 99, 16.5)]}.items():
    BARVY[k_] = [(0, 99, -9, 99, SEDA_L), (0, 99, -9, .55, VINOVA)] + [(a, b, y, 99, VINOVA) for a, b, y in v_]
# domy, u kterých hledání spár (spary.py) našlo mříž, ale jsou zateplené nebo nové
ZATEPLENE = {164364, 162395, 169012, 329394, 168427}
ZDENE = {170325: (.70, .70, .68)}                         # domy s plným zděným zábradlím teras: barva
PASY_BARVY = {(170483, -625, 262): CERVENA, (170483, -631, 247): CERVENA, (170483, -578, 287): BILA, (170483, -592, 283): BILA}      # předsazená průčelí podle středu
# klín věže u náměstí: červený rám s lodžiemi přes dvě patra, dole světlý pás s oknem
TMAVY = (.17, .08, .07)
for i_, a_, svetly in ((16, 3.9, (3.3, 99)), (15, 2.9, (0, 5.1))):
    RUCNI[170483, i_] = dict(P=2.965, yp=2.1, rezy=(18.5,), barvy=[(0, 99, -9, 18.6, CERVENA), (0, 99, 18.6, 99, TMAVY), (*svetly, 18.7, 21.2, (.62, .52, .40))], okna=pas(.3, 8.1, 4, (.9, 6.83, 12.76), 1.1) + rada((a_,), (19.4,), 1.9, 1.4),
                             lod=[(.3, 8.1, k, k) for k in (1, 3, 5)])
RUCNI[170483, 86] = dict(P=2.965, yp=3., barvy=[(0, 99, -9, 99, CERVENA)], okna=[])
RUCNI[170325, 0] = RUCNI[170325, 1]      # protější průčelí téhož domu je stejné
# západní čelo nad parkovištěm: průběžné bílé terasy přes celou šířku, pod nimi otevřený podchod se sloupy
RUCNI[170325, "pás", 20] = dict(P=3.02, yp=.62, rezy=(10.4,), barvy=[(0, 99, -9, 10.6, BILA), (0, 99, 10.6, 99, (.16, .17, .18)), (0, .7, 10.6, 99, BILA), (4.9, 7., 10.6, 99, (.30, .15, .10)), (12.4, 13.4, 10.6, 99, (.30, .15, .10))],
                                okna=[], lod=[(a, b, 1, 3, dict(zab=np.array(BILA), zed=1)) for a, b in ((.15, 4.4), (4.5, 8.7), (8.8, 12.95), (13.2, 16.4), (16.5, 19.7))])
VILADOMY, USTOUPENE = (170498, 170499, 170500, 170506), 40.9      # čtyři stejné domy: písková omítka, nad touto výškou světlé ustoupené patro
RUCNI.update(vlny.pruceli())                             # domy s vlnitými balkony
RUCNI.update(kaskady.pruceli())
RUCNI.update(pruceli_dalsi.vse())
# díly domů v jiné barvě než zbytek: dva ze čtyř bloků nových domů jsou z grafitových cihel, tělocvičny školy světlé, jídelna žlutá
TMAVE_CIHLY = (.085, .08, .082)
for d_ in (barva_steny(332675, TMAVE_CIHLY, lambda x, z, y: (x + 810) * (z - 578) > 60), barva_steny(332674, TMAVE_CIHLY, lambda x, z, y: (x + 915) * (z - 571) < -60),
           barva_steny(173022, (.62, .64, .60), lambda x, z, y: z > 604 and x > -592 and y > 49), barva_steny(173022, ZLUTA, lambda x, z, y: -604 < x < -555 and 560 < z < 603 and 44 < y < 46), pruceli_dalsi.barvy()):
    for k_, v_ in d_.items():
        BARVY.setdefault(k_, v_)


def rucni_barvy():
    """{dům: barvy zapsané ručně}: ty už jsou skutečné a sytost se jim nedopočítává (natery.syte)."""
    o = {}
    for (d, _), c in BARVY.items():
        o.setdefault(d, set()).update(tuple(q[4]) for q in c)
    for k, r in RUCNI.items():
        if isinstance(r.get("barvy"), list):
            o.setdefault(k[0], set()).update(tuple(q[4]) for q in r["barvy"])
    return o
