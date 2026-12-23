"""Rozestupy tramvají: které koleje jsou fyzicky tytéž, kde se sbíhají a kříží a jak vůz zabrzdí před vozem.

Linky z Barrandova (C, D) jezdí po stejné koleji jako linky ze Slivence (A, B), odstavné koleje smyček se stýkají
u výhybek. Přepis `src/rozestupy.js`; na Unrealu nezávisí, jde zkoušet v obyčejném Pythonu.
"""
import math
from collections import defaultdict

STANI, PREDEM, ODSTAV = 21, 38, 33.6                 # stání v zastávce a přistavení před odjezdem [s], rozteč odstavených vozů [m]
SMYCKY = (('B', 'A', ('LS', 'LS2', 'LS3')), ('D', 'C', ('LB', 'LB2', 'LB3')))      # příjezd, odjezd, odstavné koleje
BLIZKO, NEJVIC = 2.75, 16.9                          # osy blíž než tolik se nevejdou vedle sebe [m]; nejvyšší rychlost [m/s]
MEZERA, PROVOZNI, NOUZOVE, ROZJEZD = 2.0, 1.1, 2.8, 1.0      # odstup stojících vozů [m], brzdění a rozjezd [m/s²]


def delka(v):
    """Délka vozu: dvojče T3 nebo 15T [m]."""
    return 28.7 if v.stara else 30.84


class Zpozdeni:
    """Zpoždění spoje: kolik sekund, jakou částí rychlosti jede, a o kolik metrů dřív v zastávkách zastavil."""
    __slots__ = ('d', 'r', 'drive', 'brzdi')

    def __init__(self, d=0.0):
        self.d, self.r, self.drive, self.brzdi = d, 1.0, {}, False


class Zona:
    """Úsek koleje a0–a1, kde by se vůz dotkl vozu na koleji `b` mezi b0 a b1."""
    __slots__ = ('b', 'a0', 'a1', 'b0', 'b1', 'smer')

    def __init__(self, b, a0, a1, b0, b1, smer):
        self.b, self.a0, self.a1, self.b0, self.b1, self.smer = b, a0, a1, b0, b1, smer


class Rozestupy:
    def __init__(self, tram):
        self.T = tram
        P = tram.P
        st = tram.bod('C', 200)
        self.posun_c = self._nejbliz(P['A'], st[0], st[2]) - 200      # staničení začátku linek z Barrandova na koleji A
        self.koleje = [k for k in P if k not in 'CD' and not k.startswith('V')]
        self.body = {k: [tram.bod(k, s)[:3] for s in range(int(P[k].L) + 1)] for k in self.koleje}
        self.zony = {k: [] for k in self.koleje}
        for a in self.koleje:
            for b in self.koleje:
                if a != b and not self._navazuje(a, b): self.zony[a] += self._stret(a, b)
        self.cista = {k: self._cisty(k) for _, _, kol in SMYCKY for k in kol if k in P}

    @staticmethod
    def _nejbliz(p, x, z):
        i = min(range(len(p.x)), key=lambda i: (p.x[i] - x) ** 2 + (p.z[i] - z) ** 2)
        j = min(i + 1, len(p.x) - 1)
        l = max(.01, p.s[j] - p.s[i])
        return p.s[i] + ((x - p.x[i]) * (p.x[j] - p.x[i]) + (z - p.z[i]) * (p.z[j] - p.z[i])) / l

    @staticmethod
    def _navazuje(a, b):
        z, na, kol = SMYCKY[0]
        return a in kol and b in (z, na) or b in kol and a in (z, na)

    def _smer(self, k, s):
        a, b = self.T.bod(k, min(self.T.P[k].L, s + 1)), self.T.bod(k, max(0, s - 1))
        l = math.hypot(a[0] - b[0], a[2] - b[2]) or 1
        return (a[0] - b[0]) / l, (a[2] - b[2]) / l

    def _stret(self, a, b):
        A, B, G, Z, z = self.body[a], self.body[b], defaultdict(list), [], None
        for j, q in enumerate(B): G[int(q[0] // 4), int(q[2] // 4)].append(j)
        for i, (x, y, w) in enumerate(A):
            bd, bj, u, v = BLIZKO, -1, int(x // 4), int(w // 4)
            for du in (-1, 0, 1):
                for dv in (-1, 0, 1):
                    for j in G.get((u + du, v + dv), ()):
                        d = math.hypot(B[j][0] - x, B[j][2] - w)
                        if d < bd and abs(B[j][1] - y) < 3: bd, bj = d, j
            if bj < 0:
                if z and i - z[1] > 3: z = None
            elif z and abs(bj - z[4]) < 12:
                z[1], z[2], z[3], z[4] = i, min(z[2], bj), max(z[3], bj), bj
            else:
                z = [i, i, bj, bj, bj]
                Z.append(z)
        o = []
        for a0, a1, b0, b1, _ in Z:
            u, v = self._smer(a, (a0 + a1) / 2), self._smer(b, (b0 + b1) / 2)
            o.append(Zona(b, a0, a1, b0, b1, u[0] * v[0] + u[1] * v[1] > .9 and a1 - a0 > 8))
        return o

    def _cisty(self, k):
        """Kus odstavné koleje, na kterém stojící vůz nikomu nepřekáží."""
        L = self.T.P[k].L
        od, do = 1.0, L - 1.0
        for z in self.zony[k]:
            if z.a0 < 60 and z.a1 < L / 2: od = max(od, z.a1 + 1.5)
            if z.a1 > L - 95 and z.a0 > L / 2: do = min(do, z.a0 - 2.5)
        return od, do

    def useky(self, v):
        """Na kterých kolejích leží skříň vozu: [(kolej, konec, začátek, je na ní čelo)]."""
        T, l, s = self.T, delka(v), v.s
        if v.p in 'BD': return [('B', s - l, s, True)]
        if v.p == 'C': return [('A', self.posun_c + s - l, self.posun_c + s, True)]
        o = [(v.p, max(0, s - l), s, True)] if s > 0 else []
        q = T.PRED.get(v.p) if v.p == 'A' else 'B'
        if s < l and q:
            L = T.P[T.PRED[v.p]].L
            o.append((q, L + s - l, L + min(0, s), v.p != 'A' and s <= 0))
        return o

    def _celo(self, v):
        """Čelo vozu na fyzické koleji."""
        if v.p == 'C': return 'A', self.posun_c + v.s
        if v.p == 'D': return 'B', v.s
        if v.smycka and v.s < 0: return 'B', self.T.P[self.T.PRED[v.p]].L + v.s
        return v.p, v.s

    def volno(self, v, L):
        """Volná dráha před čelem k jiné tramvaji: (metry, rychlost překážky, vůz)."""
        k, q = self._celo(v)
        n = (1e4, 0.0, None)
        Z = self.zony.get(k, ())
        for u in L:
            if u is v: continue
            for uk, a, b, celo in u.us:
                if uk == k:
                    if (b > q + .01 or b > q - .5 and u.id < v.id and celo) and a - q < n[0]: n = (a - q, u.v, u)
                    continue
                for z in Z:
                    if z.b != uk or b < z.b0 or a > z.b1 or z.a1 < q: continue
                    x = None
                    if not z.smer:
                        if q < z.a0: x = (z.a0 - 1 - q, 0.0, u)
                    else:
                        pr, za = z.a0 + b - z.b0, z.a0 + a - z.b0
                        if q < z.a0: x = (za - q, u.v, u) if za > z.a0 else (z.a0 - .5 - q, 0.0, u)
                        elif pr > q + .01: x = (za - q, u.v, u)
                    if x and x[0] < n[0]: n = x
        if v.smycka:                                 # vůz ze smyčky pouští před sebe vlaky, které už k výhybce přijíždějí
            for z in Z:
                if z.b not in 'AB' or not 60 < z.a0 or not 0 < z.a0 - q < 25: continue
                for u in L:
                    if u.smycka or u.v <= .5: continue
                    if any(uk == z.b and z.b0 - 25 - u.v * 7 < b < z.b0 for uk, _, b, _ in u.us) and z.a0 - 1 - q < n[0]: n = (z.a0 - 1 - q, 0.0, u)
        return n

    def _kryje(self, v, L):
        return self.volno(v, L)[0] < MEZERA or any(self.volno(u, [v])[0] < MEZERA for u in L)

    def rozestav(self):
        """Po skoku v čase: kdo by stál v jiném voze, vyjede o něco později."""
        T, hotove = self.T, []
        for v in sorted(T.seznam, key=lambda v: (not v.smycka, -v.s)):
            pryc = False
            for _ in range(90):
                if v.smycka or not self._kryje(v, hotove): break
                z = T.zpozdeni.setdefault(v.id, Zpozdeni())
                z.d += 2
                if v.ted - z.d < v.spoj.t0 - PREDEM:
                    pryc = True
                    break
                T.stav(v.spoj, v.ted - z.d, v)
                v.us = self.useky(v)
            if not pryc: hotove.append(v)
        T.seznam = hotove

    def krok(self, dt):
        """Brzdění, rozjezd a dohánění zpoždění pro další krok."""
        if dt <= 0: return
        T = self.T
        L = T.seznam = [v for v in T.seznam if self._vjezd(v, T.seznam, dt)]
        for v in L:
            d, w, kdo = self.volno(v, L)
            d = max(0.0, d - MEZERA)
            if v.smycka:
                v.sm['max'] = min(0 if d <= .1 else 99, math.sqrt(1.8 * d + w * w), d / dt)
                continue
            smi, z = math.sqrt(2 * PROVOZNI * d + w * w), T.zpozdeni.get(v.id)
            if z is None:
                if v.V < 15 and v.v <= smi and v.v * dt <= d: continue
                z = T.zpozdeni[v.id] = Zpozdeni()
            V, z.brzdi = max(v.V, 1.5), False
            if v.v > smi:
                b = min(NOUZOVE, max(PROVOZNI, (v.v * v.v - w * w) / (2 * max(.5, d))))
                z.r, z.brzdi = max(0.0, z.r - b * dt / V), True
            elif z.r < 1: z.r = min(1.0, z.r + ROZJEZD * dt / V)
            elif z.d < .5: z.r = 1.0
            elif v.V > .05: z.r = 1.06
            else: z.r = max(1.0, min(1.6 if v.i else 4.0, v.zbyva / dt))        # zpoždění se dohání hlavně kratším stáním
            if v.V * z.r * dt > d: z.r = d / (v.V * dt)
            if v.V > 14:
                Vn = max(v.V, T.stav(v.spoj, v.ted - z.d + dt, None, z.drive).V)
                if Vn * z.r > NEJVIC: z.r = NEJVIC / Vn
            if z.brzdi and z.r < .02: z.r = 0.0
            z.drive = {i: m for i, m in z.drive.items() if i >= v.i}
            if kdo and z.r == 0 and v.V > 0 and not v.stoji: self._druhy(v, z, kdo)
            z.d = max(0.0, z.d + dt * (1 - z.r))
            if z.d <= 0 and z.r >= 1 and not z.drive: del T.zpozdeni[v.id]

    def _vjezd(self, v, L, dt):
        """Na okraji modelu se vůz objeví, až když je před ním volno."""
        if v.smycka or v.p not in 'BD' or v.s > .5 or self.volno(v, L)[0] >= MEZERA: return True
        self.T.zpozdeni.setdefault(v.id, Zpozdeni()).d += dt
        return False

    def _druhy(self, v, z, u):
        """V zastávce stojí jiný vůz a za ním je místo: otevřít dveře tady, ne až po jeho odjezdu."""
        if not u.stoji or u.smycka and not u.v: return
        T, t, i = self.T, v.spoj, v.i + 1
        if i >= len(t.o): return
        zb = T.P[v.p].stops[i] - z.drive.get(i, 0) - v.s
        if not 20 < zb < 42: return
        z.drive[i] = zb
        _, _, usek, jizda = T.usek(t, i - 1, z.drive)
        z.d, z.r = max(0.0, v.ted - (t.t0 + t.o[i] - usek + jizda)), 1.0
