"""Automobily a autobusy: skutečné pruhy, model IDM (Treiber 2000), přednosti, semafory, přechody, přejezdy přes trať."""
import bisect
import math
import random

from .hodiny import den_jr

DELKY = {'hatch': 4.12, 'kombi': 4.68, 'sedan': 4.70, 'suv': 4.46, 'mpv': 4.42, 'van': 5.5, 'bus': 12.0}
PODIL = (('hatch', .36), ('kombi', .60), ('suv', .80), ('sedan', .91), ('mpv', 1.01))
VAHA = (.10, .7, .75, 1.5, 2.4, 3.4, 3.6)
BARVY = (((.62, .63, .64), .20), ((.75, .76, .76), .22), ((.012, .012, .014), .18), ((.09, .095, .10), .16), ((.022, .045, .16), .09), ((.27, .015, .018), .07), ((.05, .09, .14), .04), ((.32, .28, .22), .02), ((.04, .10, .05), .02))
HODINY = ((0, .10), (2, .04), (4, .06), (5, .28), (7, 1), (9, .85), (12, .68), (15, .95), (17, 1), (19, .62), (21, .34), (24.01, .10))


def krivka(P, h):
    for (a, p), (b, q) in zip(P, P[1:]):
        if a <= h < b: return p + (q - p) * (h - a) / (b - a)
    return P[-1][1]


def mez(x, a, b):
    return a if x < a else b if x > b else x


def uhel(a):
    return math.atan2(math.sin(a), math.cos(a))


class Usek:
    """Pruh nebo spojka v křižovatce: lomená čára X, Z, Y s délkami S."""
    __slots__ = ('id', 'a', 'b', 'r', 'v0', 'X', 'Z', 'Y', 'S', 'V', 'L', 'n', 'p', 'e', 'cr', 'sg', 'tx', 'ang0', 'ang1', 'L0', 'ta', 'f', 'v', 'vlevo', 'ulice', 'uz', 'ho', 'di', 'me', 'k', 'cx')

    def bod(self, s):
        S, n = self.S, self.n
        a = bisect.bisect_right(S, s) - 1
        a = 0 if a < 0 else n - 2 if a > n - 2 else a
        t = (s - S[a]) / ((S[a + 1] - S[a]) or 1e-5)
        X, Y, Z = self.X, self.Y, self.Z
        return X[a] + (X[a + 1] - X[a]) * t, Y[a] + (Y[a + 1] - Y[a]) * t, Z[a] + (Z[a + 1] - Z[a]) * t


def delky(u):
    s, S = 0.0, [0.0]
    for i in range(1, len(u.X)):
        s += math.hypot(u.X[i] - u.X[i - 1], u.Z[i] - u.Z[i - 1])
        S.append(s)
    u.S, u.L, u.n = S, s, len(S)


class Auto:
    __slots__ = ('id', 'k', 'barva', 'l', 'pl', 's', 'v', 'ac', 'delka', 'f', 'am', 'sd', 'ceka', 'go', 'nx', 'mrtve', 'trasa', 'ri', 'zast', 'si', 'T', 'linka', 'cil', 'drzi', 'dvere', 'p0', 'p1', 'ujeto', 'retez', 'plan')


class Provoz:
    def __init__(self, svet, tramvaje, pocet=140, seed=1):
        self.svet, self.tram, self.pocet, self.R = svet, tramvaje, pocet, random.Random(seed)
        self.pruhy, st = [], svet.sit
        for i, d in enumerate(svet.pruhy):
            if not d:
                self.pruhy.append(None)
                continue
            u = Usek()
            u.id, u.a, u.b, u.r, u.v0, u.X, u.Z, u.Y, u.V, u.p, u.e, u.cr, u.sg, u.tx, u.L0, u.ta, u.f, u.ulice = i, d['a'], d['b'], d['r'], d['v'], d['x'], d['z'], d['y'], d['V'], d['p'], d['e'], d['cr'], d['sg'], d['tx'], d['L0'], d['ta'], d['f'], d['n']
            u.uz, u.ho, u.di, u.me = d['u'], d['h'], d['d'], d['m']   # úzká místa, posun stopčáry, délka rozbočení, sousední přípojky
            delky(u)
            u.ang0, u.ang1, u.v, u.vlevo = math.atan2(u.Z[1] - u.Z[0], u.X[1] - u.X[0]), math.atan2(u.Z[-1] - u.Z[-2], u.X[-1] - u.X[-2]), u.v0, False
            self.pruhy.append(u)
        N = len(st['stupen'])
        self.stupen, self.ven, self.dov = st['stupen'], [[] for _ in range(N)], [[] for _ in range(N)]
        for u in self.pruhy:
            if u: self.ven[u.a].append(u.id); self.dov[u.b].append(u.id)
        self.semafory = {int(k): {int(a): b for a, b in v.items()} for k, v in st['semafory'].items()}
        self.prechody = [-1.0] * len(st['prechody'])            # do kdy je přechod obsazený
        self.na_prechodu = [[] for _ in st['prechody']]
        for u in self.pruhy:
            if u:
                for s, i in u.cr: self.na_prechodu[i].append((u.id, s))
        self.spojky, self.obs, self.auta, self.t, self.nid = {}, {}, [], 0.0, 0
        self.rezervace, self.odlozene = {}, []
        c, self.kum = 0.0, []
        for u in self.pruhy:
            c += u.L * VAHA[int(u.r)] * (.25 if u.p else 1) if u else 0
            self.kum.append(c)
        self.bus, self.busden, self.tl, self.minule = st['bus'], None, 0, None
        # kruhové objezdy: souvislé skupiny pruhů s hodností x,5; dovnitř smí jen tolik vozů, aby se kruh neucpal
        self.kruh, self.kapacita = {}, []
        for u in self.pruhy:
            if not u or u.r % 1 != .5 or u.id in self.kruh: continue
            k, zas, d = len(self.kapacita), [u.id], 0.0
            while zas:
                x = zas.pop()
                if x in self.kruh: continue
                self.kruh[x] = k
                q = self.pruhy[x]
                d += q.L + 6
                zas += [y for n in (q.a, q.b) for y in self.ven[n] + self.dov[n] if self.pruhy[y].r % 1 == .5]
            self.kapacita.append(max(2, int(d / 14)))

    # --- síť
    def spojka(self, a, b):
        k = a.id * 65536 + b.id
        c = self.spojky.get(k)
        if c: return c
        x0, z0, y0, x1, z1, y1 = a.X[-1], a.Z[-1], a.Y[-1], b.X[0], b.Z[0], b.Y[0]
        d = math.hypot(x1 - x0, z1 - z0)
        h, n = d * .42, 8 if d > 3 else 3
        ca, sa, cb, sb = math.cos(a.ang1), math.sin(a.ang1), math.cos(b.ang0), math.sin(b.ang0)
        c = Usek()
        c.X, c.Z, c.Y = [], [], []
        for i in range(n):
            t = i / (n - 1)
            u = 1 - t
            A, B, C, D = u * u * u, 3 * u * u * t, 3 * u * t * t, t * t * t
            c.X.append(x0 * A + (x0 + ca * h) * B + (x1 - cb * h) * C + x1 * D)
            c.Z.append(z0 * A + (z0 + sa * h) * B + (z1 - sb * h) * C + z1 * D)
            c.Y.append(y0 + (y1 - y0) * t)
        delky(c)
        da = uhel(b.ang0 - a.ang1)
        c.v = min(b.v0, a.v0, 99 if abs(da) < .06 else max(2.6, math.sqrt(2.4 * max(2, d / (2 * math.sin(max(.03, abs(da) / 2)))))))
        c.vlevo, c.k, c.a, c.b, c.cx = math.sin(da) < -.35, k, a.id, b.id, {}
        self.spojky[k] = c
        return c

    def misto(self, c, ds):
        """Bod dráhy auta posunutý o ds od čela (záporné = dozadu)."""
        l, s = self.pruhy[c.l], c.s + ds
        if s >= 0 or c.pl < 0: return l.bod(s)
        p = self.pruhy[c.pl]
        k = self.spojka(p, l)
        return k.bod(k.L + s) if k.L + s >= 0 else p.bod(p.L + k.L + s)

    def poloha(self, c):
        """(x, y, z, kurz, sklon) středu vozu; kurz jako atan2(-dz, dx)."""
        rozvor, previs = (5.9, 2.65) if c.trasa else (3.4, .95) if c.k == 'van' else (2.65, .82)
        a, b = self.misto(c, -previs), self.misto(c, -previs - rozvor)
        dx, dz = a[0] - b[0], a[2] - b[2]
        h = math.hypot(dx, dz) or 1
        m = c.delka / 2 - previs
        return a[0] - dx / h * m, a[1] + (b[1] - a[1]) * m / rozvor, a[2] - dz / h * m, math.atan2(-dz, dx), math.atan2(a[1] - b[1], rozvor) - c.ac * .004

    def vyber(self, l, c, i=0):
        if l.id in c.plan: return c.plan[l.id]
        if c.trasa and c.ri + 1 + i < len(c.trasa): return c.trasa[c.ri + 1 + i]
        O = [x for x in self.ven[l.b] if x >> 1 != l.e]
        if not O: return l.id ^ 1 if self.pruhy[l.id ^ 1] else -1
        w = []
        for x in O:
            n = self.pruhy[x]
            q = (.05, .8, .9, 1.6, 2.2, 3, 3)[int(n.r)] * (.12 if n.p else 1)
            if len(self.ven[n.b]) < 2 and self.stupen[n.b] < 2: q *= .5 if n.L > 260 else .03
            da = abs(uhel(n.ang0 - l.ang1))
            w.append(q * (1.5 if da < .5 else .05 if da > 2.4 else 1))
        return self.R.choices(O, w)[0]

    def zelena(self, uzel, l):
        t, k = (self.t + uzel * 7) % 64, self.semafory[uzel].get(l.id, 0)
        return t < 32 if k == 0 else 36 < t < 60

    def navestidlo(self, uzel, pruh):
        """Která světla právě svítí: 1 červená, 2 oranžová, 4 zelená."""
        if pruh < 0: return 2 if self.t % 1.2 < .6 else 0          # křižovatka řízená předností: jen bliká
        t, k = (self.t + uzel * 7) % 64, self.semafory[uzel].get(pruh, 0)
        if k == 0: return 4 if t < 32 else 2 if t < 35 else 3 if t > 62 else 1
        return 4 if 36 < t < 60 else 2 if 60 <= t < 63 else 3 if 34.5 < t <= 36 else 1

    @staticmethod
    def krizi(p, q):
        """Kříží se dráhy dvou průjezdů křižovatkou?"""
        if p is q or p.a == q.a: return False
        if p.b == q.b: return True
        r = p.cx.get(q.k)
        if r is None:
            r = False
            if abs(q.Y[0] - p.Y[0]) < 3:
                for i in range(p.n):
                    for k in range(q.n - 1):
                        dx, dz = q.X[k + 1] - q.X[k], q.Z[k + 1] - q.Z[k]
                        t = mez(((p.X[i] - q.X[k]) * dx + (p.Z[i] - q.Z[k]) * dz) / (dx * dx + dz * dz or 1), 0, 1)
                        if math.hypot(q.X[k] + dx * t - p.X[i], q.Z[k] + dz * t - p.Z[i]) < 2.05: r = True; break
                    if r: break
            p.cx[q.k] = q.cx[p.k] = r
        return r

    def cesta(self, c, l, nx):
        """Pruhy, které vůz projede naráz: krátké úseky mezi sousedními křižovatkami se nesmějí stát pastí."""
        o, i = [l.id, nx], 1
        while len(o) < 11:
            L = self.pruhy[o[-1]]
            if L.L > c.delka + 4 or self.stupen[L.b] < 3 or L.id in self.kruh: break
            n = self.vyber(L, c, i)
            if n is None or n < 0 or n in o: break
            c.plan[L.id] = n
            o.append(n)
            i += 1
        return o

    def smi(self, c, l, nx):
        """Smí auto do křižovatky? Když ano, rezervuje si celý průjezd."""
        n, obs, pruhy = l.b, self.obs, self.pruhy
        if self.stupen[n] < 3: return ()
        L = pruhy[nx]
        me, sg = self.spojka(l, L), n in self.semafory
        if sg and not self.zelena(n, l): return None
        for q in self.dov[n]:
            if q == l.id or q == nx ^ 1: continue
            a = obs.get(q)
            if not a: continue
            o = pruhy[q]
            da = uhel(o.ang1 - l.ang1)
            proti, zprava = abs(da) > 2.5, -2.5 < da < -.5
            if sg: pr = proti and me.vlevo
            else: pr = o.r > l.r + .01 or (o.r > l.r - .01 and (me.vlevo if proti else zprava and c.ceka < 5 + c.sd * 4))
            if not pr: continue
            meze = (3.3 if me.b == q ^ 1 or math.cos(da) > .5 else 4.5) + (1 if o.r > 4 else 0)
            for b in a:
                d = o.L - b.s
                if b is c or d < 0 or d > 85 or b.v < .3 and b.ceka > 4: continue   # kdo stojí, ten nejede
                if d / max(b.v, 1.2) < (b.v / 8 + .7 if c.ceka > 14 else meze) and b.nx != q ^ 1: return None
        o = self.cesta(c, l, nx)
        k = self.kruh.get(o[-1])
        if k is not None and l.id not in self.kruh and sum(1 for b in self.auta if self.kruh.get(b.l) == k or b.retez and self.kruh.get(b.retez[-1]) == k) >= self.kapacita[k]: return None
        for x in o[1:]:                                   # hned za křižovatkou je úzké místo a někdo v něm jede proti
            for q in pruhy[x].uz:
                if q[0] < 9 and any(b.s - b.delka < q[3] and b.s > q[2] - max(3, b.v * 2) for b in obs.get(x ^ 1, ())): return None
        for i in range(len(o) - 1):                       # nikdo nevjede do dráhy, kterou právě projíždí jiný
            R = self.rezervace.get(pruhy[o[i]].b)
            if R:
                m = self.spojka(pruhy[o[i]], pruhy[o[i + 1]])
                for b, _, bm in R:
                    if b is not c and self.krizi(m, bm): return None
        if c.ceka < 60:                                   # za křižovatkou musí být místo
            a = obs.get(o[-1])
            if a:
                b = a[-1]
                if b.v < 1.5 and b.s - b.delka < c.delka + 1.5 and b.pl != o[-2]: return None
        return o

    def rezervuj(self, c, o):
        self.uvolni(c)
        c.retez = o
        for i in range(len(o) - 1):
            self.rezervace.setdefault(self.pruhy[o[i]].b, []).append((c, i, self.spojka(self.pruhy[o[i]], self.pruhy[o[i + 1]])))

    def uvolni(self, c):
        if not c.retez: return
        for i in c.retez[:-1]:
            n = self.pruhy[i].b
            if n in self.rezervace: self.rezervace[n] = [e for e in self.rezervace[n] if e[0] is not c]
        c.retez = None

    @staticmethod
    def _projel(c, i):
        """Vůz c už i-tou křižovatku svého průjezdu opustil i zádí."""
        if c.mrtve or not c.retez or c.l not in c.retez: return True
        p = c.retez.index(c.l)
        return p > i + 1 or p == i + 1 and c.s - c.delka > .5

    def _vetve(self, c, l, k, nx, konec, mezera, lv):
        """Vůz před námi, který je zrovna na sousední větvi (rozbočení, připojení)."""
        obs, pruhy = self.obs, self.pruhy
        if c.pl >= 0 and c.s < l.di and self.stupen[l.a] > 2:
            tr = self.spojka(pruhy[c.pl], l).L + c.s
            for m in self.ven[l.a]:
                A = obs.get(m) if m != c.l else None
                if not A: continue
                M = pruhy[m]
                for b in reversed(A):
                    if b.s - b.delka > M.di: break
                    if b.pl != c.pl: continue
                    g = self.spojka(pruhy[b.pl], M).L + b.s - tr
                    if g > 0 and g - b.delka < mezera: mezera, lv = g - b.delka, b.v
        if nx and konec < 60 and self.stupen[l.b] > 2:
            for m in self.ven[l.b]:
                A = obs.get(m) if m != c.nx else None
                if not A: continue
                M = pruhy[m]
                for b in reversed(A):
                    if b.s - b.delka > M.di: break
                    if b.pl != c.l: continue
                    g = konec + self.spojka(l, M).L + b.s - b.delka
                    if g < mezera: mezera, lv = g, b.v
            for q in l.me:
                for b in obs.get(q, ()):
                    if b.go == q and b.nx == c.nx:
                        g = konec - pruhy[q].L + b.s
                        if g > 0 and g - b.delka < mezera: mezera, lv = g - b.delka, b.v
        return mezera, lv

    # --- pohyb
    def krok(self, dt, sekunda):
        self.t += dt
        now, obs, pruhy = self.t, self.obs, self.pruhy
        for n, a in self.rezervace.items():
            if a: self.rezervace[n] = [e for e in a if not self._projel(e[0], e[1])]
        for a in obs.values(): a.clear()
        for c in self.auta:
            if c.l in obs: obs[c.l].append(c)
            else: obs[c.l] = [c]
        for a in obs.values():
            if len(a) > 1: a.sort(key=lambda c: -c.s)
        for lid, a in obs.items():
            if not a: continue
            l = pruhy[lid]
            for j, c in enumerate(a):
                if c.nx is None: c.nx = self.vyber(l, c)
                nx = pruhy[c.nx] if c.nx >= 0 else None
                k = self.spojka(l, nx) if nx else None
                konec, v = l.L - c.s, c.v
                mezera, lv, stop, brzda = 1e4, 0.0, 1e4, v * v / 5
                if j:
                    b = a[j - 1]
                    mezera, lv = b.s - c.s - b.delka, b.v
                elif nx:
                    o = obs.get(c.nx)
                    if o and o[-1] is not c: mezera, lv = konec + k.L + o[-1].s - o[-1].delka, o[-1].v
                if c.s < l.di or konec < 60: mezera, lv = self._vetve(c, l, k, nx, konec, mezera, lv)
                if nx is None: stop = konec - 2
                elif c.go != lid and c.s > -2 and konec - l.ho < max(10, brzda + 7) and (j == 0 or a[j - 1].go == lid):   # rozhoduje jen první v řadě
                    if c.retez and lid in c.retez[:-1]: c.go = lid        # průjezd už má rezervovaný
                    else:
                        o = self.smi(c, l, c.nx)
                        if o is None: stop = max(.05, konec - l.ho - .4)
                        elif konec - l.ho < 6 or v < 4:
                            c.go = lid
                            if o: self.rezervuj(c, o)
                for s, i in l.cr:
                    d = s - c.s
                    if -.5 < d < brzda + 16 and self.prechody[i] > now and v * v / (2 * max(.1, d - 1.5)) < 6.5: stop = min(stop, d - 2.2)
                for s in l.sg:
                    d = s - c.s
                    if .5 < d < brzda + 14 and (now + l.e * 13) % 58 > 46 and v * v / (2 * d) < 5: stop = min(stop, d - 1)
                for s, p, ts in l.tx:
                    d = s - c.s
                    if 2.5 < d < brzda + 20 and self.tram.blizi_se(p, ts): stop = min(stop, d - 4.2)
                for q in l.uz:                              # v úzkém místě dá přednost ten, kdo je dál
                    d = q[0] - c.s
                    if d < 0 or d > brzda + 14 or c.ceka > 45: continue
                    if q[2] < 9 and any(e[0] is not c and e[2].b == lid ^ 1 and e[0].l != lid ^ 1 for e in self.rezervace.get(l.b, ())):
                        stop = min(stop, d - .8)            # protijedoucí už má rezervovaný vjezd
                        continue
                    for o in obs.get(lid ^ 1, ()):
                        if o.s - o.delka < q[3] and (o.s > q[2] + .1 or (q[2] - o.s) / max(o.v, 2) - o.ceka * .4 < max(0, d) / max(v, 2) - c.ceka * .4 + (.4 if o.id < c.id else -.4)):
                            stop = min(stop, d - .8)
                            break
                v0 = l.v0 * c.f
                if c.s <= 0:
                    v0 = min(v0, l.V[0])
                    if c.s < -.5 and c.pl >= 0: v0 = min(v0, self.spojka(pruhy[c.pl], l).v)
                else: v0 = min(v0, l.V[min(l.n - 1, bisect.bisect_right(l.S, c.s))])
                if k: v0 = min(v0, math.sqrt(k.v * k.v + 3.6 * max(0, konec)))
                if c.trasa:
                    v0 = min(v0, 13.5)
                    if c.si < len(c.zast) and c.zast[c.si][0] == c.ri:
                        d = c.zast[c.si][1] - c.s
                        if c.drzi is None:
                            stop = min(stop, d)
                            if d < 1.2 and v < .4: c.drzi, c.dvere = 9 + 10 * c.sd, 1
                        else:
                            stop = min(stop, max(.3, d))
                            c.drzi -= dt
                            if c.drzi < 2: c.dvere = 0
                            if c.drzi <= 0 and (sekunda >= c.T[c.si] - 2 or c.drzi < -14): c.si, c.drzi = c.si + 1, None   # na odjezd čeká nejvýš chvíli, ať neblokuje ulici
                am = c.am
                x = (v / max(v0, .5)) ** 4
                if mezera < 90: x += ((1.7 + max(0, v * 1.15 + v * (v - lv) / (2 * math.sqrt(am * 2.2)))) / max(mezera, .12)) ** 2
                if stop < 90: y = ((max(0, v * .35 + v * v / (2 * math.sqrt(am * 2.2))) + .5) / max(stop, .1)) ** 2
                else: y = 0
                ac = mez(am * (1 - max(x, (v / max(v0, .5)) ** 4 + y)), -8.5, am)
                if v > v0 + .3: ac = min(ac, -1.4)
                c.ac = ac if ac < -4 else c.ac + (ac - c.ac) * min(1, dt * 9)
                v1 = max(0, v + c.ac * dt)
                c.s += (v + v1) / 2 * dt
                c.ujeto += (v + v1) / 2 * dt
                c.v = v1
                if v1 < .35: c.ceka += dt
                elif v1 > 1.5: c.ceka = 0
                if c.s > l.L:
                    if nx:
                        c.plan.pop(lid, None)
                        c.pl, c.s, c.l, c.nx, c.go = lid, c.s - l.L - k.L, c.nx, None, -1
                        if c.trasa: c.ri += 1
                    else: c.mrtve = True

    # --- zakládání a rušení vozů
    def _auto(self, k, barva, l, s):
        c = Auto()
        self.nid += 1
        R = self.R
        c.id, c.k, c.barva, c.l, c.pl, c.s, c.v, c.ac, c.delka = self.nid, k, barva, l, -1, s, self.pruhy[l].v0 * .7, 0.0, DELKY[k]
        c.f, c.am, c.sd, c.ceka, c.go, c.nx, c.mrtve, c.trasa, c.ri = .86 + R.random() * .2, 1.4 if k == 'van' else 1.5 + R.random() * .7, R.random(), 0.0, -1, None, False, None, 0
        c.zast, c.si, c.T, c.linka, c.cil, c.drzi, c.dvere, c.p0, c.p1, c.ujeto = (), 0, (), None, None, None, 0, None, None, 0.0
        c.retez, c.plan = None, {}
        return c

    def barva(self):
        return self.R.choices([b[0] for b in BARVY], [b[1] for b in BARVY])[0]

    def pridej(self, P, prvni, vidi=None):
        R = self.R
        for _ in range(24):
            i = bisect.bisect_left(self.kum, R.random() * self.kum[-1])
            l = self.pruhy[i] if i < len(self.pruhy) else None
            if not l or l.L < 8: continue
            s = 2 + R.random() * (l.L - 4)
            p = l.bod(s)
            d = math.hypot(p[0] - P[0], p[2] - P[2])
            if d > 950 or (not prvni and (d < 190 or d < 420 and vidi and vidi(p))): continue
            if any(abs(c.s - s) < 14 for c in self.obs.get(i, ())): continue
            van = R.random() < .09
            r = R.random()
            k = 'van' if van else next(q for q, w in PODIL if r < w)
            c = self._auto(k, (.72, .73, .73) if van and R.random() < .7 else self.barva(), i, s)
            self.auta.append(c)
            self.obs.setdefault(i, []).append(c)
            return c

    def _autobus(self, tr, t, prvni=False):
        l, tz, t0, o, h = tr
        p, T = self.bus['trasy'][tz], [t0 + x for x in o]
        plne = [0.0]
        for x in p['l']: plne.append(plne[-1] + self.pruhy[x].L0)
        ab = [plne[i] + s for i, s in p['z']]
        D, i = ab[0], 0
        if t > T[0]:
            while i < len(T) - 1 and T[i + 1] <= t: i += 1
            D = ab[i] if i >= len(T) - 1 else ab[i] + (ab[i + 1] - ab[i]) * (t - T[i]) / max(1, T[i + 1] - T[i])
            i += 1
        ri = 0
        while ri < len(p['l']) - 1 and plne[ri + 1] <= D: ri += 1
        u = self.pruhy[p['l'][ri]]
        c = self._auto('bus', (.8, .8, .78), u.id, mez((D - plne[ri] - u.ta) * u.f, .5, u.L - .5))
        c.pl, c.v, c.f, c.am, c.trasa, c.ri, c.si, c.T, c.linka, c.cil = p['l'][ri - 1] if ri else -1, 0.0, 1.0, 1.05, p['l'], ri, min(i, len(p['z'])), T, l, self.bus['cile'][h]
        c.zast = [(q, mez((s - self.pruhy[p['l'][q]].ta) * self.pruhy[p['l'][q]].f, 1, self.pruhy[p['l'][q]].L - .5)) for q, s in p['z']]
        if any(not b.mrtve and c.s - 15 < b.s and b.s - b.delka < c.s + 4 for b in self.obs.get(c.l, ())):
            if not prvni:                                 # na místě někdo stojí, zkusí se to za chvíli znovu
                self.odlozene.append((tr, t + 90))
                return
        self.auta.append(c)
        self.obs.setdefault(c.l, []).append(c)

    def obnov(self, P, hodiny, vidi=None):
        """Doplní a zruší vozy kolem pozorovatele P = (x, y, z); volat zhruba dvakrát za sekundu."""
        l, t = hodiny.mistni(), hodiny.sekunda()
        skok = self.minule is None or abs(t - self.minule) > 90 * max(1, hodiny.rychlost)
        J = self.bus['jr'].get(den_jr(l.month, l.day, l.weekday()), ())
        want = round(self.pocet * krivka(HODINY, l.hour + l.minute / 60) * (.62 if l.weekday() > 4 else 1))
        if skok or J is not self.busden:
            self.auta, self.busden, self.odlozene = [], J, []
            self.obs.clear()
            self.rezervace.clear()
            for tr in J:
                if tr[2] - 20 < t < tr[2] + tr[3][-1]: self._autobus(tr, t, True)
        else:
            q, self.odlozene = self.odlozene, []
            for tr, e in q:
                if t < e: self._autobus(tr, t)
            for tr in J:
                if self.minule <= tr[2] - 20 < t: self._autobus(tr, t)
        self.minule = t
        zbyli, n = [], 0
        for c in self.auta:
            if c.mrtve: continue
            p = self.misto(c, 0)
            d = math.hypot(p[0] - P[0], p[2] - P[2])
            if c.trasa:
                if not (c.si >= len(c.zast) and d > 260): zbyli.append(c)
                continue
            if d > 1100 or (n >= want + 6 and d > 350): continue
            n += 1
            zbyli.append(c)
        self.auta = zbyli
        for _ in range(want if skok else 6):
            if n >= want or not self.pridej(P, skok, vidi): break
            n += 1
