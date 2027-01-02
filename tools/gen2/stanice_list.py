"""Listové přístřešky zavěšené na stožáru (Poliklinika Barrandov, Geologická), odjezdové tabule a vitríny. Geologická podle fotky z kabiny (Panoramax, 3. 3. 2026)."""
import numpy as np

import stanice_tvary as St
from stanice_barvy import TMZEL, ZELENA, ZLUTA, ZULA, plocha_ocel
from stanice_tvary import GE, PO, VYSKA
from stavby_zaklad import G, prekazka

# listové střechy: střed s, stožár (s, e), poloviční délky přední hrany a nosníku, e přední hrany, nosníku a vrcholu oblouku na každé straně
LISTY = {PO: dict(s=St.OBLOUK[PO][0], st=(2055.3, -1.25), pred=13.4, nos=St.OBLOUK[PO][1], strany={1: (1.95, *St.OBLOUK[PO][2][1]), -1: (-5.6, *St.OBLOUK[PO][2][-1])}, sklo=(60, 132, 168), ocel=ZELENA, celo=TMZEL),
         GE: dict(s=St.OBLOUK[GE][0], st=(3256.4, -1.55), pred=14., nos=St.OBLOUK[GE][1], strany={1: (1.95, *St.OBLOUK[GE][2][1]), -1: (-5.65, *St.OBLOUK[GE][2][-1])}, sklo=(126, 146, 160), ocel=ZLUTA, celo=ZLUTA)}
ODJEZDY = []                                             # odjezdové tabule s hodinami: kreslí je src/odjezdy.js podle jízdního řádu


class ListoveStrechy:
    """Část třídy Stanice (stanice_foto.py): používá self.T (trať), self.V (tvary zastávek), self.smer, self.y, self.lavicka a self.jmenovka."""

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
