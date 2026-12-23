"""Nástavby, které 3D model města nemá: ustoupená patra, strojovny, jehlany, světlíky a vzduchotechnika na domech, jejichž zbytek sedí.

Složený model (platné domy modelu města + domy z měření) se porovná s modelem povrchu. Souvislý kus, kde je skutečnost o víc než 1,2 m výš
a který byl na snímku opravdu součást domu (tabulka POTVRZENO), dostane vlastní hmotu stojící na střeše. Patro má okna jako dům pod ním,
technika jsou skříně podle výšek bez oken. Výstup nastavby.pkl: [dict(p, y, druh, dno, zem, typ, dum, …)].
"""
import sys

import cv2
import numpy as np
import shapely
import shapely.affinity
from shapely.geometry import Point, Polygon

from budovy0 import nacti, pudorys
from domy_dnes import HRANICE, rozdelene
from hmoty import K, _jemne, maska, obrys, okno, povrch, rasterizuj, smer, stan, teleso
from spolecne import O, X0, Z0, Z1, uloz, vystup

# kruhové světlíky a kupole, u kterých měření vidí skrz sklo: (x, z, poloměr, výška nad střechou)
KUPOLE = ((-277.9, -268.3, 4.9, 1.9),)
# Nálezy prohlédnuté na snímku 5 cm (2026-12-23) a jejich druh; ostatní byly stromy, zahrady ve stínu, auta na střeše garáže, ochozy a terasy.
POTVRZENO = {
    (-392, 716): "sikma", (-549, 397): "sikma", (-776, -361): "sikma", (-1694, 500): "sikma",
    (-1071, -424): "sikma", (487, -11): "sikma", (-255, -1009): "sikma", 
    (494, -516): "patro", (-1350, 864): "patro", (-490, 756): "patro", (-1643, 660): "patro",
    (666, 370): "technika", (957, 406): "technika", (684, 402): "technika", (-15, 111): "technika", (-594, 240): "technika", (1066, 371): "technika",
    (1045, 351): "technika", (968, 282): "technika", (667, 404): "technika", (1109, 423): "technika", (1000, 330): "technika", (815, 507): "technika",
    (-962, 367): "sklo", (-820, 349): "strojovna", (-889, 358): "sklo", (674, -242): "sklo", (165, -340): "solar",
    (-114, -20): "strojovna", (-733, 379): "strojovna", (547, -267): "strojovna", (767, 236): "strojovna", (801, 279): "strojovna",
    (672, 276): "strojovna", (85, -252): "strojovna", (-1023, 383): "strojovna", (124, -472): "strojovna", (788, -252): "strojovna", (666, -520): "strojovna"}


def jehlan(x, z, uhel, W, V, S, J, roh, y0, y1, barva):
    """Věžička s jehlanovou střechou nad výkrojem domu: vrchol, natočení, vzdálenost krajů na čtyři strany, vnitřní roh, výška okapu a vrcholu."""
    v, u = np.array([np.cos(uhel), np.sin(uhel)]), np.array([-np.sin(uhel), np.cos(uhel)])
    s = np.array([x, z])
    p = Polygon([s - v * W - u * S, s + v * V - u * S, s + v * V + u * roh[1], s + v * roh[0] + u * roh[1], s + v * roh[0] + u * J, s - v * W + u * J])
    return dict(p=p, druh="jehlan", y=y1, y0=y0, dy=y1 - y0, s=s, u=u, v=v, L=max(S, J), W=max(W, V), barva=barva)


# věž s měděnou střechou na nároží obchodního centra u Chaplinova náměstí (tvar ze snímku, výšky z měření)
RUCNE = (jehlan(-602.4, 562.5, -.105, 5.1, 4., 4.5, 5.7, (.5, .1), 50.7, 57.4, [.20, .31, .28]),)


def slozeny(H):
    """Model domů shora: výška, číslo domu a souřadnice trojúhelníků pohromadě ve stejné mřížce jako měření."""
    f, D = rasterizuj(), vystup("domy_dnes.pkl")
    B, _ = nacti("bud3d.pkl")
    pryc = set(D["pryc"])
    M, I = np.full(H.shape, -999, np.float32), np.full(H.shape, -1, np.int32)
    P = {}

    def pridej(t, k):
        a, b = max(int((t[..., 0].min() - X0) / K) - 1, 0), max(int((t[..., 2].min() - Z0) / K) - 1, 0)
        c, d = min(int((t[..., 0].max() - X0) / K) + 2, H.shape[1]), min(int((t[..., 2].max() - Z0) / K) + 2, H.shape[0])
        if c - a < 2 or d - b < 2:
            return
        m = np.full((d - b, c - a), -999, np.float32)
        f(np.ascontiguousarray(t.reshape(-1, 9).astype(np.float32)), len(t), m, c - a, d - b, X0 + a * K, Z0 + b * K, K)
        w = m > M[b:d, a:c]
        M[b:d, a:c][w] = m[w]
        I[b:d, a:c][w] = k
    for k, q in B.items():
        if k in pryc:
            continue
        t = np.stack([q[..., 0] - O[0], q[..., 2] - 300, O[1] - q[..., 1]], -1)
        if t[..., 0].min() < X0 + 4 or t[..., 0].max() > HRANICE + 60 or t[..., 2].min() < Z0 + 4 or t[..., 2].max() > Z1 - 4:
            continue
        pridej(t, k)
        P[k] = pudorys(t)
    for i, q in enumerate(rozdelene(D["casti"])):        # stejná čísla jako v domy_dnes.tela()
        pridej(teleso(q), 800000 + i)
        P[800000 + i] = q["p"]
    return M, I, P


def iou(a, b):
    return shapely.area(shapely.intersection(a, b)) / shapely.area(shapely.union(a, b))


def kvadr(p, uh):
    """Obdélník ve směru domu, nebo v nejlepším vlastním směru, když sedí zřetelně lépe."""
    c = p.centroid
    r = shapely.affinity.rotate(shapely.box(*shapely.affinity.rotate(p, -uh, origin=c, use_radians=True).bounds), uh, origin=c, use_radians=True)
    q = p.minimum_rotated_rectangle
    r = q if iou(q, p) > iou(r, p) + (.06 if p.area > 30 else .25) else r
    k = np.sqrt(np.clip(p.area / r.area, .6, 1.))        # výběžky a roztřepené kraje obdélník nezvětšují
    return shapely.affinity.scale(r, k, k)


def skrine(h, m, yb, uh, a, b, g):
    """Vzduchotechnika: nízká základna a na ní vyšší skříně podle výšek v měření."""
    out = []
    for pod in (.8, 2., 3.4):
        r = cv2.morphologyEx(((h > yb + pod) & m).astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
        n, L, st, _ = cv2.connectedComponentsWithStats(r, connectivity=4)
        for i in range(1, n):
            if st[i, 4] < 14:
                continue
            v = h[L == i]
            v = v[v < yb + pod + 1.6]
            for p in obrys(cv2.resize((L == i).astype(np.uint8), None, fx=4, fy=4, interpolation=cv2.INTER_NEAREST), a, b):
                q = shapely.intersection(kvadr(p, uh), g)
                out += [dict(p=e, y=float(np.percentile(v, 60)) if len(v) else yb + pod + .5, druh="plocha") for e in shapely.get_parts(q) if e.geom_type == "Polygon" and e.area > 3]
    return out


def tvar(typ, h, maska_, yb, yh, uh, a, b, c, d, g0):
    """Části jedné nástavby daného druhu."""
    if typ == "technika":
        return skrine(h, maska_ > 0, yb, uh, a, b, g0)
    Q = []
    for p in obrys(_jemne(maska_, maska(g0, a, b, c, d, 4)), a, b):
        for g in shapely.get_parts(shapely.intersection(kvadr(p, uh), g0.buffer(.02))):
            if g.geom_type != "Polygon" or g.area < 5 or g.buffer(-.6).is_empty:
                continue
            z = stan(h, g, a, b, c, d) if typ in ("sikma", "sklo") else None
            if z and z[0] != "plocha" and abs(z[1]["dy"]) > .3:
                Q.append(dict(p=g, druh=z[0], y=float(z[1]["y0"] + max(z[1]["dy"], 0)), **z[1]))
            else:
                Q.append(dict(p=g, y=float(np.median(h[(maska(g, a, b, c, d) > 0) & (maska_ > 0)])), druh="plocha"))
    return Q


def main():
    H, T = povrch()
    M, I, P = slozeny(H)
    dum = (M > -900).astype(np.uint8)
    volne = cv2.erode(dum, np.ones((3, 3), np.uint8))
    for g in [d["p"].buffer(2) for d in vystup("nove_domy.pkl")]:    # postavené až po měření povrchu
        a, b, c, d = okno(g)
        volne[b:d, a:c][maska(g, a, b, c, d) > 0] = 0
    volne[:, int((HRANICE - X0) / K):] = 0
    R = np.where(volne > 0, H - cv2.dilate(M, np.ones((3, 3), np.uint8)), 0)
    n, L, st, ce = cv2.connectedComponentsWithStats(cv2.morphologyEx((R > 1.2).astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)))
    out, kolik, nove = [], {}, []
    for i in range(1, n):
        x, y, w, h_, s = st[i]
        if s < 32:
            continue
        cx, cz = X0 + (ce[i][0] + .5) * K, Z0 + (ce[i][1] + .5) * K
        typ = min(((np.hypot(cx - u, cz - v), t) for (u, v), t in POTVRZENO.items()))
        if typ[0] > 3.5:
            nove.append((s / 4, round(cx), round(cz)))
            continue
        typ = typ[1]
        a, b, c, d = max(x - 10, 0), max(y - 10, 0), min(x + w + 10, H.shape[1]), min(y + h_ + 10, H.shape[0])
        l = L[b:d, a:c] == i
        h, m0, t = H[b:d, a:c], M[b:d, a:c], T[b:d, a:c]
        e = cv2.erode(l.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
        yb, yh = float(np.median(m0[l])), float(np.median(h[e if e.any() else l]))
        k = int(np.bincount(np.maximum(I[b:d, a:c][l], 0)).argmax())
        # skutečný kraj: polovina výšky mezi střechou modelu a nástavbou
        q = ((h > yb + max(.6, .5 * (yh - yb))) & (np.abs(m0 - yb) < 1.) & (dum[b:d, a:c] > 0)).astype(np.uint8)
        _, LL = cv2.connectedComponents(q, connectivity=4)
        o = np.bincount(LL[l & (q > 0)], minlength=2)
        if not o[1:].any():
            continue
        for f in tvar(typ, h, (LL == 1 + int(o[1:].argmax())).astype(np.uint8), yb, yh, smer(P[k]), a, b, c, d, P[k]):
            if f["y"] > yb + .5:
                kolik[typ] = kolik.get(typ, 0) + 1
                out.append(dict(f, typ=typ, dno=yb - .06, zem=float(np.median(t[l])), nad=k))
    for x, z, r, v in KUPOLE:
        j, i = int((z - Z0) / K), int((x - X0) / K)
        out.append(dict(p=Point(x, z).buffer(r, quad_segs=6), y=float(M[j, i]) + v, druh="plocha", typ="sklo", dno=float(M[j, i]) - .06, zem=float(T[j, i]), nad=int(I[j, i])))
    for q in RUCNE:
        c = q["p"].representative_point()
        j, i = int((c.y - Z0) / K), int((c.x - X0) / K)
        k = int(I[j, i])
        out.append(dict(q, p=shapely.intersection(q["p"], P[k]), typ="sikma", dno=float(M[j, i]) - .06, zem=float(T[j, i]), nad=k))
    print("nástaveb", len(out), "%.0f m2" % sum(q["p"].area for q in out), kolik, "neposouzených", len(nove), sorted(nove)[-4:])
    uloz("nastavby.pkl", out)


if __name__ == "__main__":
    sys.exit(main())
