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


def main():
    zle = 0
    for f in (hmoty_na_milimetr, osa_u_domu, stin_neni_oranzovy, omitka_neni_okno, tri_steny_v_rovine):
        try:
            f()
            print("✓", f.__name__)
        except Exception as e:                           # zkouška má dojet do konce
            zle += 1
            print("✗", f.__name__, repr(e)[:300])
    return zle


if __name__ == "__main__":
    sys.exit(main())
