"""Kousky čar ze snímků → čisté značení: pravidelné přechody, šrafy, stopčáry, čáry podle vzorů TP 133 (retezy.py).

Vstup znaceni5_surove.pkl (snímek 5 cm z března 2025, potvrzení ze snímku 10 cm z června 2024), v kulisách mimo jeho dosah znaceni_surove.pkl.
Výstup znaceni.pkl [(barva, polygon)], prechody.pkl, cary.pkl [(křivka, šířka, barva, vzor)].
"""
import collections
import sys

import numpy as np
import shapely
from shapely import STRtree
from shapely.geometry import LineString, Polygon, box

sys.path.insert(0, "/home/claude/barrandov/gen")
import geo  # noqa: E402

import dopravni_hriste as DH  # noqa: E402
import overeni as OV  # noqa: E402
import retezy as RZ  # noqa: E402
import rucne_znaceni  # noqa: E402
import v11  # noqa: E402
import sipky as SP  # noqa: E402
from spolecne import X0, X1, Z0, Z1, uloz, vystup  # noqa: E402
from zebry import ctverce, dotahni, je_na_snimku, pruh, spoj_zebry, srovnej  # noqa: E402

DOSAH5 = 1435.2                                          # východní okraj snímku 5 cm


def smer(p):
    d = p[-1] - p[0]
    return d / max(np.linalg.norm(d), 1e-9)


def kousky():
    """Kousky čar oříznuté na své buňky, s příznakem jistoty (barvu potvrzuje druhé datum snímkování)."""
    A = []
    for zdroj in (5, 10):
        for (cx, cz, h), L in vystup("znaceni5_surove.pkl" if zdroj == 5 else "znaceni_surove.pkl"):
            if zdroj == 10 and cx - 64 < DOSAH5 - 8:
                continue
            ram = box(cx - 64, cz - 64, cx + 64, cz + 64)
            for q in L:
                if zdroj == 10:
                    k, l2, s = max(q["kk"]), min(q["kk"]), q["s"] - .06
                    jisty = l2 > .10 and k > .22
                    slaby = False
                else:
                    k, l2, s = q["k"], q["l2"], q["s"]
                    jisty = l2 > max(.09, .28 * k) and k > .11
                    slaby = k > .42 and q["rovn"] < .32 and .15 < s < .62
                if s > .8 or not (jisty or slaby):
                    continue
                p = q["p"]
                m = p[len(p) // 2]
                if abs(m[0] - cx) > 72 and abs(m[1] - cz) > 72:
                    continue
                b, g, r = q["dc"]
                barva = "modra" if b - r > .035 else "zluta" if b < -.022 and r > .004 else "bila"
                for x in shapely.get_parts(shapely.intersection(LineString(p), ram)):
                    if x.geom_type != "LineString" or x.length < .33:
                        continue
                    A.append(dict(p=np.asarray(x.coords), l=x.length, s=s, k=k, jist=jisty, barva=barva))
    return A


def hrany_silnic():
    """Úsečky os ulic (na poznání vjezdů a křižovatek v mezeře čáry)."""
    import json
    U = []
    for e in json.load(open("/home/claude/barrandov/web/data/site.json", encoding="utf-8"))["edges"]:
        q = np.array([[a[0], -a[1]] for a in e[7]], float)
        U.append(np.stack([q[:-1], q[1:]], 1))
    return np.concatenate(U)


class Krizeni:
    """Kříží mezeru v čáře jiná ulice?"""

    def __init__(self):
        self.u = hrany_silnic()
        self.t = STRtree(shapely.linestrings(self.u))
        self.d = RZ.jed(self.u[:, 1] - self.u[:, 0])

    def __call__(self, a, b):
        i, j = self.t.query(shapely.linestrings(np.stack([a, b], 1)), predicate="intersects")
        d = RZ.jed(b - a)
        r = np.zeros(len(a), bool)
        r[i[np.abs((d[i] * self.d[j]).sum(1)) < .77]] = True
        return r

    def napric(self, m, d):
        """Leží kousek napříč nejbližší ulici (stopčára)?"""
        j = self.t.query_nearest(shapely.Point(m), max_distance=8, all_matches=False)
        d = d / max(np.hypot(*d), 1e-6)
        return len(j) > 0 and abs(float(self.d[j[0]] @ d)) < .5


def pulky(A):
    """Pruh přechodu přerušený vodicím pásem pro nevidomé je na snímku ze dvou půlek na jedné přímce: spojí je do jednoho kusu."""
    i = np.array([k for k, a in enumerate(A) if a["s"] > .34 and .9 < a["l"] < 3. and a["jist"]], int)
    if len(i) < 2:
        return A
    m = np.array([(A[k]["p"][0] + A[k]["p"][-1]) / 2 for k in i])
    d = np.array([smer(A[k]["p"]) for k in i])
    l = np.array([A[k]["l"] for k in i])
    t = STRtree(shapely.points(m))
    u, v = t.query(shapely.points(m), predicate="dwithin", distance=3.6)
    par = []
    for a, b in zip(u, v):
        if a >= b or abs(d[a] @ d[b]) < .985:
            continue
        w = m[b] - m[a]
        mezera = abs(w @ d[a]) - (l[a] + l[b]) / 2
        if abs(w @ np.array([-d[a][1], d[a][0]])) < .22 and .05 < mezera < 1.1 and l[a] + l[b] + mezera < 6.4:
            par.append((mezera, a, b))
    vzato, novy = set(), []
    for _, a, b in sorted(par):
        if a in vzato or b in vzato:
            continue
        vzato |= {a, b}
        p = np.vstack([A[i[a]]["p"], A[i[b]]["p"]])
        s = (p - m[a]) @ d[a]
        p = p[[int(np.argmin(s)), int(np.argmax(s))]]
        q = A[i[a]]
        novy.append(dict(q, p=np.array([p[0], (p[0] + p[1]) / 2, p[1]]), l=float(np.hypot(*(p[1] - p[0]))), s=(q["s"] + A[i[b]]["s"]) / 2))
    pryc = {int(i[k]) for k in vzato}
    print("půlek přechodů spojeno", len(novy))
    return [a for k, a in enumerate(A) if k not in pryc] + novy


class Ulice:
    """Směry ulic v okolí bodu a přechody z mapy: podle nich se zebra pozná od šrafovaného stínu."""

    def __init__(self):
        self.u = hrany_silnic()
        self.t = STRtree(shapely.linestrings(self.u))
        self.d = RZ.jed(self.u[:, 1] - self.u[:, 0])
        N, _, _ = geo.osm()
        self.k = STRtree([shapely.Point(x, -n) for x, n, t in N.values() if t and t.get("highway") == "crossing" and t.get("crossing") not in ("unmarked", "no") and t.get("crossing:markings") != "no"])

    def odklon(self, c, d):
        """Nejmenší úhel (stupně) mezi směrem d a ulicemi do 9 m od bodu; None, když tu ulice není."""
        j = self.t.query(shapely.Point(c), predicate="dwithin", distance=9)
        return float(np.degrees(np.arccos(np.clip(np.abs(self.d[j] @ d), 0, 1))).min()) if len(j) else None

    def pres(self, konce, t):
        """Protíná spojnici konců kolmo osa ulice?"""
        j = self.t.query(LineString(konce), predicate="intersects")
        return len(j) > 0 and bool((np.abs(self.d[j] @ t) > .94).any())

    def v_mape(self, c, r=5.5):
        return len(self.k.query(shapely.Point(c), predicate="dwithin", distance=r)) > 0


def srafa(A, g, n, c0, t):
    """Šikmé rovnoběžné čáry (V 13): pruhy přesně tam, kde jsou vidět; vynechaný pruh mezi dvěma sousedy se doplní podle nich."""
    K = []
    for k in g:
        p = A[k]["p"]
        v = (p - c0) @ t
        K.append((float(((p[0] + p[-1]) / 2 - c0) @ n), float(v.min()), float(v.max()), min(max(A[k]["s"], .4), .55)))
    K.sort()
    kr = np.median(np.diff([k[0] for k in K])) if len(K) > 2 else 1.
    kr = kr if .8 < kr < 2.4 else 1.
    o = []
    for a, b in zip(K, K[1:] + [None]):
        o.append(a)
        if b is not None and 1.6 * kr < b[0] - a[0] < 3.4 * kr:
            m = int(round((b[0] - a[0]) / kr))
            o += [tuple(a[i] + (b[i] - a[i]) * q / m for i in range(4)) for q in range(1, m)]
    return [("bila", Polygon([c0 + n * (u + w / 2) + t * v0, c0 + n * (u - w / 2) + t * v0, c0 + n * (u - w / 2) + t * v1, c0 + n * (u + w / 2) + t * v1])) for u, v0, v1, w in o]


def siroke(A):
    """Široké pruhy jako celé plochy (pruhy5.py); na východ od snímku 5 cm kousky os ze snímku 10 cm."""
    B, G = [], []
    for x, z, dx, dz, l, w, *_ in vystup("pruhy5.pkl"):
        c, d = np.array([x, z]), np.array([dx, dz])
        B.append(dict(p=np.array([c - d * l / 2, c, c + d * l / 2]), l=float(l), s=float(w), jist=True, barva="bila"))
        G.append(LineString([c - d * l / 2, c + d * l / 2]).buffer(w / 2 + .22, cap_style="flat"))
    # pruh srostlý s okrajovou čárou stínu plocha nenajde, osa ano: doplnit kousky os, které v žádném pruhu neleží
    K = [a for a in A if a["s"] > .36 and a["l"] > .95 and a["jist"]]
    m = np.zeros(len(K), bool)
    m[STRtree(G).query(shapely.points([a["p"][len(a["p"]) // 2] for a in K]), predicate="within")[0]] = True
    B += [a for a, q in zip(K, m) if not q]
    return pulky(B)


def prechody(vse, R, S):
    """Zebry a šrafované stíny: rovnoběžné pruhy po metru; vrátí polygony pruhů, popis přechodů a které kousky os k nim patří."""
    A = siroke(vse)
    mid = np.array([a["p"][len(a["p"]) // 2] for a in A])
    dr = np.array([smer(a["p"]) for a in A])
    ln = np.array([a["l"] for a in A])
    sir = np.array([a["s"] for a in A])
    jist = np.array([a["jist"] for a in A])
    pr = np.flatnonzero((sir > .28) & (ln > .7) & (ln < 8.5) & jist)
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
            if abs(d @ dr[ia]) < max(.45 * min(ln[ia], ln[ib]) + .4, .5 * (ln[ia] + ln[ib]) - .25 * min(ln[ia], ln[ib]) if min(ln[ia], ln[ib]) > 1.2 else 0):
                ot[kor(a)] = kor(b)
    G = {}
    for a in range(len(pr)):
        G.setdefault(kor(a), []).append(pr[a])
    out, prech, zeb = [], [], []
    tpk = STRtree(np.array([s[2] for s in S if s[0] == "parkoviste"], object))
    ul, sraf, falesne = Ulice(), 0, 0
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
        # zebra má pruhy rovnoběžné s ulicí; šikmé čáry stínu míří 30–60° k ní a jejich konce ujíždějí nebo se zkracují
        od = ul.odklon(c0, t)
        mapa = ul.v_mape(c0)
        nestejne = np.std(v1 - v0) / max(np.mean(v1 - v0), .1)
        if od is not None and od > 65 and nestejne < .25 and len(g) > 3 and w.mean() > 1.6:
            od = 0.                                      # pruhy kolmo k hlavní ulici: přechod přes ústí boční ulice, ne šrafy
        if od is not None and (od > (28 if mapa else 24) or abs(sklon) > (.62 if mapa else .30) or nestejne > .42 and not mapa):
            if len(g) > 3 or w.max() > 1.8:
                out += srafa(A, g, n, c0, t)
                sraf += 1
            continue
        if np.median(w) < 1.3 and not mapa:              # řada krátkých čárek (rampa, text, dělicí čára V 2b) není přechod
            continue
        sklon = float(np.clip(sklon, -.7, .7))
        L = 4. if abs(L - 4) < .45 else 3. if abs(L - 3) < .4 else round(L * 2) / 2
        lo, hi = float(k.min() * krok + faze), float(k.max() * krok + faze)
        kt, po = je_na_snimku(c0 + t * posun, t, n, lo, hi, L)
        if not mapa and (kt < 20 or po < .55 or hi - lo < 2.7):  # bez dokladu v mapě musí být pruhy opravdu vidět: rytmus holých stromů a panelů není zebra
            falesne += 1
            continue
        jiste = kt > 35 and po > .75 and od is not None and od < 12 and nestejne < .2
        zeb.append(dict(c=c0 + t * posun, t=t, n=n, a=lo, b=hi, k=float(krok), L=max(L, 3.), sk=sklon, m=mapa, j=jiste, v=kt if po > .5 and (od or 0) < 14 else 0.))
    zeb = spoj_zebry(zeb, R)
    Ch = STRtree(np.array([s[2] for s in S if s[0] in ("chodnik", "zpevnena", "mlat", "schody", "zastavka")], object))
    hotove = []
    for q in sorted(zeb, key=lambda q: q["a"] - q["b"]):
        dotahni(q, R, Ch)
        if q["b"] - q["a"] < 2.7:
            continue
        cel = shapely.union_all(np.array([pruh(q, q["a"]), pruh(q, q["b"])], object)).convex_hull
        st, pul = q["c"] + (q["n"] + q["t"] * q["sk"]) * (q["a"] + q["b"]) / 2, (q["b"] - q["a"]) / 2
        if any(abs((st - c_) @ t_) < 7 and abs((st - c_) @ n_) < p_ + .3 * pul for c_, t_, n_, p_ in hotove):
            continue                                     # druhý odečet téhož přechodu nebo drobné značky vedle něj
        konce = [q["c"] + q["n"] * e for e in (q["a"], q["b"])]
        silna = q["v"] > 40 and q["b"] - q["a"] > 4.5
        if not q["m"] and not q["j"] and not silna and not all(len(Ch.query(shapely.Point(e), predicate="dwithin", distance=1.8)) for e in konce):
            falesne += 1
            continue
        if not any(len(Ch.query(shapely.Point(e), predicate="dwithin", distance=3.2)) for e in konce) and not (q["j"] and ul.pres(konce, q["t"]) or q["m"] and q["v"] > 25):
            falesne += 1                                 # zebra odnikud nikam: šrafy, plechová střecha, kmeny v lese
            continue
        i_ = np.arange(int(round((q["b"] - q["a"]) / q["k"])) + 1)
        kr = (q["b"] - q["a"]) / max(i_[-1], 1)
        P = [pruh(q, q["a"] + j * kr) for j in i_]
        out += [("bila", g) for g in P]
        prech.append((q["c"], q["t"], q["n"], (q["a"], q["b"]), q["L"], cel.buffer(.35)))
        hotove.append((st, q["t"], q["n"], pul))
    v = np.zeros(len(vse), bool)                         # kousky os, které leží v pruzích, se už jako čáry nekreslí
    if out:
        tt = STRtree(np.array([shapely.buffer(o[1], .16, quad_segs=2) for o in out] + [p[5] for p in prech], object))
        v[tt.query(shapely.points([a["p"][len(a["p"]) // 2] for a in vse]), predicate="within")[0]] = True
    print("přechodů", len(prech), "šrafovaných stínů", sraf, "falešných zeber", falesne)
    return out, prech, v


class Kraj:
    """Vzdálenost bodů od kraje vozovky."""

    def __init__(self, R):
        hr = shapely.get_parts(shapely.boundary(shapely.get_parts(R)))
        self.t = STRtree(shapely.linestrings(np.concatenate([np.stack([c[:-1], c[1:]], 1) for c in (shapely.get_coordinates(h) for h in hr)])))

    def __call__(self, P):
        i, d = self.t.query_nearest(shapely.points(P), return_distance=True, all_matches=False)
        o = np.full(len(P), 99.)
        o[i[0]] = d
        return o


def spojuj(C, kr):
    for dosah, vol in ((.7, .02), (2.2, .02), (4.2, .02), (7.2, .02), (10.5, .018), (16.2, .014)):
        n = 0
        while n != len(C):
            n = len(C)
            C = RZ.spoj(C, dosah, vol, kr)
    return C


def uznat(druh, d, s, k, j, kraj, barva, pricna):
    """Je to barva? Prahy z jízdy sondy auto: nátěr má kontrast 0,8–1,6 a na snímku šířku pod 0,45 m; obrubníky, pruhy mezi kolejemi
    a odlesky jsou slabší nebo širší."""
    if barva == "zluta":
        return s < .42 and k > .35 and d > 1.2
    if barva == "modra":
        return s < .40 and k > .35 and d > 2.
    if druh == "P":
        if kraj < .36:
            return k > .70 and s < .42
        return k > .30 and s < .44 or k > .60 and s < .52 or k > .16 and s < .33 and j > .7
    if druh == "?":
        return k > .45 and s < .46 and kraj > .3 or pricna and k > .5 and s < .64 and 1.8 < d < 12
    return k > .20 and s < .46


def jednou(C):
    """Tutéž čárku mohly najít dva řetězy: ze dvou, které leží přes sebe, zůstane delší."""
    M = np.array([c[0].mean(0) for c in C])
    L = np.array([np.hypot(*(c[0][-1] - c[0][0])) for c in C])
    D = np.array([smer(c[0]) for c in C])
    i, j = STRtree(shapely.points(M)).query(shapely.points(M), predicate="dwithin", distance=4.5)
    v = M[j] - M[i]
    pod, pri = np.abs((v * D[i]).sum(1)), np.abs(v[:, 0] * -D[i][:, 1] + v[:, 1] * D[i][:, 0])
    pres = (L[i] + L[j]) / 2 - pod                           # překryv podél čáry
    m = (np.abs((D[i] * D[j]).sum(1)) > .99) & (pri < .22) & (pres > .5 * np.minimum(L[i], L[j])) & ((L[i] > L[j]) | (L[i] == L[j]) & (i < j))
    pryc = set(j[m].tolist())
    print("  dvojích čárek", len(pryc))
    return [c for k, c in enumerate(C) if k not in pryc]


def cary(A, R, S):
    """Ostatní čáry: řetězy s pravidelným vzorem. Vrátí [(křivka, šířka, barva, druh)]."""
    kr, kraj = Krizeni(), Kraj(R)
    R1 = [RZ.Retez([a["p"]], [(a["s"], a["k"], a["l"], float(a["jist"]))], a["barva"]) for a in A if a["k"] > .36 and a["s"] < .47 and a["jist"]]
    C = spojuj(R1, kr)
    print("  silných kousků", len(R1), "řetězů", len(C), flush=True)
    dl = [c for c in C if c.w > 4]                       # slabé kousky jen tam, kde silná čára ještě není
    pas = STRtree(np.array([shapely.buffer(LineString(np.vstack(c.K)), .45, quad_segs=2) for c in dl], object))
    B = [a for a in A if not (a["k"] > .36 and a["s"] < .47 and a["jist"]) and a["s"] < .66 and (a["k"] > .30 and a["l"] > .7 or a["jist"] and a["k"] > .14 and a["s"] < .40 and a["l"] > 1.)]
    v = np.zeros(len(B), bool)
    v[pas.query(shapely.points([a["p"][len(a["p"]) // 2] for a in B]), predicate="within")[0]] = True
    B = [a for a, q in zip(B, v) if not q]
    C = spojuj(C + [RZ.Retez([a["p"]], [(a["s"], a["k"], a["l"], float(a["jist"]))], a["barva"]) for a in B], kr)
    print("  se slabými", len(B), "řetězů", len(C), flush=True)
    tp = STRtree(np.array([s[2] for s in S if s[0] == "parkoviste"], object))
    out, zahozeno = [], dict(nejiste=0, barva=0, osamele=0, parkoviste=0)
    osam, overeno = [], collections.Counter()
    for c in C:
        if c.w < .8 or c.w < 1.2 and c.j < .6 * c.w:
            zahozeno["osamele"] += 1
            continue
        K = RZ.krivka(c.K)
        s = np.r_[0, np.cumsum(np.hypot(*np.diff(K, axis=0).T))]
        l = LineString(K)
        I = [(*sorted((l.project(shapely.Point(k[0])), l.project(shapely.Point(k[-1])))), *v) for k, v in zip(c.K, c.V)]
        I = sorted(q for q in I if q[1] - q[0] > .3)
        if not I:
            continue
        V = OV.oprav(K, s, RZ.vzor([q[:2] for q in I]), overeno)
        if not V:
            continue
        I = np.array(I)
        prav = sum(1 for v in V if v[2] not in ("P", "?"))
        cel = sum(v[1] - v[0] for v in V)
        if c.j < .35 * c.w and not (prav >= 4 and c.j > .12 * c.w):
            zahozeno["nejiste"] += 1
            continue
        sd = np.array([RZ.bod(K, s, (v[0] + v[1]) / 2) for v in V])
        kv = kraj(sd)
        na_p = len(tp.query(shapely.Point(sd[len(sd) // 2]), predicate="within")) > 0
        # vlastnosti běhu stejných čárek společně, plných a samostatných kousků zvlášť
        beh = {}
        for q, v in enumerate(V):
            beh.setdefault(v[2] if not isinstance(v[2], str) else q, []).append(q)
        for d_, Q in beh.items():
            a, b = min(V[q][0] for q in Q), max(V[q][1] for q in Q)
            m = (I[:, 1] > a + .1) & (I[:, 0] < b - .1)
            if not m.any():
                continue
            w = np.minimum(I[m, 1], b) - np.maximum(I[m, 0], a)
            sm, km, jm = (np.average(I[m, q], weights=w) for q in (2, 3, 5))
            for q in Q:
                v = V[q]
                d = v[1] - v[0]
                if v[2] == "P" and d > 7:
                    ke = np.median(kraj(np.array([RZ.bod(K, s, t) for t in np.linspace(v[0], v[1], 9)])))
                else:
                    ke = kv[q]
                u = RZ.usek(K, s, v[0], v[1])
                if not uznat(v[2], d, sm, km, jm, ke, c.b, kr.napric(sd[q], u[-1] - u[0])):
                    zahozeno["barva"] += 1
                    continue
                w_ = RZ.sire(sm, c.w, v[2], d, km)
                if v[2] == "?":                          # samostatný kousek: běžné délky srovnat, drobky odložit
                    L = next((L for L in (3., 1.5, 6.) if abs(d - L) < .13 * L), None)
                    if L:
                        u = RZ.usek(K, s, max(0, (v[0] + v[1] - L) / 2), min(s[-1], (v[0] + v[1] + L) / 2))
                    if len(V) == 1 or d < 1.1:
                        osam.append((u, w_, c.b, "?", d, na_p, jm, sm))
                        continue
                if na_p and cel < 12:
                    osam.append((u, w_, c.b, v[2], d, na_p, jm, sm))
                    continue
                out.append((u, w_, c.b, v[2]))
    # osamělé kousky: rovnoběžné šrafy a řady stání ano, drobky z aut ne
    if osam:
        M = np.array([o[0].mean(0) for o in osam])
        D = np.array([smer(o[0]) for o in osam])
        L = np.array([o[4] for o in osam])
        t = STRtree(shapely.points(M))
        i, j = t.query(shapely.points(M), predicate="dwithin", distance=3.6)
        v = M[j] - M[i]
        pod = np.abs((v * D[i]).sum(1))
        pri = np.abs(v[:, 0] * -D[i][:, 1] + v[:, 1] * D[i][:, 0])
        m = (i != j) & (np.abs((D[i] * D[j]).sum(1)) > .985) & (pod < .6 * L[i] + .8)
        sraf = np.bincount(i[m & (pri > .7) & (pri < 2.4)], minlength=len(osam))
        stani = np.bincount(i[m & (pri > 2.0) & (pri < 3.4)], minlength=len(osam))
        ka = kraj(M)
        for k, (u, w, b, dr_, d, na_p, jis, s_) in enumerate(osam):
            if na_p:
                if stani[k] >= 1 and d > 2.5 and jis > .5:
                    out.append((u, .125, b, "stani"))
                else:
                    zahozeno["parkoviste"] += 1
                continue
            if sraf[k] >= 2 and d > .8:
                out.append((u, .5 if s_ > .40 else .25 if s_ > .3 else .125, b, "sraf"))
            elif d > 2.2 and jis > .5 and ka[k] > .4 or d > 1.2 and jis > .8 and ka[k] > .8:
                out.append((u, w, b, "?"))
            else:
                zahozeno["osamele"] += 1
    print("  zahozeno", zahozeno, "přerušované čáry proti snímku:", dict(overeno))
    return jednou(out)


def main():
    S = vystup("plochy.pkl")
    R = shapely.union_all(np.array([s[2] for s in S if s[0] in ("vozovka", "parkoviste")], object), grid_size=.01)
    shapely.prepare(R)
    A = kousky()
    print("kousků", len(A), "jistých", sum(a["jist"] for a in A), flush=True)
    SI = [SP.polygon(*o[:5]) for o in vystup("sipky.pkl")]          # směrové šipky: přesné tvary, kousky pod nimi pryč
    t = STRtree(np.array([shapely.buffer(g, .12, quad_segs=2) for g in SI], object))
    si = np.zeros(len(A), bool)
    si[t.query(shapely.points([a["p"][len(a["p"]) // 2] for a in A]), predicate="within")[0]] = True
    A = [a for a, q in zip(A, si) if not q]
    out, prech, vp = prechody(A, R, S)
    out += [("bila", g) for g in SI]
    C = cary([a for a, q in zip(A, vp) if not q], R, S)
    n = {}
    for u, s, b, d in C:
        g = LineString(u).buffer(s / 2, cap_style="flat", join_style="mitre", mitre_limit=2, quad_segs=2)
        if g.is_empty:
            continue
        out.append((b, g))
        k = (b, s, d if isinstance(d, str) else "%g/%g" % d)
        n[k] = n.get(k, 0) + LineString(u).length
    for k in sorted(n, key=lambda q: -n[q])[:18]:
        print("   %-6s %.3f m %-8s %7.0f m" % (*k, n[k]))
    uloz("cary.pkl", C)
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
    dop = nevidet = 0
    z_mapy = []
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
        sm = (0., 0.) if t.get("crossing:markings") in ("dashes", "dots") else srovnej(c, d, nv, st, nk)    # poloha z mapy je na metry: srovnat podle snímku
        if sm is None:
            nevidet += 1
            continue
        c, st = c + d * sm[0], st + sm[1]
        pul = np.ptp(u) / 2
        if any(abs((c - c_) @ t_) < 7 and abs((c - c_) @ n_) < p_ + .3 * pul for c_, t_, n_, p_ in z_mapy):
            continue                                     # jeden přechod má v mapě dva body (na každém jízdním pásu)
        z_mapy.append((c, d, nv, pul))
        if t.get("crossing:markings") in ("dashes", "dots"):
            pas = LineString([c + nv * u.min(), c + nv * u.max()]).buffer(2.3, cap_style="flat")
            out = [o for o in out if not shapely.intersection(o[1], pas).area > .6 * o[1].area]    # řady čtverců se jinak čtou jako dvě plné čáry
            out += [("bila", o) for o in ctverce(dict(c=c, t=d, n=nv, a=u.min() + .4, b=u.max() - .4, L=3.2, sk=0.))]
            nk = 0
        for k in range(nk):
            q = c + nv * (st + (k - (nk - 1) / 2) * 1.)
            out.append(("bila", Polygon([q + d * 2 + nv * .25, q + d * 2 - nv * .25, q - d * 2 - nv * .25, q - d * 2 + nv * .25])))
        prech.append((c, d, nv, (u.min(), u.max()), 4., None))
        dop += 1
    print("doplněno podle mapy", dop, "v mapě ano, na snímku není", nevidet)
    for q, G in v11.zastavky() + v11.napisy() + v11.stani_autobusu() + rucne_znaceni.vse():                       # zastávky autobusů: místo útržků klikaté čáry celá značka
        q = shapely.buffer(q, -.25)                      # plná čára podél značky zůstane
        out = [o for o in out if not shapely.area(shapely.intersection(o[1], q)) > .4 * o[1].area] + [("bila", g) for g in G]
    hr = Polygon(DH.cary([DH.HRISTE])[0]).buffer(1.)     # dětské dopravní hřiště má nátěr v poloviční velikosti: bere ho zbytky.py přímo ze snímku
    out = [o for o in out if not hr.contains(shapely.centroid(o[1]))]
    out, na_autech = OV.bez_aut(out, PC)
    print("značek na karoseriích vyřazeno", na_autech)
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
