"""Povrch buňky: plochy → trojúhelníky se skutečnými hranami, obrubníky a zdmi.

python3 tin.py vse | python3 tin.py i j [i j …]   (buňka i,j = x // 128, z // 128)
"""
import ctypes
import os
import subprocess
import sys
import time
from multiprocessing import Pool

import numpy as np
import shapely
import triangle
from scipy.spatial import cKDTree
from shapely import STRtree
from shapely.geometry import Polygon, box

from mat import DIRA, M
from spolecne import BUNKA, OUT, X0, X1, Z0, Z1, vystup

HS = {}
SLAB = .002        # síť souřadnic v metrech
OBR = .12          # výška obrubníku
D = {}


def priprav():
    """Načte společná data jednou pro každý proces."""
    if D:
        return
    if not os.path.exists("/tmp/sit.so") or os.path.getmtime("/tmp/sit.so") < os.path.getmtime("sit.c"):
        subprocess.check_call(["gcc", "-O3", "-march=native", "-shared", "-fPIC", "-o", "/tmp/sit.so", "sit.c", "-lm"])
    L = ctypes.CDLL("/tmp/sit.so")
    d2 = np.ctypeslib.ndpointer(np.float64, flags="C")
    f1 = np.ctypeslib.ndpointer(np.float32, flags="C")
    L.chyba.argtypes = [d2, d2, np.ctypeslib.ndpointer(np.int32, flags="C"), ctypes.c_int, f1, ctypes.c_int, ctypes.c_double, f1]
    D["L"] = L
    D["H"] = np.load(OUT + "vyska.npy", mmap_mode="r")
    S = vystup("povrchy.pkl")                     # [(materiál, polygon)]
    D["m"] = np.array([s[0] for s in S])
    D["p"] = np.array([s[1] for s in S], object)
    D["t"] = STRtree(D["p"])
    z = vystup("zdi.pkl")
    from koleje import portaly, zarezy
    from stanice_tvary import KRYTI
    D["kryti"] = KRYTI
    po = portaly()
    D["port"] = shapely.union_all(po).buffer(.35)         # v portálech tunelů se svislá stěna nestaví
    D["zar"] = [(g, cKDTree(p), y, nad) for g, p, y, nad in zarezy()]
    D["zl"] = np.array([q[1] for q in z] + po, object)
    D["zt"] = STRtree(D["zl"])
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "uzly"))
    import teren
    r = teren.reseni()                            # záplaty výšek: rampy podchodů, schodiště, podesty (tools/uzly)
    D["zap"], D["vz"] = teren.uzke_pruhy() + r["zaplaty"], teren.vyska_zaplaty
    D["zapt"] = STRtree([z["g"] for z in D["zap"]])
    D["bez"] = shapely.union_all(r["bez_steny"])
    shapely.prepare(D["bez"])
    D["zl"] = np.concatenate([D["zl"], np.array([p for c in r["cary"] for p in shapely.get_parts(c)], object)])
    D["zt"] = STRtree(D["zl"])
    kn = np.array([shapely.get_coordinates(l)[[0, -1]] for l in D["zl"]])      # které konce zdí jsou volné
    kt = cKDTree(kn.reshape(-1, 2))
    import json
    os_ = [np.asarray(e[7], float)[:, :2] * [1, -1] for e in json.load(open(os.environ.get("BARRANDOV_WEB", "/home/claude/barrandov/web/data/") + "site.json"))["edges"] if len(e[7]) > 1]
    from povrchy import osm_cesty                         # mimo sídliště síť ulic pro auta není, tam platí osa z mapy
    sit_ = shapely.union_all([shapely.LineString(p) for p in os_]).buffer(5)
    for l, a in zip(*osm_cesty()):
        if a["highway"] in ("motorway", "trunk", "primary", "secondary", "tertiary", "unclassified", "residential", "living_street", "service", "motorway_link", "trunk_link", "primary_link", "secondary_link", "tertiary_link") and a.get("service") != "parking_aisle":
            os_ += [shapely.get_coordinates(q) for q in shapely.get_parts(shapely.difference(l, sit_)) if q.geom_type == "LineString" and q.length > 6]
    os_ = [p[np.r_[True, np.hypot(*np.diff(p, axis=0).T) > .05]] for p in os_]
    os_ = [p for p in os_ if len(p) > 1]
    D["osy"] = np.array([shapely.LineString(p) for p in os_], object)          # osy vozovek: podél nich jsou v asfaltu stopy, spáry a záplaty
    D["osd"] = np.array([shapely.LineString(np.r_[[p[0] + (p[0] - p[1]) / np.hypot(*(p[0] - p[1])) * 15], p, [p[-1] + (p[-1] - p[-2]) / np.hypot(*(p[-1] - p[-2])) * 15]]) for p in os_], object)
    D["ost"] = STRtree(D["osy"])
    D["zk"] = (np.array([len(x) for x in kt.query_ball_point(kn.reshape(-1, 2), .03)]) < 2).reshape(-1, 2)
    sn = np.array(vystup("snizeni.pkl")).reshape(-1, 3)   # x, z, poloměr sníženého obrubníku
    D["sn"] = sn
    import koleje
    o = []                                               # osy kolejí po půl metru: poloha, výška temene, leží na zemi (ne most ani tunel)
    for q in (vystup("osy.pkl")[k] for k in koleje.smycky.KOLEJE):       # C a D jsou starší kopie s jinou výškou
        s = np.arange(0, q["s"][-1], .5)
        zem = np.array([str(x) == "." for x in q["t"]])
        o.append(np.c_[np.interp(s, q["s"], q["P"][:, 0]), np.interp(s, q["s"], q["P"][:, 1]), np.interp(s, q["s"], q["y"]) + .10, zem[np.clip(np.searchsorted(q["s"], s), 0, len(zem) - 1)]])
    o = np.concatenate(o)
    D["kt"], D["ky"], D["kz"] = cKDTree(o[:, :2]), o[:, 2], o[:, 3] > 0
    D["kd"] = np.array([koleje.DELTA.get({v: k for k, v in M.items()}.get(i, ""), np.nan) for i in range(max(M.values()) + 1)])
    volno = koleje.tvary().bez_nateru()                  # na nástupištích, v zářezech a na rampách zastávek žádný nátěr není
    zn = [q for q in vystup("znaceni.pkl") if not q[1].centroid.within(volno)]   # vodorovné značení [(barva, polygon)]
    D["zn"], D["znm"] = np.array([q[1] for q in zn], object), np.array([M[q[0]] for q in zn])
    D["znt"] = STRtree(D["zn"])
    pr = []
    for c, t, n, (a, b), l, *_ in vystup("prechody.pkl"):   # pásmo přechodu: střed, směr vozovky, směr chůze
        c, t, n = map(np.asarray, (c, t, n))
        q = lambda u, v: c + n * u + t * v
        pr.append((Polygon([q(a - 1.6, -l / 2), q(b + 1.6, -l / 2), q(b + 1.6, l / 2), q(a - 1.6, l / 2)]), Polygon([q(a - 3.2, -.4), q(b + 3.2, -.4), q(b + 3.2, .4), q(a - 3.2, .4)])))
    D["pr"] = np.array([p[0] for p in pr], object)
    D["prs"] = np.array([p[1] for p in pr], object)
    D["prt"] = STRtree(D["prs"])


def vyska(x, z):
    H = D["H"]
    a = np.clip(np.asarray(x) - X0 - .5, 0, H.shape[1] - 1.001)
    b = np.clip(np.asarray(z) - Z0 - .5, 0, H.shape[0] - 1.001)
    i, j = a.astype(int), b.astype(int)
    f, g = a - i, b - j
    return (H[j, i] * (1 - f) + H[j, i + 1] * f) * (1 - g) + (H[j + 1, i] * (1 - f) + H[j + 1, i + 1] * f) * g


def snizeni(x, z):
    """1 = plná výška obrubníku, ~0.12 = snížený na přechodu nebo vjezdu."""
    s = D["snc"]
    if not len(s):
        return np.ones_like(x)
    d = np.hypot(x[:, None] - s[None, :, 0], z[:, None] - s[None, :, 1]) - s[None, :, 2]
    t = np.clip(d.min(1) / 1.3, 0, 1)
    return .12 + .88 * t * t * (3 - 2 * t)


VOZ = np.array([M["asfalt"], M["bila"], M["zluta"], M["modra"], M["trat_asfalt"]])
MEKKE = {M[k] for k in ("trava", "louka", "les", "pole", "hlina", "tartan", "umela", "antuka", "pisek", "travnata_trat", "sterk", "mlat", "guma_modra", "guma_okr", "guma_zelena")}
CEST = {M[k] for k in ("chodnik", "ikona", "parketa", "dlazdice", "beton", "kostky", "ruzova", "cervena", "svetla")}


def pl(g):
    """Jen plošné části výsledku (průniky vracejí i body a čáry na hranicích)."""
    if g.geom_type in ("Polygon", "MultiPolygon"):
        return g
    q = [p for p in shapely.get_parts(g) if p.geom_type == "Polygon"] if g.geom_type == "GeometryCollection" else []
    return shapely.multipolygons(q) if q else Polygon()


def cisti(g):
    g = shapely.get_parts(g)
    return [p for p in g if p.geom_type == "Polygon" and p.area > .0015]


def buslou(i, j, lod):
    cx, cz = i * BUNKA, j * BUNKA
    ram = box(cx, cz, cx + BUNKA, cz + BUNKA)
    sir = box(cx - 2, cz - 2, cx + BUNKA + 2, cz + BUNKA + 2)
    k = D["t"].query(sir, predicate="intersects")
    if not len(k):
        return None
    P = {}
    q = np.array([pl(x) for x in shapely.intersection(D["p"][k], sir, grid_size=SLAB)], object)
    for m in np.unique(D["m"][k]):
        P[int(m)] = shapely.union_all(q[D["m"][k] == m], grid_size=SLAB)
    voz = [m for m in P if m in VOZ]
    k = D["znt"].query(sir, predicate="intersects") if lod < 2 else []
    if len(k):
        for b in np.unique(D["znm"][k]):
            q = [g for g in D["zn"][k[D["znm"][k] == b]] if lod == 0 or 2 * g.area / g.length > .2]
            if not q:
                continue
            cil = [m for m in P if m in CEST] if b == M["svetla"] else voz      # světlé pásy patří do dlažby náměstí, nátěr na vozovku
            if not cil:
                continue
            z = pl(shapely.intersection(shapely.union_all(np.array(q, object), grid_size=SLAB), sir, grid_size=SLAB))
            z = pl(shapely.intersection(z, shapely.union_all([P[m] for m in cil], grid_size=SLAB), grid_size=SLAB))
            if z.is_empty:
                continue
            for m in cil:
                P[m] = pl(shapely.difference(P[m], z, grid_size=SLAB))
            P[int(b)] = pl(shapely.union_all([z, P[int(b)]], grid_size=SLAB)) if int(b) in P else z
        voz = [m for m in P if m in VOZ]
    if lod == 0 and voz:
        R = shapely.union_all([P[m] for m in voz], grid_size=SLAB)
        K = pl(shapely.difference(R.buffer(.15, quad_segs=2, join_style="mitre", mitre_limit=1.6), R, grid_size=SLAB))
        ob = []
        for m in list(P):
            if m in MEKKE or m in CEST:
                a = pl(shapely.intersection(K, P[m], grid_size=SLAB))
                if not a.is_empty:
                    ob.append(a)
                    P[m] = pl(shapely.difference(P[m], K, grid_size=SLAB))
        if ob:
            P[M["obrubnik"]] = shapely.union_all(ob, grid_size=SLAB)
        k = D["prt"].query(sir, predicate="intersects")
        if len(k):                                       # hmatné pásy u přechodů: varovný 40 cm podél obrubníku, signální 80 cm k němu
            var = pl(shapely.difference(R.buffer(.55, quad_segs=2, join_style="mitre", mitre_limit=1.6), R.buffer(.15, quad_segs=2, join_style="mitre", mitre_limit=1.6), grid_size=SLAB))
            sig = pl(shapely.difference(shapely.union_all(D["prs"][k]), R.buffer(.55, quad_segs=2, join_style="mitre", mitre_limit=1.6), grid_size=SLAB))
            pas = pl(shapely.union_all([pl(shapely.intersection(var, shapely.union_all(D["pr"][k]), grid_size=SLAB)), sig], grid_size=SLAB))
            hm = []
            for m in list(P):
                if m in CEST:
                    a = pl(shapely.intersection(pas, P[m], grid_size=SLAB))
                    if not a.is_empty:
                        hm.append(a)
                        P[m] = pl(shapely.difference(P[m], pas, grid_size=SLAB))
            if hm:
                P[M["hmat"]] = shapely.union_all(hm, grid_size=SLAB)
    if lod == 0:
        C = [P[m] for m in P if m in CEST]
        if C:
            C = shapely.union_all(C, grid_size=SLAB)
            K = pl(shapely.difference(C.buffer(.06, quad_segs=1, join_style="mitre", mitre_limit=1.5), C, grid_size=SLAB))
            lm = []
            for m in list(P):
                if m in MEKKE:
                    a = pl(shapely.intersection(K, P[m], grid_size=SLAB))
                    if not a.is_empty:
                        lm.append(a)
                        P[m] = pl(shapely.difference(P[m], K, grid_size=SLAB))
            if lm:
                P[M["lem"]] = shapely.union_all(lm, grid_size=SLAB)
    G, Gm = [], []
    for m, g in P.items():
        for p in cisti(shapely.intersection(g, ram, grid_size=SLAB)):
            G.append(p)
            Gm.append(m)
    if not G:
        return None
    return np.array(G, object), np.array(Gm), ram


def sit(i, j, lod):
    b = buslou(i, j, lod)
    if b is None:
        return None
    G, Gm, ram = b
    cx, cz = i * BUNKA, j * BUNKA
    if lod == 2:                                        # z dálky: příbuzné povrchy spojit, drobné plochy připojit k sousedům
        sk = {M["louka"]: M["trava"], M["travnata_trat"]: M["trava"], **{M[k]: M["chodnik"] for k in ("ikona", "parketa", "dlazdice", "tvarnice", "kostky", "hmat", "obrubnik", "lem", "ruzova", "cervena", "svetla")}, M["trat_asfalt"]: M["asfalt"], M["koleje_panel"]: M["beton"], M["zlab"]: M["sterk"], M["koleje_kostky"]: M["kostky"], M["koleje_cihla"]: M["kostky"]}
        Gm = np.array([sk.get(int(m), int(m)) for m in Gm])
        for mez in (6., 25.):
            G = [pl(shapely.union_all(G[Gm == m], grid_size=SLAB)) for m in np.unique(Gm)]
            Gm = np.concatenate([np.full(len(shapely.get_parts(g)), m) for g, m in zip(G, np.unique(Gm))])
            G = np.concatenate([shapely.get_parts(g) for g in G])
            mal = shapely.area(G) < mez
            if mal.all() or not mal.any():
                break
            tv = STRtree(G[~mal])
            Gm[mal] = Gm[~mal][tv.nearest(shapely.point_on_surface(G[mal]))]
        u = np.unique(Gm)
        G = [pl(shapely.union_all(G[Gm == m], grid_size=SLAB)) for m in u]
        Gm = np.concatenate([np.full(len(shapely.get_parts(g)), m) for g, m in zip(G, u)])
        G = np.concatenate([shapely.get_parts(g) for g in G])
    if lod:
        try:
            G = shapely.coverage_simplify(G, .12 if lod == 1 else 1.7, simplify_boundary=False)
        except shapely.errors.GEOSException:
            pass
    s = D["sn"]
    D["snc"] = s[(s[:, 0] > cx - 5) & (s[:, 0] < cx + BUNKA + 5) & (s[:, 1] > cz - 5) & (s[:, 1] < cz + BUNKA + 5)]
    r = np.arange(0, BUNKA + 1, (4., 4., 8.)[lod])
    kraj = shapely.LineString([(cx + a, cz) for a in r] + [(cx + BUNKA, cz + a) for a in r[1:]] + [(cx + a, cz + BUNKA) for a in r[::-1][1:]] + [(cx, cz + a) for a in r[::-1][1:]])
    zi = D["zt"].query(ram, predicate="intersects")
    zl = [shapely.intersection(z, ram, grid_size=SLAB) for z in D["zl"][zi]] if lod < 2 else []
    U = shapely.union_all([*shapely.boundary(G), kraj, *zl], grid_size=SLAB)
    U = shapely.segmentize(U, (5.01, 10.01, 24.)[lod])
    V, E = {}, set()
    def vid(p):
        q = (int(round((p[0] - cx) / SLAB)), int(round((p[1] - cz) / SLAB)))
        return V.setdefault(q, len(V))
    for g in shapely.get_parts(U):
        if g.geom_type != "LineString":
            continue
        c = [vid(p) for p in shapely.get_coordinates(g)]
        for a, b_ in zip(c[:-1], c[1:]):
            if a != b_:
                E.add((min(a, b_), max(a, b_)))
    E = np.array(sorted(E))
    P = np.array(list(V), float) * SLAB
    # výškové pole pro měření chyby
    kr = 2.
    n = int(BUNKA / kr) + 1
    gx, gz = np.meshgrid(np.arange(n) * kr, np.arange(n) * kr)
    HF = vyska(gx + cx, gz + cz).astype(np.float32)
    seg = shapely.linestrings(P[E].reshape(-1, 2, 2))
    st = STRtree(seg)
    krok = (8., 16., 32.)[lod]
    a = np.arange(krok / 2, BUNKA, krok)
    X = np.stack(np.meshgrid(a, a), -1).reshape(-1, 2)
    if len(D["snc"]) and lod == 0:                      # rampy snížených obrubníků
        w = np.linspace(0, 2 * np.pi, 9)[:-1]
        for x, z, ro in D["snc"]:
            for ra in (ro, ro + .65, ro + 1.3):
                X = np.concatenate([X, np.c_[x - cx + ra * np.cos(w), z - cz + ra * np.sin(w)]])
    def volne(X, d):
        X = X[(X > .5).all(1) & (X < BUNKA - .5).all(1)]
        if not len(X):
            return X
        r_ = st.query_nearest(shapely.points(X), return_distance=True, all_matches=False)
        dd = np.full(len(X), 9e9)
        dd[r_[0][0]] = r_[1]
        return X[dd > d]
    X = volne(X, .45)
    tol = {0: .035, 1: .12, 2: .7}[lod]
    for kolo in range(5):
        Q = np.concatenate([P, X]) if len(X) else P
        t = triangle.triangulate({"vertices": Q, "segments": E}, "p")
        W, I = t["vertices"], t["triangles"].astype(np.int32)
        Y = vyska(W[:, 0] + cx, W[:, 1] + cz)
        if kolo == 4:
            break
        er = np.zeros((n, n), np.float32)
        D["L"].chyba(np.ascontiguousarray(W), np.ascontiguousarray(Y), np.ascontiguousarray(I), len(I), HF, n, kr, er)
        e = np.abs(er)
        c = np.argwhere(e > tol)
        if not len(c):
            break
        c = c[np.argsort(-e[c[:, 0], c[:, 1]])]
        obs = np.zeros((n + 4, n + 4), bool)
        nove = []
        for q in c:
            if not obs[q[0] + 2, q[1] + 2]:
                nove.append((q[1] * kr, q[0] * kr))
                w_ = 1 if e[q[0], q[1]] > 2.5 * tol else 2
                obs[q[0] + 2 - w_:q[0] + 3 + w_, q[1] + 2 - w_:q[1] + 3 + w_] = True
        nove = volne(np.array(nove, float), .5)
        if not len(nove):
            break
        X = np.concatenate([X, nove])
    # materiál trojúhelníku podle těžiště
    tc = W[I].mean(1)
    gt = STRtree(G)
    pi, gi = gt.query(shapely.points(tc + (cx, cz)), predicate="within")
    mt = np.full(len(I), -1)
    mt[pi] = Gm[gi]
    if (mt < 0).any():
        z_ = np.nonzero(mt < 0)[0]
        r_ = gt.query_nearest(shapely.points(tc[z_] + (cx, cz)), all_matches=False)
        mt[z_[r_[0]]] = Gm[r_[1]]
    a_, b_ = W[I[:, 1]] - W[I[:, 0]], W[I[:, 2]] - W[I[:, 0]]
    ar = a_[:, 0] * b_[:, 1] - a_[:, 1] * b_[:, 0]
    ok = (np.abs(ar) > 2e-5) & ((mt != DIRA) | (lod == 2))
    mt[mt == DIRA] = M["svetla"]                         # z dálky je stavba jen povrch na zemi
    I, mt = I[ok], mt[ok]
    return dict(W=W, I=I, mt=mt, Y=Y, E=E, zdi=zl, cx=cx, cz=cz, lod=lod, G=G, Gm=Gm)


def strany(t):
    """Výšky vrcholů podle strany zdi: klíč (vrchol, výseč)."""
    W, I, cx, cz = t["W"], t["I"], t["cx"], t["cz"]
    H = np.repeat(t["Y"][:, None], 1, 1)[:, 0]
    hv = H[I]                                       # výška rohu trojúhelníku
    sek = np.zeros(I.shape, int)
    if not t["zdi"]:
        return hv, sek
    zu = shapely.union_all([z for z in t["zdi"] if not z.is_empty])
    if zu.is_empty:
        return hv, sek
    shapely.prepare(zu)
    E = t["E"]
    p0, p1 = W[E[:, 0]] + (cx, cz), W[E[:, 1]] + (cx, cz)
    m = shapely.dwithin(shapely.points((p0 + p1) / 2), zu, .02) & shapely.dwithin(shapely.points(p0), zu, .02) & shapely.dwithin(shapely.points(p1), zu, .02)
    ze = E[m]
    if not len(ze):
        return hv, sek
    sousedi = {}
    for a, b in ze:
        sousedi.setdefault(a, []).append(b)
        sousedi.setdefault(b, []).append(a)
    je = np.zeros(len(W), bool)
    je[list(sousedi)] = True
    tc = W[I].mean(1)
    for k, c in zip(*np.nonzero(je[I])):
        v = I[k, c]
        N = sousedi[v]
        if len(N) < 2:
            r = np.abs(W[v] - BUNKA / 2).max() > BUNKA / 2 - .01 and na_kraji(W[v] + (cx, cz), tc[k] + (cx, cz))
            if r:                                   # zeď pokračuje v sousední buňce
                hv[k, c], sek[k, c] = r, 8
            continue                                # konec zdi: jedna výška
        u = np.sort([np.arctan2(*(W[b] - W[v])[::-1]) for b in N])
        a = np.arctan2(*(tc[k] - W[v])[::-1])
        s = np.searchsorted(u, a) % len(u)
        a0, a1 = u[s - 1], u[s]
        if a1 <= a0:
            a1 += 2 * np.pi
        st = (a0 + a1) / 2
        vel = 1.1 / max(.5, np.sin(min((a1 - a0) / 2, np.pi / 2)))
        vel *= 1.2
        x, z = W[v, 0] + cx + np.cos(st) * vel, W[v, 1] + cz + np.sin(st) * vel
        hv[k, c] = vyska(x, z)
        sek[k, c] = s + 1
    return hv, sek


DAL = 1.32                                          # metrové pole má skok zdi rozmazaný asi na metr; dál už platí


def na_kraji(v, tc):
    """Výška vrcholu, kde zeď protíná kraj buňky: podle směru celé zdi, aby v obou buňkách vyšla stejně."""
    l = D["zl"][D["zt"].query_nearest(shapely.Point(v), all_matches=False)[0]]
    s = l.project(shapely.Point(v))
    if l.distance(shapely.Point(v)) > .03 or min(s, l.length - s) < .05 and not l.is_closed:
        return None
    a, b = (np.array(l.interpolate(q).coords[0]) for q in (max(s - .3, 0), min(s + .3, l.length)))
    n = np.array([a[1] - b[1], b[0] - a[0]])
    n *= np.sign(n @ (tc - v)) / max(np.hypot(*n), 1e-9)
    return float(vyska(*(v + n * DAL)))


def u_zdi_blizko(t, hv, sek):
    """Vrcholy kousek od zdi (kraj dlažby, obruba) berou výšku ze své strany: jinak 6 cm od zdi začínala hromada z rozmazaného skoku."""
    X = t["W"] + (t["cx"], t["cz"])
    i, k = D["zt"].query_nearest(shapely.points(X), max_distance=DAL - .02, all_matches=False)
    if not len(i):
        return hv, sek
    L = D["zl"][k]
    s = shapely.line_locate_point(L, shapely.points(X[i]))
    q = shapely.get_coordinates(shapely.line_interpolate_point(L, s))
    v = X[i] - q
    r = np.hypot(*v.T)
    ok = (r > .021) & ~((s < .02) & D["zk"][k, 0] | (s > shapely.length(L) - .02) & D["zk"][k, 1])      # za volným koncem zdi se obě úrovně spojují
    i, q, v, r = i[ok], q[ok], v[ok] / r[ok, None], r[ok]
    a, b = q + v * DAL, q - v * DAL
    ha, hb = vyska(*a.T), vyska(*b.T)
    w = np.clip((np.abs(ha - hb) - .2) / .3, 0, 1)
    j, _ = D["zt"].query(shapely.linestrings(np.stack([q + v * np.maximum(.02, r - .01)[:, None], a], 1)), predicate="intersects")
    w[j] = 0                                            # mezi dvěma zdmi blízko sebe rozhodují přesné pruhy (uzke.py)
    u = np.zeros(len(X))
    h = np.zeros(len(X))
    u[i], h[i] = w, ha
    m = u[t["I"]]
    return hv * (1 - m) + h[t["I"]] * m, np.where(m > 0, np.where(sek > 0, sek, 9), sek)


def podle_koleji(t, hv):
    """Štěrk, dlažba a panely trati mají výšku od kolejnic. Metrové pole ji u nástupiště a u zdi míchá se sousedem a štěrk pak zakryje pražce."""
    d = D["kd"][t["mt"]]
    k = np.flatnonzero(np.isfinite(d))
    if not len(k):
        return hv
    q = t["W"][t["I"][k]] + (t["cx"], t["cz"])
    r, i = D["kt"].query(q.reshape(-1, 2), k=3)
    v = 1 / (r + .1) ** 2
    y = ((D["ky"][i] * v).sum(1) / v.sum(1)).reshape(-1, 3) - d[k][:, None]
    w = np.where(D["kz"][i].all(1), np.clip((4.9 - r[:, 0]) / 1.2, 0, 1), 0).reshape(-1, 3)
    w[np.abs(y - hv[k]) > .6] = 0                        # jiná úroveň: trať nad silnicí nebo pod lávkou
    hv[k] = hv[k] * (1 - w) + y * w
    return hv


def smer_dlazby(t):
    """Natočení dlažby: směr nejbližší dlouhé hrany vlastní plochy (stupně 0–180)."""
    I, W, mt = t["I"], t["W"], t["mt"]
    out = np.zeros(len(I), np.uint8)
    dl = np.isin(mt, [M["ikona"], M["parketa"], M["ruzova"], M["cervena"], M["svetla"], M["dlazdice"], M["kostky"], M["obrubnik"], M["lem"], M["beton"], M["hmat"], M["tvarnice"], M["koleje_kostky"], M["koleje_cihla"], M["koleje_panel"]])
    if not dl.any():
        return out
    gt = STRtree(t["G"])
    tc = shapely.points(W[I[dl]].mean(1) + (t["cx"], t["cz"]))
    pi, gi = gt.query(tc, predicate="within")
    vysl = np.zeros(int(dl.sum()))
    for g in np.unique(gi):
        p = t["G"][g]
        body = pi[gi == g]
        c = shapely.get_coordinates(p.simplify(.05))
        d = np.diff(c, axis=0)
        l = np.linalg.norm(d, axis=1)
        a = np.degrees(np.arctan2(d[:, 1], d[:, 0])) % 180
        b = (l > 1.2) & ((c[:-1] % BUNKA > .01) | (c[1:] % BUNKA > .01)).all(1)
        if not b.any():
            b = l > 0
        siroka = p.area / max(p.length / 2, 1e-6) > 4.5
        if siroka or b.sum() == 1:                   # náměstíčko: jeden směr
            h = np.zeros(180)
            np.add.at(h, (a[b].round().astype(int) % 180), l[b])
            h = np.convolve(np.r_[h[-4:], h, h[:4]], np.ones(9), "valid")
            vysl[body] = np.argmax(h)
        else:
            hr = shapely.linestrings(np.stack([c[:-1][b], c[1:][b]], 1))
            r = STRtree(hr).query_nearest(tc[body], all_matches=False)
            vysl[body[r[0]]] = a[b][r[1]]
    out[dl] = np.round(vysl / 180 * 256 / 6).astype(int) * 6 % 256
    return out


def podel_vozovky(t):
    """Asfalt: pro každý roh trojúhelníku vzdálenost od osy ulice (1/8 m, vlevo záporná) a staničení (1/8 m); 0 a 0 = bez osy (parkoviště, dvory)."""
    I, W = t["I"], t["W"] + (t["cx"], t["cz"])
    e8, s8 = np.zeros(I.shape, int), np.zeros(I.shape, int)
    k = np.flatnonzero(np.isin(t["mt"], [M["asfalt"], M["trat_asfalt"]]))
    if not len(k):
        return e8, s8
    i, j = D["ost"].query_nearest(shapely.points(W[I[k]].mean(1)), max_distance=11., all_matches=False)
    if not len(i):
        return e8, s8
    k, L = np.repeat(k[i], 3).reshape(-1, 3), np.repeat(D["osd"][j], 3)
    X = W[I[k[:, 0]]].reshape(-1, 2)
    s = shapely.line_locate_point(L, shapely.points(X))
    q = shapely.get_coordinates(shapely.line_interpolate_point(L, s))
    a, b = (shapely.get_coordinates(shapely.line_interpolate_point(L, np.clip(s + d, 0, shapely.length(L)))) for d in (-.4, .4))
    u, v = b - a, X - q
    e = np.hypot(*v.T) * np.sign(u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0])
    ok = (np.abs(e.reshape(-1, 3)) < 15.5).all(1)
    e8[k[ok, 0]] = np.clip(128 + np.round(e * 8), 1, 255).astype(int).reshape(-1, 3)[ok]
    s8[k[ok, 0]] = (1 + np.repeat(j * 7919 % 32768, 3) + np.round(s * 8).astype(int)).reshape(-1, 3)[ok]
    return e8, s8


def normaly(x, z):
    e = 1.
    gx = (vyska(x + e, z) - vyska(x - e, z)) / (2 * e)
    gz = (vyska(x, z + e) - vyska(x, z - e)) / (2 * e)
    n = np.stack([-gx, np.ones_like(gx), -gz], -1)
    return n / np.linalg.norm(n, axis=-1, keepdims=True)


def slozka(t):
    """Trojúhelníky → vrcholy s výškou, materiálem a natočením, svislé stěny obrubníků, sukně na kraji."""
    W, I, mt, cx, cz, lod = t["W"], t["I"], t["mt"], t["cx"], t["cz"], t["lod"]
    hv, sek = u_zdi_blizko(t, *strany(t)) if lod < 2 else strany(t)
    hv = podle_koleji(t, hv)
    ram = shapely.box(cx, cz, cx + BUNKA, cz + BUNKA)
    for g, tr, yk, nad in D["zar"]:                       # portály: před tunelem dno zářezu, nad tunelem povrch
        if g.intersects(ram):
            m = shapely.contains_xy(g, *(W[I].mean(1) + (cx, cz)).T)
            y_ = yk[tr.query(W[I[m]].reshape(-1, 2) + (cx, cz))[1]].reshape(-1, 3)
            hv[m] = np.maximum(hv[m], y_ + D["kryti"]) if nad else np.minimum(hv[m], y_ + .005)
    zapl = np.zeros(len(I), bool)
    if lod < 2:                                           # rampy, schodiště a podesty: přesné roviny
        pi, gi = D["zapt"].query(shapely.points(W[I].mean(1) + (cx, cz)), predicate="within")
        nej = np.full(len(I), -1)
        np.maximum.at(nej, pi, gi)
        for k in np.unique(gi):
            m = nej == k
            hv[m] = D["vz"](D["zap"][k], W[I[m]][..., 0] + cx, W[I[m]][..., 1] + cz, vyska)
            zapl |= m
    ang = smer_dlazby(t) if lod < 2 else np.zeros(len(I), np.uint8)
    an3 = np.repeat(ang[:, None], 3, 1).astype(int)
    st3 = np.zeros_like(an3)
    if lod < 2:
        e8, s8 = podel_vozovky(t)
        an3, st3 = np.where(e8 > 0, e8, an3), s8
    sn = snizeni(W[:, 0] + cx, W[:, 1] + cz) if lod == 0 else np.ones(len(W))
    voz = np.isin(mt, VOZ) | np.isin(mt, [M["travnata_trat"], M["sterk"], M["koleje_panel"], M["koleje_kostky"], M["koleje_cihla"], M["zlab"]])
    lem = mt == M["lem"]
    zv = np.where(voz[:, None], 0., OBR * sn[I]) if lod == 0 else np.where(voz[:, None], 0., .05)
    if lod == 0:
        zv = zv + np.where(lem[:, None], .035, 0)
    y = hv + zv
    # normály: z výškového pole, u zdí z trojúhelníku
    N = normaly(W[:, 0] + cx, W[:, 1] + cz)[I]
    p = np.stack([W[I][..., 0], y, W[I][..., 1]], -1)
    fn = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
    fn *= np.sign(fn[:, 1:2]) + (fn[:, 1:2] == 0)
    fn /= np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-9)
    mt = np.where((np.abs(fn[:, 1]) < .42) & np.isin(mt, [*CEST, M["asfalt"]]), M["beton"], mt)      # dlažba ani asfalt nestojí skoro svisle: u zářezu je to zeď
    u_zdi = sek.any(1) | zapl
    N[u_zdi] = fn[u_zdi][:, None]
    # pořadí proti směru hodin při pohledu shora (y nahoru)
    ot = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])[:, 1] < 0
    I = I.copy()
    for A in (I, y, sek, N, an3, st3):
        A[ot] = A[ot][:, [0, 2, 1]]
    klic, vx = {}, []
    def vrchol(x, yy, z, m, a, n, s=0):
        q = (int(round(x * 500)), int(round(yy * 200)), int(round(z * 500)), int(m), int(a), int(round(n[0] * 127)), int(round(n[2] * 127)), int(s))
        i = klic.get(q)
        if i is None:
            i = klic[q] = len(vx)
            vx.append(q)
        return i
    T_ = []
    for k in range(len(I)):
        T_.append([vrchol(W[I[k, c], 0], y[k, c], W[I[k, c], 1], mt[k], an3[k, c], N[k, c], st3[k, c]) for c in range(3)])
    # svislé plochy mezi sousedy s různou výškou (obrubníky, zdi)
    hr = {}
    for k in range(len(I)):
        for c in range(3):
            a, b = I[k, c], I[k, (c + 1) % 3]
            hr.setdefault((min(a, b), max(a, b)), []).append((k, c))
    svis = 0
    u_port = D["port"].intersects(shapely.box(cx, cz, cx + BUNKA, cz + BUNKA))
    for (a, b), s in hr.items():
        if len(s) == 2:
            (k0, c0), (k1, c1) = s
            y0 = {I[k0, c0]: y[k0, c0], I[k0, (c0 + 1) % 3]: y[k0, (c0 + 1) % 3]}
            y1 = {I[k1, c1]: y[k1, c1], I[k1, (c1 + 1) % 3]: y[k1, (c1 + 1) % 3]}
            da, db = y0[a] - y1[a], y0[b] - y1[b]
            if max(abs(da), abs(db)) < .006:
                continue
            if da + db < 0:                          # k0 = vyšší strana
                k0, c0, k1, c1, y0, y1 = k1, c1, k0, c0, y1, y0
            u, v = I[k0, c0], I[k0, (c0 + 1) % 3]
            d = W[v] - W[u]
            n = np.array([-d[1], 0, d[0]]) / max(np.hypot(*d), 1e-9)     # ven z vyšší plochy
            c3 = W[I[k0, (c0 + 2) % 3]]
            if (c3 - W[u]) @ n[[0, 2]] > 0:
                n = -n
            vys = max(abs(da), abs(db))
            if u_port and vys > 1 and shapely.contains_xy(D["port"], *((W[u] + W[v]) / 2 + (cx, cz))):
                continue
            if vys > .3 and lod < 2 and (zapl[k0] or zapl[k1]) and shapely.contains_xy(D["bez"], *((W[u] + W[v]) / 2 + (cx, cz))):
                continue                                 # stěnu rampy staví stavby_uzly.py
            m = mt[k0] if mt[k0] in (M["obrubnik"], M["lem"]) else M["beton"] if vys > .3 else mt[k0]
            aa = int(round((np.degrees(np.arctan2(d[1], d[0])) % 180) / 180 * 256)) % 256
            q = [vrchol(W[u, 0], y0[u], W[u, 1], m, aa, n), vrchol(W[v, 0], y0[v], W[v, 1], m, aa, n), vrchol(W[v, 0], y1[v], W[v, 1], m, aa, n), vrchol(W[u, 0], y1[u], W[u, 1], m, aa, n)]
            T_.append([q[0], q[3], q[2]])
            T_.append([q[0], q[2], q[1]])
            svis += 1
        elif len(s) == 1:                            # okraj buňky: sukně
            k0, c0 = s[0]
            u, v = I[k0, c0], I[k0, (c0 + 1) % 3]
            if not ((W[u] < .01) & (W[v] < .01) | (W[u] > BUNKA - .01) & (W[v] > BUNKA - .01)).any():
                continue
            q = [vrchol(W[u, 0], y[k0, c0], W[u, 1], mt[k0], ang[k0], N[k0, c0]), vrchol(W[v, 0], y[k0, (c0 + 1) % 3], W[v, 1], mt[k0], ang[k0], N[k0, (c0 + 1) % 3])]
            hl = .5 if lod == 0 else 1.5
            w = [vrchol(W[v, 0], y[k0, (c0 + 1) % 3] - hl, W[v, 1], mt[k0], ang[k0], N[k0, (c0 + 1) % 3]), vrchol(W[u, 0], y[k0, c0] - hl, W[u, 1], mt[k0], ang[k0], N[k0, c0])]
            T_.append([q[0], w[1], w[0]])
            T_.append([q[0], w[0], q[1]])
    V = np.array(vx, np.int32)
    Q = np.array(T_, np.int32)
    Q = Q[(Q[:, 0] != Q[:, 1]) & (Q[:, 1] != Q[:, 2]) & (Q[:, 0] != Q[:, 2])]
    return V, Q, svis


def bunka(a):
    """Vada geometrie v jedné buňce nesmí shodit celý výpočet: zkusí to bez hmatných pásů a pak bez značení."""
    priprav()
    try:
        return bunka_(a)
    except Exception as e:
        print("znovu", a, str(e)[:90], flush=True)
        zal = D["prt"], D["znt"]
        try:
            D["prt"] = STRtree([])
            try:
                return bunka_(a)
            except Exception:
                D["znt"] = STRtree([])
                return bunka_(a)
        finally:
            D["prt"], D["znt"] = zal


def bunka_(a):
    i, j = a
    o = {}
    for lod in (0, 1, 2):
        t = sit(i, j, lod)
        if t is None:
            continue
        o[lod] = slozka(t)
    np.savez(OUT + "tin/%d_%d.npz" % (i, j), **{"%s%d" % (n, l): x for l, (V, Q, s) in o.items() for n, x in (("v", V), ("i", Q))})
    return i, j, {l: (len(v), len(q), s) for l, (v, q, s) in o.items()}


if __name__ == "__main__":
    os.makedirs(OUT + "tin", exist_ok=True)
    if sys.argv[1] == "chybi":                           # jen buňky starší než značení
        m = os.path.getmtime(OUT + sys.argv[2])
        C = [(i, j) for i in range(int(X0 // BUNKA), int(X1 // BUNKA)) for j in range(int(Z0 // BUNKA), int(Z1 // BUNKA)) if not os.path.exists(OUT + "tin/%d_%d.npz" % (i, j)) or os.path.getmtime(OUT + "tin/%d_%d.npz" % (i, j)) < m]
        print("chybí", len(C))
    elif sys.argv[1] == "vse":
        C = [(i, j) for i in range(int(X0 // BUNKA), int(X1 // BUNKA)) for j in range(int(Z0 // BUNKA), int(Z1 // BUNKA))]
    elif sys.argv[1] == "okno":
        a = list(map(int, sys.argv[2:6]))
        C = [(i, j) for i in range(a[0], a[1] + 1) for j in range(a[2], a[3] + 1)]
    else:
        a = list(map(int, sys.argv[1:]))
        C = list(zip(a[::2], a[1::2]))
    t0 = time.time()
    S = np.zeros((3, 3))
    with Pool(2) as p:
        for n, (i, j, s) in enumerate(p.imap_unordered(bunka, C, chunksize=1)):
            for l, q in s.items():
                S[l] += q
            if n % 40 == 0 or len(C) < 10:
                print(n + 1, len(C), i, j, s, "%.0f s" % (time.time() - t0), flush=True)
    print("celkem vrcholy, trojúhelníky, svislé:", S.astype(int).tolist(), "%.0f s" % (time.time() - t0))
