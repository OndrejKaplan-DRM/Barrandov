"""Střešní okna a sluneční panely na šikmých střechách ze snímku 5 cm.

Každá rovina střechy se narovná do směru okapu a spádu. Na barevné krytině je okno i panel kus bez její barvy (šedomodrý obdélník), na šedé
kus modřejší nebo tmavší. Stín komína barvu krytiny drží, proto nestačí tmavost. Výstup stresni_okna.pkl: okna [(x, z, y, ex, ez, spád, šířka,
výška)] a panely [totéž]; x, z, y je střed obdélníku na rovině střechy, (ex, ez) směr okapu, rozměry jsou skutečné (po spádu). Kreslí stavby.py.
Panely na plochých střechách hledá ploche_panely.py, kreslí se tady: řady na nízké konstrukci se sklonem k jihu, jinak ke straně, kam řada míří.
"""
import sys
from multiprocessing import Pool

import cv2
import numpy as np
import shapely

from spolecne import O, uloz, vystup

PX, VYCHOD, SEVER = .05, 1238., -1431.


def roviny(s):
    """Trojúhelníky střechy po rovinách: [(normála nahoru, trojúhelníky)]."""
    n = np.cross(s[:, 1] - s[:, 0], s[:, 2] - s[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]
    n *= np.where(n[:, 1] < 0, -1, 1)[:, None]
    k = {}
    for i, q in enumerate(np.c_[np.round(n * 12), np.round((s.mean(1) * n).sum(1) * 2)].astype(int).tolist()):
        k.setdefault(tuple(q), []).append(i)
    return [(n[i].mean(0) / np.linalg.norm(n[i].mean(0)), s[i]) for i in k.values()]


def obraz(P, e, d):
    """Rovina střechy narovnaná: řádky po spádu dolů, sloupce podél okapu; (Lab, maska, počátek)."""
    from znaceni5 import orto5
    c = np.concatenate([np.asarray(g.exterior.coords) for g in shapely.get_parts(P)])
    u, v = c @ e, c @ d
    u0, v0 = u.min(), v.min()
    w, h = int((u.max() - u0) / PX) + 1, int((v.max() - v0) / PX) + 1
    x0, z0, x1, z1 = P.bounds
    a, b = x0 - 1, z0 - 1
    n = int(max(x1 - x0, z1 - z0) / PX) + 42
    im = orto5(a, b, n)
    uu, vv = np.meshgrid(u0 + (np.arange(w) + .5) * PX, v0 + (np.arange(h) + .5) * PX)
    x, z = uu * e[0] + vv * d[0], uu * e[1] + vv * d[1]
    q = cv2.remap(im, ((x - a) / PX - .5).astype(np.float32), ((z - b) / PX - .5).astype(np.float32), cv2.INTER_LINEAR)
    m = np.zeros((h, w), np.uint8)
    for g in shapely.get_parts(P):
        r = np.asarray(g.exterior.coords)
        cv2.fillPoly(m, [np.c_[(r @ e - u0) / PX, (r @ d - v0) / PX].round().astype(np.int32)], 1)
    return cv2.cvtColor(cv2.GaussianBlur(q, (0, 0), .8).astype(np.float32) / 255, cv2.COLOR_BGR2LAB), m, u0, v0


def najdi(a):
    k, L_ = a
    okna, panely = [], []
    for n, t in L_:
        sp = np.degrees(np.arccos(np.clip(n[1], -1, 1)))
        if not 12 < sp < 62:
            continue
        P = shapely.union_all([shapely.Polygon(x[:, [0, 2]]).buffer(.01) for x in t])
        if P.area < 14 or P.bounds[2] > VYCHOD or P.bounds[1] < SEVER:
            continue
        d = np.array([n[0], n[2]]) / np.hypot(n[0], n[2])        # po spádu dolů
        e = np.array([-d[1], d[0]])
        I, m, u0, v0 = obraz(P, e, d)
        vn = cv2.erode(m, np.ones((9, 9), np.uint8)) > 0
        if vn.sum() < 2000:
            continue
        L, A, B = I[..., 0], I[..., 1], I[..., 2]
        z = np.median(I[vn], 0)
        C0 = float(np.hypot(z[1], z[2]))
        if C0 > 13:
            W = vn & (np.hypot(A, B) < .55 * C0) & (B < z[2] - 6) & (B < 6) & (A < 9)
        else:
            W = vn & ((B < z[2] - 4.5) & (np.abs(L - z[0]) > 3) | (L < z[0] - 13) & (B < 1.5))
        W = cv2.morphologyEx(W.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
        W = cv2.morphologyEx(W, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
        if W[vn].mean() > .8:                            # celá rovina jiné barvy: stín stromu nebo špatná střecha
            continue
        co = n[1]                                        # kosinus sklonu: délka po spádu = půdorys / co
        o_, p_, hotove = [], [], np.zeros(W.shape, np.uint8)
        for velke in (True, False):                      # pole panelů má mezi moduly světlé spáry: nejdřív je spojit, okna až ze zbytku
            Q = cv2.morphologyEx(W, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8)) if velke else W & (hotove == 0)
            for q in cv2.findContours(Q, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0]:
                S = cv2.contourArea(q) * PX * PX
                if S < (3. if velke else .22):
                    continue
                (cx, cy), (w, h), u = cv2.minAreaRect(q)
                if abs(u) > 45:                          # verze OpenCV se liší znaménkem úhlu
                    w, h, u = h, w, u - np.copysign(90, u)
                if abs(u) > 11 or w * h * PX * PX * (.84 if velke else .66) > S:
                    continue
                r = np.zeros(W.shape, np.uint8)
                cv2.fillPoly(r, [cv2.boxPoints(((cx, cy), (w, h), u)).round().astype(np.int32)], 1)
                kr = (cv2.dilate(r, np.ones((15, 15), np.uint8)) - cv2.dilate(r, np.ones((5, 5), np.uint8))) > 0
                if (vn & (W == 0))[kr].mean() < (.80 if velke else .62):      # stín přechází ze strany na stranu, panel má kolem dokola krytinu
                    continue
                if velke and (np.abs(I[kr] - z).max(1) < 13).mean() < .74:     # u kraje střechy je to stín na zemi
                    continue
                w, h = w * PX, h * PX / co
                j = float(np.median(L[r > 0]))
                zap = (float(u0 + cx * PX), float(v0 + cy * PX), w, h, j)
                if velke:
                    if min(w, h) > .9 and w * h > 3.2 and j < 50 and j < z[0] - 4 and w * h < .8 * P.area / co:
                        p_.append(zap)
                        hotove |= cv2.dilate(r, np.ones((9, 9), np.uint8))
                elif .45 <= w <= 1.7 and .6 <= h <= 2.1 and w < 1.6 * h:
                    o_.append(zap)
        if len(o_) > 3:                                  # okna v těsné mřížce jsou moduly panelů
            c = np.array([q[:2] for q in o_])
            mrizka = (np.hypot(*(c[:, None] - c[None]).transpose(2, 0, 1)) < 1.9).sum(1) > 3
            p_ += [q for q, x in zip(o_, mrizka) if x]
            o_ = [q for q, x in zip(o_, mrizka) if not x]
        if len(o_) > 16:                                 # flekatá krytina, ne řada oken
            o_ = []
        x_, rov = t.reshape(-1, 3).mean(0), n
        for S, out in ((o_, okna), (p_, panely)):
            for u, v, w, h, _ in S:
                x, zz = e * u + d * v
                y = x_[1] - (rov[0] * (x - x_[0]) + rov[2] * (zz - x_[2])) / rov[1]
                out.append((round(float(x), 2), round(float(zz), 2), round(float(y), 2), round(float(e[0]), 4), round(float(e[1]), 4), round(float(sp), 1), round(w, 2), round(h, 2)))
    return k, okna, panely


class StresniOkna:
    """Okna: šedý plechový rám a tmavé sklo; panely: moduly 1 × 1,7 m s mezerami. Leží na rovině střechy, kreslí se jen zblízka."""

    def __init__(self, S):
        self.S = S

    def pole(self, q, w, h, dole, nahore, du=0., dv=0.):
        """Tenká deska rovnoběžná se střechou: vrchní plocha a čtyři boky; du, dv posun středu po okapu a po spádu dolů."""
        x, z, y, ex, ez, sp = q[:6]
        s, c = np.sin(np.radians(sp)), np.cos(np.radians(sp))
        e, d, n = np.array([ex, 0, ez]), np.array([ez * c, -s, -ex * c]), np.array([ez * s, c, -ex * s])
        o = np.array([x, y, z]) + e * du + d * dv
        r = [o + e * a * w / 2 + d * b * h / 2 for a, b in ((-1, 1), (1, 1), (1, -1), (-1, -1))]
        if np.cross(r[1] - r[0], r[3] - r[0]) @ n < 0:
            r = r[::-1]
        G = self.S.G
        G.ctyr(*(p + n * nahore for p in r))
        if dole is not None:
            for a, b in zip(r, r[1:] + r[:1]):
                G.ctyr(a + n * dole, b + n * dole, b + n * nahore, a + n * nahore)

    def vse(self):
        D = vystup("stresni_okna.pkl")
        G = self.S.G
        with self.S.zblizka():
            for q in D["okna"]:
                w, h = q[6:]
                G.b((74, 76, 78), "kov")
                self.pole(q, w + .10, h + .10, -.03, .075)
                G.b((40, 50, 62), "kov")
                self.pole(q, w - .06, h - .08, None, .085)
            for q in D["panely"]:
                w, h = q[6:]
                nu, nv = max(1, round(w / 1.03)), max(1, round(h / 1.72))
                for i in range(nu):
                    for j in range(nv):
                        G.b((26, 31, 46), "kov")
                        self.pole(q, w / nu - .03, h / nv - .03, .04, .12, (i + .5) * w / nu - w / 2, (j + .5) * h / nv - h / 2)
        ploche = vystup("ploche_panely.pkl")
        for q in ploche:
            self.rada(*q[:7])
        return len(D["okna"]), len(D["panely"]), len(ploche)

    def rada(self, x, z, y, ex, ez, w, h):
        """Jedna řada panelů na ploché střeše se sklonem 10° k jihu: tmavá deska a zadní plech jsou vidět i zdálky, světlé rámy modulů jen zblízka."""
        if ex > 0 or ex == 0 and ez > 0:                 # spád míří po (ez, −ex): k jihu (+z) musí být ex záporné
            ex, ez = -ex, -ez
        G, t = self.S.G, np.tan(np.radians(10.))
        pruhu = max(1, round(h / 2.1))                   # hluboké pole jsou mírné stříšky za sebou, jinak by zadní hrana trčela metr nad střechu
        hp = h / pruhu
        nv = 2 if hp > 1.45 else 1                       # dva moduly naležato nad sebou, jinak jeden
        nu = max(1, round(w / (1.72 if nv == 2 or hp < 1.2 else 1.03)))
        c = np.cos(np.radians(10.))
        for k in range(pruhu):
            o = (k + .5) * hp - h / 2
            q = (x + ez * o, z - ex * o, y + .14 + hp / 2 * t, ex, ez, 10.)
            G.b((25, 30, 45), "kov")
            self.pole(q, w, hp / c, 0., .05)
            G.b((150, 153, 156), "kov")                  # zadní plech od střechy k horní hraně, z obou stran
            a, b = ((q[0] + s * ex * w / 2 - ez * hp / 2, q[1] + s * ez * w / 2 + ex * hp / 2) for s in (-1, 1))
            for p, r in ((a, b), (b, a)):
                G.ctyr(*(np.array(v) for v in ((p[0], y, p[1]), (r[0], y, r[1]), (r[0], y + .15 + hp * t, r[1]), (p[0], y + .15 + hp * t, p[1]))))
            with self.S.zblizka():
                G.b((158, 162, 168), "kov")
                for i in range(nu + 1):
                    self.pole(q, .035, hp / c, None, .062, i * w / nu - w / 2)
                for j in range(nv + 1):
                    self.pole(q, w, .035, None, .062, 0., (j * hp / nv - hp / 2) / c)


def main():
    from budovy0 import nacti_vse
    from strechy_barvy import strme
    jsou = {w["b"] for w in vystup("budovy.pkl")["info"]}
    B, _ = nacti_vse()
    U = []
    for k, q in B.items():
        if k in jsou:
            t = np.stack([q[..., 0] - O[0], q[..., 2] - 300, O[1] - q[..., 1]], -1)
            r = [x for _, s in strme(t) for x in roviny(np.asarray(s, float))]
            if r:
                U.append((k, r))
    okna, panely = [], []
    with Pool(2) as p:
        for _, a, b in p.imap_unordered(najdi, U, chunksize=12):
            okna += a
            panely += b
    uloz("stresni_okna.pkl", dict(okna=okna, panely=panely))
    print("střech", len(U), "střešních oken", len(okna), "polí panelů", len(panely), "%.0f m2" % sum(q[6] * q[7] for q in panely))


if __name__ == "__main__":
    sys.exit(main())
