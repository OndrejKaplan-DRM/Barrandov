"""Rozměry zastávek a zářezů tramvaje v soustavě trati (staničení s, vzdálenost e vpravo od koleje A).

Odečteno z narovnaných snímků (tools/sondy/pas.py), čar technické mapy a fotografií (docs/PREDLOHY.md). Jediný zdroj pro terén (záplaty výšek pro síť
povrchu) i pro stavby (stanice_foto.py): nástupiště, rampa a schody mezi zdmi mají výšku od kolejí, ne z metrového výškopisu, který svislé zdi rozmaže.
"""
import numpy as np
import shapely
from scipy.ndimage import gaussian_filter1d
from scipy.spatial import cKDTree

CH, KB, PO, SB, GE = "Chaplinovo náměstí", "K Barrandovu", "Poliklinika Barrandov", "Sídliště Barrandov", "Geologická"
HRANA, VYSKA = 1.36, .24                                 # hrana nástupiště od osy koleje, výška nad temenem kolejnice
KRYTI = 5.25                                             # nejmenší výška země nad kolejí v tunelu; změřená zem je tam 5,3–5,7 m nad kolejí, strop se jí přizpůsobí (stavby_trat.tunely)
PREKLAD = 4.35                                           # spodek překladu nad ústím tunelu
USTI = 5.45                                              # půl šířky ústí od osy trati

# zářezy: čára zdi od konce zastávky na pravé straně kolem ústí tunelu zpět na levou; usti = rozsah s, kde pod překladem vede trať
ZAREZY = {
    "CHZ": dict(barva="cervena", smer=-1, portal=2293.9, prava=[(2306, 6.7), (2310, 6.7), (2315, 6.2), (2320, 5.2), (2325, 3.8), (2330, 2.0), (2334, 1.3)], cara=[(2333.5, 4.25), (2328.6, 4.35), (2319.5, 4.42), (2314.9, 4.45), (2308.6, 4.64), (2305.85, 4.54), (2303.8, 3.95), (2301.4, 3.2), (2299.9, 2.55), (2298.6, 1.6),
                (2297.4, .43), (2296.7, -.85), (2296.35, -1.9), (2296.35, -2.9), (2296.62, -3.86), (2297.2, -4.9), (2298.55, -6.15), (2299.9, -6.95), (2301.3, -7.45), (2303.56, -8.1), (2305.98, -8.6), (2310.8, -9.07),
                (2315.3, -9.13), (2325.4, -8.86), (2332., -8.9)]),
    "CHV": dict(barva="cervena", smer=1, portal=2520.1, cara=[(2415.2, 3.9), (2459., 3.9), (2490., 3.95), (2503.5, 3.75), (2506.3, 3.45), (2508.44, 3.22), (2510.9, 2.67), (2513.3, 1.98), (2515.27, 1.2), (2516.97, 0.), (2517.45, -.6),
                (2517.78, -1.3), (2517.94, -2.06), (2517.78, -2.95), (2517.39, -3.76), (2516.79, -4.45), (2515.53, -5.36), (2514.29, -5.98), (2511.06, -6.99), (2508.66, -7.34), (2504., -7.6), (2499., -7.8), (2492., -8.),
                (2476., -8.2), (2463., -8.4), (2449., -8.6), (2414.6, -8.6)]),
    "KBZ": dict(barva="modra", smer=-1, portal=2726.3, cara=[(2784.4, 4.45), (2742.1, 4.49), (2737.4, 4.09), (2734.65, 3.64), (2731.69, 2.71), (2730.1, 1.74), (2728.84, .7), (2727.96, -1.08), (2728.08, -2.02), (2728.65, -2.95),
                (2729.28, -3.96), (2730.63, -4.99), (2733.41, -6.37), (2735.84, -6.86), (2739.47, -7.28), (2744.36, -7.67), (2784.4, -7.6)]),
    "POV": dict(barva="zelena", smer=1, portal=2145.1, cara=[(2098.6, 4.6), (2109.92, 4.99), (2128.7, 4.76), (2131.37, 4.46), (2133.65, 4.01), (2137.42, 3.), (2139.66, 1.85), (2141.56, .22), (2142.6, -1.99), (2141.56, -4.21),
                (2139.63, -5.77), (2137.33, -6.85), (2133.49, -7.9), (2129.5, -8.59), (2099.6, -8.72)]),
}

# schodiště v chodbách mezi zdmi: levý a pravý bok zdola nahoru, podesty jako podíl délky (od, do), výšky: dole nástupiště, nahoře terén v bodě „horni“
SCHODY = {
    "CH východ": dict(stanice=CH, useky=[dict(leva=[(2374.5, 7.16), (2364.55, 7.24)], prava=[(2374.5, 4.40), (2364.55, 4.49)], podesty=[(.509, .639)]),
                                        dict(leva=[(2361.85, 7.28), (2361.81, 10.65)], prava=[(2364.55, 7.24), (2364.54, 10.65)], podesty=[])],
                      rohy=[[(2364.55, 4.49), (2361.87, 4.53), (2361.85, 7.28), (2364.55, 7.24)]], horni=(2363.2, 11.6), pata=2375.),
    "CH západ": dict(stanice=CH, useky=[dict(leva=[(2341.77, 4.66), (2351.24, 4.62)], prava=[(2341.77, 7.34), (2351.24, 7.29)], podesty=[(.488, .615)]),
                                       dict(leva=[(2351.24, 7.29), (2351.24, 10.65)], prava=[(2353.9, 7.29), (2353.9, 10.65)], podesty=[])],
                     rohy=[[(2351.24, 4.62), (2351.24, 7.29), (2353.9, 7.29), (2353.9, 4.62)]], horni=(2352.5, 11.6), pata=2341.),
    "KB SZ": dict(stanice=KB, useky=[dict(leva=[(2800.62, -8.78), (2801.05, -9.70), (2801.74, -10.92), (2802.55, -12.33), (2803.66, -13.72), (2805.51, -15.57), (2807.97, -17.40), (2810.27, -18.69), (2812.16, -19.52), (2814.33, -20.19)],
                                          prava=[(2803.84, -9.0), (2804.43, -9.06), (2806.22, -10.32), (2808.34, -11.60), (2810.93, -12.75), (2815.46, -14.65)], podesty=[(.0, .06), (.30, .42), (.66, .78)])],
                  rohy=[], horni=(2814.5, -23.2), pata=2802.),
    "KB SV": dict(stanice=KB, useky=[dict(leva=[(2835.40, -9.02), (2834.91, -9.02), (2832.72, -10.65), (2830.33, -11.97), (2827.77, -12.95), (2823.71, -14.60)],
                                          prava=[(2838.69, -8.77), (2838.16, -9.71), (2837.31, -11.29), (2836.65, -12.27), (2834.99, -14.27), (2833.25, -15.92), (2831.02, -17.53), (2828.92, -18.71), (2826.90, -19.55), (2824.91, -20.17)],
                                          podesty=[(.0, .06), (.30, .42), (.66, .78)])], rohy=[], horni=(2824.7, -23.2), pata=2837.),
    "KB JZ": dict(stanice=KB, useky=[dict(leva=[(2803.89, 5.95), (2804.45, 5.88), (2806.83, 7.60), (2809.42, 8.98), (2815.53, 11.68)],
                                          prava=[(2800.51, 5.64), (2801.01, 6.62), (2801.74, 7.94), (2802.58, 9.19), (2803.90, 10.81), (2805.58, 12.38), (2808.02, 14.28), (2810.20, 15.54), (2812.39, 16.51), (2814.33, 17.11)],
                                          podesty=[(.0, .06), (.30, .42), (.66, .78)])], rohy=[], horni=(2814.5, 18.4), pata=2802.),
    "KB JV": dict(stanice=KB, useky=[dict(leva=[(2838.69, 5.59), (2837.50, 7.89), (2836.48, 9.47), (2835.02, 11.17), (2833.83, 12.38), (2831.03, 14.44), (2828.17, 16.0), (2824.87, 17.08)],
                                          prava=[(2835.43, 6.0), (2834.91, 5.83), (2832.74, 7.45), (2830.37, 8.77), (2823.69, 11.65)], podesty=[(.0, .06), (.30, .42), (.66, .78)])], rohy=[], horni=(2824.7, 18.4), pata=2837.),
}

# rozsah nástupišť ve staničení a jejich zadní okraj vpravo a vlevo (e), kde není přesný obrys
ROZSAH = {CH: (2337.4, 2414.4), KB: (2785., 2855.), PO: (2020., 2096.), SB: (1511., 1586.), GE: (3219., 3297.)}
ZADA = {PO: (5.7, -9.6), SB: (6.5, -9.8), GE: (6.0, -10.1)}
# listové přístřešky: střed s, poloviční délka nosníku, e nosníku a vrcholu zadního oblouku na každé straně; dlažba sahá až k oblouku
OBLOUK = {PO: (2055.4, 11.7, {1: (3.8, 7.8), -1: (-7.4, -10.6)}), GE: (3256.3, 11.1, {1: (3.5, 7.6), -1: (-7.3, -11.5)})}


def zadni_oblouk(st, strana, u):
    """e zadního oblouku přístřešku ve vzdálenosti u od středu."""
    _, nos, k = OBLOUK[st]
    en, ev = k[strana]
    v = abs(ev - en)
    R = (nos ** 2 + v * v) / (2 * v)
    return en + (1. if strana > 0 else -1.) * (np.sqrt(np.maximum(R * R - np.square(u), 0)) - (R - v))


# nástupiště: rozsah s a zadní hrana (s, e) po každé straně; e na levé straně je absolutní (od koleje A)
NASTUPISTE = {
    CH: {1: [(2337.4, 6.82), (2339.2, 6.86), (2341.75, 7.32), (2341.78, 4.6), (2350.6, 4.4), (2351.2, 3.95), (2361.5, 3.9), (2365.2, 4.3), (2374.45, 4.35), (2374.5, 7.1), (2377.7, 7.1), (2377.75, 4.7), (2382., 4.7), (2382.1, 4.95), (2409.2, 4.92), (2410.2, 6.3), (2415.2, 6.32)],
         -1: [(2337.4, -9.15), (2393.9, -9.15), (2394.1, -10.2), (2409., -10.2), (2414.6, -10.05)]},
    KB: {1: [(2784.8, 5.45), (2800.51, 5.66), (2803.89, 5.97), (2804.45, 5.9), (2806.83, 7.57), (2809.42, 8.95), (2815.53, 11.6), (2823.69, 11.6), (2830.37, 8.73), (2832.74, 7.41), (2834.91, 5.85), (2835.43, 6.02), (2838.7, 5.61), (2855., 5.55)],
         -1: [(2784.8, -8.65), (2800.62, -8.8), (2803.84, -9.02), (2804.43, -9.08), (2806.22, -10.3), (2808.34, -11.57), (2810.93, -12.72), (2815.6, -14.6), (2823.71, -14.56), (2827.77, -12.92), (2830.33, -11.94), (2832.72, -10.62), (2834.91, -9.04), (2835.4, -9.04), (2838.69, -8.79), (2855., -8.8)]},
}
# záhony mezi dvěma zdmi: obrys (s, e) a výška povrchu podle staničení
ZAHONY = {"CH západ": dict(obrys=[(2306., 5.3), (2313.8, 5.25), (2318., 5.75), (2325., 6.3), (2333.4, 6.72), (2333.5, 4.6), (2325., 4.75), (2319., 5.05), (2313., 5.2)], y=[(2306., 14.), (2313.8, 13.7), (2320., 13.2), (2325., 11.9), (2330., 10.), (2333.5, 9.3)])}
# zdi z leštěné žuly: čára (s, e), odkud kam (dole/nahoře: „nást“ nástupiště, „rampa“, „zahon“, „teren“ za zdí, „schody“), zábradlí na koruně
ZULA = [
    dict(st=CH, cara=[(2313.8, 5.25), (2318., 5.75), (2325., 6.3), (2333.4, 6.72)], dole="zahon", nahore="teren", zabradli=True),
    dict(st=CH, cara=[(2333.4, 6.72), (2339.2, 6.86), (2341.75, 7.32)], dole="nast", nahore="teren", zabradli=True),
    dict(st=CH, cara=[(2341.75, 7.32), (2353.9, 7.29)], dole="schody", nahore="teren", zabradli=True, do=2351.2),
    dict(st=CH, cara=[(2364.55, 7.24), (2374.5, 7.14), (2377.75, 7.12)], dole="schody", nahore="teren", zabradli=True),
    dict(st=CH, cara=[(2377.75, 7.12), (2377.78, 4.72)], dole="nast", nahore="teren", zabradli=True),
    dict(st=CH, cara=[(2377.78, 4.72), (2382., 4.72), (2382.1, 4.96), (2409.2, 4.93), (2410.2, 6.32), (2414.6, 6.32)], dole="nast", nahore="teren", zabradli=True),
    dict(st=KB, cara=[(2815.46, -14.65), (2823.71, -14.60)], dole="nast", nahore="lavka", zabradli=False),
    dict(st=KB, cara=[(2815.53, 11.68), (2823.69, 11.65)], dole="nast", nahore="lavka", zabradli=False),
]
# podesta mezi horními konci dvou schodišť, na kterou dosedá lávka: rovná plocha s kolmou zdí k nástupišti
LAVKA_E = {-1: -14.62, 1: 11.66}                          # líc zdi k nástupišti
LAVKA = {-1: ("KB SZ", "KB SV"), 1: ("KB JZ", "KB JV")}
# rampa pro vozíky Chaplinovo náměstí → parkoviště: vodorovné podesty (od, do), kód 60407 technické mapy
RAMPA = dict(bod=(2450., 5.2), od=2414.6, do=2518.5, nahore=(2521., 5.5), podesty=[(2423.7, 2425.35), (2434.1, 2435.8), (2444.5, 2446.15), (2454.9, 2456.6), (2465.3, 2467.), (2475.8, 2477.4), (2487.2, 2488.9), (2497.7, 2499.3), (2508., 2509.7)])


class Tvary:
    """Převod tvarů na souřadnice scény. T = stavby_zaklad.Trat, vyska = funkce výškového pole (x, z)."""

    def __init__(self, T, vyska):
        self.T, self.vyska = T, vyska
        self.strom = cKDTree(T.P)

    def st(self, x, z):
        """Staničení bodů, spojitě podél trati."""
        q = np.c_[np.ravel(x), np.ravel(z)]
        i = self.strom.query(q)[1]
        return (self.T.s[i] + ((q - self.T.P[i]) * self.T.t[i]).sum(1)).reshape(np.shape(x))

    def eb(self, s):
        return np.interp(s, self.T.s, self.T.eb)

    def xz(self, P):
        P = np.asarray(P, float)
        return self.T.bod(P[:, 0], P[:, 1])[:, [0, 2]]

    def kolej(self, s):
        return np.interp(s, self.T.s, self.T.y)

    # --- zářezy ---
    def zarez(self, jm):
        """Osa obkladu po 1 m: body čáry, normála do zářezu, výška kolejí a horní hrany, klopení, příznak ústí tunelu."""
        z = ZAREZY[jm]
        l = shapely.LineString(self.xz(z["cara"]))
        n = int(round(l.length))
        P = shapely.get_coordinates(shapely.line_interpolate_point(l, np.linspace(0, l.length, n + 1)))
        P = np.c_[gaussian_filter1d(P[:, 0], 1.2, mode="nearest"), gaussian_filter1d(P[:, 1], 1.2, mode="nearest")]
        d = np.gradient(P, axis=0)
        d /= np.linalg.norm(d, axis=1, keepdims=True)
        N = np.c_[-d[:, 1], d[:, 0]]
        se = np.array([self.T.stan(p)[:2] for p in P])
        m = int(np.argmin(np.abs(se[:, 1] - self.eb(se[:, 0]) / 2) + np.where(np.abs(se[:, 0] - z["portal"]) < 9, 0, 99)))   # bod v ose trati
        stred = self.T.bod(z["portal"] - z["smer"] * 12, float(self.eb(z["portal"])) / 2)[[0, 2]]
        if ((stred - P[m]) * N[m]).sum() < 0:
            N = -N
        s = np.interp(np.arange(len(P)), np.arange(len(P)), se[:, 0])
        y = self.kolej(s)
        ven = np.max([self.vyska(*(P - N * o).T) for o in (2.2, 3.2)], 0)
        if jm == "CHV":                                  # nad rampou nese trubku parapet
            ven = np.where(se[:, 1] > 0, np.minimum(self.rampa_y(s) + 1.1, 14.3) - .95, ven)
        if "prava" in z:                                 # šířka klopení na snímku udává výšku přesněji než výškopis u zdi
            ven = np.where((se[:, 1] > 0) & (s > z["prava"][0][0]), y + np.interp(s, *np.array(z["prava"]).T) - .95, ven)
        u = se[:, 1] - self.eb(s) / 2
        usti = (np.abs(s - z["portal"]) < 15.5) & (np.abs(u) < USTI)
        a, b = np.flatnonzero(usti)[[0, -1]]             # nad ústím je výškopis rozmazaný: přímka mezi oběma boky
        ven[a:b + 1] = np.linspace(ven[max(0, a - 2)], ven[min(len(ven) - 1, b + 2)], b - a + 1)
        dal = np.maximum(np.maximum(a - np.arange(len(ven)), np.arange(len(ven)) - b), 0)      # u ústí musí koruna přesáhnout překlad
        top = np.maximum.reduce([gaussian_filter1d(ven, 4., mode="nearest") + .95, y + 1.15, y + PREKLAD + 1.5 - .42 * dal])
        H = gaussian_filter1d(top - y, 1.5, mode="nearest")
        return dict(P=P, N=N, s=s, e=se[:, 1], y=y, H=H, L=np.clip(.22 * H, .3, 1.45), usti=usti, m=m, **{k: z[k] for k in ("barva", "smer", "portal")})

    @staticmethod
    def klop(q, h):
        """Posun obkladu ven od čáry zdi ve výšce h nad kolejí: pata předsazená do zářezu, horní hrana vykloněná."""
        return q["L"] * (np.clip(h / q["H"], 0, 1) ** 1.5 - .55)

    def vnitrek(self, jm, h=None):
        """Půdorys zářezu po horní hranu obkladu, nebo po jeho líc ve výšce h nad kolejí."""
        q = self.zarez(jm)
        C = q["P"] - q["N"] * (q["L"] * .45 + .06 if h is None else self.klop(q, h))[:, None]
        return shapely.make_valid(shapely.Polygon(C)).buffer(0)

    def usti(self, jm):
        """Kus čáry zdi, pod kterým vede trať do tunelu."""
        q = self.zarez(jm)
        a, b = np.flatnonzero(q["usti"])[[0, -1]]
        return shapely.LineString((q["P"] - q["N"] * (q["L"] * .45 + .06)[:, None])[a:b + 1])

    def nad_ustim(self, jm, za=6.):
        """Terén mezi obloukem obkladu a tunelem: (polygon, body, výšky)."""
        q = self.zarez(jm)
        s1 = q["portal"] + q["smer"] * za
        s = np.linspace(q["portal"] - q["smer"] * 16, s1, 24)
        p = shapely.Polygon(self.xz(np.r_[np.c_[s, self.eb(s) / 2 + 7.5], np.c_[s, self.eb(s) / 2 - 7.5][::-1]]))
        pryc = [self.vnitrek(jm)]
        if RAMPA["od"] < q["portal"] < RAMPA["do"] + 25:
            u = np.linspace(RAMPA["od"] - 1, max(s.max(), RAMPA["do"]) + 3, 40)
            pryc.append(shapely.Polygon(self.xz(np.r_[np.c_[u, np.full(40, 4.)], np.c_[u, np.full(40, 14.)][::-1]])))
        g = [v for v in shapely.get_parts(shapely.difference(p, shapely.union_all(pryc))) if v.contains(shapely.Point(self.xz([(q["portal"], float(self.eb(q["portal"])) / 2)])[0]))][0]
        m = np.abs(q["s"] - q["portal"]) < 18
        B = (q["P"] - q["N"] * (q["L"] * .45 + .6)[:, None])[m]
        k = np.c_[np.full(16, s1), np.linspace(-7.5, 7.5, 16) + float(self.eb(s1)) / 2]
        K, k2 = self.xz(k), self.xz(k + np.array([q["smer"] * 2., 0.]))
        def nad(P):                                      # měřená zem; jen přímo nad tubusem aspoň tolik, aby se pod ni vešel strop
            v = self.st(*P.T)
            e = np.einsum("ij,ij->i", P - self.xz(np.c_[v, np.zeros(len(v))]), self.xz(np.c_[v, np.ones(len(v))]) - self.xz(np.c_[v, np.zeros(len(v))]))
            return np.maximum(self.vyska(*P.T), np.where(np.abs(e - self.eb(v) / 2) < 5.3, self.kolej(v) + KRYTI, -1e9))
        Y = nad(k2)
        x0, z0, x1, z1 = g.bounds                        # dál od ústí platí měřený svah, výškopis je rozmazaný jen u hrany
        D = np.stack(np.meshgrid(np.arange(x0, x1, .9), np.arange(z0, z1, .9)), -1).reshape(-1, 2)
        D = D[shapely.contains_xy(g, *D.T) & (shapely.distance(shapely.points(D), shapely.LineString(q["P"])) > 2.6)]
        YD = nad(D) if len(D) else np.zeros(0)
        return g, np.r_[B, K, D], np.r_[(q["y"] + q["H"])[m] - .95 - .12, Y, YD]

    # --- rampa ---
    def rampa_y(self, s):
        """Povrch rampy: sklon mezi podestami, podesty vodorovné."""
        R = RAMPA
        y0 = float(self.kolej(R["od"])) + .05            # konec nástupiště je sjetý až ke kolejím
        y1 = float(self.vyska(*self.xz([R["nahore"]])[0])) + .12
        U, L = [(R["od"], 0.)], 0.
        for a, b in R["podesty"]:
            L += a - U[-1][0]
            U += [(a, L), (b, L)]
        L += R["do"] - U[-1][0]
        U.append((R["do"], L))
        U = np.array(U)
        return y0 + (y1 - y0) * np.interp(s, U[:, 0], U[:, 1]) / L

    # --- schody ---
    def schody(self, jm):
        """Stupně schodiště: [(polygon 4×2, výška)] zdola nahoru, podesty zvlášť; krok 16 cm."""
        z = SCHODY[jm]
        pata = z["useky"][0]
        y0 = float(self.kolej(z["pata"])) + VYSKA
        y1 = float(self.vyska(*self.xz([z["horni"]])[0])) + .12
        b = []                                           # běhy: (levý, pravý bok, výstup podle délky)
        for u in z["useky"]:
            A, B = (shapely.LineString(self.xz(u[k])) for k in ("leva", "prava"))
            m = [0., *[v for p in u["podesty"] for v in p], 1.]
            for i in range(0, len(m), 2):
                if m[i + 1] - m[i] > .01:
                    b.append([A, B, m[i], m[i + 1], (A.length + B.length) / 2 * (m[i + 1] - m[i])])
                if i + 2 < len(m) and m[i + 2] - m[i + 1] > .01:
                    b.append([A, B, m[i + 1], m[i + 2], 0.])
            b.append(None)
        L = sum(q[4] for q in b if q)
        n = int(round((y1 - y0) / .16))
        stupne, podesty, y, zb, hot = [], [], y0, 0., 0
        rohy = list(z["rohy"])
        for q in b:
            if q is None:
                if rohy:
                    podesty.append((shapely.Polygon(self.xz(rohy.pop(0))), y))
                continue
            A, B, u0, u1, l = q
            f = lambda v: (shapely.get_coordinates(shapely.line_interpolate_point(A, v, normalized=True)), shapely.get_coordinates(shapely.line_interpolate_point(B, v, normalized=True)))
            if not l:
                a, c = f(np.linspace(u0, u1, 5))
                podesty.append((shapely.Polygon(np.r_[a, c[::-1]]), y))
                continue
            zb += l
            k = int(round(n * zb / L)) - hot
            hot += k
            a, c = f(np.linspace(u0, u1, k + 1))
            for i in range(k):
                y += (y1 - y0) / n
                stupne.append((np.array([a[i], a[i + 1], c[i + 1], c[i]]), y))
        obrys = shapely.union_all([shapely.Polygon(q).buffer(.004) for q, _ in stupne] + [g.buffer(.004) for g, _ in podesty])
        del pata
        return dict(stupne=stupne, podesty=podesty, obrys=obrys, y0=y0, y1=y1, vyska_stupne=(y1 - y0) / n)

    def u_lavky(self, strana):
        """Podesta mezi horními konci dvou schodišť a náměstíčko před ní: (polygon, výška povrchu y(x, z)).
        Výškopis se tu na třech metrech propadá k nástupišti; rovina podesty do něj plynule přechází."""
        A, B = (self.schody(jm) for jm in LAVKA[strana])
        a, b = A["stupne"][-1][0][1:3], B["stupne"][-1][0][1:3]          # horní hrany posledních stupňů
        h = shapely.MultiPoint(np.r_[a, b]).convex_hull
        s0, s1 = float(self.st(*a.mean(0))[()]), float(self.st(*b.mean(0))[()])
        dolu = shapely.Polygon(self.xz([(s0 - 8, 0.), (s1 + 8, 0.), *((s, LAVKA_E[strana]) for s in (s1 + 8, s0 - 8))]))
        g = shapely.difference(h.buffer(3.6, join_style="mitre"), shapely.union_all([A["obrys"].buffer(.02), B["obrys"].buffer(.02), dolu]))
        g = max(shapely.get_parts(g), key=lambda q: q.area)
        rovina = lambda x, z: np.interp(self.st(x, z), sorted((s0, s1)), [y for _, y in sorted(((s0, A["y1"]), (s1, B["y1"])))])

        def y(x, z):
            t = np.clip(shapely.distance(shapely.points(x, z), h) / 3.4, 0, 1)
            t = t * t * (3 - 2 * t)
            return rovina(x, z) * (1 - t) + (self.vyska(x, z) + .12) * t
        return g, y

    def trasa(self, jm):
        """Osa schodiště zdola nahoru pro zkoušku chodce: [(x, z)], výška dole a nahoře."""
        r = self.schody(jm)
        c = [q.mean(0) for q, _ in r["stupne"]]
        t = [c[0] - (c[1] - c[0]) / np.hypot(*(c[1] - c[0])) * 1.1]
        for i, p in enumerate(c):
            if i and np.hypot(*(p - c[i - 1])) > 1.1:    # mezi běhy leží podesta
                m = min((g for g, _ in r["podesty"]), key=lambda g: g.distance(shapely.Point((p + c[i - 1]) / 2)))
                t += [c[i - 1], np.array(m.centroid.coords[0])]
            if i % 5 == 0:
                t.append(p)
        return [*t, c[-1], self.xz([SCHODY[jm]["horni"]])[0]], r["y0"], r["y1"]

    def trasa_rampy(self):
        R = RAMPA
        s = np.r_[R["od"] - 1.2, np.arange(R["od"] + 2, R["do"], 6.), R["do"] + .6]
        return [self.xz([(v, R["bod"][1])])[0] for v in s], float(self.rampa_y(R["od"])), float(self.rampa_y(R["do"]))

    # --- záplaty výšek pro síť povrchu ---
    def sklon(self, st, s):
        """Výška nástupiště nad kolejí: rovné, na obou koncích rampa 2,6 m."""
        a, b = ROZSAH[st]
        return np.clip(np.minimum(s - a, b - s) / 2.6, 0, 1) * (VYSKA - .02) + .02

    def nastupiste(self, st, strana, od=.30):
        """Půdorys nástupiště od hrany (posunuté o „od“) k zadní zdi (e absolutně)."""
        kraj = lambda v: HRANA + od if strana > 0 else float(self.eb(v)) - HRANA - od
        a, b = ROZSAH[st]
        if st in NASTUPISTE:
            Z = NASTUPISTE[st][strana]
        else:
            v = np.linspace(a, b, 24 if st not in OBLOUK else 96)
            e = np.full(len(v), ZADA[st][0 if strana > 0 else 1])
            if st in OBLOUK:
                sg = 1. if strana > 0 else -1.
                u = v - OBLOUK[st][0]
                e = np.where(np.abs(u) < OBLOUK[st][1], sg * np.maximum(sg * e, sg * zadni_oblouk(st, strana, np.clip(u, -OBLOUK[st][1], OBLOUK[st][1])) + .10), e)
            Z = list(zip(v, e))
        h = [(v, kraj(v)) for v in np.linspace(Z[-1][0], Z[0][0], 24)]
        return shapely.make_valid(shapely.Polygon(self.xz([*Z, *h]))).buffer(0)

    def vzorky(self, g, y, krok=.5):
        """Body mřížky v polygonu (a na jeho obvodu) s výškou y(x, z)."""
        x0, z0, x1, z1 = g.bounds
        q = np.stack(np.meshgrid(np.arange(x0, x1 + krok, krok), np.arange(z0, z1 + krok, krok)), -1).reshape(-1, 2)
        q = np.r_[q[shapely.contains_xy(g, *q.T)], shapely.get_coordinates(shapely.segmentize(g, krok))]
        return q, y(*q.T)

    def zaplaty(self):
        """[(jméno, polygon, body, výšky)]: výška pole pod povrchem (chodník k ní přidává obrubník 12 cm)."""
        O = []
        ys = lambda d: lambda x, z: self.kolej(self.st(x, z)) + d
        for st in ROZSAH:                                # povrch nástupiště kreslí stanice_foto.py, síť terénu leží 5 cm pod ním
            for strana in (1, -1):
                g = self.nastupiste(st, strana, .03)
                O.append(("nástupiště", g, *self.vzorky(g, lambda x, z, st=st: self.kolej(self.st(x, z)) + self.sklon(st, self.st(x, z)) - .12 - .05)))
        for strana in LAVKA:
            g, y = self.u_lavky(strana)
            O.append(("u lávky", g, *self.vzorky(g, lambda x, z, y=y: y(x, z) - .12)))
        for jm in ZAREZY:
            g = self.vnitrek(jm)
            s = np.array([self.T.stan(p)[0] for p in shapely.get_coordinates(g)])
            s = np.linspace(s.min() - 1, s.max() + 1, 80)
            trat = shapely.Polygon(self.xz(np.r_[np.c_[s, np.full(80, 1.75)], np.c_[s, self.eb(s) - 1.75][::-1]]))
            for q in shapely.get_parts(shapely.difference(g, trat)):
                if q.geom_type == "Polygon" and q.area > .3:
                    O.append(("chodník v zářezu", q, *self.vzorky(q, ys(-.12))))
            O.append(("nad ústím", *self.nad_ustim(jm)))
        for r in ZAHONY.values():
            g = shapely.difference(shapely.make_valid(shapely.Polygon(self.xz(r["obrys"]))).buffer(0), shapely.union_all([self.vnitrek(jm) for jm in ZAREZY]))
            for q in shapely.get_parts(g):
                if q.geom_type == "Polygon" and q.area > .5:
                    O.append(("záhon", q, *self.vzorky(q, lambda x, z, r=r: np.interp(self.st(x, z), *np.array(r["y"]).T) - .12)))
        for jm in SCHODY:
            r = self.schody(jm)
            B = np.concatenate([shapely.get_coordinates(shapely.segmentize(shapely.Polygon(q), .4)) for q, _ in r["stupne"]] + [shapely.get_coordinates(shapely.segmentize(g, .4)) for g, _ in r["podesty"]])
            Y = np.concatenate([np.full(len(shapely.get_coordinates(shapely.segmentize(shapely.Polygon(q), .4))), y) for q, y in r["stupne"]] + [np.full(len(shapely.get_coordinates(shapely.segmentize(g, .4))), y) for g, y in r["podesty"]])
            for g in shapely.get_parts(r["obrys"]):
                O.append(("schody", shapely.Polygon(g.exterior), B, Y - .12 - .30))
        return O

    def rampa(self, plochy):
        """Záplata rampy: přesný obrys z technické mapy (plocha pod zadaným bodem)."""
        p = shapely.Point(self.xz([RAMPA["bod"]])[0])
        g = [q for q in plochy if q.contains(p)]
        if not g:
            return []
        O = [("rampa", g[0], *self.vzorky(g[0], lambda x, z: self.rampa_y(self.st(x, z)) - .12))]
        p = shapely.Point(self.xz([(RAMPA["bod"][0], 4.2)])[0])      # zídka vedle rampy: staví ji stanice_foto.py, terén pod ní nesmí vyčnívat
        return O + [("zídka", q, *self.vzorky(q, lambda x, z: self.rampa_y(self.st(x, z)) - .4)) for q in plochy if q.contains(p)]

    def bez_nateru(self):
        """Nástupiště, zářezy a rampa: čáry odečtené ze snímku tam jsou jen stíny a obrubníky."""
        s = np.linspace(RAMPA["od"], RAMPA["do"] + 6, 30)
        r = shapely.Polygon(self.xz(np.r_[np.c_[s, np.full(30, 3.9)], np.c_[s, np.full(30, 7.6)][::-1]]))
        return shapely.union_all([r, *(self.nastupiste(st, k) for st in ROZSAH for k in (1, -1)), *(self.vnitrek(jm) for jm in ZAREZY)])

    def oblast(self, st, okraj=1.):
        """Obdélník zastávky: uvnitř neplatí schody z OpenStreetMap."""
        s, e0, e1 = {CH: ((2335., 2379.), 3.4, 12.), KB: ((2798., 2841.), 4.8, 18.6)}[st]
        A = [shapely.Polygon(self.xz([(s[0] - okraj, e0), (s[1] + okraj, e0), (s[1] + okraj, e1), (s[0] - okraj, e1)]))]
        if st == KB:
            A.append(shapely.Polygon(self.xz([(s[0] - okraj, -8.2), (s[1] + okraj, -8.2), (s[1] + okraj, -22.6), (s[0] - okraj, -22.6)])))
        return shapely.union_all(A)
