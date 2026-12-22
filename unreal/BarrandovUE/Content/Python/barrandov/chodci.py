"""Chodci: síť chodníků, přecházení přes přechody a koleje, čekání, nástup a výstup na zastávkách, lavičky."""
import math
import random

from .provoz import krivka, mez, uhel

KLIPY = {'chuze': 0, 'prochazka': 1, 'svizne': 2, 'beh': 3, 'klid': 4, 'rozhlizi': 5, 'telefon': 6, 'hovor': 7, 'sedi': 8, 'destnik': 9, 'telefonchuze': 10}
K = KLIPY
HODINY = ((0, .05), (4, .02), (5.5, .2), (7.2, .85), (9, .6), (12, .72), (15, .95), (17.5, 1), (20, .55), (22, .22), (24.01, .06))


class Hrana:
    __slots__ = ('i', 'a', 'b', 'ty', 'hw', 'P', 's', 'L', 'tx', 'cr', 'mx', 'mz')

    def bod(self, s):
        """(x, z, směr x, směr z); u lomů se směr plynule stáčí, aby lidé jdoucí stranou neuskakovali."""
        S, P, i, n = self.s, self.P, 0, len(self.s)
        while i < n - 2 and S[i + 1] < s: i += 1
        a, b, l = P[i], P[i + 1], (S[i + 1] - S[i]) or 1
        s = mez(s, S[i], S[i + 1])
        dx, dz, u, v = (b[0] - a[0]) / l, (b[1] - a[1]) / l, s - S[i], S[i + 1] - s
        x, z, r = a[0] + dx * u, a[1] + dz * u, min(1.8, l * .5)
        if i and u < r: q, w, j = P[i - 1], .5 + u / r * .5, i - 1
        elif i < n - 2 and v < r: q, w, j = P[i + 2], .5 + v / r * .5, i + 1
        else: return x, z, dx, dz
        m = (S[j + 1] - S[j]) or 1
        ex, ez = ((a[0] - q[0]) / m, (a[1] - q[1]) / m) if j < i else ((q[0] - b[0]) / m, (q[1] - b[1]) / m)
        dx, dz = dx * w + ex * (1 - w), dz * w + ez * (1 - w)
        m = math.hypot(dx, dz)
        return (x, z, dx / m, dz / m) if m > .05 else (x, z, (b[0] - a[0]) / l, (b[1] - a[1]) / l)


class Clovek:
    __slots__ = ('id', 'kdo', 'zaklad', 'destnik', 'mer', 'seed', 'st', 'e', 'd', 's', 'lat', 'tl', 'x', 'y', 'z', 'a', 'v', 'klip', 'c', 'mrtvy', 'cx', 'ct', 'gx', 'gz', 'py', 'px', 'pz', 'cesta', 'uzel', 'prichazi', 'qa', 'ttl', 'p0', 'p1', 'herec')


class Chodci:
    def __init__(self, svet, tramvaje, provoz, pocet=240, seed=5):
        self.svet, self.tram, self.provoz, self.pocet, self.R = svet, tramvaje, provoz, pocet, random.Random(seed)
        D = svet.chodniky
        self.U, self.H, self.sousedi = D['u'], [], [[] for _ in D['u']]
        for i, (a, b, ty, hw, P, tx, cr) in enumerate(D['h']):
            h = Hrana()
            s, S = 0.0, [0.0]
            for q, w in zip(P, P[1:]):
                s += math.hypot(w[0] - q[0], w[1] - q[1])
                S.append(s)
            h.i, h.a, h.b, h.ty, h.hw, h.P, h.s, h.L, h.tx, h.cr = i, a, b, ty, hw, P, S, s, tx, cr
            h.mx, h.mz = P[len(P) // 2]
            if s > .2 and len(P) > 1:
                self.sousedi[a].append((i, 0))
                self.sousedi[b].append((i, 1))
            self.H.append(h)
        self.lide, self.t, self.nid, self.blizko, self.kde, self.lavicky, self.dest, self.zima, self.snih = [], 0.0, 0, [], None, {}, 0.0, False, 0.0
        L = svet.lide['lide']
        self.L = L
        self.vyber = {'t': [i for i, p in enumerate(L) if p['kind'] not in (2, 3) and not p['warm']], 'z': [i for i, p in enumerate(L) if p['kind'] not in (2, 3) and p['warm']], 'd': [i for i, p in enumerate(L) if p['kind'] == 2], 'b': [i for i, p in enumerate(L) if p['kind'] == 3]}
        self.nastupiste = [dict(n, lide=[], zap=False, dalsi=2.0, posl=-1, vystup=0, ct=0.0) for n in D['nastupiste']]
        self.klic = {('A' if n['k'] == 'A' else 'B') + n['n']: n for n in self.nastupiste}

    # --- kdo to je a jak jde
    def novy(self, **o):
        R, w = self.R, Clovek()
        r = R.random()
        kdo = o.pop('kdo', None)
        if kdo is None:
            V = self.vyber
            kdo = R.choice(V['d'] if r < .10 else V['b'] if r < .125 and not self.zima else V['z'] if R.random() < (.97 if self.zima else .45) else V['t'])
        u, kind = R.random(), self.L[kdo]['kind']
        self.nid += 1
        w.id, w.kdo, w.seed, w.st, w.e, w.d, w.s, w.lat, w.tl, w.x, w.y, w.z, w.a, w.v = self.nid, kdo, R.random(), 'jde', 0, 0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, None, 0.0
        w.zaklad = K['beh'] if kind == 3 else K['chuze'] if u < .56 else K['prochazka'] if u < .74 else K['svizne'] if u < .90 else K['beh'] if kind == 2 else K['telefonchuze']
        w.destnik, w.mer = kind != 2 and R.random() < .62, (.86 + R.random() * .18 if kind == 2 else .95 + R.random() * .09)
        w.klip, w.c, w.mrtvy, w.cx, w.ct, w.cesta, w.uzel, w.prichazi, w.qa, w.ttl, w.p0, w.p1, w.herec, w.py, w.px, w.pz, w.gx, w.gz = K['klid'], K['klid'], False, -1, 0.0, [], None, False, None, None, None, None, None, None, 0.0, 0.0, 0.0, 0.0
        for k, v in o.items(): setattr(w, k, v)
        self.lide.append(w)
        return w

    def rychlost(self, w, klip):
        return max(.4, self.L[w.kdo]['klipy'][klip][3] * w.mer * (.94 + w.seed * .12))

    def chuze(self, w):
        if w.zaklad == K['beh']: return K['beh']
        if self.dest > .18 or self.snih > .45: return K['destnik'] if w.destnik else K['svizne']
        return w.zaklad

    def _strana(self, w):
        h, R = self.H[w.e], self.R
        w.tl = (1 if R.random() < .5 else -1) * max(.6, h.hw - .9) if h.ty == 2 else mez(.25 + (R.random() * 2 - 1) * .8, -1, 1) * max(.15, h.hw - .45)

    def _dal(self, w):
        h = self.H[w.e]
        n, f = (h.a, -1) if w.d else (h.b, 1)
        p = h.bod(.01 if w.d else h.L - .01)
        dx, dz, V, W = p[2] * f, p[3] * f, [], []
        for i, d in self.sousedi[n]:
            if i == w.e: continue
            o = self.H[i]
            q = o.bod(o.L if d else 0)
            c = (q[2] * dx + q[3] * dz) * (-1 if d else 1)
            V.append((i, d))
            W.append((.25 + max(0, c + .6) ** 2) * (.45 if o.ty == 2 else 1) * (.15 if len(self.sousedi[o.a if d else o.b]) < 2 else 1))
        return self.R.choices(V, W)[0] if V else (w.e, w.d ^ 1)

    def nebezpeci(self, cr):
        P = self.provoz
        for lid, s in P.na_prechodu[cr]:
            for c in P.obs.get(lid, ()):
                d = s - c.s
                if d < -5 or d > 60: continue
                if d < 1.2:
                    if d > -4.8: return True
                elif c.v > 2 and d < c.v * c.v / 7 + c.v * .5: return True
        return False

    # --- pohyb
    def krok(self, dt):
        self.t += dt
        G, T, R, vyska = {}, self.provoz, self.R, self.svet.vyska
        for w in self.lide: G.setdefault((int(w.x // 3), int(w.z // 3)), []).append(w)
        for w in self.lide:
            c, v = w.c, 0.0
            if w.st == 'jde':
                h, c = self.H[w.e], self.chuze(w)
                v, stoji, s1 = self.rychlost(w, c), False, h.L - w.s if w.d else w.s
                for s, p, ts in h.tx:
                    if 1.4 < (h.L - s if w.d else s) - s1 < 3.2 and self.tram.blizi_se(p, ts): stoji = True
                if w.cx >= 0:
                    w.ct += dt
                    if w.ct > .5 and not self.nebezpeci(w.cx) or w.ct > 14: w.cx = -1
                    else:
                        if w.ct > .35: T.prechody[w.cx] = max(T.prechody[w.cx], T.t + .4)
                        stoji = True
                elif h.ty == 3 and h.cr >= 0: T.prechody[h.cr] = max(T.prechody[h.cr], T.t + .35 + min(1.2, (h.L - s1) * .1))
                f = -1 if w.d else 1
                if stoji: v, c = 0.0, K['klid']
                elif w.a is not None:
                    px, pz, i, j = math.cos(w.a), -math.sin(w.a), int(w.x // 3), int(w.z // 3)
                    for u in (-1, 0, 1):
                        for q in (-1, 0, 1):
                            for o in G.get((i + u, j + q), ()):
                                if o is w: continue
                                dx, dz = o.x - w.x, o.z - w.z
                                fr = dx * px + dz * pz
                                if 0 < fr < 1.9:
                                    sd = -dx * pz + dz * px
                                    if -.55 < sd < .55:
                                        w.tl = mez(w.tl + (-1 if sd > 0 else 1) * dt * 1.1 * f, -h.hw, h.hw)
                                        if fr < .55: v *= .45
                w.lat += mez(w.tl - w.lat, -dt * .5, dt * .5)
                w.s += f * v * dt
                if w.s < 0 or w.s > h.L:
                    pres = -w.s if w.s < 0 else w.s - h.L
                    i, d = self._dal(w)
                    n = self.H[i]
                    if n.ty == 3 and n.cr >= 0 and i != w.e and self.nebezpeci(n.cr): w.cx, w.ct = n.cr, 0.0
                    l = -w.lat if w.d != d else w.lat
                    w.e, w.d, w.s = i, d, n.L - min(pres, n.L * .4) if d else min(pres, n.L * .4)
                    self._strana(w)
                    w.lat = mez(l, -n.hw, n.hw)
                    h, f = n, -1 if d else 1
                p = h.bod(w.s)
                nx, nz = p[0] - p[3] * w.lat, p[1] + p[2] * w.lat
                ta = math.atan2(-p[3] * f, p[2] * f)
                w.a = ta if w.a is None else uhel(w.a + mez(uhel(ta - w.a), -dt * 3.2, dt * 3.2))
                d = math.hypot(nx - w.x, nz - w.z)
                k = 1 if d > 5 else min(1, (v * 1.7 + .5) * dt / max(d, 1e-6))
                w.x += (nx - w.x) * k
                w.z += (nz - w.z) * k
                w.y = vyska(w.x, w.z)
            elif w.st in ('volne', 'nastup'):
                c = self.chuze(w)
                v, dx, dz = self.rychlost(w, c), w.gx - w.x, w.gz - w.z
                d = math.hypot(dx, dz)
                if d < .35:
                    if w.st == 'nastup': w.mrtvy = True; continue
                    if w.prichazi:
                        q = w.qa
                        w.prichazi, w.st, w.c, w.x, w.y, w.z, w.a, v = False, 'ceka', self._postoj(), q[0], q[1], q[2], q[3], 0.0
                        c = w.c
                    elif w.cesta: w.gx, w.gz = w.cesta.pop(0)
                    elif w.uzel is not None and self.sousedi[w.uzel]:
                        w.e, w.d = R.choice(self.sousedi[w.uzel])
                        w.st, w.s, w.lat = 'jde', self.H[w.e].L if w.d else 0.0, 0.0
                        self._strana(w)
                    else: w.mrtvy = True; continue
                else:
                    ta = math.atan2(-dz, dx)
                    w.a = uhel((w.a or 0) + mez(uhel(ta - (w.a or 0)), -dt * 5, dt * 5))
                    w.x += dx / d * v * dt
                    w.z += dz / d * v * dt
                    g = vyska(w.x, w.z)
                    if w.py is not None and math.hypot(w.x - w.px, w.z - w.pz) < 3.2: g = max(w.py, g)
                    w.y += (g - w.y) * min(1, dt * 6)
            w.klip, w.v = c, v
        self.lide = [w for w in self.lide if not w.mrtvy]

    def _postoj(self):
        return self.R.choice((K['klid'], K['klid'], K['rozhlizi'], K['telefon'], K['telefon']))

    # --- zastávky
    def _misto(self, n):
        R = self.R
        s = max(2, n['s'] - 15 + (R.random() - .5) * 27)
        a, b = self.tram.bod(n['k'], s + .5), self.tram.bod(n['k'], s - .5)
        dx, dz = a[0] - b[0], a[2] - b[2]
        l = math.hypot(dx, dz) or 1
        rx, rz, o = -dz / l, dx / l, 2.3 + R.random() * 1.7
        return (a[0] + b[0]) / 2 + rx * o, (a[1] + b[1]) / 2 + .325, (a[2] + b[2]) / 2 + rz * o, math.atan2(-dz, dx) + math.pi / 2 + (R.random() - .5) * 1.4

    def _uzel(self, x, z):
        m, bd = 0, 1e9
        for i, _ in self.blizko:
            for n in (self.H[i].a, self.H[i].b):
                d = math.hypot(self.U[n][0] - x, self.U[n][1] - z)
                if d < bd: m, bd = n, d
        return m if bd < 60 else None

    def zastavky(self, dt, P, mira):
        R, T = self.R, self.tram
        for n in self.nastupiste:
            if math.hypot(n['x'] - P[0], n['z'] - P[2]) > 330:
                if n['zap']:
                    for w in n['lide']: w.mrtvy = True
                    n['lide'], n['zap'] = [], False
                continue
            want = round((7 if n['k'] == 'A' else 2.5) * min(1, mira * 1.1) * (.7 if 'Slivenec' in n['n'] or 'Sídliště' in n['n'] else 1))
            if not n['zap']:
                n['zap'] = True
                for _ in range(want):
                    if R.random() < .8:
                        q = self._misto(n)
                        n['lide'].append(self.novy(st='ceka', c=self._postoj(), x=q[0], y=q[1], z=q[2], a=q[3]))
            n['lide'] = [w for w in n['lide'] if not w.mrtvy]
            t = next((v for v in T.seznam if v.stoji and not v.smycka and self.klic.get(('A' if v.p in 'AC' else 'B') + T.P[v.p].names[v.nx if v.v == 0 and v.s >= min(T.P[v.p].stops[v.nx], T.P[v.p].L) - .01 else v.i]) is n), None)
            n['dalsi'] -= dt
            if n['dalsi'] < 0:
                n['dalsi'] = 5 + R.random() * 14
                if len(n['lide']) < want and not t:
                    q = self._misto(n)
                    u = self._uzel(q[0], q[2])
                    if u is not None and math.hypot(self.U[u][0] - P[0], self.U[u][1] - P[2]) > 22:
                        x, z = self.U[u]
                        n['lide'].append(self.novy(st='volne', x=x, z=z, y=self.svet.vyska(x, z), a=math.atan2(z - q[2], q[0] - x), gx=q[0], gz=q[2], px=q[0], pz=q[2], py=q[1], qa=q, prichazi=True))
            if t and t.dvere:
                D = T.dvere(t)
                if n['posl'] != t.id and D:
                    n['posl'], n['ct'] = t.id, .8
                    n['vystup'] = round(R.random() ** 2 * (9 if n['k'] == 'B' else 3) * (.3 + mira))
                    for w in n['lide']:
                        if w.st == 'ceka' and R.random() < .85:
                            q = min(D, key=lambda q: math.hypot(q[0] - w.x, q[2] - w.z))
                            w.st, w.gx, w.gz, w.px, w.pz, w.py = 'nastup', q[0], q[2], q[0], q[2], w.y
                n['ct'] -= dt
                if n['vystup'] > 0 and n['ct'] < 0 and D:
                    n['vystup'], n['ct'] = n['vystup'] - 1, .5 + R.random() * .7
                    q = R.choice(D)
                    k = 2 + R.random()
                    ox, oz = q[0] + q[3] * k, q[2] + q[4] * k
                    u = self._uzel(ox, oz)
                    self.novy(st='volne', x=q[0], y=q[1], z=q[2], a=math.atan2(-q[4], q[3]), gx=ox, gz=oz, cesta=[tuple(self.U[u])] if u is not None else [], uzel=u, px=q[0], pz=q[2], py=q[1])
            elif t:
                for w in n['lide']:
                    if w.st == 'nastup': w.st, w.c = 'ceka', K['klid']
            else: n['posl'] = -1

    # --- zakládání a rušení
    def obnov(self, P, hodiny, dest=0.0, snih=0.0, vidi=None):
        l, R = hodiny.mistni(), self.R
        o = hodiny.obdobi()
        self.dest, self.snih, self.zima = dest, snih, o > 1.55 or o < .55 or dest > .3
        self.mira = krivka(HODINY, l.hour + l.minute / 60) * (1 - .55 * min(1, dest * 1.4) - .28 * snih)
        prvni = self.kde is None or math.dist(self.kde, P) > 160
        if prvni or math.dist(self.kde, P) > 30:
            self.kde, self.blizko, self.kum, c = tuple(P), [], [], 0.0
            for h in self.H:
                if h.L < .3: continue
                d = math.hypot(h.mx - P[0], h.mz - P[2])
                if d > 260 + h.L * .5: continue
                c += h.L * (.35 if h.ty == 2 else 1) * (3.4 if d < 60 else 1.9 if d < 130 else .7)
                self.blizko.append((h.i, c))
                self.kum.append(c)
        vyska = max(0, P[1] - self.svet.vyska(P[0], P[2]) - 60)
        want, n = round(self.pocet * self.mira * max(0, 1 - vyska / 240)), 0
        for w in self.lide:
            if w.st != 'jde': continue
            d = math.hypot(w.x - P[0], w.z - P[2])
            if d > 290 or n > want + 5 and d > 120: w.mrtvy = True
            else: n += 1
        self.lide = [w for w in self.lide if not w.mrtvy]
        if not self.kum: return
        for _ in range((want - n) if prvni else min(6, want - n)):
            for _ in range(14):
                h = self.H[R.choices(self.blizko, cum_weights=self.kum)[0][0]]
                s = R.random() * h.L
                p = h.bod(s)
                d = math.hypot(p[0] - P[0], p[1] - P[2])
                y = self.svet.vyska(p[0], p[1])
                if d > 250 or not prvni and (d < 26 or d < 150 and vidi and vidi((p[0], y, p[1]))): continue
                w = self.novy(e=h.i, d=R.randrange(2), s=s, x=p[0], y=y, z=p[1])
                self._strana(w)
                w.lat = w.tl
                w.x, w.z = p[0] - p[3] * w.lat, p[1] + p[2] * w.lat
                break
        den = 8.5 < l.hour < 20.5 and dest < .1 and snih < .1 and not self.zima
        for i, (x, z, a) in enumerate(self.svet.chodniky['lavicky']):
            d = math.hypot(x - P[0], z - P[2])
            on, je = den and d < 170 and (i * 7919 + int(l.hour * 1.5) * 104729) % 97 < 41, self.lavicky.get(i)
            if on and not je and (d > 30 or prvni):
                b, k = a - math.pi / 2, (R.random() - .5) * .7
                self.lavicky[i] = self.novy(st='sedi', c=K['sedi'], x=x + math.cos(b) * k, z=z - math.sin(b) * k, y=self.svet.vyska(x, z), a=b - math.pi / 2, kdo=R.choice(self.vyber['z'] + self.vyber['t']))
            elif je and not on and d > 45:
                je.mrtvy = True
                del self.lavicky[i]
