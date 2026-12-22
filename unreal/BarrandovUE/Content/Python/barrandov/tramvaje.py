"""Tramvaje podle jízdního řádu PID. Poloha je čistou funkcí času, čas jde libovolně posouvat."""
import bisect
import datetime as dt
import math

from .hodiny import den_jr

STANI = 21  # běžná doba stání v zastávce, s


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
    __slots__ = ('id', 'linka', 'p', 't0', 't1', 'o', 'cil', 'druh', 'vuz')


class Vuz:
    """Tramvaj na trati v daném okamžiku."""
    __slots__ = ('id', 'linka', 'cil', 'p', 's', 'v', 'stoji', 'dvere', 'i', 'nx', 'stara', 'smycka', 'cislo')


class Tramvaje:
    DALSI = {'B': 'LS', 'LS': 'A', 'D': 'LB', 'LB': 'C'}
    PRED = {'A': 'LS', 'LS': 'B', 'C': 'LB', 'LB': 'D'}

    def __init__(self, svet):
        self.P, self.cile = svet.trate, svet.jr['cile']
        self.dny = {d: self._priprav(j) for d, j in svet.jr['jr'].items()}
        self.seznam, self.smycky, self.ls = [], {}, None

    def _priprav(self, J):
        tr = []
        for i, (l, p, t0, o, h) in enumerate(J):
            s = Spoj()
            s.id, s.linka, s.p, s.t0, s.o, s.t1, s.cil, s.druh, s.vuz = i, l, p, t0, o, t0 + o[-1], h, None, None
            tr.append(s)
        obraty = []
        for pr, od, sm in (('B', 'A', 'LS'), ('D', 'C', 'LB')):
            dep, vzato = sorted((t for t in tr if t.p == od), key=lambda t: t.t0), set()
            for t in sorted((t for t in tr if t.p == pr), key=lambda t: t.t1):
                d = next((d for d in dep if d.id not in vzato and d.linka == t.linka and d.t0 >= t.t1 + 90), None)
                if d and d.t0 - t.t1 < 3600:
                    vzato.add(d.id)
                    if t.druh is None: t.druh, t.vuz = h01(t.id, 5), 9100 + int(h01(t.id, 9) * 250)
                    d.druh, d.vuz = t.druh, t.vuz
                    obraty.append((t.t1 + STANI + 4, d.t0 - 38, 100000 + t.id, sm, t))
        for t in tr:
            if t.druh is None: t.druh, t.vuz = h01(t.id, 5), 9100 + int(h01(t.id, 9) * 250)
        obraty.sort(key=lambda q: q[0])
        return tr, obraty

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

    def _stav(self, t, now, idp):
        P = self.P[t.p]
        st, o, n, rel = P.stops, t.o, len(t.o), now - t.t0
        w = Vuz()
        w.id, w.linka, w.cil, w.p, w.stara, w.smycka, w.cislo, w.v, w.stoji, w.dvere = t.id + idp, t.linka, t.cil, t.p, t.druh > .74, False, t.vuz, 0.0, True, 0
        if rel < 0:
            w.s, w.i, w.nx, w.dvere = max(st[0], 0), 0, 0, 1 if -30 < rel < -4 else 0
            return w
        i = 0
        while i < n - 1 and o[i + 1] <= rel: i += 1
        if i >= n - 1:
            w.s, w.i, w.nx, w.dvere = min(st[n - 1], P.L), n - 1, n - 1, 1 if rel - o[n - 1] < STANI - 6 else 0
            return w
        D, usek = st[i + 1] - st[i], o[i + 1] - o[i]
        dw = 0 if i == n - 2 else min(STANI, usek * .42)
        T, r = usek - dw, rel - o[i]
        q, v = jizda(D, T, r)
        w.s, w.v, w.i, w.nx, w.stoji = min(st[i] + q, P.L), v, i, i + 1, r >= T
        w.dvere = 1 if w.stoji and r - T > 1.5 and usek - r > 4 else 0
        return w

    def krok(self, hodiny, dt_):
        l, sec = hodiny.mistni(), hodiny.sekunda()
        vc = l - dt.timedelta(days=1)
        dnes, vcera = self.dny[den_jr(l.month, l.day, l.weekday())], self.dny[den_jr(vc.month, vc.day, vc.weekday())]
        L, skok = [], self.ls is None or abs(sec - self.ls) > 30
        self.ls = sec
        for (tr, obraty), now, off in ((dnes, sec, 0), (vcera, sec + 86400, 500000)):
            for t in tr:
                if t.t0 - 38 <= now <= t.t1 + STANI + 4: L.append(self._stav(t, now, off))
            akt = sorted((p for p in obraty if p[0] < now < p[1]), key=lambda p: p[1])
            for i, (ta, td, pid, sm, t) in enumerate(akt):
                pid += off
                delka, jede = self.P[sm].L, td - now < 26
                cil = delka if jede else max(34, delka * .66 - i * 35)
                s = self.smycky.get(pid)
                if s is None or skok: s = 0 if now - ta < 12 else cil
                d = cil - s
                v = min(6.5, max(0, d) * .45 + (.25 if d > .05 else 0))
                s = min(cil, s + v * dt_)
                self.smycky[pid] = s
                w = Vuz()
                w.id, w.linka, w.cil, w.p, w.s, w.v, w.stoji, w.dvere, w.i, w.nx, w.stara, w.smycka, w.cislo = pid, t.linka, t.cil, sm, s, v if d > .05 else 0, d < .1, 0, 0, 0, t.druh > .74, True, t.vuz
                L.append(w)
        if len(self.smycky) > 80: self.smycky.clear()
        self.seznam = L
        return L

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
        """Blíží se k bodu s koleje k tramvaj? Pro přejezdy a přechody."""
        for t in self.seznam:
            if t.p != k: continue
            d = s - t.s
            if -34 < d < max(22, t.v * 5.5) and (t.v > .4 or (-33 < d < 6 and not t.stoji) or -31 < d < 3): return True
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
