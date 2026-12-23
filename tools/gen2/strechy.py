"""Ploché a mírně šikmé střechy domů: spojení dílů, atiky, barva ze snímku a zelené plochy (dvory na garážích, trávník na střeše)."""
import os
from collections import defaultdict

import cv2
import numpy as np
import shapely
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from shapely import STRtree
from shapely.geometry import Polygon

from spolecne import DATA, OUT

KDE_INFRA = (-2048., -1433.6, 409.6)                     # počátek a strana dlaždice infračerveného snímku (0,2 m na bod)
NIZKO = 14.                                              # do této výšky leží snímek střechy na svém místě; výš je kvůli náklonu o metry vedle
_sn = {}


def troj(p):
    """Triangulace polygonu s dírami (GEOS): body a trojúhelníky lícem vzhůru."""
    p = shapely.set_precision(p, .002)
    if p.is_empty or p.area < 1e-3:
        return None
    t = shapely.get_parts(shapely.constrained_delaunay_triangles(p))
    t = t[shapely.area(t) > 1e-5]
    if not len(t):
        return None
    a = shapely.get_coordinates(t).reshape(-1, 4, 2)[:, :3]
    ar = (a[:, 1, 0] - a[:, 0, 0]) * (a[:, 2, 1] - a[:, 0, 1]) - (a[:, 2, 0] - a[:, 0, 0]) * (a[:, 1, 1] - a[:, 0, 1])
    a[ar > 0] = a[ar > 0][:, ::-1]                      # x doprava, z dolů: lícem vzhůru
    P, inv = np.unique(a.reshape(-1, 2).round(4), axis=0, return_inverse=True)
    return P, inv.reshape(-1, 3)


def kusy_strech(t):
    """Skoro vodorovné trojúhelníky spojené hranou jsou jedna střecha: spád ke vpusti ji nesmí rozsekat na schody s atikou.
    Vrátí číslo souvislého kusu pro každý trojúhelník."""
    v = np.round(t.reshape(-1, 3) * 50).astype(np.int64)
    _, v = np.unique(v, axis=0, return_inverse=True)
    v = v.reshape(-1, 3)
    e = np.sort(np.concatenate([v[:, [0, 1]], v[:, [1, 2]], v[:, [2, 0]]]), axis=1)
    _, e = np.unique(e, axis=0, return_inverse=True)
    n = len(t)
    g = coo_matrix((np.ones(3 * n), (np.tile(np.arange(n), 3), n + e.ravel())), shape=(n + e.max() + 1,) * 2)
    return connected_components(g, directed=False)[1][:n]


def _vyrez(im, p, x0, z0, na_metr, okraj):
    """Lineární barvy bodů snímku uvnitř střechy a jejich řádky a sloupce."""
    a, b, c, d = p.bounds
    i0, j0, i1, j1 = int((a - x0) * na_metr), int((b - z0) * na_metr), int((c - x0) * na_metr) + 2, int((d - z0) * na_metr) + 2
    if i0 < 0 or j0 < 0 or i1 > im.shape[1] or j1 > im.shape[0]:
        return None
    m = np.zeros((j1 - j0, i1 - i0), np.uint8)
    for q in shapely.get_parts(p.buffer(-okraj)):
        if q.geom_type == "Polygon" and not q.is_empty:
            cv2.fillPoly(m, [np.round((np.asarray(q.exterior.coords)[:, :2] - (x0 + i0 / na_metr, z0 + j0 / na_metr)) * na_metr - .5).astype(np.int32)], 1)
    v = np.asarray(im[j0:j1, i0:i1])
    m &= (v.max(-1) > 0).astype(np.uint8)
    if m.sum() < 6:
        return None
    r, s = np.nonzero(m)
    v = v[r, s].astype(np.float32)[:, ::-1] / 255
    return np.where(v <= .04045, v / 12.92, ((v + .055) / 1.055) ** 2.4), r + j0, s + i0


def _osluneno(v):
    j = v.mean(1)
    return np.median(v[j > np.percentile(j, 40)], 0)


def barva_strechy(p, y=None):
    """Barva střechy (medián osluněné části). Přednost má pohled přesně shora do fotogrammetrie: letecký snímek je u vysokých domů o metry vedle
    a syté krytiny vybledl. Kde je fotogrammetrie starší než dům (jiná výška povrchu), platí snímek."""
    if "mesh" not in _sn:
        _sn["mesh"], _sn["dsm"] = cv2.imread(DATA + "mesh_top_05.jpg"), np.load(DATA + "mesh_dsm_05.npy", mmap_mode="r")
        _sn["o"] = np.load(OUT + "orto_04.npy", mmap_mode="r")
    r = _vyrez(_sn["mesh"], p, -2160., -1440., 2., .5)
    if r is not None and (y is None or abs(float(np.median(_sn["dsm"][r[1], r[2]])) - 300 - y) < 2.5):
        return .69 * _osluneno(r[0])                       # bílá fólie má v fotogrammetrii 0,9 a ve skutečnosti kolem 0,6
    r = _vyrez(_sn["o"], p, -1843.2, -1228.8, 2.5, .4)
    return None if r is None else _osluneno(r[0]) * .8


def syt(bs):
    """Barva střechy pro shader: šum snímku u šedých střech potlačit, sytou červenou nebo zelenou krytinu nechat."""
    c = (bs.max() - bs.min()) / max(bs.max(), 1e-3)
    k = .5 + .42 * np.clip((c - .22) / .25, 0, 1)
    return np.clip(bs * k + np.mean(bs) * (1 - k), .04, .68)


def _infra(i, j):
    if (i, j) not in _sn:
        f = DATA + "infra/i_%d_%d.jpg" % (i, j)
        if len(_sn) > 12:
            _sn.pop(next(k for k in _sn if not isinstance(k, str)))
        _sn[i, j] = cv2.imread(f) if os.path.exists(f) else None
    return _sn[i, j]


# dvory na střeše garáže, které se v době infračerveného snímku teprve osazovaly: trávník všude kromě cestiček {dům: [body osy]}
ZAHRADY = {332675: [(-838.5, 557.1), (-821.1, 557.4), (-817.5, 559.4), (-815.2, 565.4), (-812, 571.3), (-809.3, 575.4), (-807.9, 581.4)]}


def zelen(p, nad_zemi, dum=None):
    """Živá zeleň na střeše z infračerveného snímku: skvrny na nízkých podnožích, na vysoké střeše jen všechno, nebo nic."""
    if dum in ZAHRADY and nad_zemi < NIZKO:
        return shapely.difference(p.buffer(-.4), shapely.LineString(ZAHRADY[dum]).buffer(.8))
    q = p.buffer(-.8 if nad_zemi < NIZKO else -1.6)
    if q.is_empty or p.area < 45:
        return None
    x0, z0, x1, z1 = q.bounds
    ox, oz, S = KDE_INFRA
    i, j = int(((x0 + x1) / 2 - ox) // S), int(((z0 + z1) / 2 - oz) // S)
    im = _infra(i, j)
    if im is None:
        return None
    ox, oz = ox + i * S, oz + j * S
    a0, b0, a1, b1 = (int(v) for v in (max(0, (x0 - ox) * 5), max(0, (z0 - oz) * 5), min(2048, (x1 - ox) * 5), min(2048, (z1 - oz) * 5)))
    if a1 - a0 < 6 or b1 - b0 < 6:
        return None
    I = im[b0:b1, a0:a1].astype(np.float32)
    x, z = np.meshgrid(ox + (np.arange(a0, a1) + .5) / 5, oz + (np.arange(b0, b1) + .5) / 5)
    m = shapely.contains_xy(q, x, z)
    n = cv2.blur((I[..., 2] - I[..., 1]) / np.maximum(I[..., 2] + I[..., 1], 20), (3, 3)) > .12
    podil = float(n[m].mean()) if m.any() else 0.
    if nad_zemi >= NIZKO:
        return p.buffer(-.5, join_style="mitre") if podil > .45 else None
    if podil < .12:
        return None
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
    n = cv2.morphologyEx(cv2.morphologyEx((n & m).astype(np.uint8), cv2.MORPH_CLOSE, k), cv2.MORPH_OPEN, k)
    G = []
    for c in cv2.findContours(n, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0]:
        if len(c) > 20 and cv2.contourArea(c) > 75:
            g = Polygon(c[:, 0] / 5. + (ox + (a0 + .5) / 5, oz + (b0 + .5) / 5)).buffer(0).simplify(.22)
            G += [h for h in shapely.get_parts(g) if h.geom_type == "Polygon" and h.area > 3]
    return shapely.intersection(shapely.union_all(G), p) if G else None


def kresli(strechy, cell, T, DRUH, zem):
    """Nakreslí střechy do buněk; vrátí počet atik a plochu zelených střech."""
    SP = np.array([s["p"] for s in strechy], object)
    st = STRtree(SP)
    otec = list(range(len(SP)))

    def kor(a):
        while otec[a] != a:
            otec[a] = otec[otec[a]]
            a = otec[a]
        return a
    for a, b in zip(*st.query(SP, predicate="dwithin", distance=.06)):
        if a < b and abs(strechy[a]["y"] - strechy[b]["y"]) < .3 and strechy[a]["a"] and strechy[b]["a"]:      # díly jedné šikmé střechy mají stejné y
            otec[kor(a)] = kor(b)
    G = defaultdict(list)
    for a in range(len(SP)):
        G[kor(a)].append(a)
    natik, trava, pod_zemi, kusy = 0, 0., 0, {}

    def vodorovne(si, p, vy, sn, druh, bi, kam=0.):
        q = troj(p)
        if q:
            si.pridej(np.c_[q[0][:, 0], vy(q[0]) - sn + kam, q[0][:, 1]], q[0] - np.floor(q[0].min(0)), [0, 1, 0], DRUH[druh], bi, q[1])
    for g in G.values():
        cel = shapely.union_all(np.array([SP[a].buffer(.04, join_style="mitre") for a in g], object)).buffer(-.04, join_style="mitre")
        vel = cel.area > 45 and strechy[g[0]]["a"]
        vys = [SP[b] for a in g for b in st.query(SP[a], predicate="dwithin", distance=.06) if strechy[b]["y"] > strechy[a]["y"] + .5] if vel else []
        vys = shapely.union_all(np.array(vys, object)).buffer(.04, join_style="mitre") if vys else Polygon()
        vnitr = shapely.intersection(shapely.union(cel, vys).buffer(-.30, join_style="mitre"), cel) if vel else None      # u stěny vyšší hmoty atika není
        for a in g:
            s = strechy[a]
            si = cell[s["c"]]
            f_, U = s.get("f"), s.get("U", s["p"])
            c = shapely.get_coordinates(U)
            if f_ is None and s["y"] < np.min(zem(c[:, 0], c[:, 1])) - .05:
                pod_zemi += 1                            # dno hmoty pod terénem nikdo neuvidí
                continue
            if s.get("kus") is None or s["kus"] not in kusy:
                z = zelen(U, s["y"] - float(np.min(zem(c[:, 0], c[:, 1]))), s["b"])
                bs = barva_strechy(U if z is None else U.difference(z), s["y"])
                bz = barva_strechy(z, s["y"]) if z is not None else None
                kusy[s.get("kus")] = (z, np.array([.24, .24, .235]) if bs is None else bs, np.clip(np.array([.09, .115, .05]) if bz is None else bz, (.055, .085, .03), (.17, .19, .09)))
                trava += 0 if z is None else z.area
            z, bs, bz = kusy[s.get("kus")]
            vy = (lambda c_, f_=f_: c_[:, 0] * f_[0] + c_[:, 1] * f_[1] + f_[2]) if f_ else (lambda c_, y_=s["y"]: np.full(len(c_), y_))
            bi = T.barva(syt(bs))
            sn = (.42 if U.area > 90 else .15) if vel and not vnitr.is_empty else 0.
            pv = s["p"].intersection(vnitr) if sn else s["p"]
            if z is not None:
                vodorovne(si, pv.intersection(z), vy, sn, "zelen", T.barva(bz), .03)
                pv = pv.difference(z)
            vodorovne(si, pv, vy, sn, "plocha", bi)
            if not sn:
                continue
            vodorovne(si, s["p"].difference(vnitr), vy, 0., "atika", 5 if s["a"] else 3)
            # vnitřní líc atiky
            hr = shapely.difference(s["p"].intersection(shapely.boundary(vnitr)), vys.buffer(.03))
            if hr.geom_type in ("MultiLineString", "GeometryCollection") and not hr.is_empty and any(x.geom_type == "LineString" for x in shapely.get_parts(hr)):
                hr = shapely.line_merge(hr)
            for ls in shapely.get_parts(hr):
                if ls.geom_type != "LineString":
                    continue
                cc = np.asarray(ls.coords)
                for a_, b_ in zip(cc[:-1], cc[1:]):
                    e = b_ - a_
                    L = float(np.hypot(*e))
                    if L < .05:
                        continue
                    nv = np.array([e[1], -e[0]]) / L
                    mm = (a_ + b_) / 2 + nv * .05
                    if not shapely.contains_xy(vnitr, mm[0], mm[1]):
                        nv = -nv
                    ya, yb = vy(np.array([a_, b_]))
                    xyz = np.array([[a_[0], ya, a_[1]], [b_[0], yb, b_[1]], [b_[0], yb - sn, b_[1]], [a_[0], ya - sn, a_[1]]])
                    o = np.cross(xyz[1] - xyz[0], xyz[2] - xyz[0]) @ [nv[0], 0, nv[1]] > 0
                    si.pridej(xyz, np.array([[0, 0], [L, 0], [L, sn], [0, sn]]), [nv[0], 0, nv[1]], DRUH["hladka"], bi, [[0, 1, 2], [0, 2, 3]] if o else [[0, 2, 1], [0, 3, 2]])
            natik += 1
    print("dna hmot pod terénem", pod_zemi, "zelené střechy %.0f m2" % trava)
    return natik
