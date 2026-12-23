"""Kousky čar ze snímku → řetězy → pravidelné čáry.

Značení kreslí stroj podle pravidel, takže skutečná čára je hladká, stejně široká a čárky mají stálou délku i mezeru.
Kousky z letecké fotky (přerušené auty, stíny a stromy) se proto napřed spojí do řetězů po oblouku, řetězem se proloží
hladká křivka a na ní se pozná vzor: plná, 3/6 m, 1,5/1,5 m, 3/1,5 m, 1/1 m, 6/3 m. Chybějící čárky se doplní, délky srovnají.
"""
import numpy as np
import shapely
from scipy.linalg import solveh_banded
from shapely import STRtree
from shapely.geometry import LineString

VZORY = [(3., 6., .125), (1.5, 1.5, .25), (3., 1.5, .125), (3., 3., .125), (6., 3., .125), (6., 12., .125), (1., 1., .125), (1.5, 3., .125), (.5, .5, .25)]


MEZER = {v[:2]: max(2, int(16 / (v[0] + v[1]))) for v in VZORY}      # kolik chybějících čárek po sobě ještě doplnit (do 16 m)


def jed(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


class Retez:
    """Posloupnost kousků; každý kousek je pole bodů ve směru řetězu a k němu (šířka na snímku, kontrast, délka, jistota)."""
    __slots__ = ("K", "V", "s", "w", "b", "j")

    def __init__(self, K, V, b):
        self.K, self.V, self.b = K, V, b
        v = np.array(V)
        self.w, self.j = float(v[:, 2].sum()), float((v[:, 2] * v[:, 3]).sum())
        o = np.argsort(v[:, 0])
        self.s = float(v[o, 0][np.searchsorted(np.cumsum(v[o, 2]), v[:, 2].sum() / 2)])

    def konec(self, e):
        """Bod a směr ven na konci e (0 začátek, 1 konec) z posledních 8 m."""
        K = self.K if e else [k[::-1] for k in self.K[::-1]]
        q, d = [], 0.
        for k in K[::-1]:
            q.append(k[::-1])
            d = np.hypot(*(k[-1] - K[-1][-1])) if len(q) > 1 else np.hypot(*(k[0] - k[-1]))
            if d > 8:
                break
        q = np.vstack(q)
        a = q[0]
        q = q[np.hypot(*(q - a).T) < 8.]
        if len(q) < 3:
            return a, jed(a - q[-1])
        r = np.hypot(*(q - a).T)
        if r.max() > 5:                                  # delší úsek může být oblouk: směr z parabolické náhrady
            m = q - a
            t = jed(m[np.argmax(r)])
            n = np.array([-t[1], t[0]])
            u, v = m @ t, m @ n
            c = np.polyfit(u, v, 2)
            return a + n * c[2], -jed(t + n * c[1])
        m = q.mean(0)
        t = np.linalg.svd(q - m, full_matrices=False)[2][0]
        t = t if t @ (a - m) > 0 else -t
        return m + t * ((a - m) @ t), t


def spoj(R, dosah, volnost=.02, krizeni=None):
    """Jedno kolo spojování: vzájemně nejlepší dvojice konců, které leží na společném oblouku."""
    n = len(R)
    E, U = np.zeros((2 * n, 2)), np.zeros((2 * n, 2))
    for i, r in enumerate(R):
        for e in (0, 1):
            E[2 * i + e], U[2 * i + e] = r.konec(e)
    t = STRtree(shapely.points(E))
    a, b = t.query(shapely.points(E), predicate="dwithin", distance=dosah)
    m = a // 2 != b // 2
    a, b = a[m], b[m]
    v = E[b] - E[a]
    g = np.hypot(*v.T)
    nic = g < .30
    th1 = np.arctan2(U[a][:, 0] * v[:, 1] - U[a][:, 1] * v[:, 0], (U[a] * v).sum(1))
    w = -U[b]
    th2 = np.arctan2(v[:, 0] * w[:, 1] - v[:, 1] * w[:, 0], (v * w).sum(1))
    dt = np.arctan2(U[a][:, 0] * w[:, 1] - U[a][:, 1] * w[:, 0], (U[a] * w).sum(1))
    bok = np.abs(U[a][:, 0] * v[:, 1] - U[a][:, 1] * v[:, 0])
    e = np.where(nic, bok, g * np.abs(th1 - th2) / 2)
    ok = np.where(nic, (np.abs(dt) < .22) & (bok < .12), (np.abs(th1) < .24) & (np.abs(th2) < .24) & (e < .07 + volnost * g))
    s = np.array([r.s for r in R])
    W = np.array([r.w for r in R])
    B = np.array([r.b for r in R])
    ok &= np.abs(s[a // 2] - s[b // 2]) < np.where(np.minimum(W[a // 2], W[b // 2]) < 1.2, .24, .16)
    ok &= (B[a // 2] == B[b // 2])
    c = g + 8 * e + 3 * (np.abs(th1) + np.abs(th2)) * ~nic
    c = np.where(ok, c, 1e9)
    if krizeni is not None and ok.any():
        k = np.flatnonzero(ok & (g > 2.5))
        c[k[krizeni(E[a[k]], E[b[k]])]] = 1e9
    nej = np.full(2 * n, -1)
    o = np.lexsort((c, a))
    p = o[np.r_[True, np.diff(a[o]) > 0]] if len(o) else o
    p = p[c[p] < 1e8]
    nej[a[p]] = b[p]
    par = {}
    for q in range(2 * n):
        if nej[q] >= 0 and nej[nej[q]] == q:
            par[q] = nej[q]
    pouz = np.zeros(n, bool)
    out = []
    for i in range(n):                                   # projít řetězce od volných konců (pak zbylé uzavřené)
        if pouz[i] or (2 * i in par and 2 * i + 1 in par):
            continue
        out.append(projdi(R, par, pouz, i, 0 if 2 * i not in par else 1))
    for i in range(n):
        if not pouz[i]:
            par.pop(par.pop(2 * i))
            out.append(projdi(R, par, pouz, i, 0))
    return out


def projdi(R, par, pouz, i, vstup):
    K, V, b = [], [], R[i].b
    while True:
        pouz[i] = True
        r = R[i]
        K += r.K if vstup == 0 else [k[::-1] for k in r.K[::-1]]
        V += r.V if vstup == 0 else r.V[::-1]
        q = 2 * i + (1 - vstup)
        if q not in par or pouz[par[q] // 2]:
            break
        i, vstup = par[q] // 2, par[q] % 2
    return Retez(K, V, b) if len(K) > len(r.K) else r


def krivka(K, mez=.12):
    """Hladká křivka řetězem (třetí diference: plynulá změna křivosti); vrací body po půl metru."""
    q = np.vstack([k[np.linspace(0, len(k) - 1, max(2, int(len(k) / 6))).astype(int)] for k in K])
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]
    ok = np.r_[True, np.diff(s) > .02]
    q, s = q[ok], s[ok]
    L = s[-1]
    if L < 14 or len(q) < 6:
        m = q.mean(0)
        t = np.linalg.svd(q - m, full_matrices=False)[2][0]
        t = t if t @ (q[-1] - q[0]) > 0 else -t
        n = np.array([-t[1], t[0]])
        if np.abs((q - m) @ n).max() < max(mez, .012 * L) or len(q) < 4:
            u = (q - m) @ t
            return np.array([m + t * u.min(), m + t * u.max()])
    N = max(5, int(round(L / .5)) + 1)
    u = np.linspace(0, L, N)
    g = np.stack([np.interp(u, s, q[:, 0]), np.interp(u, s, q[:, 1])], 1)
    d = np.abs(u[:, None] - s[np.clip(np.searchsorted(s, u)[:, None] + [-1, 0], 0, len(s) - 1)]).min(1)
    w = np.where(d < .4, 1., 1e-4)
    D = np.array([-1., 3., -3., 1.])
    for lam in (3e5, 3e4, 4e3, 500., 60., 6., .5):
        A = np.zeros((4, N))                             # horní pásy symetrické matice W + λ·D3ᵀD3
        k = np.arange(N - 3)
        for i in range(4):
            for j in range(i, 4):
                np.add.at(A[3 - (j - i)], k + j, lam * D[i] * D[j])
        A[3] += w + 1e-9
        x = solveh_banded(A, g * w[:, None])
        r = np.where(w > .5, np.hypot(*(x - g).T), 0)
        if r.max() < mez:
            break
        x2, r = _bez_vyboceni(A, g, w, r, mez)
        if x2 is not None:
            return x2
    return x


def _bez_vyboceni(A, g, w, r, mez):
    """Krátké vybočení (čára sjela na bok auta nebo na obrubník) nesmí rozvlnit celou křivku: vynechá se, když zbytek sedí a je dlouhý."""
    x, v = None, w
    for _ in range(3):
        m = r > .7 * mez
        i = np.flatnonzero(m)
        beh = max((len(q) for q in np.split(i, np.flatnonzero(np.diff(i) > 3) + 1)), default=0)
        if m.sum() > .16 * (w > .5).sum() or beh > 20 or r.max() > .9:
            return None, r
        v = np.where(m, 1e-4, w)
        B = A.copy()
        B[3] += v - w
        x = solveh_banded(B, g * v[:, None])
        r = np.where(w > .5, np.hypot(*(x - g).T), 0)
        if r[v > .5].max() < mez:
            return x, r
    return None, r


def bod(C, S, u):
    """Bod na lomené čáře ve vzdálenosti u."""
    return np.array([np.interp(u, S, C[:, 0]), np.interp(u, S, C[:, 1])])


def usek(C, S, a, b):
    m = (S > a + .05) & (S < b - .05)
    return np.vstack([bod(C, S, a), C[m], bod(C, S, b)])


def pulmetrove(I):
    """Vodicí čára zastávkových zálivů 0,5/0,5 m: čárky po metru by se jinak slily do plné. Vrátí čárky a zbylé intervaly."""
    c = np.array([(a + b) / 2 for a, b in I])
    d = np.array([b - a for a, b in I])
    ok = (d > .3) & (d < .92)
    out, vzato = [], np.zeros(len(I), bool)
    i = 0
    while i < len(I):
        B = [i] if ok[i] else []
        j = i + 1
        while B and j < len(I) and c[j] - c[B[-1]] < 8.4:
            D = c[j] - c[B[-1]]
            m = max(1, round(D))
            if ok[j] and D > .8 and abs(D - m) < .10 + .04 * m:
                B.append(j)
            j += 1
        if len(B) >= 5 and c[B[-1]] - c[B[0]] < 2.4 * len(B):
            u, n = c[B], np.r_[0, np.cumsum(np.maximum(1, np.round(np.diff(c[B]))))]
            k = np.polyfit(n, u, 1) if n[-1] < 60 else None
            for q in range(int(n[-1]) + 1):
                m = np.interp(q, n, u) if k is None else np.polyval(k, q)
                out.append([m - .25, m + .25, (.5, .5)])
            vzato |= (c > u[0] - .3) & (c < u[-1] + .3)
            i = B[-1] + 1
        else:
            i += 1
    return out, [q for q, v in zip(I, vzato) if not v]


def vzor(I, zakryto=None):
    """Intervaly natřených míst → [(od, do, druh)]; druh = 'P' plná nebo (délka, mezera)."""
    drobne, I = pulmetrove(sorted(I))
    if not I:
        return drobne
    J = []
    for a, b in I:
        if J and a - J[-1][1] < .38:
            J[-1][1] = max(b, J[-1][1])
        else:
            J.append([a, b])
    I = np.array(J)
    d = I[:, 1] - I[:, 0]
    c = I.mean(1)
    n = len(I)
    druh = [None] * n
    best = [0] * n
    for L, G, _ in VZORY:
        t = max(.16 * L, .22)
        ok = np.abs(d - L) < t
        T = L + G
        i = 0
        while i < n:                                     # nejdelší běhy: sousední čárky vzdálené celý počet period
            if not ok[i]:
                i += 1
                continue
            B = [i]
            j = i + 1
            while j < n:
                D = c[j] - c[B[-1]]
                m = round(D / T)
                if ok[j] and 1 <= m <= MEZER[(L, G)] and abs(D - m * T) < .05 * m * T + .13:
                    B.append(j)
                    j += 1
                elif j + 1 < n and ok[j + 1] and d[j] < L:     # zkrácená (zakrytá) čárka uvnitř běhu se přeskočí
                    D = c[j + 1] - c[B[-1]]
                    m = round(D / T)
                    if 1 <= m <= MEZER[(L, G)] and abs(D - m * T) < .05 * m * T + .13:
                        B.append(j + 1)
                        j += 2
                    else:
                        break
                else:
                    break
            if len(B) >= (2 if L >= 2.5 else 3):
                for k in range(B[0], B[-1] + 1):
                    if len(B) > best[k]:
                        best[k], druh[k] = len(B), (L, G, B[0], tuple(B))
            i = max(B[-1], i + 1) if len(B) > 1 else i + 1
    out = []
    hot = set()
    for k in range(n):
        if druh[k] is None:
            out.append([I[k, 0], I[k, 1], "P" if d[k] > 4.1 else "?"])
            continue
        L, G, a0, B = druh[k]
        B = tuple(b for b in B if druh[b] is druh[k] or druh[b] == druh[k])
        if (L, G, a0) in hot:
            continue
        hot.add((L, G, a0))
        T = L + G
        for x, y in zip(B, B[1:] + (None,)):
            out.append([c[x] - L / 2, c[x] + L / 2, (L, G)])
            if y is not None:
                m = max(1, round((c[y] - c[x]) / T))
                for q in range(1, m):
                    z = c[x] + (c[y] - c[x]) * q / m
                    out.append([z - L / 2, z + L / 2, (L, G)])
    if drobne:
        a, b = drobne[0][0], drobne[-1][1]
        out = [q for q in out if q[1] < a + .3 or q[0] > b - .3] + drobne
    out.sort(key=lambda q: q[0])
    r = []
    for q in out:                                        # plné čáry: mezery po autech a stínech zacelit
        if r and q[2] == "P" and r[-1][2] == "P" and q[0] - r[-1][1] < 9.:
            r[-1][1] = q[1]
        elif r and q[0] < r[-1][1] + .05:                # překryv
            if q[1] > r[-1][1] + .4 and q[2] == r[-1][2] == "P":
                r[-1][1] = q[1]
        else:
            r.append(q)
    return r


def sire(s, w, druh, delka, k=1.):
    """Skutečná šířka podle vzoru a šířky na snímku (rozmazání snímku přidá asi 0,12 m)."""
    if druh == (.5, .5):
        return .25
    if druh != "P" and druh != "?":
        z = next(v[2] for v in VZORY if v[:2] == druh)
        return .25 if druh == (1.5, 1.5) and s > .27 else .125 if druh == (1.5, 1.5) else .5 if s > .45 and druh[0] < 2 else z
    if s < .30 or k < .45 and s < .40:                   # sešlapaná čára se na snímku rozšíří
        return .125
    return .25 if s < .43 or delka > 14 else .5
