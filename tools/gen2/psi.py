"""Psi: tvar podle kostry a svalů (hladce spojená tělesa), kosti s vahami, zastínění koutů a tři stupně podrobnosti.

python3 psi.py            všechna plemena → web/data/psi.bin + psi.json
python3 psi.py -n labrador /tmp/pes.jpg      náhled jednoho plemene ze čtyř stran

Míry jsou v násobcích výšky v kohoutku (H), osa x míří k hlavě, y nahoru, z do strany; počátek je pod středem trupu. Poměry podle standardů FCI
(labrador 122, německý ovčák 166, jezevčík 148, Jack Russell teriér 345, border kolie 297, francouzský buldoček 101): výška v kohoutku, délka trupu od
ramenního kloubu po sedací hrbol, hloubka hrudníku, délka hlavy. Podrobnosti v docs/CHODCI.md.
"""
import json
import os
import sys

import cv2
import numpy as np
from scipy.ndimage import map_coordinates

W = os.environ.get("BARRANDOV_WEB", "/home/claude/barrandov/web/data/")
KOSTI = ["panev", "bedra", "hrudnik", "krk", "sije", "hlava", "ocas1", "ocas2", "ocas3", "uchoL", "uchoP"]
for _s in "LP":
    KOSTI += [k + _s for k in ("lopatka", "paze", "predlokti", "zaprsti", "tlapa")]
for _s in "LP":
    KOSTI += [k + _s for k in ("stehno", "berec", "nart", "tlapka")]
K = {k: i for i, k in enumerate(KOSTI)}

# H výška v kohoutku [m]; L délka trupu; hl hloubka hrudníku; s polovina šířky hrudníku; kost síla nohou; pr pokles zádě; srst délka srsti
# hlava: (délka, polovina šířky a výšky lebky, podíl čenichu, polovina výšky čenichu u kořene a na konci, polovina jeho šířky u kořene a na konci); krk: (délka, sklon, síla)
PLEMENA = {
    "labrador": dict(H=.56, L=1.12, hl=.52, s=.178, kost=1.0, pr=.0, srst=0., hlava=(.445, .128, .112, .47, .078, .066, .070, .058), krk=(.34, .74, .118), ucho="visici", ocas="vydri"),
    "ovcak": dict(H=.60, L=1.16, hl=.49, s=.160, kost=.92, pr=.05, srst=.016, hlava=(.455, .112, .104, .53, .066, .050, .058, .044), krk=(.36, .84, .112), ucho="stojate", ocas="savle"),
    "jezevcik": dict(H=.225, L=2.08, hl=.74, s=.245, kost=1.42, pr=.0, srst=0., hlava=(.80, .185, .180, .53, .132, .094, .112, .084), krk=(.62, .96, .190), ucho="dlouhe", ocas="rovny"),
    "terier": dict(H=.285, L=1.10, hl=.52, s=.170, kost=1.0, pr=.0, srst=.003, hlava=(.56, .160, .142, .46, .098, .078, .086, .066), krk=(.36, .96, .125), ucho="knoflik", ocas="nahoru"),
    "kolie": dict(H=.51, L=1.13, hl=.50, s=.165, kost=.85, pr=.01, srst=.030, hlava=(.445, .114, .104, .50, .064, .048, .056, .044), krk=(.34, .62, .110), ucho="pololezate", ocas="chundelaty"),
    "buldocek": dict(H=.31, L=1.10, hl=.58, s=.235, kost=1.28, pr=.0, srst=0., hlava=(.46, .225, .190, .20, .150, .140, .170, .150), krk=(.28, .62, .200), ucho="netopyri", ocas="pahyl"),
    "vorisek": dict(H=.40, L=1.13, hl=.50, s=.165, kost=.90, pr=.0, srst=.022, hlava=(.475, .132, .120, .48, .076, .058, .066, .052), krk=(.34, .82, .115), ucho="pololezate", ocas="zatoceny"),
}


def klouby(q):
    """Poloha kloubů v klidovém postoji (levá strana, z kladné)."""
    L, D, k = q["L"], q["hl"], q["kost"]
    xf, xr = L / 2 - .235, -L / 2 + .06                     # přední a zadní tlapy; ramenní kloub přečnívá před přední nohu
    loket = 1 - D + .015
    zf, zr = q["s"] * .68, q["s"] * .66
    n = {}
    n["lopatka"] = (xf - .055, .955, zf * .55)
    n["rameno"] = (xf + .105 + .04 * (D - .5), loket + .165, zf * .92)
    n["loket"] = (xf - .012, loket, zf * 1.02)
    zap = min(.17, loket * .36)
    n["zapesti"] = (xf + .004, zap, zf)
    n["prst"] = (xf + .024, min(.055, zap * .34), zf)
    n["spicka"] = (xf + .085 * min(1.25, k), .02, zf)
    kyc = .745 - q["pr"] * .5
    n["kycel"] = (xr + .115, kyc, zr * .82)
    hlez = min(.25, loket * .52)
    kol = hlez + (kyc - hlez) * .53
    n["koleno"] = (xr + .255, kol, zr * 1.05)
    n["hlezno"] = (xr - .035, hlez, zr)
    n["prstz"] = (xr - .004, min(.052, hlez * .23), zr)
    n["spickaz"] = (xr + .062 * min(1.25, k), .02, zr)
    n["panev"] = (xr + .13, .88 - q["pr"], 0.)
    n["bedra"] = (-.02, .90, 0.)
    n["hrudnik"] = (xf - .03, .88, 0.)
    kl, ku, _ = q["krk"]
    n["krk"] = (xf + .02, .835, 0.)
    n["sije"] = (xf + .02 + kl * .5 * np.cos(ku), .835 + kl * .5 * np.sin(ku), 0.)
    n["hlava"] = (xf + .02 + kl * np.cos(ku), .835 + kl * np.sin(ku), 0.)
    return {a: np.array(b, float) for a, b in n.items()}


def smin(a, b, k):
    h = np.clip(.5 + .5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)


class Telo:
    """Hladce spojená tělesa; každé nese svou kost (nebo dvě s přechodem) a látku."""

    def __init__(self, P):
        self.P = P
        self.d = None
        self.v = []                                          # (vzdálenost, kost a, kost b, podíl b)

    def pridej(self, d, k, a, b=None, t=None):
        self.d = d if self.d is None else smin(self.d, d, k)
        self.v.append((d, a, a if b is None else b, t))

    def kuzel(self, a, b, r0, r1, k, ka, kb=None, zpl=1., osa=2):
        """Zaoblený komolý kužel z a do b; zpl < 1 ho zploští v dané ose."""
        a, b = np.array(a, float), np.array(b, float)
        P = self.P
        if zpl != 1:
            s = np.ones(3)
            s[osa] = 1 / zpl
            P, a, b = P * s.astype(P.dtype), a * s, b * s
        u = b - a
        t = np.clip(((P - a.astype(P.dtype)) @ u.astype(P.dtype)) / (u @ u), 0, 1)
        d = np.sqrt((((P - a.astype(P.dtype)) - t[..., None] * u.astype(P.dtype)) ** 2).sum(-1)) - (r0 + (r1 - r0) * t)
        self.pridej(d * (min(zpl, 1.) if zpl != 1 else 1), k, ka, kb, None if kb is None else t)

    def elipsoid(self, c, r, k, ka, rot=(0., 0., 0.)):
        """Elipsoid natočený o úhly kolem z (v bočním pohledu), x a y."""
        c, r = np.array(c, float), np.array(r, float)
        q = self.P - c.astype(self.P.dtype)
        cz, sz, cx, sx, cy, sy = np.cos(rot[0]), np.sin(rot[0]), np.cos(rot[1]), np.sin(rot[1]), np.cos(rot[2]), np.sin(rot[2])
        M = np.array([[cz, sz, 0], [-sz, cz, 0], [0, 0, 1]]) @ np.array([[1, 0, 0], [0, cx, sx], [0, -sx, cx]]) @ np.array([[cy, 0, -sy], [0, 1, 0], [sy, 0, cy]])
        q = q @ M.T.astype(self.P.dtype)
        k0 = np.sqrt(((q / r.astype(self.P.dtype)) ** 2).sum(-1))
        k1 = np.sqrt(((q / (r * r).astype(self.P.dtype)) ** 2).sum(-1))
        self.pridej(k0 * (k0 - 1) / np.maximum(k1, 1e-5), k, ka)

    def trup(self, S, prechod):
        """Trup jako řada oválných řezů (x, horní a dolní obrys, polovina šířky); kosti pánev, bedra a hrudník podle x."""
        S = np.array(sorted(S), float)
        x = self.P[..., 0]
        g = [np.interp(x, S[:, 0], S[:, i]).astype(self.P.dtype) for i in (1, 2, 3)]
        h, c = (g[0] - g[1]) / 2, (g[0] + g[1]) / 2
        dy, dz = self.P[..., 1] - c, self.P[..., 2]
        wy = g[2] * np.clip(1.02 - .16 * dy / np.maximum(h, 1e-3), .7, 1.2)          # hrudník je u páteře užší než dole u žeber? ne: nejširší je nad polovinou
        k0 = (np.abs(dy / h) ** 2.25 + np.abs(dz / wy) ** 2.25) ** (1 / 2.25)
        d = (k0 - 1) * np.minimum(h, wy) * .92
        e = np.maximum(S[0, 0] - x, x - S[-1, 0])
        d = np.where(e > 0, np.sqrt(np.maximum(d, 0) ** 2 + e ** 2), d)
        a, b = prechod
        self.d = d if self.d is None else smin(self.d, d, .02)
        t = np.clip((x - a[0]) / (a[1] - a[0]), 0, 1)
        u = np.clip((x - b[0]) / (b[1] - b[0]), 0, 1)
        self.v.append((np.where(x < (a[1] + b[0]) / 2, d, 9.), K["panev"], K["bedra"], t))
        self.v.append((np.where(x >= (a[1] + b[0]) / 2, d, 9.), K["bedra"], K["hrudnik"], u))


def postav(q, P):
    """Tělo plemene q v bodech P (z ≥ 0 je levá strana; tělo je souměrné)."""
    T, J, k = Telo(P), klouby(q), q["kost"]
    L, D, s, f = q["L"], q["hl"], q["s"], q["srst"]
    xf, xr = L / 2 - .235, -L / 2 + .06
    dno, pr = 1 - D, q["pr"]
    # trup: obrys hřbetu a břicha
    slabina = dno + (1 - dno) * (.24 if D < .55 else .18) - pr * .6
    S = [(xf + .235, .80, dno + .16, s * .34), (xf + .17, .885, dno + .055, s * .70), (xf + .08, .965, dno + .004, s * .93), (xf - .05, 1.0, dno - .004, s * 1.0),
         (xf - .20, .972, dno + .010, s * 1.03), (xf * .1 + xr * .1, .955 - pr * .2, dno + (slabina - dno) * .35, s * .98),
         (xr + .33, .955 - pr * .4, slabina - .02, s * .84), (xr + .20, .957 - pr * .7, slabina + .03, s * .82), (xr + .08, .925 - pr, slabina + .07, s * .80),
         (xr - .01, .875 - pr, slabina + .13, s * .60), (xr - .06, .82 - pr, slabina + .19, s * .28)]
    S = [(a, b + f * .35, min(c, b - .10) - f * .9, d + f * .7) for a, b, c, d in S]
    T.trup(S, ((xr + .16, xr + .36), (xf - .34, xf - .10)))
    Z = np.array([1, 1, 1])
    # rameno a přední noha
    c = J["lopatka"] * .42 + J["rameno"] * .58
    T.elipsoid(c + (-.01, .01, .012), (.095 + f, .20, .052 + f * .5), .05, K["lopatkaL"], (-.36, 0, 0))
    T.kuzel(J["rameno"] + (0, 0, -.012), J["loket"] + (-.020, .010, -.006), .086 * k ** .5, .074 * k ** .7, .045, K["pazeL"], zpl=.88)
    T.kuzel(J["loket"] + (.004, -.004, 0), J["zapesti"], .066 * k + f * .4, .0445 * k, .030, K["predloktiL"], zpl=.90)
    T.elipsoid(J["zapesti"] + (.003, .002, 0), (.047 * k, .046 * k, .043 * k), .02, K["predloktiL"])
    T.kuzel(J["zapesti"], J["prst"], .0415 * k, .0425 * k, .018, K["zaprstiL"], zpl=.95)
    tlapa(T, J["prst"], J["spicka"], k, K["tlapaL"], 1.)
    # stehno, bérec, nárt
    hy, ko, he = J["kycel"], J["koleno"], J["hlezno"]
    T.kuzel(hy + (-.015, -.01, .008), ko + (-.045, .045, .0), .128 + f * .6, .075 + f * .5, .06, K["stehnoL"], zpl=.60)
    T.kuzel(hy + (.045, -.02, .0), ko + (-.012, .022, .0), .085, .055, .05, K["stehnoL"], zpl=.62)
    T.kuzel(hy + (-.10, -.05, .0), ko + (-.12, -.02, 0), .070 + f, .048 + f * .8, .05, K["stehnoL"], zpl=.62)      # zadní svaly stehna (kalhoty)
    T.kuzel(ko + (-.012, 0, 0), he + (.012, .014, 0), .074 * k ** .6 + f * .3, .039 * k, .035, K["berecL"], zpl=.80)
    T.kuzel(ko * .55 + hy * .10 + he * .35 + (-.05, .0, 0), he + (-.018, .026, 0), .042, .0170 * k, .030, K["berecL"], zpl=.7)       # Achillova šlacha
    T.elipsoid(he + (-.006, .006, 0), (.043 * k, .046 * k, .034 * k), .018, K["nartL"], (.5, 0, 0))
    T.kuzel(he, J["prstz"], .0385 * k, .0400 * k, .018, K["nartL"], zpl=.92)
    tlapa(T, J["prstz"], J["spickaz"], k * .96, K["tlapkaL"], .95)
    krk_a_hlava(T, q, J)
    ocas(T, q, xr, pr)
    return T, J


def tlapa(T, a, b, k, kost, m):
    """Tlapa: polštář a čtyři prsty."""
    c = (a + b) / 2
    T.elipsoid(c + (-.010, .014, 0), (.070 * k * m, .038 * k * m, .052 * k * m), .018, kost)
    for dz, dx in ((-.036, -.012), (-.0135, .010), (.0135, .010), (.036, -.012)):
        T.elipsoid(b + (dx * k - .008, .007, dz * k), (.034 * k * m, .0275 * k * m, .0175 * k * m), .008, kost)


def krk_a_hlava(T, q, J):
    f, s = q["srst"], q["s"]
    h, sw, sh, c, v0, v1, w0, w1 = q["hlava"]
    kr, si, hl, rk = J["krk"], J["sije"], J["hlava"], q["krk"][2]
    T.kuzel(kr + (-.03, -.02, 0), si, min(s * 1.0, .2 + rk * .3) + f, rk * 1.10 + f * 1.3, .07, K["krk"], K["sije"], zpl=.84)
    T.kuzel(si, hl + (.01, -.01, 0), rk * 1.10 + f * 1.3, rk * .92 + f * .7, .04, K["sije"], K["hlava"], zpl=.86)
    T.kuzel(kr + (.10, -.15, 0), hl * .72 + si * .28 + (.04, -.05, 0), s * .62 + f, rk * .74 + f, .07, K["krk"], K["sije"], zpl=.9)            # hrdlo a předhrudí
    a = -.24 if c > .3 else -.06                               # hlava v místních osách: počátek v týlu, dopředu a mírně dolů
    u, v = np.array([np.cos(a), np.sin(a), 0]), np.array([-np.sin(a), np.cos(a), 0])
    M = lambda x, y, z: hl + u * x + v * y + np.array([0, 0, z])
    lb, kh = h * (1 - c), K["hlava"]                             # délka lebky a čenichu
    y0 = -.10 * sh                                               # osa čenichu je pod osou lebky: stop
    T.elipsoid(M(lb * .46, sh * .10, 0), (lb * .64, sh, sw), .03, kh, (a, 0, 0))
    T.elipsoid(M(lb * .66, -sh * .34, 0), (lb * .56, sh * .72, sw * .90), .03, kh, (a, 0, 0))                                                   # líce
    T.elipsoid(M(lb * .84, sh * .50, sw * .44), (lb * .24, sh * .24, sw * .30), .030, kh, (a, 0, 0))                                             # nadočnicový oblouk
    x0, x1 = lb * .86, h
    T.kuzel(M(x0, y0 - v0 * .20, w0 * .36), M(x1 - v1 * .85, y0 - v1 * .22, w1 * .36), v0 * .80, v1 * .84, .035, kh)                              # horní čenich: dvě boule vedle sebe dají hranatý průřez
    T.kuzel(M(x0 - .02, y0 - v0 * .92, w0 * .22), M(x1 - v1 * 1.5, y0 - v1 * .98, w1 * .18), v0 * .48, v1 * .42, .022, kh)                         # spodní čelist
    T.elipsoid(M(x1 - v1 * 1.05, y0 - v1 * .50, w1 * .50), (v1 * 1.05, v1 * .66, w1 * .62), .02, kh, (a, 0, 0))                                    # pysky
    T.hlava = dict(M=M, h=h, lb=lb, sw=sw, sh=sh, a=a, x1=x1, y0=y0, v0=v0, v1=v1, w0=w0, w1=w1)
    usi(T, q, M, lb, sw, sh, a)


def usi(T, q, M, lb, sw, sh, a):
    u, k = q["ucho"], K["uchoL"]
    if u == "visici":                                            # nasazené vzadu na temeni, spodní okraj u líce
        T.elipsoid(M(lb * .26, sh * .62, sw * .80), (.055, .036, .052), .02, k, (a, 0, 0))
        T.elipsoid(M(lb * .36, sh * .02, sw * 1.10), (.066, .104, .0165), .012, k, (a + .28, -.20, .22))
    elif u == "dlouhe":
        T.elipsoid(M(lb * .24, sh * .34, sw * .86), (.075, .060, .055), .02, k, (a, 0, 0))
        T.elipsoid(M(lb * .30, -sh * .52, sw * 1.09), (.150, .245, .024), .014, k, (a + .10, -.12, .12))
    elif u == "stojate":
        T.kuzel(M(lb * .24, sh * .58, sw * .56), M(lb * .20, sh * .58 + .085, sw * .74), .060, .060, .014, k, zpl=.30)
        T.kuzel(M(lb * .20, sh * .58 + .085, sw * .74), M(lb * .16, sh * .58 + .215, sw * .90), .060, .007, .010, k, zpl=.28)
    elif u == "netopyri":
        T.kuzel(M(lb * .26, sh * .62, sw * .60), M(lb * .20, sh * .62 + .120, sw * .80), .082, .078, .016, k, zpl=.28)
        T.kuzel(M(lb * .20, sh * .62 + .120, sw * .80), M(lb * .18, sh * .62 + .235, sw * .94), .078, .034, .012, k, zpl=.26)
    elif u == "knoflik":                                         # krátce stojí a přepadne dopředu
        T.kuzel(M(lb * .16, sh * .66, sw * .66), M(lb * .22, sh * .66 + .085, sw * .86), .058, .046, .014, k, zpl=.36)
        T.kuzel(M(lb * .26, sh * .66 + .080, sw * .90), M(lb * .62, sh * .66 - .010, sw * 1.10), .046, .014, .012, k, zpl=.40)
    else:                                                        # pololežaté: spodní polovina stojí, špička padá dopředu
        T.kuzel(M(lb * .18, sh * .64, sw * .62), M(lb * .16, sh * .64 + .115, sw * .88), .052, .034, .014, k, zpl=.36)
        T.kuzel(M(lb * .18, sh * .64 + .112, sw * .88), M(lb * .46, sh * .64 + .060, sw * 1.06), .034, .012, .010, k, zpl=.45)


def ocas(T, q, xr, pr):
    t, f = q["ocas"], q["srst"]
    x, y = xr - .035, .885 - pr
    B = {"vydri": ([(x, y), (x - .115, y - .105), (x - .200, y - .260), (x - .235, y - .440)], (.066, .064, .052, .018)),
         "savle": ([(x, y - .01), (x - .080, y - .170), (x - .120, y - .370), (x - .205, y - .570)], (.052, .058, .058, .018)),
         "rovny": ([(x, y - .04), (x - .220, y - .080), (x - .450, y - .105), (x - .700, y - .080)], (.085, .064, .045, .014)),
         "nahoru": ([(x + .01, y + .01), (x - .050, y + .160), (x - .070, y + .310), (x - .050, y + .450)], (.060, .054, .048, .018)),
         "chundelaty": ([(x, y - .01), (x - .085, y - .180), (x - .140, y - .390), (x - .245, y - .570)], (.048, .070, .074, .018)),
         "pahyl": ([(x + .01, y - .01), (x - .030, y - .050), (x - .045, y - .090), (x - .050, y - .120)], (.055, .042, .032, .018)),
         "zatoceny": ([(x + .01, y + .02), (x - .070, y + .150), (x + .005, y + .270), (x + .130, y + .250)], (.050, .066, .068, .022))}[t]
    p, r = np.array(B[0], float), np.array(B[1], float) + f * np.array([.3, .3, .3, 0])
    t = np.linspace(0, 3, 10)                                  # plynulá křivka body a po třech dílech na kost
    from scipy.interpolate import CubicSpline, PchipInterpolator
    c, rr = CubicSpline(range(4), p)(t), PchipInterpolator(range(4), r)(t)
    for i in range(9):
        T.kuzel((*c[i], 0), (*c[i + 1], 0), rr[i], rr[i + 1], .03 if i > 1 else .045, K["ocas%d" % (i // 3 + 1)])
    T.ocas = p


def sit(q, krok=.0075):
    """Povrch, normály, váhy a zastínění v plné podrobnosti."""
    from skimage.measure import marching_cubes
    a, b = np.array([-q["L"] / 2 - .75, -.03, -krok * 1.5]), np.array([q["L"] / 2 + q["hlava"][0] + .45, 1.95, max(.36, q["s"] * 2.0, q["hlava"][1] * 1.6)])
    n = np.ceil((b - a) / krok).astype(int)
    g = [a[i] + np.arange(n[i]) * krok for i in range(3)]
    D = np.empty(n, np.float32)
    for i in range(0, n[0], 40):                               # po deskách, ať se vejde do paměti
        P = np.stack(np.meshgrid(g[0][i:i + 40], g[1], g[2], indexing="ij"), -1).astype(np.float32)
        P[..., 2] = np.abs(P[..., 2])
        D[i:i + 40] = postav(q, P)[0].d
    if q["srst"] > .01:                                        # delší srst: prameny
        X, Y, Zz = np.meshgrid(*g, indexing="ij", sparse=True)
        pr = np.sin(X * 31 + 3.1 * np.sin(Y * 19) + Zz * 47) * np.sin(Y * 57 - X * 19 + 2.2 * np.sin(Zz * 37)) + .8 * np.sin(Zz * 83 + Y * 71 + 1.7 + 2. * np.sin(X * 23)) * np.sin(X * 27 - Y * 63)
        hx, hy = klouby(q)["hlava"][:2]                          # na hlavě a uších je srst krátká
        D += (pr * q["srst"] * .13 * np.clip((Y - .20) / .25, 0, 1) * np.clip((np.hypot(X - hx - .16, Y - hy - .08) - .26) / .12, .12, 1)).astype(np.float32)
    m = int(round((0 - a[2]) / krok - .5))                     # zrcadlo: buňky se zápornou z
    D2 = np.concatenate([D[:, :, :0:-1][:, :, :-1], D], 2) if False else np.concatenate([D[:, :, ::-1][:, :, :-3], D], 2)
    zz = np.concatenate([-g[2][::-1][:-3], g[2]])
    V, F, _, _ = marching_cubes(D2, 0., spacing=(krok,) * 3)
    V += (a[0], a[1], zz[0])
    return V, F, D2, np.array([a[0], a[1], zz[0]]), krok


def vlastnosti(q, V, D2, a, krok):
    """Normály ze spádu pole vzdáleností, zastínění koutů, váhy kostí."""
    c = (V - a) / krok
    vz = lambda p: map_coordinates(D2, ((p - a) / krok).T, order=1, mode="nearest")
    e = krok * 1.2
    N = np.stack([vz(V + np.eye(3)[i] * e) - vz(V - np.eye(3)[i] * e) for i in range(3)], 1)
    N /= np.maximum(np.linalg.norm(N, axis=1), 1e-9)[:, None]
    o = np.zeros(len(V))
    for h, w in ((.02, .8), (.045, 1.), (.09, 1.), (.17, .8)):
        o += w * np.clip((h - vz(V + N * h)) / h, 0, 1)
    ao = np.clip(1 - o / 3.6 * 1.25, .12, 1)
    ao *= np.clip(.62 + V[:, 1] * 1.4, .62, 1)                  # těsně nad zemí je méně oblohy
    P = V.copy()
    P[:, 2] = np.abs(P[:, 2])
    T, J = postav(q, P)
    d = np.stack([v[0] for v in T.v], 1)
    wv = np.exp(-np.clip(d - d.min(1, keepdims=True), 0, 1) / .016)
    We = np.zeros((len(V), len(KOSTI)))
    for i, (_, ka, kb, t) in enumerate(T.v):
        t = 0 if t is None else t
        We[:, ka] += wv[:, i] * (1 - t)
        We[:, kb] += wv[:, i] * t
    prava = V[:, 2] < 0
    for jm, i in K.items():                                      # pravá strana: levé kosti se přehodí na pravé
        if jm.endswith("L"):
            j = K[jm[:-1] + "P"]
            We[prava, j] = We[prava, i]
            We[prava, i] = 0
    We[We < .04 * We.max(1, keepdims=True)] = 0
    o = np.argsort(-We, 1)[:, :4]
    w = np.take_along_axis(We, o, 1)
    return N, ao, o, w / w.sum(1, keepdims=True), T, J


def koule(c, r, n=8):
    """Malá koule (oko, čumák): vrcholy a trojúhelníky."""
    V, F = [], []
    for i in range(n // 2 + 1):
        for j in range(n):
            f, t = np.pi * i / (n // 2), 2 * np.pi * j / n
            V.append((np.sin(f) * np.cos(t), np.cos(f), np.sin(f) * np.sin(t)))
    for i in range(n // 2):
        for j in range(n):
            p, q, r_, s = i * n + j, i * n + (j + 1) % n, (i + 1) * n + j, (i + 1) * n + (j + 1) % n
            F += [(p, q, r_), (q, s, r_)]
    V = np.array(V)
    return V * r + c, V / np.linalg.norm(V, axis=1)[:, None], np.array(F)


def plemeno(jm, cile=(5200, 1700, 460)):
    """Tři stupně podrobnosti: [vrcholy, normály, zastínění, kosti, váhy, látka, trojúhelníky], klouby."""
    import fast_simplification
    q = PLEMENA[jm]
    V, F, D2, a, krok = sit(q)
    U = []
    for c in cile:
        z = U and (U[0][0][:U[0][7]], U[0][6][:U[0][8]]) or (V, F)                    # hrubší stupně z jemného, bez očí a čumáku
        v, f = fast_simplification.simplify(z[0].astype(np.float32), z[1].astype(np.int32), target_reduction=1 - c / len(z[1]), agg=4 if not U else 7)
        N, ao, o, w, T, J = vlastnosti(q, v, D2, a, krok)
        mt = np.zeros(len(v))
        g = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])                       # pořadí vrcholů podle normály
        obr = (g * N[f].mean(1)).sum(1) < 0
        f = f.copy()
        f[obr] = f[obr][:, ::-1]
        casti = [(v, N, ao, o, w, mt, f)]
        H = T.hlava
        n = 10 if c > 4000 else 8 if c > 1000 else 6
        M, lb = H["M"], H["lb"]
        prid = [(M(H["x1"] - H["v1"] * .24, H["y0"] + H["v1"] * .20, 0), np.array([.36, .36, .52 * H["w1"] / H["v1"]]) * H["v1"], 1)]      # čumák
        if c > 1000:
            for z in (1, -1):
                prid.append((M(lb * 1.03, H["y0"] + H["v0"] * .62, z * H["sw"] * .57), np.full(3, .0165 * (H["sh"] / .11) ** .7), 2))
        for cc, r, lt in prid:
            vv, nn, ff = koule(cc, r, n)
            oo = np.tile([K["hlava"], 0, 0, 0], (len(vv), 1))
            ww = np.tile([1., 0, 0, 0], (len(vv), 1))
            casti.append((vv, nn, np.full(len(vv), .9), oo, ww, np.full(len(vv), lt), ff))
        z, S = 0, [[] for _ in range(7)]
        for cst in casti:
            for i in range(6):
                S[i].append(cst[i])
            S[6].append(cst[6] + z)
            z += len(cst[0])
        U.append([np.concatenate(x) for x in S] + [len(v), len(f)])
    return U, J, T


def nahled(U, soubor, jm):
    """Čtyři pohledy bez barev s hladkým stínováním: zboku, zepředu šikmo, zezadu, shora."""
    V, N, ao, _, _, mt, F = U[:7]
    O = []
    for az, el in ((0, 6), (-55, 12), (125, 14), (-90, 4)):
        a, e = np.radians(az), np.radians(el)
        R = np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]])
        X = np.array([[1, 0, 0], [0, np.cos(e), -np.sin(e)], [0, np.sin(e), np.cos(e)]])
        p, n = V @ (X @ R).T, N @ (X @ R).T
        w, h = 760, 640
        sc = min(700 / max(np.ptp(V[:, 0]), 1.2), 590 / np.ptp(V[:, 1]))
        q = np.stack([w / 2 + (p[:, 0] - (p[:, 0].max() + p[:, 0].min()) / 2) * sc, h / 2 - (p[:, 1] - (p[:, 1].max() + p[:, 1].min()) / 2) * sc], 1)
        l = (np.clip(n @ np.array([-.45, .70, .55]), 0, 1) * .80 + .24 + .10 * n[:, 1]) * ao * np.where(mt > 0, .15, 1.)
        im, zb = np.full((h, w), .52, np.float32), np.full((h, w), -1e9, np.float32)
        for t in F:
            A = q[t]
            x0, y0 = np.maximum(np.floor(A.min(0)).astype(int), 0)
            x1, y1 = np.minimum(np.ceil(A.max(0)).astype(int) + 1, (w, h))
            d = (A[1, 0] - A[0, 0]) * (A[2, 1] - A[0, 1]) - (A[2, 0] - A[0, 0]) * (A[1, 1] - A[0, 1])
            if x1 <= x0 or y1 <= y0 or abs(d) < 1e-9:
                continue
            gx, gy = np.meshgrid(np.arange(x0, x1) + .5, np.arange(y0, y1) + .5)
            b1 = ((gx - A[0, 0]) * (A[2, 1] - A[0, 1]) - (A[2, 0] - A[0, 0]) * (gy - A[0, 1])) / d
            b2 = ((A[1, 0] - A[0, 0]) * (gy - A[0, 1]) - (gx - A[0, 0]) * (A[1, 1] - A[0, 1])) / d
            b0 = 1 - b1 - b2
            m = (b0 >= -1e-6) & (b1 >= -1e-6) & (b2 >= -1e-6)
            z = b0 * p[t[0], 2] + b1 * p[t[1], 2] + b2 * p[t[2], 2]
            s = zb[y0:y1, x0:x1]
            m &= z > s
            s[m] = z[m]
            im[y0:y1, x0:x1][m] = (b0 * l[t[0]] + b1 * l[t[1]] + b2 * l[t[2]])[m]
        O.append(np.clip(im * 235, 0, 255).astype(np.uint8))
    im = np.vstack([np.hstack(O[:2]), np.hstack(O[2:])])
    cv2.putText(im, jm + " %d vrcholu %d trojuhelniku" % (len(V), len(F)), (12, 26), 0, .7, 0, 2, cv2.LINE_AA)
    cv2.imwrite(soubor, im, [1, 88])


def main():
    if "-n" in sys.argv:
        jm, f = sys.argv[sys.argv.index("-n") + 1:][:2]
        U, _, _ = plemeno(jm)
        nahled(U[0], f, jm)
        print(jm, [(len(u[0]), len(u[6])) for u in U])
        return
    M, B = dict(kosti=KOSTI, plemena=[]), bytearray()
    for jm, q in PLEMENA.items():
        U, J, T = plemeno(jm)
        lod, s = [], float(max(np.abs(U[0][0]).max(), 1.))
        for V, N, ao, o, w, mt, F, _, _ in U:                          # 20 B na vrchol: poloha int16 + látka, normála int8 + zastínění, kosti, váhy
            n = len(V)
            v = np.zeros((n, 20), np.uint8)
            p = np.zeros((n, 4), np.int16)
            p[:, :3] = np.round(V / s * 32767)
            p[:, 3] = mt.astype(int)
            v[:, :8] = p.view(np.uint8).reshape(n, 8)
            nn = np.zeros((n, 4), np.int8)
            nn[:, :3] = np.round(N * 127)
            nn[:, 3] = np.round(ao * 127)
            v[:, 8:12] = nn.view(np.uint8)
            v[:, 12:16] = o
            q8 = np.round(w * 255).astype(int)
            q8[:, 0] += 255 - q8.sum(1)
            v[:, 16:20] = q8
            while len(B) % 4:
                B.append(0)
            z = len(B)
            B += v.tobytes()
            f = F.astype(np.uint16)
            B += f.tobytes()
            lod.append([z, n, int(f.size)])
        M["plemena"].append(dict(n=jm, H=q["H"], L=q["L"], s=round(s, 5), ocas=q["ocas"], srst=q["srst"], klouby={k: [round(float(c), 4) for c in v] for k, v in J.items()}, ocasy=[[round(float(c), 4) for c in p] for p in T.ocas],
                                 hlava={k: round(float(v), 4) for k, v in T.hlava.items() if k != "M"}, lod=lod))
        print(jm, lod)
    open(W + "psi.bin", "wb").write(bytes(B))
    json.dump(M, open(W + "psi.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print("psi.bin", len(B))


if __name__ == "__main__":
    main()
