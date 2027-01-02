"""Zastávky tramvaje na Barrandově tak, jak vypadají na fotografiích (docs/PREDLOHY.md): nástupiště, žebrové a listové přístřešky, oblouky, obklad zářezů.

Polohy jsou ve staničení trati a pocházejí z narovnaných snímků (tools/sondy/pas.py) a technické mapy (stanice_tvary.py). Každá zastávka má svou barvu oceli.
"""
import numpy as np
import shapely
from shapely.geometry import LineString

import stanice_tvary as St
from koleje import tvary
from spolecne import vystup
from stanice_tvary import CH, GE, HRANA, KB, PO, PREKLAD, SB, VYSKA
from stavby_stanice import oblouk_der, prihrada
from stavby_zaklad import CEDULE, G, pochozi, prekazka, useky, zblizka

CERVENA, RUZOVA, MODRA, ZELENA, TMZEL, ZLUTA, BILA = (164, 30, 36), (196, 112, 116), (30, 80, 170), (120, 192, 50), (20, 88, 78), (222, 148, 28), (228, 230, 228)
NEREZ, ZULA, PANEL, DLAZBA = (196, 198, 200), (40, 40, 43), (222, 219, 208), (150, 149, 143)
BARVA = {CH: CERVENA, KB: MODRA, PO: ZELENA, SB: BILA, GE: ZLUTA}
# oblouky přes koleje: staničení a paty (e vlevo, e vpravo)
OBLOUKY = {CH: ([2339.4, 2351., 2364.4, 2378., 2393.5, 2409.], -9.7, 4.7), KB: ([2785.2, 2796.4, 2808., 2815.8, 2823.6, 2831.3, 2843., 2854.4], -8.55, 6.1),
           SB: ([1514., 1525.7, 1537.4, 1549., 1560.6, 1572.3, 1583.8], -9., 6.3)}
# listové střechy: střed s, stožár (s, e), poloviční délky přední hrany a nosníku, e přední hrany, nosníku a vrcholu oblouku na každé straně
LISTY = {PO: dict(s=St.OBLOUK[PO][0], st=(2055.3, -1.25), pred=13.4, nos=St.OBLOUK[PO][1], strany={1: (1.95, *St.OBLOUK[PO][2][1]), -1: (-5.6, *St.OBLOUK[PO][2][-1])}, sklo=(60, 132, 168), ocel=ZELENA, celo=TMZEL),
         GE: dict(s=St.OBLOUK[GE][0], st=(3256.4, -1.55), pred=14., nos=St.OBLOUK[GE][1], strany={1: (1.95, *St.OBLOUK[GE][2][1]), -1: (-5.65, *St.OBLOUK[GE][2][-1])}, sklo=(126, 146, 160), ocel=ZLUTA, celo=ZLUTA)}
ODJEZDY = []                                             # odjezdové tabule s hodinami: kreslí je src/odjezdy.js podle jízdního řádu
LAMPY = {PO: [2029., 2039.5, 2072.5, 2082.5], GE: [3227.5, 3237., 3276., 3285.5]}
ROZSAH = St.ROZSAH


def plocha_ocel(P, t3, w, s):
    """Plochá ocel podél lomené čáry P: výška w v rovině čáry, tloušťka s ve směru t3."""
    P, t3 = np.asarray(P, float), np.asarray(t3, float)
    q = np.gradient(P, axis=0)
    q /= np.maximum(np.linalg.norm(q, axis=1, keepdims=True), 1e-9)
    R = np.cross(q, t3)
    R /= np.maximum(np.linalg.norm(R, axis=1, keepdims=True), 1e-9)
    w = np.broadcast_to(np.asarray(w, float), len(P))[:, None] / 2
    A = [P + R * w + t3 * s / 2, P - R * w + t3 * s / 2, P - R * w - t3 * s / 2, P + R * w - t3 * s / 2]
    for a, b in zip(A, A[1:] + A[:1]):
        G.ctyrky(a[:-1], a[1:], b[1:], b[:-1])
    for i in (0, -1):
        G.ctyr(*(a[i] for a in A))


def hladce(P, n):
    """Hladká křivka danými body (Catmull–Rom)."""
    P = np.asarray(P, float)
    Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    o = []
    for i in range(1, len(Q) - 2):
        t = np.linspace(0, 1, n, endpoint=False)[:, None]
        a, b, c, d = Q[i - 1:i + 3]
        o.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    return np.vstack([*o, P[-1:]])


class Stanice:
    def __init__(self, T):
        self.T, self.V = T, tvary()

    def smer(self, s):
        """Jednotkový směr trati na staničení."""
        return np.array([np.interp(s, self.T.s, self.T.t[:, 0]), 0., np.interp(s, self.T.s, self.T.t[:, 1])])

    def y(self, x, z, h=0.):
        return self.V.kolej(self.V.st(x, z)) + h

    def pas(self, s, e0, e1, h0, h1=None):
        """Pás podél trati mezi e0 a e1 (čísla nebo pole podle s)."""
        a, b = self.T.bod(s, e0, h0), self.T.bod(s, e1, h0 if h1 is None else h1)
        G.ctyrky(a[:-1], a[1:], b[1:], b[:-1])

    # --- nástupiště ---
    def nastupiste(self, st, strana):
        """Kamenná hrana, tmavý hmatový pás, zámková dlažba s tmavšími pruhy, rampy na koncích."""
        T, V = self.T, self.V
        s0, s1 = ROZSAH[st]
        s = np.unique(np.r_[np.arange(s0, s1, 2.), s0 + 2.6, s1 - 2.6, s1])
        sm = 1. if strana > 0 else -1.
        kraj = lambda v, o: (np.zeros(len(v)) if strana > 0 else V.eb(v)) + sm * o
        sklon = lambda v: V.sklon(st, v)
        g = V.nastupiste(st, strana)
        f = lambda x, z: V.kolej(V.st(x, z)) + sklon(V.st(x, z))
        se = lambda x, z: np.c_[(q := V.st(x, z)), ((np.c_[x, z] - T.bod(q, 0.)[:, [0, 2]]) * np.c_[np.interp(q, T.s, T.n[:, 0]), np.interp(q, T.s, T.n[:, 1])]).sum(1)]
        G.b({PO: (134, 146, 138), GE: (158, 150, 128)}.get(st, DLAZBA), "zamkova").deska(shapely.segmentize(g, 2.6), f, uv=se)      # řady kamenů podél hrany
        pochozi(g, f)
        G.b((204, 200, 188), "beton")
        h = sklon(s)
        self.pas(s, kraj(s, HRANA), kraj(s, HRANA + .32), h + .004)
        self.pas(s, kraj(s, HRANA), kraj(s, HRANA), np.full(len(s), -.5), h + .004)
        pochozi(shapely.Polygon(V.xz(np.r_[np.c_[s, kraj(s, HRANA)], np.c_[s, kraj(s, HRANA + .32)][::-1]])), f)
        G.b((78, 78, 78), "dlazba")
        k = (s > s0 + 2) & (s < s1 - 2)
        self.pas(s[k], kraj(s[k], HRANA + .40), kraj(s[k], HRANA + .80), h[k] + .008)
        with zblizka():
            G.b((98, 97, 94), "zamkova")
            for v in np.arange(s0 + 3.4, s1 - 3, 2.4):
                l = shapely.intersection(LineString(V.xz([(v, float(kraj(np.array([v]), HRANA + .82)[0])), (v, float(kraj(np.array([v]), 8.)[0]))])), g.buffer(-.12))
                l = [q for q in shapely.get_parts(l) if q.geom_type == "LineString" and q.length > .5]
                if l:
                    a, b = np.asarray(l[0].coords)
                    t = self.smer(v)[[0, 2]] * .10
                    y = self.y(np.array([a[0], b[0]]), np.array([a[1], b[1]]), VYSKA + .006)
                    G.ctyr([a[0] - t[0], y[0], a[1] - t[1]], [a[0] + t[0], y[0], a[1] + t[1]], [b[0] + t[0], y[1], b[1] + t[1]], [b[0] - t[0], y[1], b[1] - t[1]])

    def mezikolejni(self, st):
        """Zábradlí mezi kolejemi: ploché sloupky v barvě zastávky a jedna ocelová trubka."""
        T, (s0, s1) = self.T, ROZSAH[st]
        s = np.arange(s0 + 1.5, s1 - 1, 2.4)
        P = T.bod(s, self.V.eb(s) / 2, 0.)
        with zblizka():
            for q, v in zip(P, s):
                if st == GE:                             # ploché pásy na betonové patce, dole černá objímka, mezi nimi tenká lanka
                    t = self.smer(v)[[0, 2]]
                    G.b(ZLUTA, "kov").kvadr(q + [0, .16, 0], t, .05, .84, .16)
                    G.b((34, 34, 36), "kov").kvadr(q + [0, -.02, 0], t, .07, .19, .18)
                    G.b((158, 154, 146), "beton").kvadr(q - [0, .12, 0], t, .34, .13, .46)
                else:
                    G.b(BARVA[st], "kov").kvadr(q - [0, .15, 0], self.smer(v)[[0, 2]], .11, 1.14, .055)
            G.b((126, 130, 132) if st == GE else NEREZ, "kov").trubka(P + [0, 1.02, 0], .050 if st == GE else .034, 8)
            if st == GE:
                G.b((70, 74, 76), "drat")
                for h in (.36, .60, .82):
                    G.trubka(P + [0, h, 0], .006, 4)
        prekazka(P[:, [0, 2]], P[:, 1] - 1, P[:, 1] + 1.)

    # --- velké oblouky a nosníky nad kolejemi ---
    def oblouky(self, st, vrch=6.25):
        S, e0, e1 = OBLOUKY[st]
        th = np.linspace(np.pi, 0, 31)
        for v in S:
            e = (e0 + e1) / 2 + (e1 - e0) / 2 * np.cos(th)
            h = .1 + vrch * np.clip(np.sin(th), 0, 1) ** .66
            P = self.T.bod(np.full(31, v), e, h)
            oblouk_der(P, self.smer(v), BARVA[st], w=.42, s=.20)
            G.b((90, 94, 98), "kov")
            c = self.T.bod(v, (e0 + e1) / 2 + .4, vrch - .55)
            G.trubka([c + [0, .5, 0], c + [0, .1, 0]], .02, 5)
            G.b(BARVA[st] if st == KB else (150, 154, 158), "kov").trubka([c + [0, .14, 0], c + [0, .06, 0], c - [0, .12, 0]], .24, 10)
            G.b((250, 246, 232), "svitidlo").kvadr(c - [0, .14, 0], [1, 0], .30, .04, .30, dno=True)

    def nosniky(self, st):
        """Bílé příhradové nosníky podél přístřešků."""
        S = np.array(OBLOUKY[st][0])
        n = lambda s: np.c_[np.interp(s, self.T.s, self.T.n[:, 0]), np.interp(s, self.T.s, self.T.n[:, 1])]
        if st == CH:                                     # mezi oblouky vypjatá čočka: dva pásy dole, jeden obloukem nahoře
            for a, b in zip(S[:-1], S[1:]):
                for e in (-6.25, 2.35):
                    if e > 0 and a < 2352 < b:
                        continue
                    k = max(4, int(round((b - a) / 1.3)))
                    s = np.linspace(a, b, k + 1)
                    u = np.sin(np.linspace(0, np.pi, k + 1))
                    A, B, C = (self.T.bod(s, e + d * u, h) for d, h in ((-.42, 4.3 - .25 * u), (.42, 4.3 - .25 * u), (0., 4.35 + 1.15 * u)))
                    G.b(BILA, "kov")
                    for q in (A, B, C):
                        G.trubka(q, .032, 6)
                    with zblizka():
                        for i in range(k):
                            for p, q in ((A, C), (B, C), (A, B)):
                                G.trubka([p[i], q[i + 1]] if i % 2 else [q[i], p[i + 1]], .016, 4)
                            if i:
                                G.trubka([A[i], C[i], B[i]], .016, 4)
            return
        for a, b in ([(S[0], S[3]), (S[4], S[7])] if st == KB else [(S[0], S[-1])]):
            s = np.arange(a, b + .1, 1.45)
            for e, w in (((-5.2, 1.35), (3.2, 1.35)) if st == KB else ((-7.15, 1.5), (1.2, 1.35))):
                prihrada(self.T.bod(s, e, 4.55), n(s), w=w, r=.02, barva=BILA)
        if st == KB:                                     # šikmá táhla mezi oblouky
            G.b((176, 180, 184), "drat")
            for a, b in zip(S[:-1], S[1:]):
                if b - a > 9:
                    for p, q in (((a, -4.4), (b, 2.4)), ((b, -4.4), (a, 2.4))):
                        G.trubka(self.T.bod(np.array([p[0], q[0]]), np.array([p[1], q[1]]), np.array([4.7, 4.7])), .012, 4)

    def lavicka(self, s, e, sm, barva, l):
        """Lavička z ocelových latí s opěradlem; sm = směr k trati."""
        t = self.smer(s)[[0, 2]]
        with zblizka():
            for d, h, w in ((-.02, .45, .07), (.10, .46, .07), (.22, .46, .07), (.34, .44, .07)):
                G.b(barva, "kov").kvadr(self.T.bod(s, e + sm * d, VYSKA + h - .02), t, l, .025, w, dno=True)
            for d, h in ((-.10, .60), (-.15, .74), (-.20, .88)):
                G.kvadr(self.T.bod(s, e + sm * d, VYSKA + h), t, l, .08, .022, dno=True)
            for u in (-l / 2 + .25, 0, l / 2 - .25):
                plocha_ocel(self.T.bod(np.full(4, s + u), e + sm * np.array([.34, .10, -.06, -.23]), VYSKA + np.array([.42, .40, .46, 1.0])), self.smer(s), .05, .03)
                G.kvadr(self.T.bod(s + u, e + sm * .12, VYSKA), t, .05, .42, .07)
        P = self.T.bod(np.array([s - l / 2, s + l / 2]), e + sm * .1, 0.)
        prekazka(P[:, [0, 2]], P[:, 1], P[:, 1] + 1.)

    def jmenovka(self, st, s, e, h, strana):
        t = self.smer(s) * strana
        CEDULE.append(dict(t=st, p=self.T.bod(s, e, h).round(2).tolist(), a=round(float(np.arctan2(-t[0], -t[2])), 3), d="zastavka", b=dict(zip((CH, KB, PO, SB, GE), ("cervena", "modra", "zelena", "bila", "zluta")))[st]))

    # --- listový přístřešek (Poliklinika Barrandov, Geologická) ---
    def list_strecha(self, st):
        """Zahnuté křídlo: rovná přední hrana s trubkou, podélný nosník na sloupu, vzadu kruhový oblouk na sloupcích, žebra se sbíhají ke stožáru."""
        T, L = self.T, LISTY[st]
        sc, (ms, me) = L["s"], L["st"]
        M = T.bod(ms, me, 0.)
        G.b(L["ocel"], "kov").trubka([M - [0, .3, 0], M + [0, 6, 0], M + [0, 11.6, 0]], .16, 12)
        if st == GE:                                     # hlavice, ze které lana vybíhají
            G.trubka([M + [0, 11.05, 0], M + [0, 11.15, 0]], .34, 12)
            G.trubka([M + [0, 11.6, 0], M + [0, 11.72, 0]], .22, 12)
        else:
            G.trubka([M + [0, 11.6, 0], M + [0, 13.4, 0]], .05, 7)
        for strana, (ef, en, ev) in L["strany"].items():
            sg = 1. if strana > 0 else -1.
            zadni = lambda u: St.zadni_oblouk(st, strana, u)
            ge = st == GE                                # podle fotky z kabiny: trubka před okrajem, zuby na okraji, hustší žebra a lana, dva sloupy
            k = 19 if ge else 15
            un = np.linspace(-L["nos"], L["nos"], k)     # body na nosníku; žebra míří od stožáru
            q = np.abs(en - me)
            sm_ = (un + sc - ms) / q                     # sklon žebra vůči kolmici
            uf = np.clip(ms - sc + sm_ * abs(ef - me), -L["pred"], L["pred"])
            uf[0], uf[-1] = -L["pred"], L["pred"]
            uz = un.copy()
            for _ in range(25):                          # průsečík žebra se zadním obloukem
                uz = np.clip(ms - sc + sm_ * np.abs(zadni(np.clip(uz, -L["nos"], L["nos"])) - me), -L["nos"], L["nos"])
            HF, HN, HZ = 3.55, 3.30, 2.72
            F, N, Z = T.bod(sc + uf, ef, HF + VYSKA), T.bod(sc + un, en, HN + VYSKA), T.bod(sc + uz, zadni(uz), HZ + (HN - HZ) * (np.abs(uz) / L["nos"]) ** 3 + VYSKA)
            G.b(L["sklo"], "plexi")
            K = T.bod(sc + uf, ef - sg * .62, HF + .13 + VYSKA) if ge else F       # okraj skla před trubkou
            for a, b in ((K, F), (F, N), (N, Z))[0 if ge else 1:]:
                G.ctyrky(a[:-1], a[1:], b[1:], b[:-1])
            G.b(L["ocel"], "kov")
            if ge:
                plocha_ocel(K - [0, .05, 0], np.array([0., 1., 0.]), .16, .07)
                ven = (K - F) / np.linalg.norm(K - F, axis=1)[:, None]
                for p, v in zip(K, ven):
                    plocha_ocel([p, p + v * .26 + [0, .03, 0], p + v * .50 + [0, .10, 0]], self.smer(sc), np.array([.20, .13, .03]), .03)
            for i in range(k):                           # žebra
                P = np.array([K[i], F[i], N[i], Z[i]][0 if ge else 1:]) - [0, .07, 0]
                if np.linalg.norm(P[-2] - P[-1]) < .1:
                    P = P[:-1]
                plocha_ocel(P, self.smer(sc), .12, .07)
            G.trubka(N - [0, .16, 0], .085, 8)
            u = np.linspace(-L["nos"], L["nos"], 33)     # zadní obloukový nosník
            O = T.bod(sc + u, zadni(u), HZ + (HN - HZ) * (np.abs(u) / L["nos"]) ** 3 + VYSKA - .06)
            G.trubka(O, .085, 8)
            G.b(L["celo"], "kov").trubka(np.r_[T.bod(np.array([sc - L["pred"] - .5]), ef, HF + VYSKA - .08), F - [0, .08, 0], T.bod(np.array([sc + L["pred"] + .5]), ef, HF + VYSKA - .08)], .15, 12)
            for du in (-L["nos"] + .5, L["nos"] - .5) if ge else (0.,):
                S0 = T.bod(sc + du, en, 0.)
                if ge:                                   # ploché zužující se nohy na koncích nosníku, tmavá pata
                    b = T.bod(sc + du, en - sg * .12, 0.)
                    napric = T.bod(sc + du, en + .5, 0.) - T.bod(sc + du, en - .5, 0.)
                    G.b(ZLUTA, "kov")
                    plocha_ocel([b, (b + S0) / 2 + [0, (HN + VYSKA) / 2, 0], S0 + [0, HN + VYSKA - .1, 0]], self.smer(sc), np.array([.48, .40, .32]), .14)
                    G.b((40, 40, 42), "kov").kvadr(b + [0, VYSKA - .02, 0], napric[[0, 2]], .52, .05, .20)
                else:
                    G.b(TMZEL if st == PO else ZLUTA, "kov").trubka([S0, S0 + [0, HN + VYSKA - .1, 0]], .14, 12)
                prekazka(np.array([S0[[0, 2]] - .12, S0[[0, 2]] + .12]), S0[1] - .5, S0[1] + 3)
            G.b(L["ocel"], "kov")
            j = np.linspace(3, 29, 8).astype(int)        # sloupky pod zadním obloukem, mezi nimi sklo a nízká žulová zídka
            for i in j:
                p = O[i]
                y0 = self.y(p[0], p[2])
                G.kvadr([p[0], y0, p[2]], self.smer(sc)[[0, 2]], .10, p[1] - y0, .10)
            for a, b in zip(j[:-1], j[1:]):
                p, r = O[a], O[b]
                y0, y1 = self.y(p[0], p[2]), self.y(r[0], r[2])
                G.b((176, 200, 196) if st == PO else (178, 186, 184), "sklo").ctyr([p[0], y0 + .62, p[2]], [r[0], y1 + .62, r[2]], [r[0], y1 + 2.25, r[2]], [p[0], y0 + 2.25, p[2]])
                G.b(ZULA, "zula")
                e = (r - p)[[0, 2]]
                l = float(np.hypot(*e))
                G.kvadr([(p[0] + r[0]) / 2, min(y0, y1), (p[2] + r[2]) / 2], e / l, l, .56, .20)
            prekazka(O[3:30, [0, 2]], O[3:30, 1] - 3.4, O[3:30, 1])
            G.b((70, 74, 76), "drat")
            for i in range(0, k, 1 if ge else 2):        # lana od stožáru k přední hraně a nosníku
                G.trubka([M + [0, 11.2 - (.05 if ge else .15) * abs(i - k // 2), 0], K[i] + ven[i] * .46 + [0, .09, 0] if ge else (F if i % 4 else N)[i]], .011, 4)
                if ge and i % 3 == 1:
                    G.trubka([M + [0, 10.6, 0], N[i]], .011, 4)
            for u in (-5.2, 5.2):
                self.lavicka(sc + u, float(zadni(np.array(u))) - sg * .75, -sg, L["ocel"], 2.4)
            for u in (-6.5, 6.5):
                self.jmenovka(st, sc + u, ef + sg * .9, 2.62 + VYSKA, strana)
            if ge:
                self.odjezdy(st, sc - 3.2, en, HN + VYSKA, strana)
                self.vitrina(sc - 1.9, en + sg * .35, self.smer(sc) if strana > 0 else np.cross(self.smer(sc), [0., 1., 0.]))

    def odjezdy(self, st, s, e, strop, strana):
        """Závěsná odjezdová tabule s hodinami napříč nástupištěm, čitelná z obou stran; obsah kreslí src/odjezdy.js."""
        t, c = self.smer(s), self.T.bod(s, e, strop - .72)
        nap = np.cross(t, [0., 1., 0.])
        G.b((34, 36, 38), "kov").kvadr(c - [0, .21, 0], nap[[0, 2]], 2.16, .42, .13, dno=True)
        for d in (-.8, .8):
            G.trubka([c + nap * d + [0, .2, 0], c + nap * d + [0, .68, 0]], .018, 5)
        ODJEZDY.append(dict(t=st, strana=int(strana), p=c.round(3).tolist(), a=round(float(np.arctan2(t[0], t[2])), 4), w=2.10, h=.37, d=.068))

    def vitrina(self, s, e, podel):
        """Stojan s jízdními řády a mapou: dva ploché sloupky z šedé oceli, mezi nimi zasklená deska. Obsah jen jako obecné bloky."""
        c, d = self.T.bod(s, e, VYSKA), np.asarray(podel, float)
        d = d / np.linalg.norm(d)
        n = np.cross(d, [0., 1., 0.])
        for v in (-.72, .72):
            G.b((132, 138, 140), "kov").kvadr(c + d * v, d[[0, 2]], .10, 2.08, .16)
        G.b((96, 102, 106), "kov").kvadr(c + [0, .62, 0], d[[0, 2]], 1.34, 1.40, .07, dno=True)
        for sm in (-1., 1.):
            for u, y, w, v, barva in ((0, .68, 1.26, 1.28, (222, 224, 220)), (-.40, 1.10, .36, .78, (176, 196, 210)), (.02, 1.10, .40, .78, (236, 234, 226)), (.44, 1.10, .34, .78, (228, 226, 214)), (0, .74, 1.14, .28, (206, 210, 204)), (-.28, 1.90, .58, .05, (40, 84, 150))):
                o = .037 + (.003 if w < 1.2 else 0.)
                G.b(barva, "hladka").kvadr(c + d * u * sm + n * sm * o + [0, y, 0], d[[0, 2]], w, v, .004)
        q = np.array([c[[0, 2]] + d[[0, 2]] * .78, c[[0, 2]] - d[[0, 2]] * .78])
        prekazka(q, np.full(2, c[1] - .5), np.full(2, c[1] + 2.))

    def lampy(self, st):
        """Stožárky s lomeným ramenem přes nástupiště a lampou."""
        b = BARVA[st]
        for s in LAMPY[st]:
            for strana in (1, -1):
                sg = 1. if strana > 0 else -1.
                o = 0. if strana > 0 else float(self.V.eb(s))
                p = self.T.bod(s, o + sg * 5.0, 0.)
                G.b(b, "kov").trubka([p, p + [0, 4.9, 0]], .062, 10)
                G.trubka([p + [0, 4.9, 0], p + [0, 6.6, 0]], .02, 5)
                A = [self.T.bod(s, o + sg * e, h) for e, h in ((2.0, 3.72), (4.2, 3.98), (6.6, 4.30), (7.6, 4.42))]
                plocha_ocel(A, self.smer(s), np.array([.05, .17, .15, .04]), .07)
                for e, h in ((3.0, 3.62), (6.3, 4.05)):
                    c = self.T.bod(s, o + sg * e, h)
                    G.b((214, 216, 214), "kov").kvadr(c, self.smer(s)[[0, 2]], 2.3, .09, .22, dno=True)
                    G.b((255, 248, 232), "svitidlo").kvadr(c - [0, .02, 0], self.smer(s)[[0, 2]], 2.1, .02, .16, dno=True)
                G.b((90, 94, 96), "drat")
                for e, h in ((2.4, 3.8), (6.8, 4.33)):
                    G.trubka([p + [0, 6.4, 0], self.T.bod(s, o + sg * e, h)], .008, 4)
                prekazka(np.array([p[[0, 2]] - .1, p[[0, 2]] + .1]), p[1] - .5, p[1] + 3)

    # --- Sídliště Barrandov ---
    def bila_strecha(self):
        """Bílá střecha jižního nástupiště: prohnutá žebra po 2 m, na nich plech a sklo; na severní straně jen krátký přístřešek."""
        T, st = self.T, SB                               # předloha: 15T Barrandov.jpg
        a, b = OBLOUKY[st][0][0], OBLOUKY[st][0][-1]
        K = hladce([(6.35, .05), (6.45, 1.2), (6.25, 2.2), (5.5, 2.95), (4.3, 3.22), (3.1, 3.20), (1.9, 3.02)], 4)
        S = np.linspace(a, b, 37)
        Q = np.array([T.bod(np.full(len(K), v), K[:, 0], K[:, 1] + VYSKA) for v in S])
        G.b(BILA, "kov")
        for v, q in zip(S, Q):
            plocha_ocel(q, self.smer(v), .13, .07)
        for barva, druh, i0, i1 in (((188, 200, 200), "sklo", 5, 12), ((214, 216, 212), "lamely", 14, 20), ((196, 206, 206), "plexi", 20, len(K) - 1)):
            G.b(barva, druh)
            for i in range(i0, i1):
                G.ctyrky(Q[:-1, i], Q[1:, i], Q[1:, i + 1], Q[:-1, i + 1])
        G.b(BILA, "kov")
        for i in (4, 12, 16, 20):
            G.trubka(Q[:, i], .032, 6)
        G.b((206, 208, 206), "kov").trubka(np.r_[T.bod(np.array([a - .4]), 1.9, 3.02 + VYSKA), Q[:, -1], T.bod(np.array([b + .4]), 1.9, 3.02 + VYSKA)], .12, 10)
        P = T.bod(np.arange(a, b + 1, 3.), 6.35, 0.)
        prekazka(P[:, [0, 2]], P[:, 1] - .5, P[:, 1] + 3)
        for v in np.arange(a + 6, b - 4, 11.6):
            self.lavicka(v, 5.75, -1., (176, 178, 178), 2.6)
            self.jmenovka(st, v + 3, 2.9, 2.5 + VYSKA, 1)
        s = np.linspace(1545., 1553., 5)                 # severní přístřešek
        for v in s:
            G.b(BILA, "kov").kvadr(T.bod(v, -9.4, VYSKA), self.smer(v)[[0, 2]], .09, 2.5, .09)
            plocha_ocel(T.bod(np.full(3, v), np.array([-9.6, -8., -6.4]), VYSKA + np.array([2.45, 2.6, 2.72])), self.smer(v), .10, .06)
        G.b((190, 202, 202), "plexi")
        self.pas(s, -9.6, -6.4, VYSKA + 2.52, VYSKA + 2.78)
        G.b((188, 200, 200), "sklo")
        self.pas(s, -9.4, -9.4, VYSKA + .3, VYSKA + 2.2)
        self.lavicka(1549., -8.7, 1., (176, 178, 178), 2.6)
        for v in (1530., 1549., 1568.):
            self.jmenovka(st, v, -7.6, 2.45 + VYSKA, -1)

    # --- obklad zářezů ---
    def obklad(self, jm):
        """Bílé panely se dvěma barevnými pruhy, žebry po 1 m a trubkou na koruně; u tunelu obklad obíhá nad ústím jako překlad."""
        V = self.V
        q = V.zarez(jm)
        barva, trubka, zebro = {"cervena": ((186, 34, 40), RUZOVA, (150, 34, 40)), "modra": (MODRA, (34, 84, 176), (30, 72, 150)), "zelena": ((16, 84, 74), (28, 108, 104), ZELENA)}[q["barva"]]
        n, H, y = len(q["s"]), q["H"], q["y"]
        us = q["usti"]
        kde = lambda h, o=0.: np.c_[(q["P"] - q["N"] * (V.klop(q, h) - o)[:, None])[:, 0], y + h, (q["P"] - q["N"] * (V.klop(q, h) - o)[:, None])[:, 1]]
        seg = us[:-1] | us[1:]                           # úseky nad ústím začínají až překladem
        h0 = [np.where(seg, PREKLAD, -.05), np.where(seg, PREKLAD, -.05)]
        L = np.r_[0, np.cumsum(np.hypot(*np.diff(q["P"], axis=0).T))]
        i, j = slice(0, -1), slice(1, None)

        def pruh(f0, f1, o=0.):
            """Pás obkladu mezi výškami f0 a f1 (funkce staničení, v každém úseku oba konce)."""
            A = [np.maximum(f0[k], h0[m]) for m, k in enumerate((i, j))]
            B = [np.maximum(np.minimum(f1[k], H[k]), A[m]) for m, k in enumerate((i, j))]
            ok = (B[0] - A[0] > .015) | (B[1] - A[1] > .015)
            K = []
            for m, k in enumerate((i, j)):
                w = np.zeros(n)
                w[k] = A[m]
                a = kde(w, o)[k]
                w = np.zeros(n)
                w[k] = B[m]
                K.append((a, kde(w, o)[k]))
            (a0, b0), (a1, b1) = K
            uv = np.stack([np.c_[L[i], A[0]], np.c_[L[j], A[1]], np.c_[L[j], B[1]], np.c_[L[i], B[0]]], 1)
            G.ctyrky(a0[ok], a1[ok], b1[ok], b0[ok], uv[ok])
        t = np.linspace(0, 1, 8)
        G.b(PANEL, "panel")
        for a, b in zip(t[:-1], t[1:]):
            pruh(np.where(a == 0, -.05, H * a), H * b)
        d = np.maximum(np.maximum(np.flatnonzero(us)[0] - np.arange(n), np.arange(n) - np.flatnonzero(us)[-1]), 0)
        c0 = np.minimum(1.0, .31 * H)                    # horní pruh jde podél koruny, spodní stoupá k překladu
        c1 = c0 + np.minimum(.52, .15 * H)
        k2 = 1.30 + (PREKLAD + .02 - 1.30) * np.clip(1 - d / 42., 0, 1) ** 1.25
        G.b(barva, "hladka")
        pruh(H - c1, H - c0, .014)
        z2 = np.where(H - c1 > k2 + .75, k2, H + 9)
        pruh(np.minimum(z2, H), np.minimum(z2 + .48, H), .014)
        R = kde(H) + [0, .10, 0]
        G.b(trubka, "kov").trubka(hladce(R, 3), .105, 10)
        with zblizka():
            for m in range(n):
                hd = PREKLAD if us[m] else 0.
                w = np.zeros(n)
                o = []
                for h in np.linspace(hd, max(H[m] - c0[m], hd + .1), 6):
                    w[m] = h
                    o.append(kde(w, .02)[m])
                G.b(zebro, "hladka").trubka(o, .017, 4)
                w[m] = max(H[m] - c0[m], hd)
                a = kde(w, .02)[m]
                w[m] = H[m]
                b, c = kde(w, .02)[m], kde(w, .17)[m]
                w[m] = H[m] - c0[m] * .45
                e = kde(w, .06)[m]
                G.b(zebro if q["barva"] == "zelena" else barva, "kov")
                G.ctyr(a, e, c + [0, .02, 0], b)
                k = min(m, n - 2)
                T_ = (R[k + 1] - R[k]) / np.linalg.norm(R[k + 1] - R[k])
                G.trubka([R[m] - T_ * .04, R[m] + T_ * .04], .120, 10)
        P = q["P"] - q["N"] * V.klop(q, 1.)[:, None]
        for a, b, je in useky(~us):
            if je and b - a > 1:
                prekazka(P[a:b], y[a:b] - 1, y[a:b] + np.minimum(H[a:b], 3.))
        for m in (0, n - 1):                             # čelo skořepiny u zastávky
            h = np.linspace(0, H[m], 8)
            w, o = np.zeros(n), []
            for v in h:
                w[m] = v
                o.append((kde(w)[m], kde(w, -.24 - .35 * (1 - v / H[m]))[m]))
            G.b(PANEL, "panel").ctyrky(np.array([a for a, _ in o[:-1]]), np.array([a for a, _ in o[1:]]), np.array([b for _, b in o[1:]]), np.array([b for _, b in o[:-1]]))
            G.b(barva, "kov").trubka([a for a, _ in o], .03, 6)
        # překlad nad ústím: hrana a podhled až k tunelu
        a, b = np.flatnonzero(us)[[0, -1]]
        C = kde(np.full(n, PREKLAD))[max(0, a - 1):b + 2]
        G.b(barva, "hladka").ctyrky(C[:-1] - [0, .12, 0], C[1:] - [0, .12, 0], C[1:] + [0, .16, 0], C[:-1] + [0, .16, 0])
        g = shapely.Polygon(np.r_[C[:, [0, 2]], V.xz([(q["portal"] + q["smer"] * .3, float(V.eb(q["portal"])) / 2 + v) for v in ((-6.3, 6.3) if ((C[-1, [0, 2]] - V.xz([(q["portal"], float(V.eb(q["portal"])) / 2 - 6.3)])[0]) ** 2).sum() < ((C[-1, [0, 2]] - V.xz([(q["portal"], float(V.eb(q["portal"])) / 2 + 6.3)])[0]) ** 2).sum() else (6.3, -6.3))])]).buffer(0)
        G.b((104, 101, 95), "beton").deska(shapely.segmentize(g, 3.), lambda x, z: self.y(x, z, PREKLAD - .10))

    # --- leštěná žula a zábradlí na koruně ---
    def zabradli_zula(self, P, y, barva=CERVENA, h=1.05):
        """Ploché sloupky po 1 m, nahoře ocelová trubka, pod ní tři tenké pruty."""
        l = LineString(P)
        if l.length < .8:
            return
        k = max(1, int(round(l.length)))
        Q = shapely.get_coordinates(shapely.line_interpolate_point(l, np.linspace(0, l.length, k + 1)))
        L = np.r_[0, np.cumsum(np.hypot(*np.diff(np.asarray(P, float), axis=0).T))]
        Y = np.interp(np.linspace(0, l.length, k + 1), L, y)
        with zblizka():
            for m in range(k + 1):
                d = Q[min(m + 1, k)] - Q[max(m - 1, 0)]
                d /= max(np.hypot(*d), 1e-9)
                G.b(barva, "kov").kvadr([Q[m, 0], Y[m] - .02, Q[m, 1]], d, .016, h - .03, .10)
            G.b(NEREZ, "kov").trubka(np.c_[Q[:, 0], Y + h, Q[:, 1]], .028, 8)
            for v in (.28, .52, .76):
                G.trubka(np.c_[Q[:, 0], Y + v, Q[:, 1]], .009, 5)
        prekazka(Q, Y - .3, Y + h)

    def dole(self, kod, s, x, z):
        V = self.V
        if kod == "nast":
            return V.kolej(s) + VYSKA - .02
        if kod == "zahon":
            return np.interp(s, *np.array(St.ZAHONY["CH západ"]["y"]).T) - .1
        if kod == "schody":                              # podle sklonu schodů u zdi
            r = V.schody("CH východ" if np.mean(s) > 2358 else "CH západ")
            c = np.array([q.mean(0) for q, _ in r["stupne"]] + [shapely.get_coordinates(g.centroid)[0] for g, _ in r["podesty"]])
            Y = np.array([v for _, v in r["stupne"]] + [v for _, v in r["podesty"]])
            i = np.hypot(c[:, None, 0] - x, c[:, None, 1] - z).argmin(0)
            return Y[i] - .5
        return V.rampa_y(s) - .05

    def zulove_zdi(self):
        """Obklad opěrných zdí z leštěných žulových desek s krycí deskou a zábradlím."""
        V = self.V
        for w in St.ZULA:
            l = LineString(V.xz(w["cara"]))
            C = shapely.get_coordinates(shapely.segmentize(l, 1.5))
            s = V.st(*C.T)
            if "do" in w:
                m = s <= w["do"]
                C, s = C[m], s[m]
            d = np.gradient(C, axis=0)
            d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)
            N = np.c_[-d[:, 1], d[:, 0]]                 # od trati ven
            o = V.T.bod(s, 0.)[:, [0, 2]]
            N *= np.sign(((C - o) * N).sum(1).mean())
            y0 = self.dole(w["dole"], s, *C.T)
            y1 = V.u_lavky(1 if np.mean(w["cara"], 0)[1] > 0 else -1)[1](*C.T) if w["nahore"] == "lavka" else np.maximum(np.max([V.vyska(*(C + N * k).T) for k in (1.8, 2.6)], 0) + .12, y0 + .3)
            self.zula_zed(C, N, y0, np.interp(np.arange(len(y1)), *_hladce1(y1)), w["zabradli"])

    def zula_zed(self, C, N, y0, y1, zabradli, deska=.34):
        A = lambda o, y: np.c_[C[:, 0] + N[:, 0] * o, y, C[:, 1] + N[:, 1] * o]
        L = np.r_[0, np.cumsum(np.hypot(*np.diff(C, axis=0).T))]
        G.b(ZULA, "zula")
        a, b = A(-.05, y0), A(-.05, y1)
        G.ctyrky(a[:-1], a[1:], b[1:], b[:-1], np.stack([np.c_[L[:-1], y0[:-1]], np.c_[L[1:], y0[1:]], np.c_[L[1:], y1[1:]], np.c_[L[:-1], y1[:-1]]], 1))
        G.b((92, 92, 94), "zula")                        # krycí deska
        for (o0, h0), (o1, h1) in (((-.09, 0.), (-.09, .07)), ((-.09, .07), (deska, .07)), ((deska, .07), (deska, -.05))):
            a, b = A(o0, y1 + h0), A(o1, y1 + h1)
            G.ctyrky(a[:-1], a[1:], b[1:], b[:-1])
        prekazka(C, y0 - .2, y1)
        if zabradli:
            self.zabradli_zula(C + N * .12, y1 + .07)

    # --- rampa a schody ---
    def rampa(self):
        """Zídka mezi rampou a zářezem, vysoká žulová zeď, madlo; povrch rampy je v síti povrchu."""
        V, R = self.V, St.RAMPA
        s = np.arange(R["od"] + .6, 2497.5, 2.)          # nízká zídka 1 m nad rampou, oboustranně žulová
        y = V.rampa_y(s)
        for e, o in ((4.50, -1), (4.02, 1)):
            C = V.xz(np.c_[s, np.full(len(s), e)])
            a, b = np.c_[C[:, 0], y - .5, C[:, 1]], np.c_[C[:, 0], y + 1., C[:, 1]]
            G.b(ZULA, "zula").ctyrky(a[:-1], a[1:], b[1:], b[:-1], np.stack([np.c_[s[:-1], y[:-1] - .5], np.c_[s[1:], y[1:] - .5], np.c_[s[1:], y[1:] + 1.], np.c_[s[:-1], y[:-1] + 1.]], 1))
        G.b((120, 120, 120), "zula")
        a, b = (np.c_[(c := V.xz(np.c_[s, np.full(len(s), e)]))[:, 0], y + 1.02, c[:, 1]] for e in (3.96, 4.56))
        G.ctyrky(a[:-1], a[1:], b[1:], b[:-1])
        C = V.xz(np.c_[s, np.full(len(s), 4.5)])
        prekazka(C, y - .5, y + 1.05)
        with zblizka():
            C = V.xz(np.c_[s, np.full(len(s), 4.62)])
            G.b(NEREZ, "kov").trubka(np.c_[C[:, 0], y + .86, C[:, 1]], .024, 8)
            for k in range(0, len(s), 1):
                p = V.xz([(s[k], 4.5)])[0]
                G.trubka([[p[0], y[k] + .80, p[1]], [C[k, 0], y[k] + .84, C[k, 1]]], .010, 5)
        s = np.arange(2497.5, R["do"] - .5, 1.5)         # nad záhonem už jen zábradlí na nízké obrubě
        C = V.xz(np.c_[s, np.interp(s, [2497.5, 2503., 2519.], [4.45, 4.75, 5.0])])
        self.zabradli_zula(C, V.rampa_y(s) + .10)
        plochy = [p for k, _, p in vystup("plochy.pkl") if k == "stavba"]
        g = [p for p in plochy if p.contains(shapely.Point(V.xz([(2450., 6.75)])[0]))]
        e = 6.32
        if g:                                            # líc vysoké zdi přesně podle technické mapy
            c = shapely.get_coordinates(shapely.segmentize(g[0].exterior, 1.))
            se = np.array([V.T.stan(v)[:2] for v in c])
            m = np.abs(se[:, 0] - 2450) < 30
            e = float(np.percentile(se[m, 1], 12))
        s = np.arange(2414.6, 2517.6, 2.)
        C = V.xz(np.c_[s, np.full(len(s), e)])
        o = V.T.bod(s, 0.)[:, [0, 2]]
        N = (C - o) / np.linalg.norm(C - o, axis=1, keepdims=True)
        y0 = V.rampa_y(s) - .1
        y1 = np.maximum(V.vyska(*(C + N * 3.).T) + .12, y0 + .35)
        self.zula_zed(C, N, y0, np.interp(np.arange(len(y1)), *_hladce1(y1)), True, deska=.75)

    def schody(self):
        """Schodiště mezi zdmi: žulové stupně se světlou hranou, madla po obou stranách."""
        n = 0
        for jm, d in St.SCHODY.items():
            r = self.V.schody(jm)
            v = r["vyska_stupne"]
            Q = np.array([q for q, _ in r["stupne"]])
            Y = np.array([y for _, y in r["stupne"]])
            n += len(Y)
            bod = lambda p, y: np.c_[p[:, 0], y, p[:, 1]]
            a, b, c, e = (Q[:, k] for k in range(4))     # dolní levý, horní levý, horní pravý, dolní pravý
            with zblizka():
                G.b((74, 74, 78), "zula")
                G.ctyrky(bod(a, Y - v - .03), bod(e, Y - v - .03), bod(e, Y), bod(a, Y))
                G.ctyrky(bod(a, Y), bod(e, Y), bod(c, Y), bod(b, Y))
                G.b((168, 166, 160), "hladka")
                t = .045 / np.maximum(np.linalg.norm(b - a, axis=1), .1)[:, None]
                G.ctyrky(bod(a, Y + .004), bod(e, Y + .004), bod(e + (c - e) * t, Y + .004), bod(a + (b - a) * t, Y + .004))
                G.b((86, 86, 90), "zula")
                for g, y in r["podesty"]:
                    G.deska(g, y)
            G.b((74, 74, 78), "zula")                    # z dálky jen šikmá plocha
            for q, y in zip(Q, Y):
                g = shapely.Polygon(q)
                if g.area > .01:
                    ab, m = (q[1] + q[2]) / 2 - (q[0] + q[3]) / 2, (q[0] + q[3]) / 2
                    l2 = float(ab @ ab)
                    pochozi(g, lambda x, z, m=m, ab=ab, l2=l2, y=y: y - v / 2 + ((x - m[0]) * ab[0] + (z - m[1]) * ab[1]) / l2 * v)
            for g, y in r["podesty"]:
                pochozi(g, lambda x, z, y=y: np.full(len(x), y))
            for w in d["useky"]:                         # boky: tam, kde není terén, stojí zídka
                for k, sm in (("leva", 1), ("prava", -1)):
                    self.bok(jm, w, k, r)
        print("zastávkových schodišť", len(St.SCHODY), "stupňů", n)

    def bok(self, jm, w, k, r):
        """Boční zeď a madlo jednoho běhu: koruna 1 m nad stupni, nebo terén za zdí, když je výš."""
        V = self.V
        l, dr = LineString(V.xz(w[k])), LineString(V.xz(w["prava" if k == "leva" else "leva"]))
        C = shapely.get_coordinates(shapely.segmentize(l, .8))
        c = np.array([q.mean(0) for q, _ in r["stupne"]] + [shapely.get_coordinates(g.centroid)[0] for g, _ in r["podesty"]])
        Y = np.array([v for _, v in r["stupne"]] + [v for _, v in r["podesty"]])
        M = shapely.get_coordinates(shapely.line_interpolate_point(dr, shapely.line_locate_point(l, shapely.points(C), normalized=True), normalized=True))
        m = (C + M) / 2
        i = np.hypot(c[:, None, 0] - m[:, 0], c[:, None, 1] - m[:, 1]).argmin(0)
        y = np.interp(np.arange(len(C)), *_hladce1(Y[i]))
        d = np.gradient(C, axis=0)
        d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)
        N = (C - M) / np.maximum(np.linalg.norm(C - M, axis=1, keepdims=True), 1e-9)      # ven od schodů
        ven = V.vyska(*(C + N * 1.8).T) + .12
        kb = jm.startswith("KB")
        volno = ven < y + .5                             # za bokem je volný prostor: zídka s madlem
        for a, b, je in useky(volno):
            if b - a < 2:
                continue
            q = slice(a, b)
            if je:
                y0, y1 = y[q] - 1.2, y[q] + (.30 if kb else .12)
                self.zula_zed(C[q], N[q], np.minimum(y0, ven[q] - .3), y1, False, deska=.20)
                a0, b0 = (np.c_[C[q][:, 0] + N[q][:, 0] * .20, v, C[q][:, 1] + N[q][:, 1] * .20] for v in (np.minimum(y0, ven[q] - .3), y1))
                G.b(ZULA, "zula").ctyrky(a0[:-1], a0[1:], b0[1:], b0[:-1])
                self.zabradli_zula(C[q] + N[q] * .06, y1 + .05, MODRA if kb else CERVENA)
            elif kb:
                self.zula_zed(C[q], N[q], y[q] - .6, np.maximum(ven[q], y[q] + .5), True) if False else self.zula_kb(C[q], N[q], y[q] - .6, np.maximum(ven[q], y[q] + .5))
        with zblizka():
            p = C - N * .09
            G.b(NEREZ, "kov").trubka(np.c_[p[:, 0], y + .98, p[:, 1]], .022, 8)
        prekazka(C, y - 1.2, y + 1.1)

    def zula_kb(self, C, N, y0, y1):
        self.zula_zed(C, N, y0, y1, False)
        self.zabradli_zula(C + N * .12, y1 + .07, MODRA)

    # --- vstup na lávku od Tilleho náměstí ---
    def vstup_lavky(self):
        """Dva pruhované sloupy s koulí, nad nimi oblouková střecha z průsvitných desek; po stranách kryty schodů na stožárech s lany."""
        T, V = self.T, self.V
        zem = lambda s, e: float(V.vyska(*V.xz([(s, e)])[0])) + .12

        def klenba(s0, s1, e0, e1, h, vz, n=9, ne=6):
            """Valená střecha: oblouk přes s, podélně podél e; h = výška paty, vz = vzepětí."""
            u = np.linspace(0, 1, n)
            E = np.linspace(e0, e1, ne)
            Q = np.array([T.bod(s0 + (s1 - s0) * u, np.full(n, e), 0.) * [1, 0, 1] + np.c_[u * 0, h + vz * np.sin(np.pi * u) ** .9, u * 0] for e in E])
            G.b((206, 190, 188), "plexi")
            for i in range(n - 1):
                G.ctyrky(Q[:-1, i], Q[1:, i], Q[1:, i + 1], Q[:-1, i + 1])
            G.b(CERVENA, "kov")
            t = T.bod(s0, e1) - T.bod(s0, e0)
            t /= np.linalg.norm(t)
            for k, q in enumerate(Q):
                plocha_ocel(q - [0, .05, 0], t, .22 if k in (0, ne - 1) else .11, .06)
            for i in range(n):
                G.trubka(Q[:, i] - [0, .03, 0], .03 if 0 < i < n - 1 else .06, 6)
            return Q
        y = zem(2357.7, 12.)
        for s in (2354.9, 2360.7):                       # pruhované sloupy
            p = T.bod(s, 10.75) * [1, 0, 1]
            for k in range(12):
                G.b((236, 236, 232) if k % 2 else (26, 26, 28), "omitka").trubka([p + [0, y + k * .31, 0], p + [0, y + (k + 1) * .31, 0]], .34, 18)
            G.b(CERVENA, "kov").trubka([p + [0, y + 3.72, 0], p + [0, y + 4.3, 0]], .345, 18)
            t = np.linspace(-.5, .5, 9) * np.pi
            G.trubka(np.c_[np.zeros(9), np.sin(t) * .42, np.zeros(9)] + p + [0, y + 4.66, 0], np.maximum(np.cos(t) * .42, .01), 16)
            prekazka(np.array([p[[0, 2]] - .3, p[[0, 2]] + .3]), y - 1, y + 4)
            for d in (-1.9, 1.9):                        # šikmé vzpěry střechy
                plocha_ocel([p + [0, y + 4.8, 0], T.bod(s, 10.75 + d) * [1, 0, 1] + [0, y + 6.3, 0]], self.smer(s), .20, .08)
        klenba(2353.6, 2362., 8.4, 14.6, y + 5.9, 2.3, n=13, ne=8)
        G.b((70, 74, 76), "drat")
        for s0, n in ((2338.2, 3), (2361.7, 3)):          # kryty nad schody: tři klenby, stožár s lany uprostřed každé
            for k in range(n):
                a, b = s0 + k * 5.35, s0 + (k + 1) * 5.35
                e1 = 11.1 if not (a < 2354 < b + 1) else 9.6
                klenba(a, b, 4.7, e1, y + 2.65, 1.05)
                m, e = (a + b) / 2, 7.62
                p = T.bod(m, e) * [1, 0, 1]
                yz = zem(m, 8.9) if e > 7.3 else y
                G.b(CERVENA, "kov").trubka([p + [0, min(yz, y) - .3, 0], p + [0, y + 3.6, 0], p + [0, y + 6.1, 0]], .11, 10)
                G.trubka([p + [0, y + 6.1, 0], p + [0, y + 6.7, 0]], .035, 6)
                plocha_ocel([T.bod(m, 4.9) * [1, 0, 1] + [0, y + 3.35, 0], p + [0, y + 3.2, 0], T.bod(m, e1 - .2) * [1, 0, 1] + [0, y + 3.35, 0]], self.smer(m), np.array([.12, .34, .12]), .10)
                G.b((70, 74, 76), "drat")
                for c, f in ((a, 5.), (b, 5.), (a, e1 - .3), (b, e1 - .3)):
                    G.trubka([p + [0, y + 6., 0], T.bod(c, f) * [1, 0, 1] + [0, y + 2.7, 0]], .010, 4)
                prekazka(np.array([p[[0, 2]] - .12, p[[0, 2]] + .12]), y - 1, y + 3)

    # --- K Barrandovu: plachty na příhradových stožárech a lávka na dvou obloucích ---
    def stozar(self, pata, vrch, r=.50):
        """Příhradový stožár ze tří trubek, nahoře se sbíhají."""
        a, b = np.asarray(pata, float), np.asarray(vrch, float)
        d = (b - a) / np.linalg.norm(b - a)
        u = np.cross(d, [0, 0, 1.] if abs(d[2]) < .9 else [1., 0, 0])
        u /= np.linalg.norm(u)
        v = np.cross(d, u)
        n = max(4, int(np.linalg.norm(b - a) / 1.05))
        t = np.linspace(0, 1, n + 1)
        R = r * (1 - t) + .07 * t
        N = [a + (b - a) * t[:, None] + (u * np.cos(w) + v * np.sin(w)) * R[:, None] for w in (0, 2.0944, 4.1888)]
        G.b(MODRA, "kov")
        for q in N:
            G.trubka(q[[0, n // 2, n]], .055, 7)
        with zblizka():
            for i in range(1, n):
                for k in range(3):
                    G.trubka([N[k][i], N[(k + 1) % 3][i]], .024, 5)
                    if i % 2:
                        G.trubka([N[k][i], N[(k + 1) % 3][i + 1]], .018, 4)

    def plachta(self, strana):
        """Napnutá membrána: okraje prověšené mezi stožáry, dva trubkové oblouky u lávky a čtyři vytažené kužely; výška z Laplaceovy rovnice."""
        from scipy.spatial import Delaunay
        V, sc = self.V, 2819.5
        # (s − střed, e, výška nad horním terénem) – polovina obrysu, druhá je zrcadlová
        if strana < 0:
            vnit, vnej = [(22.7, -9., 2.9), (15.5, -8.4, 3.5), (11.5, -10., 3.8), (4.5, -12.7, 4.0)], [(8., -20.6, 4.2), (15.5, -16.9, 3.7), (19., -12.4, 3.3)]
            oblouk, velky, vrcholy = (-10.5, 5.9), (-24.2, 8.2), [(15.8, -10.9, 5.7), (9.9, -15.1, 6.9)]
        else:
            vnit, vnej = [(22.7, 6.5, 2.9), (15.5, 6.1, 3.5), (11.6, 8.3, 3.8), (4.5, 11.7, 4.0)], [(8., 18.6, 4.2), (15.5, 14.7, 3.7), (19., 10.3, 3.3)]
            oblouk, velky, vrcholy = (9.6, 5.9), (22.4, 8.2), [(16.1, 9.1, 5.7), (9.9, 13.6, 6.9)]
        y0 = float(np.median(V.vyska(*V.xz([(sc + d, e) for d in (-9, 0, 9) for e in ((-20., -18.) if strana < 0 else (16., 18.))]).T))) + .1

        def usek(a, b, n, pr, ven=None):
            """Okraj mezi dvěma stožáry: prověšení dovnitř plachty (pr) nebo oblouk trubky."""
            a, b = np.array(a, float), np.array(b, float)
            t = np.linspace(0, 1, n, endpoint=False)[:, None]
            q = a + (b - a) * t
            if ven is None:
                d = b[:2] - a[:2]
                m = np.array([-d[1], d[0]]) / np.hypot(*d)
                m *= np.sign(((np.array([0., -15. if strana < 0 else 13.]) - (a[:2] + b[:2]) / 2) * m).sum())
                q[:, :2] += m * (pr * np.hypot(*d) * 4 * t * (1 - t))
                q[:, 2] -= (.16 * np.hypot(*d) * t * (1 - t))[:, 0]
            else:
                w = np.sin(np.pi * t[:, 0])
                q[:, 1] = q[:, 1] + (ven[0] - (a[1] + b[1]) / 2) * w
                q[:, 2] = q[:, 2] + (ven[1] - (a[2] + b[2]) / 2) * w ** .8
            return q
        zr = lambda p: (-p[0], *p[1:])
        L = [zr(p) for p in vnit] + vnit[::-1] + vnej[::-1] + [zr(p) for p in vnej]
        Q, tr = [], []
        for i, (a, b) in enumerate(zip(L, L[1:] + L[:1])):
            n = max(5, int(np.hypot(b[0] - a[0], b[1] - a[1]) / .7))
            o = oblouk if i == 3 else velky if i == 10 else None
            q = usek(a, b, n, .115, o)
            if o:
                tr.append(np.r_[q, [b]])
            Q.append(q)
        Q = np.concatenate(Q)
        g = shapely.Polygon(Q[:, :2])
        x0, z0, x1, z1 = g.bounds
        m = np.stack(np.meshgrid(np.arange(x0, x1, .75), np.arange(z0, z1, .65)), -1)
        m[::2, :, 0] += .37
        m = m.reshape(-1, 2)
        m = m[shapely.contains_xy(g.buffer(-.34), *m.T)]
        vr = np.array([q for p in vrcholy for q in (p, zr(p))])
        m = m[np.hypot(*(m[:, None] - vr[None, :, :2]).transpose(2, 0, 1)).min(1) > .55]
        kr = np.array([[p[0] + .34 * np.cos(w), p[1] + .34 * np.sin(w), p[2]] for p in vr for w in np.arange(0, 6.2, .7854)])      # kroužek na špičce kužele
        P = np.r_[Q, kr, np.c_[m, np.full(len(m), 5.)]]
        k = len(Q) + len(kr)
        D = Delaunay(P[:, :2]).simplices
        c = P[D][:, :, :2].mean(1)
        D = D[shapely.contains_xy(g, *c.T) & (np.hypot(*(c[:, None] - vr[None, :, :2]).transpose(2, 0, 1)).min(1) > .30)]
        from scipy.sparse import coo_matrix, diags
        from scipy.sparse.linalg import spsolve
        e = np.unique(np.sort(np.r_[D[:, [0, 1]], D[:, [1, 2]], D[:, [2, 0]]], 1), axis=0)
        A = coo_matrix((np.ones(2 * len(e)), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), shape=(len(P),) * 2).tocsr()
        M = diags(np.asarray(A.sum(1)).ravel()) - A
        P[k:, 2] = spsolve(M[k:, k:].tocsc(), -M[k:, :k] @ P[:k, 2])
        S = V.xz(np.c_[sc + P[:, 0], P[:, 1]])
        X = np.c_[S[:, 0], y0 + P[:, 2], S[:, 1]]
        n = np.cross(X[D[:, 1]] - X[D[:, 0]], X[D[:, 2]] - X[D[:, 0]])
        D[n[:, 1] < 0] = D[n[:, 1] < 0][:, ::-1]
        n[n[:, 1] < 0] *= -1
        N = np.zeros_like(X)
        for j in range(3):
            np.add.at(N, D[:, j], n)
        N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
        uv = np.c_[P[:, 0], P[:, 1]]
        G.b((232, 231, 222), "plachta").pridej(X, uv, N, D)
        G.b((176, 170, 152), "plachta").pridej(X - [0, .02, 0], uv, -N, D[:, ::-1])
        bod = lambda q: (lambda w: np.array([w[0], y0 + q[2], w[1]]))(V.xz([(sc + q[0], q[1])])[0])
        G.b((226, 228, 226), "kov")
        for q in tr:                                     # trubkové oblouky
            G.trubka([bod(v) for v in q], .15, 10)
        G.b((206, 208, 206), "kov").trubka(X[np.r_[np.arange(len(Q)), 0]], .03, 5)
        c0 = np.array([0., -15. if strana < 0 else 13.])
        T_ = []
        for i, p in enumerate(L):                        # stožáry se vyklánějí od plachty ven
            d = np.array(p[:2]) - c0
            if 4 <= i % 14 <= 4 or abs(p[0]) < 5:        # u lávky míří k ose koleje
                d = np.array([np.sign(p[0]) * .25, np.sign(-c0[1])])
            d = d / np.hypot(*d)
            h = 11.2 if abs(p[0]) == 8. else 7.4 if abs(p[0]) > 22 else 8.6
            a, b = np.array(p[:2]) + d * .35, np.array(p[:2]) + d * (2.9 if abs(p[0]) == 8. else 2.1)
            w = V.xz([(sc + a[0], a[1])])[0]
            y = float(self.zem(w[0], w[1]))
            t = bod((b[0], b[1], h))
            self.stozar([w[0], y - .2, w[1]], t, .52)
            prekazka(np.array([w - .4, w + .4]), y - 1, y + 3)
            G.b((74, 78, 84), "drat").trubka([t, bod(p)], .014, 4)
            T_.append(t)
        G.b((74, 78, 84), "drat")
        for a, b in zip(T_, T_[1:] + T_[:1]):            # obvodová lana mezi hlavami a závěsy kuželů
            G.trubka(np.array([a + (b - a) * u - [0, .5 * 4 * u * (1 - u), 0] for u in np.linspace(0, 1, 7)]), .013, 4)
        for q in vr:
            p = bod(q)
            for i in np.argsort([np.hypot(*(t - p)[[0, 2]]) for t in T_])[:3]:
                G.trubka([T_[i], p + [0, .05, 0]], .012, 4)
            G.b((60, 62, 66), "kov").trubka([p - [0, .03, 0], p + [0, .06, 0]], .36, 12)
            G.b((74, 78, 84), "drat")

    def zem(self, x, z):
        from stavby_zaklad import zem
        return zem(np.array([x]), np.array([z]))[0]

    def lavka_kb(self):
        """Lávka u zastávky K Barrandovu visí na dvou bílých trubkových obloucích, nakloněných k sobě a spojených příčkami."""
        from stavby_mosty import MOSTOVKA
        M = [q for q in MOSTOVKA if q[0] == 1000172]
        if not M:
            return
        V, sc, e0, l = self.V, 2819.45, -1.45, 10.6
        p = V.xz([(sc, e0)])[0]
        y = max(float(np.max(f(p[0], p[1]))) for _, _, f in M)
        t = np.linspace(-1, 1, 33)
        R = []
        for sm in (-1, 1):
            q = V.xz(np.c_[sc + sm * (1.55 + 1.95 * np.abs(t) ** 2.2), e0 + l * t])
            R.append(np.c_[q[:, 0], y - .9 + 7.3 * (1 - t ** 2) ** .92, q[:, 1]])
            G.b((232, 234, 232), "kov").trubka(R[-1], .19, 12)
            prekazka(np.array([q[0] - .2, q[0] + .2]), y - 6, y + 2)
            prekazka(np.array([q[-1] - .2, q[-1] + .2]), y - 6, y + 2)
        k = [i for i in range(33) if R[0][i, 1] > y + 2.9]
        k = k[::3]
        for i in k:
            G.trubka([R[0][i], R[1][i]], .075, 8)
        with zblizka():
            for a, b in zip(k[:-1], k[1:]):
                G.trubka([R[0][a], R[1][b]], .04, 6)
                G.trubka([R[1][a], R[0][b]], .04, 6)
        G.b((198, 202, 204), "drat")
        for sm, r in zip((-1, 1), R):
            for i in range(4, 30, 2):
                if r[i, 1] > y + .9:
                    q = V.xz([(sc + sm * (1.72 + .9 * abs(t[i]) ** 2), e0 + l * t[i])])[0]
                    G.trubka([r[i], [q[0], y + .05, q[1]]], .014, 5)

    def vse(self):
        for st in ROZSAH:
            for strana in (1, -1):
                self.nastupiste(st, strana)
            self.mezikolejni(st)
        for st in OBLOUKY:
            self.oblouky(st)
            self.nosniky(st)
        import stanice_zebra
        stanice_zebra.postav(self)
        for st in LISTY:
            self.list_strecha(st)
            self.lampy(st)
        self.bila_strecha()
        for jm in St.ZAREZY:
            self.obklad(jm)
        self.zulove_zdi()
        self.rampa()
        self.schody()
        self.vstup_lavky()
        for strana in (1, -1):
            self.plachta(strana)
        self.lavka_kb()


def _hladce1(y):
    """Uzly pro vyhlazení řady hodnot klouzavým průměrem."""
    y = np.asarray(y, float)
    k = np.pad(y, 2, mode="edge")
    return np.arange(len(y)), np.convolve(k, np.array([1, 2, 3, 2, 1]) / 9, "valid")
