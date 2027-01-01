"""Přiřadí plochám materiál a připraví snížené obrubníky. (první verze: podle tříd a OSM)"""
import sys

import numpy as np
import shapely
from shapely import STRtree

sys.path.insert(0, "/home/claude/barrandov/gen")
import geo  # noqa: E402

from hriste_povrch import barva  # noqa: E402
from mat import DIRA, M  # noqa: E402
from spolecne import OUT, T, X0, X1, Z0, Z1, uloz, vystup  # noqa: E402

POVRCH = {"asphalt": "chodnik", "paving_stones": "parketa", "concrete": "beton", "concrete:plates": "beton", "sett": "kostky", "cobblestone": "kostky", "unhewn_cobblestone": "kostky",
          "compacted": "mlat", "fine_gravel": "mlat", "gravel": "mlat", "unpaved": "mlat", "dirt": "hlina", "ground": "hlina", "grass": "trava", "earth": "hlina", "sand": "pisek"}


def osm_cesty():
    N, W, R = geo.osm()
    L, A = [], []
    for i, (n, t) in W.items():
        h = t.get("highway")
        if not h or h in ("proposed", "construction", "corridor") or t.get("area") == "yes":
            continue
        p = geo.pts(N, W[i])
        if len(p) < 2:
            continue
        p = np.c_[p[:, 0], -p[:, 1]]
        if p[:, 0].max() < X0 or p[:, 0].min() > X1 or p[:, 1].max() < Z0 or p[:, 1].min() > Z1:
            continue
        L.append(shapely.LineString(p))
        A.append(dict(t, id=i))
    return np.array(L, object), A


def trat_materialy(out):
    """Tramvajové těleso: rozdělit napříč tam, kde se mění svršek (svrsek.py), na štěrk, trávník, panely, dlažbu a kostky."""
    from scipy.spatial import cKDTree
    from koleje import typ_v
    from smycky import KOLEJE
    O = vystup("osy.pkl")
    body, druh, rezy, osa = [], [], [], []
    for k in KOLEJE:
        o = O[k]
        s = np.arange(0, o["s"][-1], .5)
        P = np.c_[np.interp(s, o["s"], o["P"][:, 0]), np.interp(s, o["s"], o["P"][:, 1])]
        t = np.gradient(P, axis=0)
        t /= np.maximum(np.hypot(*t.T)[:, None], 1e-9)
        n = np.c_[-t[:, 1], t[:, 0]]
        T_ = np.array([typ_v(v, k) for v in s])
        for i in np.flatnonzero(T_[1:] != T_[:-1]) + 1:
            rezy.append(shapely.LineString([P[i] - n[i] * 14, P[i] + n[i] * 14]))
        body.append(P)
        druh.append(T_)
        osa.append(shapely.LineString(P))
    t, druh = cKDTree(np.concatenate(body)), np.concatenate(druh)
    osa = shapely.union_all(osa)
    tr = STRtree(rezy)
    o = []
    for m, p in out:
        if m != M["sterk"] or shapely.distance(p, osa) > 20:
            o.append((m, p))
            continue
        j = tr.query(p, predicate="intersects")
        kusy = shapely.get_parts(shapely.polygonize([shapely.union_all([shapely.boundary(p)] + [shapely.intersection(rezy[i], p.buffer(.01)) for i in j], grid_size=.004)])) if len(j) else [p]
        for q in kusy:
            c = q.representative_point()
            if not p.contains(c):
                continue
            r, i = t.query([c.x, c.y])
            o.append((M[druh[i]] if r < 9 else m, q))
    return o


def pred_portaly(out):
    """V zářezu před tunelem vede až k ústí jen trať a po stranách dlážděný chodníček (mapa tam nechává proužky trávníku)."""
    from koleje import tvary, typ_v
    from stanice_tvary import ZAREZY
    V = tvary()
    for jm, z in ZAREZY.items():
        s = np.linspace(z["portal"] - 24, z["portal"] + 24, 49)
        pas = lambda e: shapely.Polygon(V.xz(np.r_[np.c_[s, V.eb(s) / 2 + e], np.c_[s, V.eb(s) / 2 - e][::-1]]))
        g = shapely.intersection(V.vnitrek(jm), pas(8.))
        trat = shapely.intersection(g, shapely.Polygon(V.xz(np.r_[np.c_[s, np.full(49, 1.75)], np.c_[s, V.eb(s) - 1.75][::-1]])))
        o = []
        for k, p in out:
            if p.intersects(g):
                o += [(k, q) for q in shapely.get_parts(shapely.difference(p, g, grid_size=.002)) if q.geom_type == "Polygon" and q.area > .01]
            else:
                o.append((k, p))
        out = o
        for m, q in ((M[typ_v(z["portal"] - z["smer"] * 12)], trat), (M["dlazdice"], shapely.difference(g, trat, grid_size=.002))):
            out += [(m, r) for r in shapely.get_parts(shapely.set_precision(q, .002)) if r.geom_type == "Polygon" and r.area > .01]
    return out


def zalivy(out):
    """Zastávkové zálivy z žulových kostek (zastavky.py je poznalo podle zrnitosti na snímku)."""
    import os
    from spolecne import OUT
    if not os.path.exists(OUT + "zalivy.pkl"):
        return out
    Z = [z[0] for z in vystup("zalivy.pkl") if z[4]]
    if not Z:
        return out
    t = STRtree(Z)
    U = np.array(Z, object)
    o = []
    for k, p in out:
        j = t.query(p, predicate="intersects") if k == M["asfalt"] else []
        if not len(j):
            o.append((k, p))
            continue
        u = shapely.union_all(U[j])
        o += [(k, q) for q in shapely.get_parts(shapely.difference(p, u, grid_size=.002)) if q.geom_type == "Polygon" and q.area > .01]
        o += [(M["kostky"], q) for q in shapely.get_parts(shapely.intersection(p, u, grid_size=.002)) if q.geom_type == "Polygon" and q.area > .01]
    return o


def vladne(h, vse):
    """Platí povrch z mapy pro celou plochu? h = délky cest podle povrchu, vse = délka všech cest v ploše.

    Metr hliněné pěšiny, která na chodník jen ústí, neudělá hliněný celý chodník."""
    x = max(h, key=h.get)
    return h[x] > (.5 if x in ("hlina", "mlat", "trava", "pisek") else .25) * vse


def hriste(tri):
    """Hřiště a sportoviště: povrch ze snímku (hriste_povrch.py) místo jednotného koberce; písek a guma se vykrojí i z trávníku kolem prvků.

    Bere a vrací trojice (druh, materiál, plocha); co je určené ze snímku, má druh „hotovo“."""
    H = vystup("hriste_povrch.pkl")
    P, K = np.array([p for _, p in H], object), np.array([k for k, _ in H])
    t = STRtree(P)
    o = []
    for d, m, p in tri:
        if d not in ("hriste", "trava", "pole", "les", "zpevnena", "piskoviste"):
            o.append((d, m, p))
            continue
        j = t.query(p, predicate="intersects")
        j = j if d == "hriste" else j[K[j] != "trava"]
        if len(j):
            for i in j:
                o += [("hotovo", M[K[i]], q) for q in shapely.get_parts(shapely.intersection(p, P[i], grid_size=.002)) if q.geom_type == "Polygon" and q.area > .01]
            p = shapely.difference(p, shapely.union_all(P[j]), grid_size=.002)
        m = M["trava"] if d == "hriste" else m
        o += [(d, m, q) for q in shapely.get_parts(p) if q.geom_type == "Polygon" and q.area > .01]
    return o


def svahy_zeleznice(S):
    """Strmé svahy uvnitř drážního pozemku: mapa celý pozemek vede jako kolejiště, štěrk ale leží jen pod kolejemi a svah je zarostlý."""
    import cv2
    H = np.load(OUT + "vyska.npy").astype(np.float32)
    gx, gz = (cv2.Sobel(H, cv2.CV_32F, *d, ksize=3) / 8 for d in ((1, 0), (0, 1)))
    s = cv2.GaussianBlur(np.degrees(np.arctan(np.hypot(gx, gz))), (0, 0), 1.2)
    m = (s > 24) & (np.load(OUT + "trida.npy", mmap_mode="r")[1::2, 1::2][:H.shape[0], :H.shape[1]] == T["zeleznice"] + 1)
    R = []
    for j in np.nonzero(m.any(1))[0]:                    # řádek po řádku souvislé běhy
        d = np.flatnonzero(np.diff(np.r_[0, m[j].astype(np.int8), 0]))
        R += [shapely.box(a + X0, j + Z0, b + X0, j + Z0 + 1) for a, b in zip(d[::2], d[1::2])]
    g = shapely.union_all(R).buffer(1.2).buffer(-1.5).simplify(.45)
    kol = shapely.union_all([shapely.LineString(p) for p, *_ in vystup("vlakove_osy.pkl")]).buffer(2.3)
    return shapely.union_all([p for p in shapely.get_parts(g.difference(kol)) if p.area > 25])


def zlab_u_trati(out, S):
    """Úzký pás betonu těsně podél koleje (žlab, kabelovod) je na uličních fotkách v rovině se štěrkem a stejně tmavý jako on, ne světlý obrubník."""
    from scipy.spatial import cKDTree
    from stavby_zaklad import Trat
    t = cKDTree(Trat().P)
    tr = shapely.union_all([p for d, _, p in S if d == "trat"]).buffer(.2)
    shapely.prepare(tr)
    o, n = [], 0.
    for m, p in out:
        if m == M["beton"] and p.length > 16 and 2 * p.area / p.length < 1.1 and tr.intersects(p) and t.query(p.representative_point().coords[0])[0] < 7 and p.exterior.intersection(tr).length > .3 * p.length:
            m, n = M["zlab"], n + p.length / 2
        o.append((m, p))
    print("žlab podél trati: %d m" % n)
    return o


def main():
    import dlazba
    import dlazba_fotky
    import lesni_zem
    import strisky
    stani = list(strisky.obrysy().values())
    volne = shapely.union_all([g for _, g in stani]).buffer(.3)
    sede = dlazba.asfaltove()
    S = vystup("plochy.pkl")
    L, A = osm_cesty()
    pesi = np.array([a["highway"] in ("footway", "path", "pedestrian", "steps", "cycleway", "platform", "living_street") for a in A])
    vuz = np.array([a["highway"] not in ("footway", "path", "pedestrian", "steps", "cycleway", "platform") for a in A])
    tp = STRtree(L)
    P = np.array([s[2] for s in S], object)
    out = []
    qi, qj = tp.query(P, predicate="intersects")
    od = np.searchsorted(qi, np.arange(len(P) + 1))
    for k, (t, kod, p) in enumerate(S):
        w = qj[od[k]:od[k + 1]]
        m = {"trava": "trava", "les": "les", "pole": "pole", "vozovka": "asfalt", "parkoviste": "asfalt", "chodnik": "chodnik", "trat": "sterk", "zpevnena": "beton",
             "hriste": "umela", "voda": "dno", "stavba": "beton", "dum": "beton", "zeleznice": "sterk"}.get(t)
        if t in ("chodnik", "zpevnena") and len(w):
            h, vse = {}, 1e-6
            for q in w[pesi[w]]:
                s, d_ = POVRCH.get(A[q].get("surface", "")), L[q].intersection(p).length
                vse += d_
                if s:
                    h[s] = h.get(s, 0) + d_
            if h and vladne(h, vse):
                m = max(h, key=h.get)
            elif dlazba.klic(p) in sede:
                m = "asfalt"                             # mapa povrch neuvádí a na snímku je šedý jako vozovka: u chodníků se značkou je to ze tří čtvrtin asfalt
        if t == "vozovka" and len(w):
            h = {}
            for q in w[vuz[w]]:
                s = POVRCH.get(A[q].get("surface", ""))
                if s:
                    h[s] = h.get(s, 0) + L[q].intersection(p).length
            if h:
                x = max(h, key=h.get)
                m = {"chodnik": "asfalt"}.get(x, x)
        if t == "pole" and p.area > 300 and p.centroid.x < 1240:
            c = barva(p, 200)                            # „orná půda“ světlá a šedá je štěrkový dvůr nebo skládka materiálu
            if c is not None and c[0] > 62 and c[1] < 4.5:
                m = "mlat"
        if t == "dum" and volne.intersects(p) and volne.intersection(p).area > .5 * p.area:      # pod volnou střechou není podlaha domu
            m = next(strisky.POVRCH[d] for d, g in stani if g.intersects(p))
        if kod == 795 and p.area < 9:                    # ochranné ostrůvky přechodů jsou dlážděné, i když je v dubnu kryje špína
            m = "ruzova"
        m = {797: "hlina", 799: "hlina", 798: "mlat", 794: "sterk"}.get(kod, m)          # pěšiny a mlatové cesty (druhy.py, zastavba.py)
        out.append((M[m], p))
    tri = dlazba.pouzij(hriste([(s[0], *q) for s, q in zip(S, out)]), M)           # povrch hřišť a barva dlažby ze snímku
    out = zlab_u_trati(zalivy(pred_portaly(trat_materialy([q[1:] for q in tri]))), S)
    sv = svahy_zeleznice(S)
    shapely.prepare(sv)
    dr = [(m, p) for m, p in out if m == M["sterk"] and sv.intersects(p)]
    out = [(m, p) for m, p in out if not (m == M["sterk"] and sv.intersects(p))]
    for m, p in dr:
        for mm, g in ((m, shapely.difference(p, sv, grid_size=.002)), (M["louka"], shapely.intersection(p, sv, grid_size=.002))):
            out += [(mm, q) for q in shapely.get_parts(g) if q.geom_type == "Polygon" and q.area > .01]
    print("zarostlé svahy u železnice: %.0f m2" % sv.area)
    out = dlazba_fotky.pouzij(lesni_zem.pouzij(out, M))
    out = [(M["trava"] if m == M["pole"] and 2 * p.area / p.length < 3. and p.area < 400 else m, p) for m, p in out]      # úzký pruh „orné půdy“ u trati a silnice je trávník
    diry = [s[2] for s in S if s[1] == 1999]
    if diry:
        diry = shapely.union_all(diry).buffer(.001)
        shapely.prepare(diry)
        out = [(DIRA if diry.contains(shapely.point_on_surface(p)) else m, p) for m, p in out]
    uloz("povrchy.pkl", out)
    R = shapely.union_all(P[[s[0] in ("vozovka", "parkoviste") for s in S]], grid_size=.01)
    hr = shapely.boundary(R)
    sn = []
    for g, a in zip(L, A):
        x = shapely.intersection(g, hr)
        if x.is_empty:
            continue
        pe = a["highway"] in ("footway", "path", "cycleway", "steps", "pedestrian")
        r = 1.9 if a.get("footway") == "crossing" or a.get("crossing") else 1.2 if pe else 3.0
        sn += [(c[0], c[1], r) for c in shapely.get_coordinates(x)]
    uloz("snizeni.pkl", np.array(sn))
    print("ploch", len(out), "snížení", len(sn))


if __name__ == "__main__":
    main()
