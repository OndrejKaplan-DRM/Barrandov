"""Domy v dnešní podobě tam, kde 3D model města zastaral: tvar podle výškového modelu povrchu.

Model města má u části domů stav před přestavbou (podnož bez věží, dům s jinou výškou) a drží i zbourané haly. Každý dům se proto porovná
s měřením povrchu. Nesedí-li na víc než čtvrtině půdorysu, složí se znovu: rovné plochy střechy se najdou v měření, obrys se srovná
do hlavních směrů domu a hmoty se postaví na sebe (podnož, křídla, věž); šikmá střecha se proloží stanem, pultem nebo jehlanem.
Výstup domy_dnes.pkl: pryc (id z modelu města, které neplatí), zbourano (půdorysy bez domu), casti [dict(p, y, druh, id, …)].
"""
import os
import sys

import cv2
import numpy as np
import shapely
from shapely import STRtree
from shapely.geometry import Polygon

from budovy0 import nacti, pudorys
from hmoty import K, _plny, hmoty, maska, obrys, okno, povrch, rasterizuj, sklon, smer, srovnej, teleso  # noqa: F401
from spolecne import O, OUT, X0, Z0, Z1, uloz, vystup

HRANICE = 1240
NAVIC = ((494, 454),)                         # střechy mimo mapu, které jsou i na snímku; ostatní byly haldy a filmové kulisy (prohlédnuto 2026-12-23)
PRESTAV = ((-1056, 870), (-1052, 866), (-1886, -582))    # domky, kterým model města nechal starou střechu, i když je pod mezí (viz nastavby.py)
MLADE = {(812, -976): 4.6, (-1191, -522): 3.2, (797, -437): 3., (-949, -467): 2.8, (921, -983): 2.8}   # domy mladší než měření povrchu: výška od oka ze snímku


def rozsir(g, H, T, cizi):
    """Dům větší než v mapě: rovná plocha, která na půdorys ve stejné výšce plynule navazuje a není to jiný dům."""
    a, b, c, d = okno(g, 40)
    h, t = H[b:d, a:c], T[b:d, a:c]
    m = maska(g, a, b, c, d) > 0
    od, sk = sklon(h)
    v = h[m & (h - t > 2.6)]
    if len(v) < 200:
        return g
    q, e = np.histogram(v, np.arange(v.min(), v.max() + .8, .4))
    q = np.convolve(q, [1, 1, 1], "same")
    y = e[np.argmax(q)] + .2                             # výška největší rovné plochy domu
    if q.max() < .3 * m.sum():
        return g
    r = ((np.abs(h - y) < .7) & (od < .14) & (h - t > 2.4)).astype(np.uint8)
    for q in cizi:
        r[maska(q.buffer(.6), a, b, c, d) > 0] = 0
    r = cv2.morphologyEx(r | (m & (np.abs(h - y) < 1.6)).astype(np.uint8), cv2.MORPH_OPEN, np.ones((7, 7), np.uint8))
    _, L = cv2.connectedComponents(r)
    k = np.bincount(L[m & (r > 0)], minlength=1)
    if len(k) < 2:
        return g
    r = (L == np.argmax(k[1:]) + 1).astype(np.uint8)
    if (r & ~m).sum() / 4 < 40 or r.sum() / 4 > 2.6 * g.area:
        return g
    r = cv2.morphologyEx(cv2.dilate(r, np.ones((3, 3), np.uint8)), cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    q = [srovnej(p, smer(g), kratka=2.5) for p in obrys(cv2.resize(r, None, fx=4, fy=4, interpolation=cv2.INTER_NEAREST), a, b)]
    q = max(q, key=lambda p: p.area) if q else g
    if _plny(q.buffer(3, join_style="mitre").buffer(-3, join_style="mitre")) > .8:
        q = q.minimum_rotated_rectangle                  # hala: zuby v obrysu jsou od věcí na střeše
    q = shapely.union(q, g).buffer(.3, join_style="mitre").buffer(-.3, join_style="mitre")
    return max(shapely.get_parts(q), key=lambda p: p.area)


def domy_osm():
    """Domy v OSM (prosinec 2026) jako strom mnohoúhelníků: kde je dům v čerstvé mapě, tam hrbolatý povrch nejsou stromy."""
    sys.path.insert(0, "/home/claude/barrandov/gen")
    import geo
    N, W, _ = geo.osm()
    G = []
    for i, (u, t) in W.items():
        if t.get("building") and t["building"] not in ("no", "roof", "carport") and u[0] == u[-1] and len(u) > 3:
            q = geo.pts(N, W[i])
            G.append(Polygon(np.c_[q[:, 0], -q[:, 1]]).buffer(0))
    return STRtree(np.array(G, object))


def porost(d, m, p, osm):
    """Je celá plocha hrbolatá jako koruny stromů? Posuzuje se dva metry od okraje, u malých staveb se nepozná."""
    v = cv2.erode(m.astype(np.uint8), np.ones((9, 9), np.uint8)) > 0
    if v.sum() <= 40 or (d[v] > .25).mean() <= .6:
        return False
    j = osm.query(p, predicate="intersects")
    return not len(j) or shapely.area(shapely.intersection(osm.geometries[j], p)).sum() < .3 * p.area


def nesedi(r, drs):
    """Nesedí dům s měřením? (r = rozdíly výšek v bodech střechy, drs = hrbolatost povrchu.) Velkému smí nesedět čtvrtina, chybějící kus
    dodá nastavby.py; u rodinného domku stačí dvě pětiny a 8 m²: jinak by přízemní tvar zůstal i domu, který má dávno patro.
    U malých staveb musí být povrch hladký, jinak je to strom nad kůlnou."""
    s, m2 = (r > 1.5).mean(), (r > 1.5).sum() / 4
    cely = np.median(r) > 1.1 and (np.abs(r - np.median(r)) < .5).mean() > .6 and len(r) / 4 > 20      # celá střecha stejně vedle
    return s > .25 and m2 > 40 or (s > .4 and m2 > 8 or cely) and (drs[r > 1.1] < .2).mean() > .5


def rozdelene(casti):
    """Hmoty jednoho domu vedle sebe místo na sobě: nižší končí tam, kde začíná vyšší. Dvě stěny v téže rovině by jinak problikávaly."""
    H = {}
    for q in casti:
        H.setdefault(q["zdroj"], []).append(q)
    out = []
    for L in H.values():
        nad = None
        for q in sorted(L, key=lambda q: -q["y"]):
            p = q["p"] if nad is None else shapely.difference(q["p"], nad, grid_size=.001)
            out += [dict(q, p=g) for g in shapely.get_parts(p) if g.geom_type == "Polygon" and g.area > 3 and not g.buffer(-.35).is_empty]
            # hrany splývající na mřížce nechávají ve sjednocení čáry; rozdíl umí jen plochy
            nad = shapely.union_all([g for g in shapely.get_parts(q["p"] if nad is None else shapely.union(nad, q["p"], grid_size=.001)) if g.geom_type == "Polygon"])
    return out


def tela():
    """Tělesa pro budovy.py ve tvaru modelu města: {id: trojúhelníky v UTM}, {id: vlastnosti} a id, která z modelu města vypadnou."""
    if not os.path.exists(OUT + "domy_dnes.pkl"):
        return {}, {}, []
    D = vystup("domy_dnes.pkl")
    B, A = {}, {}
    vrch, cely = {}, {}
    for q in D["casti"]:
        h = q["zdroj"]
        vrch[h] = max(vrch.get(h, 0), q["y"] - q["zem"])
        cely[h] = shapely.union(cely[h], q["p"], grid_size=.001) if h in cely else q["p"]
    for i, q in enumerate(rozdelene(D["casti"])):
        if q.get("pryc"):                                # číslo zůstává obsazené: na ostatní čísla navazují snímky průčelí
            continue
        t = teleso(q)
        k, h = 800000 + i, q["zdroj"]
        B[k] = np.stack([t[..., 0] + O[0], O[1] - t[..., 2], t[..., 1] + 300], -1)
        v, c, s = q["y"] - q["zem"], vrch[h], cely[h].area
        n = max(1, round(v / 3.05)) if v > 7 or s < 240 else 1
        # vzhled a druh určuje celý dům, ne jeho část: podnož má stejnou omítku a okna jako věž nad ní
        A[k] = [(dict(KOD_label="rodinné domy" if s < 260 and c < 10 else "bytové domy" if c > 9.5 else "obchodní zařízení" if s > 140 else "ostatní",
                      POCET_PODLAZI=n, NOVA_BUDOVA=1, DUM=int(h), VYSKA_DOMU=float(c), OBRYS=cely[h]), [])]
        if c > 6:                                        # hmoty jednoho domu mají stropy ve stejných rovinách
            A[k][0][0].update(VYSKA_PATRA=float(np.clip((c - .5) / max(1, round((c - .5) / 3.05)), 2.85, 3.3)), PODLAHA=q["zem"] + .15)
    for i, q in enumerate(vystup("nastavby.pkl") if os.path.exists(OUT + "nastavby.pkl") else []):
        t = teleso(q)
        k = 880000 + i
        B[k] = np.stack([t[..., 0] + O[0], O[1] - t[..., 2], t[..., 1] + 300], -1)
        A[k] = [(dict(KOD_label="nástavba", POCET_PODLAZI=1, NASTAVBA=q["typ"], NAD=q["nad"], BARVA=q.get("barva")), [])]
    return B, A, D["pryc"]


def z_mapy(H, T, drs, vracene, B2, casti, pozdeji, osm):
    """Domy z čerstvé mapy, které po vyřazení starých tvarů nestojí nikde: obrys z mapy, hmoty a výšky z měření.
    Dům mladší než měření povrchu dostane výšku z tabulky MLADE."""
    from zastavba import NE, blizko
    V = [pudorys(np.stack([q[..., 0] - O[0], q[..., 2] - 300, O[1] - q[..., 1]], -1)) for q in vracene]
    J = STRtree(np.array([shapely.make_valid(g) for g in B2 + V + [q["p"] for q in casti] + list(shapely.get_parts(pozdeji))], object))
    out, bez = [], 0
    for g in osm.geometries:
        c = g.centroid
        if g.geom_type != "Polygon" or g.area < 38 or not (X0 + 6 < c.x < HRANICE and Z0 + 6 < c.y < Z1 - 6) or blizko(NE, c):
            continue
        j = J.query(g, predicate="intersects")
        q = shapely.difference(g, shapely.union_all(J.geometries[j]).buffer(.3, join_style="mitre")) if len(j) else g
        q = max(shapely.get_parts(q), key=lambda p: p.area, default=q)
        q = max(shapely.get_parts(q.buffer(-1.2, join_style="mitre").buffer(1.2, join_style="mitre")), key=lambda p: p.area, default=q)
        if q.geom_type != "Polygon" or q.area < max(30, .55 * g.area):
            continue
        a, b, c, d = okno(q)
        m = cv2.erode(maska(q, a, b, c, d), np.ones((3, 3), np.uint8)) > 0
        if m.sum() < 30:
            continue
        h, t = H[b:d, a:c], T[b:d, a:c]
        y0 = float(np.percentile(t[m], 10))
        stoji = (h[m] - t[m] > 2.).mean() > .6
        Q = [e for e in hmoty(h, t, q, a, b, c, d) if e["y"] - y0 > 1.9] if stoji else []
        if stoji and not Q:
            Q = [dict(p=q, y=float(np.percentile(h[m], 60)), druh="plocha")]
        if not Q:                                        # mapa má i bazény, terasy a zbourané domy: bez výšky jen to, co je vidět na snímku
            r = blizko(MLADE, g.centroid)
            bez += r is None
            Q = [dict(p=q, y=y0 + MLADE[r], druh="plocha")] if r else []
        out += [dict(e, zdroj=-1000 - len(out), zem=y0, patro=i) for i, e in enumerate(Q)]
    print("domů z mapy navíc: částí", len(out), "%.0f m2" % sum(e["p"].area for e in out), "bez výšky (bazény, terasy, zbourané)", bez)
    return out


def main():
    H, T = povrch()
    drs, _ = sklon(H, 7)
    f = rasterizuj()
    osm = domy_osm()
    B, _ = nacti("bud3d.pkl")
    S0 = vystup("plochy0.pkl")
    P0 = [p for k, _, p in S0 if k == "dum"]
    pozdeji = shapely.union_all(np.array([q["p"].buffer(1) for q in vystup("nove_domy.pkl")], object))
    pryc, zbour, zmen, zmen_id = [], [], [], []
    for k, q in B.items():
        t = np.stack([q[..., 0] - O[0], q[..., 2] - 300, O[1] - q[..., 1]], -1)
        c = t.reshape(-1, 3)
        if c[:, 0].min() < X0 + 4 or c[:, 0].max() > HRANICE + 60 or c[:, 2].min() < Z0 + 4 or c[:, 2].max() > Z1 - 4:
            continue
        p = pudorys(t)
        if p.is_empty or p.area < 20:
            continue
        a, b, c_, d = okno(p, 3)
        M = np.full((d - b, c_ - a), -999, np.float32)
        f(np.ascontiguousarray(t.reshape(-1, 9).astype(np.float32)), len(t), M, c_ - a, d - b, X0 + a * K, Z0 + b * K, K)
        vn = cv2.erode((M > -900).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
        if vn.sum() < 30:
            continue
        h, z = H[b:d, a:c_][vn], T[b:d, a:c_][vn]
        r = np.abs(h - M[vn])
        les = porost(drs[b:d, a:c_], M > -900, p, osm)
        if (h - z < 1.3).mean() > .8 or les and (r < 1).mean() < .3:   # na místě domu je dnes zem nebo stromy
            pryc.append(k)
            zbour.append(p)
        elif nesedi(r, drs[b:d, a:c_][vn]) and not les or any(p.distance(shapely.Point(q)) < 1.5 for q in PRESTAV):
            pryc.append(k)
            zmen.append(p)
            zmen_id.append(k)
    print("zbourané", len(zbour), "%.0f m2" % sum(p.area for p in zbour), "jiný tvar", len(zmen), "%.0f m2" % sum(p.area for p in zmen))
    s_ = set(pryc)
    B2 = np.array([pudorys(np.stack([q[..., 0] - O[0], q[..., 2] - 300, O[1] - q[..., 1]], -1)) for k, q in B.items() if k not in s_], object)
    tb, tp = STRtree(B2), STRtree(np.array(P0, object))
    casti, dnes_zem, kolik = [], [], {}
    zm = shapely.union_all(np.array(zmen, object)).buffer(.6)
    kusy = []
    for n, p in enumerate(P0):
        x, z = p.centroid.x, p.centroid.y
        if p.area < 25 or not (X0 + 6 < x < HRANICE + 60 and Z0 + 6 < z < Z1 - 6) or shapely.area(shapely.intersection(p, pozdeji)) > .3 * p.area:
            continue
        j = tb.query(p, predicate="intersects")
        if len(j) and shapely.area(shapely.intersection(B2[j], p)).sum() > .3 * p.area:
            q = shapely.intersection(shapely.difference(p, shapely.union_all(B2[j]).buffer(.15)), zm)   # vedle platného modelu jen vyměněný díl
            kusy += [(n, g) for g in shapely.get_parts(q) if g.geom_type == "Polygon" and g.area > 40 and g.buffer(-1.5).area > 6]
            continue
        kusy.append((n, p))
    for n, p in kusy:
        a, b, c, d = okno(p)
        m = cv2.erode(maska(p, a, b, c, d), np.ones((3, 3), np.uint8)) > 0
        if m.sum() < 30:
            continue
        h, t = H[b:d, a:c], T[b:d, a:c]
        if (h[m] - t[m] < 1.3).mean() > .8 or porost(drs[b:d, a:c], m, p, osm):
            dnes_zem.append(p)
            continue
        g = p
        if p.area > 90:
            g = rozsir(p, H, T, [P0[i] for i in tp.query(p.buffer(20)) if i != n] + [B2[i] for i in tb.query(p.buffer(20))])
            if g.area > p.area + 30:
                kolik["rozšířené"] = kolik.get("rozšířené", 0) + 1
                a, b, c, d = okno(g)
                h, t = H[b:d, a:c], T[b:d, a:c]
                m = cv2.erode(maska(g, a, b, c, d), np.ones((3, 3), np.uint8)) > 0
        y0 = float(np.percentile(t[m], 10))
        Q = hmoty(h, t, g, a, b, c, d) or [dict(p=g, y=float(np.percentile(h[m], 70)), druh="plocha")]
        nad = lambda q: float(np.median((h - t)[maska(q["p"], a, b, c, d) > 0])) if q["p"].area > 6 else 0.
        Q = [q for q in Q if q["y"] - y0 > 1.9 and nad(q) > 1.7]
        for i, q in enumerate(Q):
            casti.append(dict(q, zdroj=n, zem=y0, patro=i))
        k = (len(Q), "šikmé" if any(q["druh"] != "plocha" for q in Q) else "")
        kolik[k] = kolik.get(k, 0) + 1
    C = shapely.union_all(np.array([q["p"] for q in casti], object), grid_size=.01)
    vrat = []
    for k, p in zip(zmen_id, zmen):
        q = shapely.difference(p, C.buffer(.5))
        if q.area > .4 * p.area:
            a, b, c, d = okno(p)
            m = maska(q, a, b, c, d) > 0
            if m.any() and np.median((H - T)[b:d, a:c][m]) > 1.8:   # nepokrytý zbytek opravdu stojí
                vrat.append(k)
    pryc = [k for k in pryc if k not in vrat]
    print("ponecháno z modelu města", len(vrat))
    # rovné střechy, které mapa jako dům nemá (teren_dnes.py): haly, sklady, filmové kulisy
    D = np.load(OUT + "domy_navic.npy") if os.path.exists(OUT + "domy_navic.npy") else np.zeros(H.shape, np.uint8)
    D = cv2.morphologyEx(D, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    nv, L, st, _ = cv2.connectedComponentsWithStats(D)
    G = STRtree(np.array([q["p"] for q in casti] + P0 + list(B2) + [pozdeji], object))
    navic = 0
    for i in range(1, nv):
        x, y, w, h_, n = st[i]
        if n < 240 or not any(abs(X0 + (x + w / 2) * K - u) < 14 and abs(Z0 + (y + h_ / 2) * K - v) < 14 for u, v in NAVIC):
            continue
        a, b, c, d = max(x - 6, 0), max(y - 6, 0), min(x + w + 6, D.shape[1]), min(y + h_ + 6, D.shape[0])
        r = cv2.morphologyEx(cv2.dilate((L[b:d, a:c] == i).astype(np.uint8), np.ones((3, 3), np.uint8)), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
        for p in obrys(cv2.resize(r, None, fx=4, fy=4, interpolation=cv2.INTER_NEAREST), a, b):
            q = p.buffer(-3.3).buffer(3.3).minimum_rotated_rectangle
            j = G.query(q, predicate="intersects")
            if len(j):
                q = shapely.difference(q, shapely.union_all(G.geometries[j]).buffer(.3))
                q = max(shapely.get_parts(q), key=lambda g: g.area, default=q)
            if q.geom_type != "Polygon" or q.area < 60 or _plny(q) < .55:
                continue
            m = maska(q, a, b, c, d) > 0
            if m.sum() < 100:
                continue
            y1, y0 = float(np.median(H[b:d, a:c][m])), float(np.percentile(T[b:d, a:c][m], 10))
            if y1 - y0 < 2.3:
                continue
            navic += 1
            casti.append(dict(p=q, y=y1, druh="plocha", zdroj=-navic, zem=y0, patro=0))
    print("domů mimo mapu", navic)
    print("složeno z hmot", kolik, "částí", len(casti), "půdorysů bez domu", len(dnes_zem), "%.0f m2" % sum(p.area for p in dnes_zem))
    casti += z_mapy(H, T, drs, [B[k] for k in vrat], list(B2), casti, pozdeji, osm)
    casti, stare, P1 = stavby_navic(H, T, B, set(pryc), casti, pozdeji)
    pryc += stare
    # kde dům už nestojí, je na zemi to, co ukazuje snímek
    zem = {id(p) for p in dnes_zem}
    for i, (k, kod, p) in enumerate(S0):
        if k == "dum" and id(p) in zem:
            S0[i] = (povrch_misto_domu(p), kod, p)
    import domy_mimo
    zb, S0 = domy_mimo.zbytky(H, T, P1 + [q["p"] for q in casti if not q.get("pryc")] + list(shapely.get_parts(pozdeji)), S0, -2000, paluby())
    casti += zb
    uloz("plochy0.pkl", S0)
    uloz("domy_dnes.pkl", dict(pryc=pryc, zbourano=zbour + dnes_zem, casti=casti))


def stavby_navic(H, T, B, pryc, casti, pozdeji):
    """Přidá stavby, které nemá model ani mapa (domy_mimo.py); vrátí i id domů modelu, na jejichž místě stojí nové."""
    import domy_mimo
    K_ = [k for k in B if k not in pryc]
    P = [pudorys(np.stack([B[k][..., 0] - O[0], B[k][..., 2] - 300, O[1] - B[k][..., 1]], -1)) for k in K_]
    K_, P = [k for k, p in zip(K_, P) if not p.is_empty], [p for p in P if not p.is_empty]
    Q, stare = domy_mimo.postav(H, T, P + [q["p"] for q in casti] + list(shapely.get_parts(pozdeji)), -1000)
    print("staveb mimo model i mapu", len({q["zdroj"] for q in Q}), "%.0f m2, na místě starých" % sum(q["p"].area for q in Q), len(stare))
    n = len(P)
    return [dict(q, pryc=True) if i + n in stare else q for i, q in enumerate(casti)] + Q, [K_[i] for i in stare if i < n], [p for i, p in enumerate(P) if i not in stare]


def paluby():
    """Obrysy dvorů na střechách garáží (uzly/resic.py): zahrady odečtené ze snímku."""
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "uzly"))
    from paluby import ZAHRADY
    return [Polygon(c) for c in ZAHRADY.values()]


def povrch_misto_domu(p):
    """Zeleň, nebo zpevněná plocha na místě zbouraného domu podle barvy leteckého snímku."""
    from znaceni5 import orto5
    c = p.representative_point()
    r = min(max(np.sqrt(p.area) / 3, 2.), 8.)
    im = orto5(c.x - r, c.y - r, int(r * 40)).reshape(-1, 3).astype(float)
    im = im[im.sum(1) > 30]
    if not len(im):
        return "trava"
    b, g, r_ = np.median(im, 0)
    return "trava" if g > b * 1.10 or r_ > b * 1.22 else "zpevnena"


if __name__ == "__main__":
    sys.exit(main())
