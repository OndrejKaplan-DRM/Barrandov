"""Domy mimo sídliště, které fotka z ulice ukazuje dobře a letecký model je nemá: barvy a okna jednotlivých stěn, barvy střech.
Zdroj: Panoramax, CC BY-SA 4.0 (jen měření barev a rozmístění). Souřadnice x podél stěny, y dolů od horní hrany, v metrech."""
import numpy as np

CIHLA, KREM, BILA = (.42, .20, .135), (.70, .62, .46), (.74, .735, .70)


def _vez(W):
    """Cihlová věž s krémovými nárožími a římsami; okna jen v ose."""
    s = W / 2
    return dict(barvy=[(0, W, -9, 99, CIHLA), (0, .9, -9, 99, KREM), (W - .9, W, -9, 99, KREM), (0, W, -9, 1.3, KREM), (0, W, 13., 99, KREM)],
                okna=[[s - .42, s + .42, .9, 1.9, 0, .22, 1, 0., 1, 0, 0], [s - 1.25, s - .25, .8, 2.1, 0, .22, 1, 0., 2, 0, 0], [s + .25, s + 1.25, .8, 2.1, 0, .22, 1, 0., 2, 0, 0],
                      [s - .5, s + .5, .7, 1.4, 0, .22, 1, 0., 4, 0, 0]])


# {(dům, stěna): šířka stěny → barvy a okna (None = okna podle typu domu)}; foto 6bf0a321
STENY = {(156586, i): _vez for i in (3, 4, 11, 15)}
STENY[156586, 0] = lambda W: dict(barvy=[(0, W, -9, 99, KREM), (0, 12.6, -9, 99, BILA)], okna=None)      # čelo do náměstí: bílá dvoupatrová část, krémový střed
STENY.update({(800035, i): lambda W: dict(barvy=[(0, W, -9, 99, (.140, .058, .037))], okna=None if i else []) for i in range(8)})      # rezavý plech (foto 586b2f73)
STRECHY = {(156586, 1912, -1019): (.40, .165, .125)}                                      # vybledlé tašky jehlanu
KANCELARE = {800035}                                     # nový dům bez bytů: žádné lodžie ani bytová okna
DOMY = {166438: (.70, .705, .70)}                        # domek u trati pod Prokopským údolím: jedna bílá omítka, pruhy na leteckém snímku jsou stíny stromů; foto f8a8ac1c


def pole(barvy, W, P, yp, nk, paleta):
    """Obdélníky barev → pole panelu (řádek = okenní pás patra, nebo parapet pod ním; sloupec 0,3 m), stejně jako barvy.predepsane."""
    X = np.zeros((2 * nk + 1, max(1, int(np.ceil(W / .3)))), int)
    for x0, x1, y0, y1, c in barvy:
        for k in range(len(X)):
            f = yp + (k >> 1) * P
            if y0 <= (f - P / 2 - .45 if k % 2 == 0 else f - .45) < y1:
                X[k, max(0, int(round(x0 / .3))):int(round(x1 / .3))] = paleta(c)
    return X
