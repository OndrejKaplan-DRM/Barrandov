"""Druh dlažby tam, kde ho ukazují uliční fotky (Panoramax, chodci 2026-01 až 2026-03) a snímek shora ho nepozná: vzor kostek je z 5 cm nečitelný.

Každý záznam je osa chodníku, šířka na každou stranu a druh; mění se jen zpevněné plochy pro pěší, ne vozovka a zeleň. Volá povrchy.py.
"""
import shapely

from mat import M

PESI = ("chodnik", "beton", "ikona", "parketa", "dlazdice", "svetla", "ruzova", "cervena", "kostky")
FOTKY = [
    ("ikona", [(-69, 122), (-105, 136), (-137, 149), (-168, 162), (-203, 176)], 16.),          # Lamačova: obchodní parter, osmihranné kameny s mechem ve spárách
    ("ikona", [(-76, 112), (-76, 100)], 5.),
    ("ikona", [(-146, 166), (-138, 150)], 6.),
    ("parketa", [(62, 58), (22, 76), (-19, 94)], 6.),                                         # šedé cihličky
    ("ruzova", [(-368, 126), (-349, 117), (-330, 108)], 6.),
    ("chodnik", [(20, -4), (1, 19), (-16, 40), (-34, 60), (-53, 82)], 5.),                     # litý asfalt
    ("chodnik", [(-181, 79), (-164, 70), (-134, 55), (-117, 46)], 5.),
    ("chodnik", [(-163, 123), (-155, 127)], 4.),
]


def pouzij(out):
    """[(materiál, Polygon)] → totéž s druhem dlažby podle fotek."""
    pesi = {M[k] for k in PESI}
    for druh, osa, w in FOTKY:
        z = shapely.LineString(osa).buffer(w, cap_style="flat", join_style="mitre")
        o, n = [], 0.
        for m, p in out:
            if m not in pesi or m == M[druh] or not z.intersects(p):
                o.append((m, p))
                continue
            for mm, g in ((M[druh], shapely.intersection(p, z, grid_size=.002)), (m, shapely.difference(p, z, grid_size=.002))):
                for q in shapely.get_parts(g):
                    if q.geom_type == "Polygon" and q.area > .01:
                        o.append((mm, q))
                        n += q.area * (mm == M[druh])
        out = o
        print("dlažba podle fotek: %s %.0f m2" % (druh, n))
    return out
