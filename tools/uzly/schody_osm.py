"""Schodiště, která technická mapa nemá: osa z OpenStreetMap, převýšení z terénu, stupně a podesty podle pravidel.

Technická mapa kreslí stupně hlavně u domů, zastávek a podchodů. Schody ve svazích a v zeleni má jen jako chodník, takže z nich byla
hladká rampa se sklonem až 60 % (sonda chodec, prosinec 2026: 72 z 94 schodišť). Pravidla: stupeň 15,5 × 31 cm, nejvýš 12 stupňů v rameni,
mezi rameny podesta aspoň 0,9 m, ramena leží tam, kde je svah nejstrmější.
"""
import numpy as np
import shapely
from shapely import STRtree
from shapely.geometry import LineString
from shapely.ops import substring

STUPEN, HLOUBKA, NEJ = .155, .31, 12
CHUZE = ("chodnik", "zpevnena", "mlat", "schody", "hlina")


def isotonni(y):
    """Nejbližší neklesající posloupnost (sdružování porušení sousedů)."""
    H, W = [], []
    for v in y:
        H.append(float(v))
        W.append(1)
        while len(H) > 1 and H[-2] > H[-1]:
            h, w = H.pop(), W.pop()
            H[-1] = (H[-1] * W[-1] + h * w) / (W[-1] + w)
            W[-1] += w
    return np.repeat(H, W)


def useky(l, lom=14.):
    """Přímé kusy osy: [(od, do)] podél čáry; zlomy menší než lom stupňů se narovnají."""
    c = shapely.get_coordinates(l.simplify(.35))
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(c, axis=0).T))] * (l.length / max(LineString(c).length, 1e-9))
    d = np.diff(c, axis=0)
    a = np.degrees(np.arctan2(d[:, 1], d[:, 0]))
    K = [0]
    for i in range(1, len(d)):
        if abs((a[i] - a[i - 1] + 180) % 360 - 180) > lom:
            K.append(i)
    K.append(len(c) - 1)
    return [(float(s[i]), float(s[j])) for i, j in zip(K[:-1], K[1:]) if s[j] - s[i] > .3]


def sirka(l, S, strom, t):
    """Šířka schodiště: údaj z mapy, jinak příčný řez plochou, po které vede; výchozí 1,8 m."""
    try:
        return float(np.clip(float(str(t.get("width")).replace("m", "")), .9, 8))
    except ValueError:
        pass
    W = []
    for s in np.linspace(.15, .85, 7) * l.length:
        p, q = (np.asarray(l.interpolate(np.clip(s + k, 0, l.length)).coords[0]) for k in (-.4, .4))
        d = (q - p) / max(np.hypot(*(q - p)), 1e-9)
        m, n = (p + q) / 2, np.array([-d[1], d[0]])
        rez = LineString([m - n * 5, m + n * 5])
        g = [S[i][2].buffer(.03) for i in strom.query(rez, predicate="intersects") if S[i][0] in CHUZE or S[i][0] == "stavba" and S[i][2].area < 60]
        for k in shapely.get_parts(shapely.intersection(shapely.union_all(g), rez)) if g else ():
            if k.distance(shapely.Point(m)) < .5:
                W.append(k.length)
    W = [w for w in W if .8 < w < 7]
    return float(np.clip(np.median(W), 1.1, 5.)) if len(W) > 2 else 1.8


def ramena(l, y0, y1, Y, w, n=None):
    """Rozdělí převýšení na ramena podél osy l; Y(s) je terén. Vrátí ramena a podesty ve tvaru jako schodiste.py."""
    sm = 1 if y1 > y0 else -1
    dh = abs(y1 - y0)
    n = n if n and .11 < dh / n < .20 else max(2, int(round(dh / STUPEN)))
    U = useky(l)
    L = sum(b - a - .1 for a, b in U)
    g = HLOUBKA
    if n * g > .94 * L:
        g = max(.94 * L / n, .26)
        n = min(n, int(.94 * L / g))
    if n < 2:
        return [], []
    h = min(dh / n, .185)
    s = np.linspace(0, l.length, max(8, int(l.length / .25)))
    yi = isotonni(sm * np.asarray(Y(s)))
    yi = np.clip((yi - yi[0]) / max(yi[-1] - yi[0], 1e-6), 0, 1) * n      # terén vyjádřený ve stupních
    meze = [0.] + [float(np.interp(b, s, yi)) for a, b in U[:-1]] + [float(n)]
    k = [max(0, int(round(q))) for q in np.diff(np.round(meze))]
    vej = [int((b - a - .1) / g) for a, b in U]
    for i in range(len(k)):                              # co se do kusu nevejde, vezme soused
        if k[i] > vej[i]:
            z, k[i] = k[i] - vej[i], vej[i]
            for j in sorted(range(len(k)), key=lambda j: abs(j - i)):
                q = min(z, vej[j] - k[j])
                if j != i and q > 0:
                    k[j] += q
                    z -= q
    out, hotovo = [], 0
    for (a, b), m in zip(U, k):
        if m < 1:
            continue
        a, b = a + (.05 if a < .01 else .25 if b - a > 2 else .02), b - (.05 if b > l.length - .01 else .25 if b - a > 2 else .02)
        volno = (b - a) - m * g
        r = max(1, int(np.ceil(m / NEJ)), int(round(m / (4 if volno > m * g else 10))))
        while r > 1 and (r - 1) * .9 > volno:
            r -= 1
        q = np.diff(np.round(np.linspace(0, m, r + 1))).astype(int)
        st = np.array([np.interp(hotovo + c, yi + np.arange(len(yi)) * 1e-6, s) for c in np.cumsum(q) - q / 2])
        d = q * g
        zac = st - d / 2
        zac[0] = max(zac[0], a)
        for i in range(1, r):
            zac[i] = max(zac[i], zac[i - 1] + d[i - 1] + .9)
        zac[-1] = min(zac[-1], b - d[-1])
        for i in range(r - 2, -1, -1):
            zac[i] = min(zac[i], zac[i + 1] - d[i] - .9)
        zac += max(0, a - zac[0])
        for i in range(r):
            out.append((zac[i], zac[i] + d[i], hotovo, hotovo + int(q[i])))
            hotovo += int(q[i])
    R, P = [], []
    for s0, s1, n0, n1 in out:
        A, B = np.asarray(l.interpolate(s0).coords[0]), np.asarray(l.interpolate(s1).coords[0])
        D = np.hypot(*(B - A))
        if D < .2:
            continue
        d = (B - A) / D
        e = np.array([-d[1], d[0]])
        q = lambda u, v, A=A, d=d, e=e: A + d * u + e * v
        R.append(dict(d=d, e=e, krok=g, car=n1 - n0 + 1, a=A, b=B, w=w, L=float(D), y0=y0 + sm * h * n0, y1=y0 + sm * h * n1, soustava=-1, teren=h * (n1 - n0), dobre=True, zdroj="osm",
                      obrys=shapely.Polygon([q(0, -w / 2), q(D, -w / 2), q(D, w / 2), q(0, w / 2)])))
    for (s0, s1, n0, n1), (t0, t1, m0, m1) in zip(out[:-1], out[1:]):
        if .05 < t0 - s1 < 2.6:                          # krátká podesta je rovná; delší úsek mezi rameny kopíruje terén
            c = substring(l, max(0, s1 - .02), t0 + .02)
            if c.length > .1:
                P.append((c.buffer(w / 2, cap_style="flat", join_style="round"), y0 + sm * h * n1))
    return R, P


# schodiště, která nejsou ani v mapě: odečteno ze snímku 5 cm (horní konec, dolní konec, šířka, stupňů)
RUCNE = [((374.7, -220.1), (375.7, -218.0), 2.3, 8), ((-572.85, 645.1), (-572.7, 647.4), 2.1, 7), ((389.3, -229.0), (390.4, -226.2), 2., 9), ((732.45, -134.6), (733.6, -130.9), 1.25, 11),
         ((-308.4, -272.9), (-311.75, -273.4), 11.4, 6)]             # široké schody před vchodem obchodního centra


def podle_povrchu(q, povrch, y0, y1, konec, n=0):
    """Převýšení z naměřeného povrchu, když je terén rovný: schody na lávku. Dolní konec musí sedět na terénu a sklon na schody; jinak None."""
    c = shapely.get_coordinates(q)
    p = [konec(c[0], c[0] - c[1], povrch, 0), konec(c[-1], c[-1] - c[-2], povrch, 0)]      # nejnižší bod: nad koncem může být koruna stromu
    d = int(p[1] < p[0])
    m = shapely.get_coordinates(shapely.line_interpolate_point(q, np.linspace(.15, .85, 5), normalized=True))
    h = np.asarray(povrch(*m.T))
    if n and abs(p[1] - p[0]) > .19 * n:                 # počet stupňů z mapy je jistější než povrch pod větvemi
        p[1 - d] = p[d] + .185 * n
    sklon = abs(p[1] - p[0]) / q.length
    if abs(p[d] - (y0, y1)[d]) > .6 or not .22 < sklon < .8 or h.min() < min(p) - .5 or np.median(h) > max(p) + .5:
        return None
    return p


def najdi(Z, S, strom, hotova, dumy, vyska, vychod=1300., povrch=None):
    """Nová ramena a podesty pro schodiště z mapy: celá, nebo jen úseky, které technické mapě chybí."""
    from zdroje import X0, Z0, Z1, uroven
    th = STRtree([r["obrys"] for r in hotova])
    td = STRtree(dumy)
    trat = STRtree(np.array([p for d, _, p in S if d == "trat"], object))
    R, P, st = [], [], dict(z_mapy=0, hotova=0, castecne=0, v_dome=0, rovina=0, nova=0, v_trati=0, lavka=0)

    def konec(c, d, f=vyska, q=50):                      # výška terénu (povrchu) těsně za koncem schodiště
        o = np.array([.3, .7, 1.1])[:, None]
        return float(np.percentile(f(*(c + d / max(np.hypot(*d), 1e-9) * o).T), q))

    def u_ramene(c):                                     # výška nejbližšího konce hotového ramene
        r = hotova[int(th.nearest(shapely.Point(c)))]
        return r["y0"] if np.hypot(*(c - r["a"])) < np.hypot(*(c - r["b"])) else r["y1"]
    rucne = STRtree([LineString([a, b]).buffer(w / 2, cap_style="flat") for a, b, w, _ in RUCNE])
    for l, t in Z.cesty(shapely.box(X0 + 6, Z0 + 6, vychod, Z1 - 6), lambda t: t.get("highway") == "steps"):
        if t.get("conveying") not in (None, "no") or l.length < .6 or len(rucne.query(l.interpolate(.5, normalized=True), predicate="within")):
            continue
        st["z_mapy"] += 1
        s = np.linspace(0, l.length, max(4, int(l.length / .4)))
        b = shapely.line_interpolate_point(l, s)
        if t.get("indoor") == "yes" or len(np.unique(td.query(b, predicate="within")[0])) > .4 * len(b) or uroven(t) < 0 and t.get("tunnel"):
            st["v_dome"] += 1
            continue
        kryto = np.zeros(len(b), bool)
        kryto[th.query(b, predicate="dwithin", distance=.6)[0]] = True
        c = shapely.get_coordinates(b)
        z = np.flatnonzero(np.diff(np.r_[True, kryto, True].astype(int)))    # začátky a konce nepokrytých úseků
        postaveno = False
        for u, v in zip(z[::2], z[1::2] - 1):
            if v - u < (1 if not kryto.any() else 4):
                continue
            y0 = konec(c[0], (c[0] - c[1]) / max(np.hypot(*(c[0] - c[1])), 1e-9)) if u == 0 else u_ramene(c[u])
            y1 = konec(c[-1], (c[-1] - c[-2]) / max(np.hypot(*(c[-1] - c[-2])), 1e-9)) if v == len(c) - 1 else u_ramene(c[v])
            q = l if u == 0 and v == len(c) - 1 else substring(l, s[u], s[v])
            n = int(t["step_count"]) if str(t.get("step_count", "")).isdigit() and not kryto.any() else 0
            if abs(y1 - y0) < .28 and not kryto.any() and povrch is not None:
                y0, y1 = podle_povrchu(q, povrch, y0, y1, konec, n) or (y0, y1)
                st["lavka"] += abs(y1 - y0) > .28
            if abs(y1 - y0) < .28 or kryto.any() and abs(y1 - y0) < .12 * q.length:
                continue
            r, p = ramena(q, y0, y1, lambda w, q=q: vyska(*shapely.get_coordinates(shapely.line_interpolate_point(q, w)).T), sirka(q, S, strom, t), n)
            if any(len(trat.query(k["obrys"].buffer(-.2), predicate="intersects")) for k in r):
                st["v_trati"] += 1
                continue
            for k in r:
                k["osm"] = t["id"]
            R += r
            P += p
            postaveno |= bool(r)
        st["castecne" if kryto.any() and postaveno else "nova" if postaveno else "hotova" if kryto.mean() > .15 else "rovina"] += 1
    for a, b, w, n in RUCNE:
        q = LineString([a, b])
        c = shapely.get_coordinates(q)
        y0, y1 = konec(c[0], c[0] - c[1]), konec(c[1], c[1] - c[0])
        if abs(y1 - y0) > .28:
            r, p = ramena(q, y0, y1, lambda v, q=q: vyska(*shapely.get_coordinates(shapely.line_interpolate_point(q, v)).T), w, n if .11 < abs(y1 - y0) / n < .2 else None)
            R += r
            P += p
    return R, P, st
