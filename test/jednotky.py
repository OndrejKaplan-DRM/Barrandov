"""Malé zkoušky generátoru na vymyšlených datech: každá hlídá chybu, která už jednou zastavila nebo pokazila přepočet.

python3 test/jednotky.py      (nepotřebuje stažené podklady)
"""
import os
import sys

import numpy as np
import shapely
from shapely import Polygon, box

R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools")
sys.path[:0] = [os.path.join(R, "gen2"), os.path.join(R, "uzly"), "/home/claude/barrandov/gen"]


def hmoty_na_milimetr():
    """domy_dnes.rozdelene: dvě hmoty, které se dotýkají rohem na milimetr, nechají ve sjednocení čáru; rozdíl ploch ji neumí."""
    from domy_dnes import rozdelene
    a = Polygon([(0, 0), (4, 0), (3.99969, 2), (4, 4), (0, 4)])
    b = Polygon([(4.000116, 1.999758), (4.001156, 2.000158), (7, 0), (7, 4)])
    assert shapely.union(a, b, grid_size=.001).geom_type == "GeometryCollection", "případ už vadu nevyvolá, najít jiný"
    V = rozdelene([dict(p=a, y=12., zdroj=1), dict(p=b, y=9., zdroj=1), dict(p=box(-5, 1, 25, 8), y=6., zdroj=1)])
    assert len(V) >= 3 and all(q["p"].geom_type == "Polygon" for q in V)
    for i, q in enumerate(V):
        assert all(shapely.intersection(q["p"], r["p"]).area < .05 for r in V[:i]), "hmoty se překrývají"


def osa_u_domu():
    """jizdni.cesta: osa uhne na zpevněný pás o dva metry vedle a na koncích zůstane v křižovatce."""
    from jizdni import cesta
    d = np.arange(-4, 4.01, .5)
    C = np.where(np.abs(d - 2) < .6, 0., 1.)[None] + .1 * np.abs(d)[None]
    p = cesta(np.repeat(C, 40, 0), (False, False)) * .5
    assert p[0] == p[-1] == 0 and np.median(p) in (1.5, 2.) and np.abs(np.diff(p)).max() <= .5, p


def stin_neni_oranzovy():
    """barvy.bez_nadechu: místo, které bylo ve stínu méně modré, není po odečtu oranžové; skutečná oranžová zůstává."""
    from barvy import SVETLO, bez_nadechu
    m = np.log([.70, .69, .68])
    o = np.stack([m, m - .3 * SVETLO, m + np.log([1.3, .7, .3])])
    v = bez_nadechu(o, m, .35)
    assert np.allclose(v[1], m, atol=.02) and np.allclose(v[2], o[2]), v


def omitka_neni_okno():
    """barvy.omitka: hlavní barva domu není tmavé sklo, když má zeď aspoň třetinu jeho zastoupení."""
    from barvy import omitka
    I = {0: np.array([[0] * 6 + [1] * 4])}
    assert np.allclose(omitka(I, [[.05, .06, .07], [.6, .5, .4]]), [.6, .5, .4])


def tri_steny_v_rovine():
    """opora.ustupy: tři stěny přes sebe v téže rovině dostanou tři různé hloubky (jen „menší ustoupí“ nechalo dvě ustoupené zase v jedné)."""
    from opora import ustupy, v_jedne_rovine
    w = lambda b, u0, sir, y1: dict(b=b, w=0, n=[0., 1.], ex=[1., 0.], d=5., u0=u0, sir=sir, y1=y1, g=0.)
    info = [w(1, 0., 20., 9.), w(2, 5., 10., 9.), w(3, 8., 6., 9.), w(4, 40., 6., 9.)]
    info[1]["d"] += .025                                 # menší stěna stála o kousek před větší
    z = ustupy(info)
    for q in info:
        q["d"] -= z.get((q["b"], q["w"]), 0)
    assert (4, 0) not in z and (1, 0) not in z and not v_jedne_rovine(info), z


def dlouha_stena_zustane_cela():
    """walls.planes: 80 m stěna, jejíž trojúhelníky mají normály o desetinu stupně jiné, je jedna rovina, ne čtyři stěny s vlastními okny."""
    import walls
    b = lambda x, y, z: (x, y, z)
    A, B, C, D = b(0, 0, 0), b(80, .16, 0), b(80, 0, 6), b(0, .16, 6)      # o 16 cm zkroucený obdélník
    zd, _, _ = walls.planes(np.array([(A, B, C), (A, C, D)], float) - (40, 0, 0))
    assert len(zd) == 1, len(zd)


def kliny_jsou_jedna_stena():
    """slouceni.slouc: klíny se šikmou společnou hranou splynou i s odečtem oken, zakřivené průčelí se svislými hranami zůstane po dílech."""
    from slouceni import slouc
    st = lambda tri, n: dict(tri=np.array(tri, float), n=np.array([*n, 0.]), ex=np.array([-n[1], n[0], 0.]), area=1.)
    a = st([[(0, 0, 0), (8, 0, 0), (8, .4, 6)]], (0., -1.))
    b = st([[(0, 0, 0), (8, .41, 6), (0, 0, 6)]], (0., -1.))
    ct = {1: dict(okna=[dict(x0=1., x1=2.)], lod=[], yp=.5)}
    assert slouc([a, b], ct) == 1 and a.get("slita") and len(b["tri"]) == 2 and ct[1]["okna"][0]["x0"] == 1.
    c = st([[(0, 0, 0), (4, 0, 0), (4, 0, 6)], [(0, 0, 0), (4, 0, 6), (0, 0, 6)]], (0., -1.))
    d = st([[(4, 0, 0), (8, .3, 0), (8, .3, 6)], [(4, 0, 0), (8, .3, 6), (4, 0, 6)]], (np.sin(.075), -np.cos(.075)))
    assert slouc([c, d]) == 0


def vlozky_deli_okno():
    """vlozky: oranžová je sytá, sklo, strom a bílá zeď ne; z okna s výplní uprostřed zbydou dvě skla a výplň s barvou."""
    from vlozky import odecti, syta, uprav
    assert syta(np.array([[.55, .17, .06], [.42, .10, .04]])).all()
    assert not syta(np.array([[.7, .7, .75], [.10, .12, .16], [.09, .16, .05], [.33, .32, .20]])).any()
    assert odecti((7.1, 9.2), [(7.4, 8.7)]) == [(7.1, 7.4), (8.7, 9.2)]
    f = dict(okna=[dict(x0=0., x1=1.), dict(x0=2., x1=5.), dict(x0=6., x1=7.)])
    g = uprav(f, dict(pryc={2}, skla={1: [(2., 3.), (4., 5.)]}, vlozky=[(1, 3., 4., (.5, .15, .05))]))["okna"]
    assert [(q["x0"], q["x1"], "vlozka" in q) for q in g] == [(0., 1., False), (2., 3., False), (4., 5., False), (3., 4., True)]


def bila_ve_stinu_neni_kremova():
    """barvy.teple: stěna modravá i před odečtem oblohy je bílá ve stínu, krémová a červená zůstanou; barvy.stromy_ve_stinu: tmavá stinná stěna je zeleň před zdí."""
    from barvy import stromy_ve_stinu, teple
    P = np.log([[.70, .70, .69], [.72, .60, .40], [.45, .10, .06], [.02, .03, .02]])
    s = lambda rgb, slunce: dict(pole=np.tile(np.array(rgb, float), (6, 6, 1)), vaha=np.ones((6, 6)), slunce=slunce)
    S = {0: s([.62, .62, .66], 1.), 1: s([.18, .23, .31], 0.), 2: s([.21, .20, .18], 0.), 3: s([.10, .075, .115], 0.)}      # osluněná bílá, táž ve stínu, krémová a červená ve stínu
    J, Q = teple(S, {i: np.full((6, 6), k, np.uint8) for i, k in enumerate((0, 1, 1, 2))}, P)
    assert [int(np.median(J[i])) for i in range(4)] == [0, 0, 1, 2] and len(Q) == 4
    V = stromy_ve_stinu(S, {0: np.zeros((6, 6), np.uint8), 1: np.full((6, 6), 3, np.uint8)}, np.exp(P))
    assert (V[1] == 0).all()


def otvory_zustanou_v_oblouku():
    """stavitel.posun_vzoru: záporná souřadnice jiné stěny v buňce nesmí posunout výšku stojiny s otvory, tyčí ani poloměr drátu."""
    from stavitel import DRUH, posun_vzoru
    uv = posun_vzoru([[3., .42], [3., 0.], [-7., -.05], [2., 12.], [1., 14.]], np.array([DRUH[k] for k in ("derovana", "tyce", "panel", "drat", "zula")]))
    assert np.allclose(uv[:2, 1], [.42, 0.]) and uv[3, 1] == 12. and (uv >= 0).all(), uv
    assert abs((uv[2, 1] + .05) % 60) < 1e-9 or abs((uv[2, 1] + .05) % 60 - 60) < 1e-9


def metr_pesiny_neurci_chodnik():
    """povrchy.vladne: hliněná pěšina, která na chodník jen ústí, ho neudělá hliněným; cesta celá z hlíny hliněná zůstane."""
    from povrchy import vladne
    assert not vladne({"hlina": 1.}, 86.) and vladne({"hlina": 40.}, 60.) and vladne({"asfalt": 20.}, 60.)


def natery_bez_zavoje():
    """natery.syte: zelený pás má být sytější, šedá stěna beze změny, cihlová tmavší než na letecké textuře."""
    import natery
    c = np.array([[.246, .456, .305], [.36, .38, .38], [.68, .36, .30]])
    q = natery.syte(c)
    assert q[0, 1] / q[0, 2] > 2.4 and np.abs(q[1] / c[1] - 1).max() < .08 and q[2] @ natery.LW < .7 * (c[2] @ natery.LW), q
    o = natery.syte(np.array([[.517, .122, .035]]))[0]         # sytý oranžový pruh na bílém štítu nesmí zčervenat ani ztmavnout
    assert o[0] > .48 and o[1] / o[0] > .18, o


def main():
    zle = 0
    for f in (hmoty_na_milimetr, osa_u_domu, stin_neni_oranzovy, omitka_neni_okno, tri_steny_v_rovine, dlouha_stena_zustane_cela, kliny_jsou_jedna_stena, vlozky_deli_okno,
              bila_ve_stinu_neni_kremova, otvory_zustanou_v_oblouku, metr_pesiny_neurci_chodnik, natery_bez_zavoje):
        try:
            f()
            print("✓", f.__name__)
        except Exception as e:                           # zkouška má dojet do konce
            zle += 1
            print("✗", f.__name__, repr(e)[:300])
    return zle


if __name__ == "__main__":
    sys.exit(main())
