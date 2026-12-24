"""Společné: 3D budovy IPR v souřadnicích scény, půdorysy střech."""
import numpy as np
import shapely

from spolecne import O, nacti


def nacti_vse():
    """3D model města opravený podle měření povrchu (domy_dnes.py) a k němu domy mladší než podklady (zastavba.py), vše v UTM."""
    import domy_dnes
    import pasy
    import zastavba
    B, A = nacti("bud3d.pkl")
    B1, A1, pryc = domy_dnes.tela()
    for k in pryc:
        B.pop(k, None)
    B2, A2, _ = zastavba.domy()
    for b, a in ((B1, A1), (B2, A2), pasy.tela()):
        B.update(b)
        A.update(a)
    import strisky
    return strisky.uprav(B, A, pudorys)


def nacti_b():
    """Domy v souřadnicích scény bez nástaveb na střechách (ty by vypadaly jako domy na nohách s volným přízemím); předsazená průčelí ano."""
    B, A = nacti_vse()
    B = {k: v for k, v in B.items() if not 880000 <= k < 890000}
    B = {k: np.stack([v[..., 0] - O[0], v[..., 2] - 300, O[1] - v[..., 1]], -1) for k, v in B.items()}   # x, y (výška), z
    return B, A


def nahore(T, mez=.2):
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    l = np.linalg.norm(n, axis=1)
    return np.abs(n[:, 1]) / np.maximum(l, 1e-9) > mez, n, l


def pudorys(T):
    m, n, l = nahore(T)
    P = [shapely.Polygon(x[:, [0, 2]]) for x in T[m]]
    P = [p.buffer(0) for p in P if p.area > 1e-4]
    return shapely.union_all(np.array(P, object), grid_size=.01) if P else shapely.Polygon()


def dle_pudorysu(q, p):
    """Stěny na obvodu otočí podle půdorysu (scéna x, z): kde je jedna strana stěny v domě a druhá venku, rozhodne on; paprsky selžou u děravých modelů."""
    a, b, c = q[:, 0], q[:, 1], q[:, 2]
    N = np.cross(b - a, c - a)
    A = np.linalg.norm(N, axis=1)
    w = np.where((A > 1e-3) & (np.abs(N[:, 2]) < .12 * np.maximum(A, 1e-9)))[0]
    if len(w) < 3 or p.is_empty:
        return q
    n = N[w, :2] / np.linalg.norm(N[w, :2], axis=1)[:, None]
    S = q[w].mean(1)
    f = lambda s: shapely.contains_xy(p, S[:, 0] + n[:, 0] * s - O[0], O[1] - S[:, 1] - n[:, 1] * s)
    ven, dov = f(.25), f(-.25)
    ob = w[ven & ~dov]                                   # normála míří do domu
    q = q.copy()
    q[ob] = q[ob][:, ::-1]
    return q


def orientuj(q):
    """Otočí stěny, které ve zdrojovém modelu míří dovnitř domu (mimo sídliště většina).

    Z těžiště každého stěnového trojúhelníku vede tři vodorovné paprsky ve směru normály a počítá průchody
    ostatními stěnami: lichý počet = normála míří dovnitř. q: (n,3,3) E, N, výška. Vrací (q, podíl otočené plochy).
    """
    a, b, c = q[:, 0], q[:, 1], q[:, 2]
    N = np.cross(b - a, c - a)
    A = np.linalg.norm(N, axis=1)
    w = np.where((A > 1e-3) & (np.abs(N[:, 2]) < .12 * np.maximum(A, 1e-9)))[0]
    if len(w) < 3:
        return q, 0.
    n = N[w, :2] / np.linalg.norm(N[w, :2], axis=1)[:, None]
    T = q[w]
    S = T.mean(1)
    hl = np.zeros(len(w))
    e1, e2 = T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]
    for uh in (.07, .53, -.61):
        co, si = np.cos(uh), np.sin(uh)
        D = np.c_[n[:, 0] * co - n[:, 1] * si, n[:, 0] * si + n[:, 1] * co, np.zeros(len(w))]
        for k in range(0, len(w), 400):                 # paprsky po dávkách kvůli paměti
            d, s = D[k:k + 400, None], S[k:k + 400, None]
            h = np.cross(d, e2[None])
            det = (e1[None] * h).sum(-1)
            f = np.where(np.abs(det) > 1e-9, 1 / np.where(np.abs(det) > 1e-9, det, 1), 0)
            r = s - T[None, :, 0]
            u = f * (r * h).sum(-1)
            g = np.cross(r, e1[None])
            v = f * (d * g).sum(-1)
            t = f * (e2[None] * g).sum(-1)
            z = (f != 0) & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > .03)
            hl[k:k + 400] += np.where(z.sum(1) % 2, -1, 1)
    P = A[w]
    j = np.abs(hl) == 3                                  # všechny tři paprsky se shodly
    m = (np.sign(hl[j]) * P[j]).sum()
    ot = np.where(j, hl < 0, m < 0)                      # nejisté podle většiny domu
    q = q.copy()
    q[w[ot]] = q[w[ot]][:, [0, 2, 1]]
    return q, float(P[ot].sum() / P.sum())
