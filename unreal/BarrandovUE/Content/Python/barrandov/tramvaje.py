"""Tramvaje podle jízdního řádu PID na skutečných kolejích. Poloha je funkce času a zpoždění spoje; zpoždění počítá `rozestupy.py`."""
import bisect
import datetime as dt
import math

from .hodiny import den_jr
from .rozestupy import ODSTAV, PREDEM, SMYCKY, STANI, Rozestupy, Zpozdeni

VMAX, VYJEZD = 16.4, 30   # kdo by podle řádu musel rychleji, raději se zpozdí [m/s]; kolik sekund předem vůz vyjíždí z odstavné koleje


def h01(a, b=0):
    x = ((a ^ 0x9e3779b9) * 0x85ebca6b ^ (b + 77) * 0xc2b2ae35) & 0xffffffff
    x ^= x >> 15
    x = (x * 0x2c1b3c6d) & 0xffffffff
    return ((x ^ x >> 13) & 0xffffffff) / 4294967296


def jizda(D, T, t):
    """Rozjezd, výběh a brzda mezi zastávkami: dráha a rychlost v čase t z T sekund."""
    if t <= 0: return 0.0, 0.0
    if t >= T: return D, 0.0
    a = 1.05
    q = T * T - 4 * D / a
    if q <= 0:
        u = t / T
        return D * u * u * (3 - 2 * u), D / T * 6 * u * (1 - u)
    v = a / 2 * (T - math.sqrt(q))
    ta = v / a
    if t < ta: return a * t * t / 2, a * t
    if t > T - ta: return D - a * (T - t) ** 2 / 2, a * (T - t)
    return v * (t - ta / 2), v


class Spoj:
    __slots__ = ('id', 'linka', 'p', 't0', 't1', 'o', 'cil', 'druh', 'vuz', 'obrat')


class Obrat:
    """Vůz, který po příjezdu čeká ve smyčce na svůj odjezd."""
    __slots__ = ('id', 'z', 'na', 'linka', 'cil', 'od', 'do', 'odjezd', 'p', 'druh', 'vuz')


class Vuz:
    """Tramvaj na trati v daném okamžiku. `V` je rychlost podle řádu, `v` skutečná."""
    __slots__ = ('id', 'linka', 'cil', 'p', 's', 'v', 'V', 'stoji', 'zbyva', 'dvere', 'i', 'nx', 'stara', 'smycka', 'cislo', 'spoj', 'ted', 'us', 'sm')


class Tramvaje:
    PRED = {'A': 'LS', 'LS': 'B', 'LS2': 'B', 'LS3': 'B', 'C': 'LB', 'LB': 'D', 'LB2': 'D', 'LB3': 'D'}
    DALSI = {'B': 'LS', 'LS': 'A', 'LS2': 'A', 'LS3': 'A', 'D': 'LB', 'LB': 'C', 'LB2': 'C', 'LB3': 'C'}

    def __init__(self, svet):
        self.P, self.cile = svet.trate, svet.jr['cile']
        self.seznam, self.smycky, self.zpozdeni, self.ls = [], {}, {}, None
        self.roz = Rozestupy(self)
        self.dny = {d: self._priprav(j) for d, j in svet.jr['jr'].items()}

    def _priprav(self, J):
        """Spáruje příjezdy a odjezdy na konečných a každému vozu přidělí odstavnou kolej."""
        tr = []
        for i, (l, p, t0, o, h) in enumerate(J):
            s = Spoj()
            s.id, s.linka, s.p, s.t0, s.o, s.t1, s.cil, s.druh, s.vuz, s.obrat = i, l, p, t0, o, t0 + o[-1], h, None, None, None
            tr.append(s)

        def vuz(t):
            if t.druh is None: t.druh, t.vuz = h01(t.id, 5), 9100 + int(h01(t.id, 9) * 250)
        obraty = []
        for pr, od, kol in SMYCKY:
            dep, vzato, L = sorted((t for t in tr if t.p == od), key=lambda t: t.t0), set(), []
            for t in sorted((t for t in tr if t.p == pr), key=lambda t: t.t1):
                d = next((d for d in dep if d.id not in vzato and d.linka == t.linka and d.t0 >= t.t1 + 90), None)
                if not d or d.t0 - t.t1 >= 3600: continue
                vzato.add(d.id)
                vuz(t)
                d.druh, d.vuz = t.druh, t.vuz
                q = Obrat()
                q.id, q.z, q.na, q.linka, q.cil, q.od, q.do, q.odjezd, q.druh, q.vuz = 100000 + t.id, t.id, d.id, t.linka, d.cil, t.t1 + STANI + 4, d.t0 - PREDEM, od, t.druh, t.vuz
                t.obrat = d.obrat = q
                L.append(q)
            L.sort(key=lambda q: q.od)
            self._odstav([k for k in kol if k in self.P], L)
            obraty += L
        for t in tr: vuz(t)
        obraty.sort(key=lambda q: q.od)
        return tr, obraty

    def _odstav(self, kol, L):
        """Vůz patří na kolej, ze které všichni před ním odjedou dřív než on; volné koleje se střídají podle linky."""
        n, ob = len(kol), [[] for _ in kol]
        misto = [max(1, int((self.roz.cista[k][1] - self.roz.cista[k][0]) / ODSTAV)) for k in kol]
        for p in L:
            V = [(j, [q for q in o if q.do > p.od]) for j, o in enumerate(ob)]
            ok = [v for v in V if len(v[1]) < misto[v[0]] and all(q.do < p.do for q in v[1])]
            j, o = min(ok or V, key=lambda v: (len(v[1]), (v[0] + int(p.linka)) % n))
            ob[j] = o + [p]
            p.p = kol[j]

    def bod(self, k, s):
        """Bod osy koleje ve vzdálenosti s: (x, y, z, značka); přechází přes navazující koleje."""
        p = self.P[k]
        while s < 0:
            k = self.PRED.get(k)
            if k is None: return None
            p = self.P[k]
            s += p.L
        while s > p.L:
            s -= p.L
            k = self.DALSI.get(k)
            if k is None: return None
            p = self.P[k]
        S = p.s
        a = bisect.bisect_right(S, s) - 1
        a = min(max(a, 0), len(S) - 2)
        t = (s - S[a]) / max(1e-6, S[a + 1] - S[a])
        return p.x[a] + (p.x[a + 1] - p.x[a]) * t, p.y[a] + (p.y[a + 1] - p.y[a]) * t, p.z[a] + (p.z[a + 1] - p.z[a]) * t, p.t[a]

    def usek(self, t, i, drive=None):
        """Úsek ze zastávky i do další: (začátek, délka, čas do odjezdu z ní, z toho jízda)."""
        st, o, dr = self.P[t.p].stops, t.o, drive or {}
        a = st[i] - dr.get(i, 0)
        D, cas = st[i + 1] - dr.get(i + 1, 0) - a, o[i + 1] - o[i]
        stani = 0 if i == len(o) - 2 else max(min(8, cas * .3), min(STANI, cas * .42, cas - D / VMAX - VMAX / 1.05))
        return a, D, cas, cas - stani

    def stav(self, t, now, w=None, drive=None):
        """Kde je spoj v čase `now` svých hodin; doplní vůz `w`, nebo založí nový."""
        P, o, n, rel = self.P[t.p], t.o, len(t.o), now - t.t0
        if w is None: w = Vuz()
        w.spoj, w.linka, w.cil, w.p, w.stara, w.smycka, w.cislo, w.sm = t, t.linka, t.cil, t.p, t.druh > .74, False, t.vuz, None
        w.v, w.stoji, w.dvere, w.zbyva = 0.0, True, 0, 0.0
        if rel < 0:
            w.s, w.i, w.nx, w.dvere, w.zbyva = P.stops[0], 0, 0, 1 if -30 < rel < -4 else 0, -rel
        else:
            i = max(0, bisect.bisect_right(o, rel) - 1)
            if i >= n - 1:
                w.s, w.i, w.nx, w.dvere = min(P.stops[n - 1] - (drive or {}).get(n - 1, 0), P.L), n - 1, n - 1, 1 if rel - o[n - 1] < STANI - 6 else 0
            else:
                a, D, cas, T = self.usek(t, i, drive)
                r = rel - o[i]
                q, w.v = jizda(D, T, r)
                w.s, w.i, w.nx, w.stoji = min(a + q, P.L), i, i + 1, r >= T
                w.zbyva = cas - r if w.stoji else 0.0
                w.dvere = 1 if w.stoji and r - T > 1.5 and cas - r > (2 if cas - T < 12 else 4) else 0
        w.V = w.v
        return w

    def krok(self, hodiny, dt_):
        l, sec = hodiny.mistni(), hodiny.sekunda()
        vc = l - dt.timedelta(days=1)
        dnes, vcera = self.dny[den_jr(l.month, l.day, l.weekday())], self.dny[den_jr(vc.month, vc.day, vc.weekday())]
        skok = self.ls is None or abs(sec - self.ls) > 30
        self.ls = sec
        if skok:
            self.smycky.clear()
            self.zpozdeni.clear()
        L = self.seznam = []
        for (tr, obraty), now, off in ((dnes, sec, 0), (vcera, sec + 86400, 500000)):
            self._smycky(obraty, now, off, dt_, skok)
            for t in tr:
                if now < t.t0 - PREDEM: continue
                pid = t.id + off
                z = self.zpozdeni.get(pid)
                te = now - z.d if z else now
                if te > t.t1 + STANI + 4:
                    if z and (t.obrat is None or t.obrat.id + off in self.smycky): del self.zpozdeni[pid]
                    continue
                if te < t.t0 - PREDEM or self._ceka(t, off, now): continue
                w = self.stav(t, te, None, z.drive if z else None)
                w.id, w.ted = pid, now
                if z: w.v *= z.r
                L.append(w)
        for w in L: w.us = self.roz.useky(w)
        if skok: self.roz.rozestav()
        self.roz.krok(dt_)
        return self.seznam

    def _ceka(self, t, off, now):
        """Odjezd z konečné smí začít, až jeho vůz dojel ze smyčky k zastávce."""
        p = t.obrat
        if p is None or p.na != t.id: return False
        s = self.smycky.get(p.id + off)
        if s: return not s['konec']
        z = self.zpozdeni.get(p.z + off)
        return now - (z.d if z else 0) <= p.od

    def _smycky(self, obraty, now, off, dt_, skok):
        """Vozy ve smyčkách: z příjezdové zastávky na odstavnou kolej, posun ve frontě a přistavení k odjezdu."""
        A = []
        for p in obraty:
            pid = p.id + off
            if now <= p.od: break
            if now > p.do + 1800:
                self.smycky.pop(pid, None)
                continue
            q = self.smycky.get(pid)
            if q and q['konec']: continue
            if skok and now >= p.do:                     # po skoku v čase: tenhle už odjel
                self.smycky[pid] = {'konec': True}
                continue
            if q is None:
                z = self.zpozdeni.get(p.z + off)
                if now <= p.od + (z.d if z else 0): continue
                q = self.smycky[pid] = {'s': None if skok and now - p.od > 8 else -max((0, *z.drive.values())) if z else 0.0, 'v': 0.0, 'max': 99, 'konec': False}
            A.append((p, q, pid))
        for p, q, pid in A:
            L, (od, do) = self.P[p.p].L, self.roz.cista[p.p]
            pred = sum(r.p == p.p and r.do < p.do for r, _, _ in A)
            jede = p.do - now < VYJEZD and not pred
            cil = L + min(0, self.P[p.odjezd].stops[0]) if jede else max(od + 32, do - pred * ODSTAV)
            if q['s'] is None: q['s'] = cil
            d = max(0, cil - q['s'])
            q['v'] = min(5, math.sqrt(1.6 * d) + (.12 if d > .05 else 0), q['max'], q['v'] + .9 * dt_)
            q['s'] = min(cil, q['s'] + q['v'] * dt_)
            if jede and now >= p.do and d < .4:
                q['konec'] = True
                if now - p.do > .5: self.zpozdeni[p.na + off] = Zpozdeni(now - p.do)
                continue
            w = Vuz()
            w.id, w.linka, w.cil, w.p, w.s, w.v, w.V, w.stoji, w.zbyva, w.dvere, w.i, w.nx = pid, p.linka, p.cil, p.p, q['s'], q['v'] if d > .05 else 0.0, q['v'], d < .1, 0.0, 0, 0, 0
            w.stara, w.smycka, w.cislo, w.spoj, w.ted, w.sm = p.druh > .74, True, p.vuz, p, now, q
            self.seznam.append(w)

    @staticmethod
    def dily(w):
        """Články vozu: (druh, vzdálenost středu od čela, půlrozteč, otočení). Zadní článek je zrcadlový, dveře má vpravo ve směru jízdy."""
        if w.stara: return (('tram_old', 6.95, 3.2, 0), ('tram_old', 21.75, 3.2, 0))
        return (('tram_cab', 5.3, 3.4, 0), ('tram_mid', 15.42, 2.6, 0), ('tram_cab2', 25.54, 3.4, 0))

    def polohy(self, w):
        """Polohy článků: [(druh, x, y, z, kurz, sklon, otočení)], kurz jako atan2(-dz, dx)."""
        o = []
        for k, f, b, r in self.dily(w):
            a, q = self.bod(w.p, w.s - f + b), self.bod(w.p, w.s - f - b)
            if not a or not q: continue
            dx, dz = a[0] - q[0], a[2] - q[2]
            o.append((k, (a[0] + q[0]) / 2, (a[1] + q[1]) / 2, (a[2] + q[2]) / 2, math.atan2(-dz, dx), math.atan2(a[1] - q[1], math.hypot(dx, dz)), r))
        return o

    def blizi_se(self, k, s):
        """Blíží se k bodu s koleje k tramvaj, nebo na něm stojí? Pro přejezdy a přechody."""
        if k == 'C': k, s = 'A', self.roz.posun_c + s
        elif k == 'D': k = 'B'
        for t in self.seznam:
            for uk, a, b, celo in t.us:
                if uk != k: continue
                d = s - b
                if d < a - b - 3: continue
                if d < 3 or celo and d < max(22, t.v * 5.5) and (t.v > .4 or d < 6 and not t.stoji): return True
        return False

    def dvere(self, w):
        """Středy dveří na pravé straně: (x, y, z, nx, nz)."""
        o = []
        for f in ((2.3, 6.95, 11.6, 17.1, 21.75, 26.4) if w.stara else (2.95, 6.2, 9.2, 13.02, 17.82, 21.64, 24.64, 27.89)):
            a, b = self.bod(w.p, w.s - f + .5), self.bod(w.p, w.s - f - .5)
            if not a or not b: continue
            dx, dz = a[0] - b[0], a[2] - b[2]
            l = math.hypot(dx, dz) or 1
            rx, rz = -dz / l, dx / l
            o.append(((a[0] + b[0]) / 2 + rx * 1.15, a[1] + .17, (a[2] + b[2]) / 2 + rz * 1.15, rx, rz))
        return o
