"""Surové čáry ze snímků → čisté značení: pravidelné přechody, obdélníkové čárky, hladké plné čáry. Výstup znaceni.pkl [(barva, polygon)]."""
import sys

import numpy as np
import shapely
from scipy.linalg import solve_banded
from shapely import STRtree
from shapely.geometry import LineString, Polygon, box

sys.path.insert(0, "/home/claude/barrandov/gen")
import geo  # noqa: E402

from spolecne import X0, X1, Z0, Z1, uloz, vystup  # noqa: E402


def smer(p):
    d = p[-1] - p[0]
    return d / max(np.linalg.norm(d), 1e-9)


def vyhlad(p, l, mez=.2):
    """Čára z letecké fotky se vlní podle stínů a zrnitosti; skutečná je rovná nebo plynulý oblouk.

    Whittakerovo vyhlazení druhou diferencí: co nejhladší, dokud se čára nikde nehne o víc než mez."""
    t = np.array([p[0], p[-1]])
    if l.length < 16:
        c = shapely.get_coordinates(shapely.segmentize(l, .5))
        m = c.mean(0)
        d = np.linalg.svd(c - m)[2][0]
        d = d if d @ smer(p) > 0 else -d
        if np.abs((c - m) @ np.array([-d[1], d[0]])).max() < mez:
            u = (c - m) @ d
            return LineString([m + d * u.min(), m + d * u.max()])
    q = shapely.get_coordinates(shapely.line_interpolate_point(l, np.linspace(0, l.length, max(4, int(l.length / .5)))))
    n = len(q)
    D2 = np.diff(np.eye(3), 2, axis=0)[0]
    for lam in (4000., 1200., 300., 60., 8.):
        A = np.zeros((5, n))                             # pásová matice I + λ·D2ᵀD2
        for i in range(3):
            for j in range(3):
                k = np.arange(n - 2)
                A[2 + i - j, k + j] += lam * D2[i] * D2[j]
        A[2] += 1
        x = solve_banded((2, 2), A, q)
        if np.hypot(*(x - q).T).max() < mez or lam == 8.:
            break
    return LineString(x).simplify(.015) if np.isfinite(x).all() else LineString(t)


def vycisti(C, R, parkoviste):
    """Drobky z aut a stínů pryč: barvy jen tam, kde dávají smysl, krátké čárky jen v řadě s jinými, na parkovišti jen stání a řady."""
    hr = shapely.get_parts(shapely.boundary(shapely.get_parts(R)))
    us = np.concatenate([np.stack([c[:-1], c[1:]], 1) for c in (shapely.get_coordinates(h) for h in hr)])
    t = STRtree(shapely.linestrings(us))
    S = np.array([shapely.get_coordinates(shapely.line_interpolate_point(LineString(c[0]), .5, normalized=True))[0] for c in C])
    L = np.array([LineString(c[0]).length for c in C])
    D = np.array([smer(c[0]) for c in C])
    kr = t.query_nearest(shapely.points(S), return_distance=True, all_matches=False)[1]
    ts = STRtree(shapely.points(S))
    i, j = ts.query(shapely.points(S), predicate="dwithin", distance=11.)
    v = S[j] - S[i]
    pod = np.abs((v * D[i]).sum(1))
    pri = np.abs(v[:, 0] * -D[i][:, 1] + v[:, 1] * D[i][:, 0])
    rada = np.zeros(len(C), int)
    m = (i != j) & (pri < .10 + .05 * pod) & (np.abs((D[i] * D[j]).sum(1)) > .97) & (L[j] > .7) & (pod - (L[i] + L[j]) / 2 < 7.5)
    np.add.at(rada, i[m], 1)
    m = (i != j) & (np.abs((D[i] * D[j]).sum(1)) > .985) & (np.abs(L[i] - L[j]) < .35 * L[i]) & (pod < 1.2) & (pri > 1.6) & (pri < 3.4)
    np.add.at(rada, i[m], 1)                             # souběžné čáry parkovacích stání
    out = []
    tp = STRtree(parkoviste)
    na_park = np.zeros(len(C), bool)
    na_park[tp.query(shapely.points(S), predicate="within")[0]] = True
    for k, (p, s, b) in enumerate(C):
        if b == "modra" and L[k] < 5:
            continue
        if na_park[k] and L[k] < 12 and not rada[k]:           # osamělá čárka mezi auty je odlesk nebo střecha, ne stání
            continue
        if b == "zluta":
            if kr[k] > 1.4:
                b = "bila"
            elif L[k] < 3 and not rada[k]:
                continue
        if b == "bila" and s > .2 and kr[k] < .42:             # světlý obrubník, ne čára
            continue
        if L[k] < 2.2 and not rada[k] or L[k] < .8:
            continue
        out.append([p, s, b])
    print("čar po vyčištění", len(out), "z", len(C))
    return out


def main():
    V = vystup("znaceni_surove.pkl")
    S = vystup("plochy.pkl")
    R = shapely.union_all(np.array([s[2] for s in S if s[0] in ("vozovka", "parkoviste")], object), grid_size=.01)
    shapely.prepare(R)
    # 1) výběr: viditelné v obou snímkováních, mimo neklidná místa
    A, slabe = [], []
    for (cx, cz, h), L in V:
        ram = box(cx - 64, cz - 64, cx + 64, cz + 64)
        for q in L:
            p = q["p"]
            m = p[len(p) // 2]
            if not (cx - 64 - 6 < m[0] < cx + 70 and cz - 70 < m[1] < cz + 70):
                continue
            g = shapely.intersection(LineString(p), ram)
            for x in shapely.get_parts(g):
                if x.geom_type != "LineString" or x.length < .5:
                    continue
                o = dict(q, p=np.asarray(x.coords), l=x.length)
                lo, hi = min(q["kk"]), max(q["kk"])
                (A if lo > .055 and hi > .10 else slabe).append(o)
    print("silné", len(A), "slabé", len(slabe))
    mid = np.array([a["p"][len(a["p"]) // 2] for a in A])
    dr = np.array([smer(a["p"]) for a in A])
    ln = np.array([a["l"] for a in A])
    sm = np.array([a["p"][len(a["p"]) // 2] for a in slabe])
    sd = np.array([smer(a["p"]) for a in slabe])
    sk = np.array([max(a["kk"]) for a in slabe])
    ts = STRtree(shapely.points(sm[sk > .12]))
    sd2 = sd[sk > .12]
    i, j = ts.query(shapely.points(mid), predicate="dwithin", distance=3.5)
    kr = np.abs((dr[i] * sd2[j]).sum(1)) < .95
    neklid = np.bincount(i[kr], minlength=len(A))
    # 2) přechody: rovnoběžné pruhy po metru
    sir = np.array([a["s"] for a in A])
    pr = np.flatnonzero((sir > .30) & (ln > 1.6) & (ln < 7.5) & (neklid < 9))
    tp = STRtree(shapely.points(mid[pr]))
    qi, qj = tp.query(shapely.points(mid[pr]), predicate="dwithin", distance=2.3)
    ot = list(range(len(pr)))

    def kor(a):
        while ot[a] != a:
            ot[a] = ot[ot[a]]
            a = ot[a]
        return a
    for a, b in zip(qi, qj):
        if a >= b:
            continue
        ia, ib = pr[a], pr[b]
        if abs(dr[ia] @ dr[ib]) < .985:
            continue
        d = mid[ib] - mid[ia]
        n = np.array([-dr[ia][1], dr[ia][0]])
        e = abs(d @ n)
        if .7 < e < 1.35 or 1.75 < e < 2.25:
            if abs(d @ dr[ia]) < .45 * min(ln[ia], ln[ib]) + .4:
                ot[kor(a)] = kor(b)
    G = {}
    for a in range(len(pr)):
        G.setdefault(kor(a), []).append(pr[a])
    out, vprechodu, prech = [], np.zeros(len(A), bool), []
    tpk = STRtree(np.array([s[2] for s in S if s[0] == "parkoviste"], object))
    for g in G.values():
        if len(g) < 3:
            continue
        g = np.array(g)
        w = ln[g]
        s = np.sign(dr[g] @ dr[g[np.argmax(w)]])
        t = (dr[g] * s[:, None] * w[:, None]).sum(0)
        t /= np.linalg.norm(t)
        n = np.array([-t[1], t[0]])
        c0 = np.median(mid[g], 0)
        if len(tpk.query(shapely.Point(c0), predicate="within")):   # „zebra“ na parkovišti jsou čáry stání mezi auty
            vprechodu[g] = True
            continue
        u = (mid[g] - c0) @ n
        v0 = np.array([((A[k]["p"] - c0) @ t).min() for k in g])
        v1 = np.array([((A[k]["p"] - c0) @ t).max() for k in g])
        # rozteč: nejlepší fáze a krok 0,9–1,15 m
        best = None
        for kr_ in np.arange(.90, 1.16, .01):
            f = np.exp(2j * np.pi * u / kr_)
            q = abs((f * w).sum()) / w.sum()
            q -= .4 * abs(kr_ - 1)
            if best is None or q > best[0]:
                best = (q, kr_, np.angle((f * w).sum()) / 2 / np.pi * kr_)
        q, krok, faze = best
        k = np.round((u - faze) / krok).astype(int)
        L = float(np.clip(np.percentile(v1 - v0, 65), 2., 6.))
        st = (v0 + v1) / 2
        sklon, posun = np.polyfit(u, st, 1) if len(g) > 4 and np.ptp(u) > 3 else (0., np.median(st))
        sklon = float(np.clip(sklon, -.7, .7))
        L = 4. if abs(L - 4) < .45 else 3. if abs(L - 3) < .4 else round(L * 2) / 2
        lo, hi = k.min(), k.max()

        def pruh(i_):
            uu = i_ * krok + faze
            c = c0 + n * uu + t * (posun + sklon * uu)
            return Polygon([c + t * L / 2 + n * .25, c + t * L / 2 - n * .25, c - t * L / 2 - n * .25, c - t * L / 2 + n * .25])
        for sm_ in (-1, 1):                              # dotáhnout ke krajům vozovky
            for _ in range(5):
                x = pruh((lo if sm_ < 0 else hi) + sm_)
                if shapely.area(shapely.intersection(R, x)) < .93 * x.area:
                    break
                if sm_ < 0:
                    lo -= 1
                else:
                    hi += 1
        if hi - lo < 3:
            continue
        for i_ in range(lo, hi + 1):
            out.append(("bila", pruh(i_)))
        cel = shapely.union_all(np.array([pruh(i_) for i_ in (lo, hi)], object)).convex_hull.buffer(.35)
        prech.append((c0, t, n, (lo * krok + faze, hi * krok + faze), L, cel))
        vprechodu |= shapely.dwithin(shapely.points(mid), cel, .01)
    print("přechodů", len(prech))
    # 3) ostatní čáry
    C = []
    for k, a in enumerate(A):
        if vprechodu[k] or neklid[k] > 5 and a["l"] < 5 or neklid[k] > 11:
            continue
        if a["s"] > .75 or a["l"] < .75:
            continue
        b, g, r = a["dc"]
        barva = "modra" if b - r > .035 else "zluta" if b < -.022 and r > .004 else "bila"
        sire = .125 if a["s"] < .235 else .25 if a["s"] < .36 else .5
        C.append([a["p"], sire, barva])
    # spojit kusy na sebe navazující (hranice buněk, drobné mezery)
    zm = True
    while zm:
        zm = False
        K = np.array([q for c in C for q in (c[0][0], c[0][-1])])
        T = STRtree(shapely.points(K))
        qi, qj = T.query(shapely.points(K), predicate="dwithin", distance=.55)
        hot = set()
        for a, b in zip(qi, qj):
            ia, ib = a // 2, b // 2
            if ia >= ib or ia in hot or ib in hot:
                continue
            pa, pb = C[ia][0], C[ib][0]
            pa = pa if a % 2 else pa[::-1]
            pb = pb if b % 2 == 0 else pb[::-1]
            ea, eb = smer(pa[-min(len(pa), 12):]), smer(pb[:12])
            sp = pb[0] - pa[-1]
            if ea @ eb < .97 or np.linalg.norm(sp) > .08 and (sp @ ea < -.45 or abs(sp @ np.array([-ea[1], ea[0]])) > .16):
                continue
            C[ia] = [np.vstack([pa, pb[1:] if np.linalg.norm(sp) < .05 else pb]), max(C[ia][1], C[ib][1]) if len(pa) < len(pb) else C[ia][1], C[ia][2]]
            C[ib] = None
            hot |= {ia, ib}
            zm = True
        C = [c for c in C if c]
    C = vycisti(C, R, np.array([s[2] for s in S if s[0] == "parkoviste"], object))
    # vyrovnat: rovné čárky jako úsečky, dlouhé jako hladká čára
    n = {}
    for p, s, b in C:
        l = LineString(p)
        r = l.simplify(.09)
        if len(r.coords) > 2:
            r = vyhlad(p, l)
        elif l.length < 3.4 and l.length > 2.6:          # běžná délka čárky 3 m
            c, d = (p[0] + p[-1]) / 2, smer(p)
            r = LineString([c - d * 1.5, c + d * 1.5])
        g = r.buffer(s / 2, cap_style="flat", join_style="mitre", mitre_limit=2, quad_segs=2)
        out.append((b, g))
        n[b, s] = n.get((b, s), 0) + r.length
    print("čáry v metrech", {k: round(v) for k, v in n.items()})
    # 4) přechody jen podle mapy (zakryté stromy): uzly highway=crossing se zebrou
    N, W, _ = geo.osm()
    PC = shapely.union_all(np.array([p[5] for p in prech], object)) if prech else Polygon()
    cesty = []
    for i_, (nn, t) in W.items():
        if t.get("highway") in ("primary", "secondary", "tertiary", "residential", "unclassified", "living_street", "service", "primary_link", "tertiary_link"):
            for a, b in zip(nn[:-1], nn[1:]):
                cesty.append((a, b))
    uz = {}
    for a, b in cesty:
        uz.setdefault(a, []).append(b)
        uz.setdefault(b, []).append(a)
    dop = 0
    for i_, (x, no, t) in N.items():
        if not t or t.get("highway") != "crossing" or i_ not in uz:
            continue
        if t.get("crossing") in ("unmarked", "no") or t.get("crossing:markings") == "no" or t.get("crossing") is None and t.get("crossing:markings") is None:
            continue
        c = np.array([x, -no])
        if not (X0 < c[0] < X1 and Z0 < c[1] < Z1) or not PC.is_empty and PC.distance(shapely.Point(c)) < 7:
            continue
        s = uz[i_]
        a = np.array(N[s[0]][:2]) * [1, -1]
        b = np.array(N[s[-1]][:2]) * [1, -1] if len(s) > 1 else c * 2 - a
        d = (b - a) / max(np.linalg.norm(b - a), 1e-6)
        nv = np.array([-d[1], d[0]])
        g = shapely.intersection(R, LineString([c - nv * 14, c + nv * 14]))
        g = [q for q in shapely.get_parts(g) if q.geom_type == "LineString" and q.distance(shapely.Point(c)) < .5]
        if not g or not 3 < g[0].length < 24:
            continue
        u = (np.asarray(g[0].coords) - c) @ nv
        nk = int((np.ptp(u) - .3) // 1.)
        st = (u.min() + u.max()) / 2
        for k in range(nk):
            q = c + nv * (st + (k - (nk - 1) / 2) * 1.)
            out.append(("bila", Polygon([q + d * 2 + nv * .25, q + d * 2 - nv * .25, q - d * 2 - nv * .25, q - d * 2 + nv * .25])))
        prech.append((c, d, nv, (u.min(), u.max()), 4., None))
        dop += 1
    print("doplněno podle mapy", dop)
    # ořez na vozovku a odstranění překryvů
    G = np.array([o[1] for o in out], object)
    Rp = shapely.get_parts(R)
    shapely.prepare(Rp)
    tr = STRtree(Rp)
    hot = np.zeros(len(G), bool)
    hot[tr.query(G, predicate="within")[0]] = True        # celé uvnitř jedné plochy: není co ořezávat
    for i_ in np.flatnonzero(~hot):
        x0, y0, x1, y1 = G[i_].bounds
        q = [shapely.intersection(G[i_], shapely.make_valid(shapely.clip_by_rect(Rp[j], x0 - .1, y0 - .1, x1 + .1, y1 + .1))) for j in tr.query(G[i_], predicate="intersects")]
        G[i_] = shapely.union_all(np.array(q, object)) if q else Polygon()
    print("oříznuto", int((~hot).sum()), "z", len(G), flush=True)
    B = np.array([o[0] for o in out])
    vys = []
    for b in ("bila", "zluta", "modra"):
        u = shapely.union_all(G[B == b], grid_size=.004)
        vys += [(b, p) for p in shapely.get_parts(u) if p.geom_type == "Polygon" and p.area > .02]
    uloz("znaceni.pkl", vys)
    uloz("prechody.pkl", [(p[0], p[1], p[2], p[3], p[4]) for p in prech])
    print("značení", len(vys), "polygonů", round(sum(p.area for _, p in vys)), "m2")


if __name__ == "__main__":
    main()
