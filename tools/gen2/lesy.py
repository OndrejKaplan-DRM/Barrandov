"""Les, ne park: v lesících u cest víc kmenů různého stáří, zavřený okraj z keřů a mladých stromků a nepravidelný podrost.

Povrchový model vidí shora jen koruny, takže z husté borové nebo dubové skupiny zbylo pár velkých korun s prázdnem mezi kmeny. Hustota podle zvyklostí
českých příměstských lesů (500–800 kmenů na hektar včetně podrostu) a podle fotografií okraje u Polikliniky Barrandov (docs/PREDLOHY.md).
"""
import cv2
import numpy as np
from scipy.spatial import cKDTree

from spolecne import X0, Z0


def sum_pole(h, w, vel, rng):
    """Hladký šum 0–1 s velikostí skvrn vel (v buňkách)."""
    q = rng.random((h // vel + 3, w // vel + 3)).astype(np.float32)
    q = cv2.resize(q, (q.shape[1] * vel, q.shape[0] * vel), interpolation=cv2.INTER_CUBIC)[:h, :w]
    return np.clip(q, 0, 1)


def rozhod(kde, odstup, rng, obs=None):
    """Nepravidelné rozmístění: náhodné pořadí buněk, kolem každého vybraného bodu volný kruh (odstup v buňkách po 0,5 m, pole nebo číslo)."""
    j, i = np.nonzero(kde)
    p = rng.permutation(len(j))[: max(1, len(j) // 3)]
    j, i = j[p], i[p]
    o = np.zeros(kde.shape, np.uint8) if obs is None else obs
    r = np.broadcast_to(np.asarray(odstup, np.float32), kde.shape)[j, i]
    v = []
    for k, (a, b, c) in enumerate(zip(j.tolist(), i.tolist(), r.tolist())):
        if not o[a, b]:
            cv2.circle(o, (b, a), max(1, int(round(c))), 1, -1)
            v.append(k)
    return j[v], i[v]


def pasmo(les, zak, K, dc):
    """Kde se les zahušťuje: souvislý les s korunami do 26 m od cest a zástavby, mimo cesty."""
    husto = cv2.boxFilter((les & K).astype(np.float32), -1, (31, 31)) > .42
    return les & husto & ~zak & (dc < 52)


def zahusti(x, z, v, r, con, zel, les, K, HL, zak, dc, rng):
    """Přidá kmeny mezi velké koruny a zúží je; vrací nové x, z, výška, poloměr, jehličnan, zeleň."""
    h, w = les.shape
    F = pasmo(les, zak, K, dc)
    j, i = np.clip(((z - Z0) * 2).astype(int), 0, h - 1), np.clip(((x - X0) * 2).astype(int), 0, w - 1)
    v_lese = F[j, i]
    r = np.where(v_lese, np.minimum(r, np.clip(.20 * v, 1.4, 3.9)), r)
    obs = np.zeros((h, w), np.uint8)
    for a, b in zip(j[v_lese].tolist(), i[v_lese].tolist()):
        cv2.circle(obs, (b, a), 4, 1, -1)
    n = sum_pole(h, w, 26, rng)
    kj, ki = rozhod(F & (HL > 2.4), 4.6 + 4.8 * n, rng, obs)
    vr = cv2.dilate(HL, np.ones((5, 5), np.uint8))[kj, ki]
    u = rng.random(len(kj))
    nizky = u < .34
    hv = np.where(nizky, 2.8 + 5.2 * rng.random(len(kj)) ** 1.4, vr * (.70 + .32 * rng.random(len(kj))))
    hv = np.maximum(np.minimum(hv, np.maximum(vr, 3.2)), 2.6)
    d, q = cKDTree(np.c_[x, z]).query(np.c_[X0 + (ki + .5) / 2, Z0 + (kj + .5) / 2])
    c2 = np.where(rng.random(len(kj)) < .72, con[q], rng.random(len(kj)) < .25) & ~(nizky & (rng.random(len(kj)) < .6))
    r2 = np.clip(hv * np.where(c2, .15, .19) * (.8 + .5 * rng.random(len(kj))), .8, 3.4)
    print("les: přidáno kmenů", len(kj), "na", round(float(F.sum()) / 4e4, 1), "ha, hustota %.1f na 100 m2" % ((len(kj) + v_lese.sum()) / max(F.sum() / 400., 1)))
    a = lambda s, t: np.r_[s, t].astype(s.dtype)
    return (a(x, X0 + (ki + rng.random(len(ki))) / 2), a(z, Z0 + (kj + rng.random(len(kj))) / 2), a(v, hv), a(r, r2), np.r_[con, c2], np.r_[zel, .25 + .5 * rng.random(len(kj))].astype(np.float32))


def podrost(les, zak, K, dc, rng):
    """Keře: (x, z, výška). Okraj lesa je zavřený od země, uvnitř rostou ve skupinách."""
    F = pasmo(les, zak, K, dc)
    h, w = F.shape
    e = cv2.distanceTransform(np.pad(F, 1)[1:-1, 1:-1].astype(np.uint8), cv2.DIST_L2, 5) / 2     # metry od okraje porostu
    n = sum_pole(h, w, 18, rng)
    okraj = F & (e > .5) & (e < 5.5 + 3 * n)
    a, b = rozhod(okraj & (dc < 60), 2.8 + 1.8 * n, rng)
    hv = np.clip(1.15 + 1.35 * rng.random(len(a)) + .25 * np.minimum(e[a, b], 3), .9, 2.55)
    m = sum_pole(h, w, 11, rng) * .6 + .4 * n
    c, d = rozhod(F & (e >= 5) & (m > .56) & (dc < 50), 3.4 + 2.6 * n, rng)
    hu = np.clip(.45 + 1.5 * rng.random(len(c)) ** 1.6, .4, 2.0)
    print("podrost: okraj", len(a), "uvnitř", len(c))
    j, i, v = np.r_[a, c], np.r_[b, d], np.r_[hv, hu]
    return np.c_[X0 + (i + rng.random(len(i))) / 2, Z0 + (j + rng.random(len(j))) / 2, v], len(a)
