"""Svršek tramvajových estakád do Hlubočep podle snímků z kabiny tramvaje (Panoramax, 3. 3. 2026) a narovnaného snímku 5 cm:
betonové zídky z dílů po čtyřech metrech s výřezy po dvaceti, za nimi na kraji mostovky červená roura a mezi kolejnicemi pojistné úhelníky, které se na koncích mostu sbíhají."""
import numpy as np

from stavby_zaklad import G, prekazka, zblizka

VRCH = .68                                               # horní hrana zídky nad temenem kolejnice
VYREZY = {-1: 3973.5, 1: 3975.}                          # staničení jednoho výřezu na každé straně, další po 20 m
BETON, ROURA, UHELNIK, SPARA = (206, 203, 194), (186, 54, 40), (98, 70, 56), (74, 72, 68)


def _pas(T, s, e, h0, h1, e1, otoc):
    """Plocha mezi dvěma čarami podél trati: (e, h0) a (e1, h1), obojí po staničení s."""
    a, b = T.bod(s, e, h0), T.bod(s, e1, h1)
    a, b = (b, a) if otoc else (a, b)
    G.ctyrky(a[:-1], b[:-1], b[1:], a[1:])


def zidka(T, a, b, st, zlab):
    """Zídka žlabu na straně st (−1 vlevo, 1 vpravo): patka rozšířená ke koleji, výřezy s rourou za nimi, spáry po 4 m."""
    c0 = VYREZY[st]
    V = c0 + 20 * np.arange(np.ceil((a + 6 - c0) / 20), np.floor((b - 6 - c0) / 20) + 1)
    s = np.unique(np.r_[np.arange(a, b, 2.), b, *(V + d for d in (-1.15, -.5, .5, 1.15))])
    s = s[np.r_[True, np.diff(s) > .05]]
    d = np.abs(s[:, None] - V[None]).min(1) if len(V) else np.full(len(s), 9.)
    top = np.interp(d, (.5, 1.15), (.10, VRCH))
    e0 = np.interp(s, T.s, T.eb) / 2
    K = [(-.20, np.full(len(s), -.34)), (-.20, np.minimum(-.06, top)), (-.05, np.minimum(.14, top)), (0., top), (.22, top), (.22, np.full(len(s), -.9))]
    k = np.arange(a, b, 4.)
    q = T.bod(k, np.interp(k, T.s, T.eb) / 2 + st * zlab, 0)
    prekazka(q[:, [0, 2]], q[:, 1] - .9, q[:, 1] + VRCH)
    G.b(BETON, "beton")
    for (p, h), (q, g) in zip(K[:-1], K[1:]):
        _pas(T, s, e0 + st * (zlab + p), h, g, e0 + st * (zlab + q), st < 0)
    with zblizka():
        G.b(SPARA, "hladka")
        for v in np.arange(np.ceil(a / 4) * 4, b, 4.):
            if len(V) == 0 or np.abs(V - v).min() > 1.3:
                e = float(np.interp(v, T.s, T.eb)) / 2 + st * (zlab + .085)
                p, n = T.bod(v, e, -.3), T.n[T.i(v)]
                G.kvadr(p, n, .29, VRCH + .303, .024)


def roura(T, s, e, st):
    """Červená roura na konzolách po třech metrech těsně u kraje mostovky."""
    P = T.bod(s, e, -.10)
    G.b(ROURA, "kov").trubka(P, .145, 9)
    with zblizka():
        G.b((92, 90, 88), "kov")
        for v in np.arange(s[0] + 1, s[-1], 3.):
            p = T.bod(v, float(np.interp(v, s, e)), -.52)
            G.kvadr(p, T.n[T.i(v)], .12, .30, .10)
            G.b(ROURA, "kov").kvadr(p + [0, .26, 0], T.n[T.i(v)], .36, .03, .09)
            G.b((92, 90, 88), "kov")


def uhelniky(T, a, b):
    """Pojistné úhelníky uvnitř obou kolejí; na koncích mostu se během pěti metrů sbíhají do osy."""
    s = np.unique(np.r_[a - 5., np.arange(a, b, 2.), b, b + 5.])
    for osa in (0., None):
        o = np.zeros(len(s)) if osa is not None else np.interp(s, T.s, T.eb)
        for st in (-1, 1):
            c = np.full(len(s), .435)
            c[[0, -1]] = .09
            G.b(UHELNIK, "hladka")
            _pas(T, s, o + st * (c - .11), -.045, -.045, o + st * (c + .11), st < 0)
            _pas(T, s, o + st * (c + .11), -.045, .005, o + st * (c + .11), st < 0)
            _pas(T, s, o + st * (c + .11), .005, .005, o + st * (c + .125), st < 0)
            _pas(T, s, o + st * (c + .125), .005, -.17, o + st * (c + .125), st < 0)
            _pas(T, s, o + st * (c - .11), -.17, -.045, o + st * (c - .11), st < 0)
            with zblizka():
                G.b((70, 50, 42), "hladka")
                for v in np.arange(a, b, 1.22):
                    p = T.bod(v, float(np.interp(v, s, o)) + st * .40, -.045)
                    G.kvadr(p, T.n[T.i(v)], .045, .022, .045)
