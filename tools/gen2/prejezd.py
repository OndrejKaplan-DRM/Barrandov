"""Přejezd za zastávkou Geologická směrem do Hlubočep podle snímku z kabiny tramvaje (Panoramax, 17. 10. 2025): oranžový sloup lampy, bílé zděné pilířky, tabule.

Polohy jsou spočítané z obrazu: úběžník kolejí (1062, 1010), ohnisko 1 480 bodů a vzdálenosti podle pat oblouku, které zná technická mapa (s 3302 a 3305).
"""
import numpy as np

ROVNE = (3305.,)                                         # tady stojí místo druhého oblouku dva rovné rezavé stožáry
S0, E0 = 3299., -3.98                                    # rovina oranžového sloupu a osa koleje, ze které je snímek
SLOUP = ((-2.50, -.1), (-2.56, .5), (-2.60, 1.4), (-2.60, 2.2), (-2.40, 3.25), (-1.99, 4.14), (-1.36, 4.86), (-.69, 5.42), (-.42, 5.42))
# staničení, vzdálenost od osy, šířka napříč, podél, výška
PILIRKY = ((3302.7, -6.55, .80, 1.05, 1.78), (3308.7, -6.95, .62, .62, 1.66), (3305.1, 2.55, .66, .62, 1.60), (3302.3, 2.55, 1.05, .70, 1.62))
SKRINE = ((869.9, -353.8), (866.6, -355.1))               # tyhle „skříně“ z technické mapy jsou ve skutečnosti levé pilířky
ORANZ, CIHLA, KRYT = (226, 140, 38), (216, 212, 202), (150, 142, 128)


def postav(G, T):
    d = lambda s: (T.bod(s + .5, 0.) - T.bod(s - .5, 0.))[[0, 2]]
    ex = d(S0) / np.hypot(*d(S0))
    en = np.array([-ex[1], ex[0]])                       # doprava od směru jízdy
    y0 = float(T.bod(S0, E0)[1])
    b = T.bod(S0, E0)[[0, 2]]
    G.b(ORANZ, "kov")
    P = [[*(b + en * e), v] for e, v in SLOUP]
    P = [[p[0], y0 + p[2], p[1]] for p in P]
    for o in (-.085, .085):                              # dvě pásnice a stojina mezi nimi
        G.trubka([[p[0] + ex[0] * o, p[1], p[2] + ex[1] * o] for p in P], .055, 6)
    G.trubka(P, .075, 6)
    G.kvadr([P[0][0], y0 - .1, P[0][2]], en, .30, 1.15, .24)
    G.kvadr([P[0][0], y0 - .1, P[0][2]], en, .52, .16, .44)
    q = b + en * -.12
    G.b((188, 192, 194), "kov").kvadr([q[0], y0 + 5.37, q[1]], en, .46, .10, .16, dno=True)
    for s, e, w, h, v in PILIRKY:
        x, y, z = T.bod(s, e)
        u = d(s) / np.hypot(*d(s))
        n = np.array([-u[1], u[0]])
        G.b(CIHLA, "cihla").kvadr([x, y - .3, z], n, w, v + .22, h)
        G.b(KRYT, "beton").kvadr([x, y + v - .08, z], n, w + .14, .08, h + .14, dno=True)
    x, y, z = T.bod(3301.82, -6.78)                      # zákaz vstupu na patě oblouku
    G.b((236, 236, 232), "hladka").kvadr([x, y + 2.05, z], en, .54, .72, .03, dno=True)
    G.b((196, 52, 42), "hladka").kvadr([x - ex[0] * .006, y + 2.05, z - ex[1] * .006], en, .54, .22, .03, dno=True)
    c = np.array([x, y + 2.53, z]) - np.array([ex[0], 0, ex[1]]) * .022
    G.trubka([c + np.array([en[0] * np.cos(a), np.sin(a), en[1] * np.cos(a)]) * .18 for a in np.linspace(0, 2 * np.pi, 17)], .018, 4)
    G.trubka([c + np.array([en[0] * np.cos(a), np.sin(a), en[1] * np.cos(a)]) * .17 for a in (2.36, 5.50)], .014, 4)
    G.b((34, 34, 36), "hladka").trubka([c + [0, .03, 0], c - [0, .11, 0]], .03, 6)
    G.trubka([c + [0, .085, 0], c + [0, .10, 0]], .03, 6)
