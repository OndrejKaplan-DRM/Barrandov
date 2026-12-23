"""Podklady pro víceúrovňová místa v jedné soustavě (x východ, z jih, y výška nad 300 m n. m.).

Každý podklad je samostatný nástroj se stejným rozhraním: dej místo, vrátí, co o něm ví.
  technická mapa Prahy  plochy, hrany viditelné i „shora neviditelné“, značky a sloupy
  3D model mostů IPR    obrys mostovky, výška vršku a spodku
  výšky ČÚZK            terén (DMR 5G) a povrch s korunami a střechami (DMP)
  ortofoto              10 cm
  OpenStreetMap         cesty s úrovní, tunely, přístřešky, boxy, garáže
  RÚIAN                 druh a stáří stavby
  Panoramax             uliční snímky (CC BY-SA 4.0)
"""
import math
import os
import pickle
import sys
from collections import defaultdict
from functools import cached_property

import cv2
import numpy as np
import shapely
from shapely import STRtree

ZDE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(ZDE, "..", "gen2"))
sys.path.insert(0, os.environ.get("BARRANDOV_GEN", "/home/claude/barrandov/gen"))
from spolecne import mosty3d, DATA, OUT, X0, X1, Z0, Z1, nacti, scena, vystup  # noqa: E402

UZLY = OUT + "uzly/"
os.makedirs(UZLY, exist_ok=True)

# hrany technické mapy, které popisují to, co shora není vidět
SKRYTE = {21910: "převzatá hrana", 60409: "schody a šachty", 60410: "stupně schodů", 71430: "opěra nebo propustek", 71810: "okraj vozovky",
          81810: "okraj chodníku", 71850: "podzemní objekt", 76430: "tunel", 91852: "voda"}
PRUCHOD = 61810                    # podchody a průjezdy v domech
PORTAL = {71420, 76420}
MOSTNI = 71425
SCHODY = {60407, 60408}
PODCHODNA, SLOUP, PILIR = 24040, 26010, 20060


class Zdroje:
    """Líně načítané podklady; co se jednou spočítá, zůstane v mezipaměti na disku."""

    def __init__(self):
        f = OUT + "dmr_dnes.npy"                          # terén opravený o dnešní stav (gen2/teren_dnes.py)
        self.dmr = np.load(f if os.path.exists(f) else DATA + "vysky_dmr_1m.npy", mmap_mode="r")
        self.dmp = np.load(DATA + "vysky_dmp_05m.npy", mmap_mode="r")

    # --- výšky ---
    def vyska(self, x, z, povrch=False):
        """Výška terénu (nebo povrchu) v bodech, bilineárně."""
        H, k = (self.dmp, 2.) if povrch else (self.dmr, 1.)
        a = np.clip((np.asarray(x, float) + 2304) * k - .5, 0, H.shape[1] - 1.001)
        b = np.clip((np.asarray(z, float) + 1792) * k - .5, 0, H.shape[0] - 1.001)
        i, j = a.astype(int), b.astype(int)
        f, g = a - i, b - j
        return (H[j, i] * (1 - f) + H[j, i + 1] * f) * (1 - g) + (H[j + 1, i] * (1 - f) + H[j + 1, i + 1] * f) * g - 300.

    # --- technická mapa ---
    @cached_property
    def linie(self):
        """{kód: [LineString…]} jen v oblasti."""
        f = UZLY + "linie.pkl"
        if os.path.exists(f):
            return pickle.load(open(f, "rb"))
        o = defaultdict(list)
        for a in nacti("dtm/linie.pkl"):
            for p in a["geometry"].get("paths") or []:
                q = scena(np.array(p)[:, :2])
                if len(q) > 1 and q[:, 0].max() > X0 and q[:, 0].min() < X1 and q[:, 1].max() > Z0 and q[:, 1].min() < Z1:
                    o[a["attributes"]["CTMTP_KOD"]].append(shapely.LineString(q))
        o = {k: np.array(v, object) for k, v in o.items()}
        pickle.dump(o, open(f, "wb"))
        return o

    @cached_property
    def stromy_linii(self):
        return {k: STRtree(v) for k, v in self.linie.items()}

    def cary(self, g, kody):
        """Hrany daných kódů, které se dotýkají místa g: [(kód, LineString)]."""
        o = []
        for k in kody:
            if k in self.linie:
                o += [(k, self.linie[k][i]) for i in self.stromy_linii[k].query(g, predicate="intersects")]
        return o

    @cached_property
    def body(self):
        """{kód: (n, 3) x, z, úhel}."""
        f = UZLY + "body.pkl"
        if os.path.exists(f):
            return pickle.load(open(f, "rb"))
        o = defaultdict(list)
        for a in nacti("dtm/body.pkl"):
            x, z = scena(np.array([a["geometry"]["x"], a["geometry"]["y"]]))
            if X0 < x < X1 and Z0 < z < Z1:
                o[a["attributes"]["CTMTP_KOD"]].append((x, z, a["attributes"]["UHEL"] or 0))
        o = {k: np.array(v) for k, v in o.items()}
        pickle.dump(o, open(f, "wb"))
        return o

    def znacky(self, g, kod):
        b = self.body.get(kod)
        return b[shapely.contains_xy(g, b[:, 0], b[:, 1])] if b is not None else np.zeros((0, 3))

    @cached_property
    def plochy(self):
        """Mozaika ploch pohledu shora: [(třída, kód, polygon)] a strom."""
        import areal
        import dopravni_hriste
        import dvory
        import lesni_cesty
        import ostrovy
        import potoky
        import rucne_plochy
        import zelen_leto
        S = potoky.pridej(ostrovy.pridej(dvory.pridej(vystup("plochy0.pkl"))))     # dvory doložené auty, trávníky ve vozovce, nádrže a mokřady
        S = areal.pridej(dopravni_hriste.pridej(rucne_plochy.pridej(S)))           # místa překreslená podle snímku
        S = lesni_cesty.pridej(zelen_leto.pridej(S))     # záhony podle léta; v lese jedna cesta místo parcely a pěšiny
        return S, STRtree(np.array([s[2] for s in S], object))

    # --- 3D model mostů ---
    @cached_property
    def mosty(self):
        """{ID: dict(typ, obrys, vrch, spodek)}; vrch a spodek jsou seznamy ploch (n, 3)."""
        o = {}
        for _, a, p, q in mosty3d():
            m = o.setdefault(a["ID_BUD"], dict(typ=a["TYP"], kusy=[], vrch=[], spodek=[], steny=[], ruz=[]))
            for u, v in zip(q, q[1:] + [len(p)]):
                r = p[u:v]
                if len(r) < 3:
                    continue
                n = np.cross(r[:-1] - r[0], r[1:] - r[0]).sum(0)
                l = np.linalg.norm(n)
                if l < 1e-6:
                    continue
                g = shapely.Polygon(r[:, [0, 2]]).buffer(0)
                if abs(n[1]) / l < .35:
                    m["steny"].append(r)
                elif g.area > .02:
                    m["ruz"].append((r, g))
        for m in o.values():
            G = [g for _, g in m["ruz"]]
            m["obrys"] = shapely.union_all(G, grid_size=.01) if G else shapely.Polygon()
        return {k: m for k, m in o.items() if not m["obrys"].is_empty}

    # --- OpenStreetMap ---
    @cached_property
    def osm(self):
        """(čáry, vlastnosti, strom) všech cest a tratí; (plochy, vlastnosti, strom) staveb a zařízení; body."""
        import geo
        N, W, _ = geo.osm()
        L, A, P, B = [], [], [], []
        for i, (n, t) in W.items():
            q = geo.pts(N, W[i])
            if len(q) < 2:
                continue
            q = np.c_[q[:, 0], -q[:, 1]]
            if q[:, 0].max() < X0 or q[:, 0].min() > X1 or q[:, 1].max() < Z0 or q[:, 1].min() > Z1:
                continue
            t = dict(t, id=i)
            if (t.get("highway") or t.get("railway") or t.get("waterway")) and t.get("area") != "yes":
                L.append(shapely.LineString(q))
                A.append(t)
            elif len(q) > 3 and np.allclose(q[0], q[-1]):
                P.append(shapely.Polygon(q).buffer(0))
                B.append(t)
        L, P = np.array(L, object), np.array(P, object)
        U = [(x, -n, dict(t, id=i)) for i, (x, n, t) in N.items() if t and X0 < x < X1 and Z0 < -n < Z1]
        return dict(cesty=L, c_vl=A, c_strom=STRtree(L), plochy=P, p_vl=B, p_strom=STRtree(P), body=U)

    def cesty(self, g, podminka=lambda t: True):
        o = self.osm
        return [(o["cesty"][i], o["c_vl"][i]) for i in o["c_strom"].query(g, predicate="intersects") if podminka(o["c_vl"][i])]

    # --- ortofoto a snímky ---
    def orto(self, x, z, h, px):
        from kresli_plochy import orto
        return orto(x, z, h, px)

    @cached_property
    def foto(self):
        import foto
        return foto

    def snimky(self, x, z, n=3, od=6, do=60, zakryt=None):
        """Uliční snímky, které míří na místo, nejlepší první; různé strany."""
        V = self.foto.miri(x, z, 40, od, do, 4)
        o = []
        for v in V:
            az = math.degrees(math.atan2(x - v[1][1], -(z + v[1][2])))
            if all(abs((az - w[4] + 180) % 360 - 180) > 25 or abs(v[2] - w[2]) > 14 for w in o):
                o.append((*v, az))
            if len(o) >= n:
                break
        return o

    @cached_property
    def ruian(self):
        L = nacti("ruian_objekty.pkl")
        return L


def uroven(t):
    """Úroveň cesty podle OSM: most +, tunel −, jinak 0."""
    try:
        v = int(float(t.get("layer", 0)))
    except ValueError:
        v = 0
    if t.get("tunnel") not in (None, "no", "building_passage"):
        return min(v, -1)
    if t.get("bridge") not in (None, "no"):
        return max(v, 1)
    return 0 if t.get("covered") or t.get("tunnel") == "building_passage" else v


def nacti_obraz(p, velikost="sd"):
    import foto
    f = foto.soubor(p, velikost)
    return cv2.imread(f) if f else None
