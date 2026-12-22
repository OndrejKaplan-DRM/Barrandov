"""Čas, kalendář a poloha Slunce a Měsíce nad Prahou (bez závislosti na Unrealu)."""
import datetime as dt
import math

SIRKA, DELKA = math.radians(50.0305), 14.3795   # sídliště Barrandov
UTC = dt.timezone.utc


def posun(u):
    """Rozdíl proti UTC v hodinách: letní čas od poslední neděle března do poslední neděle října, 1:00 UTC."""
    def ned(m):
        d = dt.datetime(u.year, m, 31, 1, tzinfo=UTC)
        return d - dt.timedelta(days=(d.weekday() + 1) % 7)
    return 2 if ned(3) <= u < ned(10) else 1


def den_jr(m, d, tyden):
    """Druh dne v jízdním řádu: prac / so / ne (svátky jezdí jako neděle). tyden: 0 = pondělí."""
    if (m, d) in {(1, 1), (5, 1), (5, 8), (7, 5), (7, 6), (9, 28), (10, 28), (11, 17), (12, 24), (12, 25), (12, 26)}:
        return 'ne'
    return 'ne' if tyden == 6 else 'so' if tyden == 5 else 'prac'


class Hodiny:
    def __init__(self, mistni=None, rychlost=1.0):
        n = mistni or dt.datetime(2026, 6, 18, 17, 40)
        u = n.replace(tzinfo=UTC)
        self.u = u - dt.timedelta(hours=posun(u - dt.timedelta(hours=1)))
        self.rychlost, self.pauza = rychlost, False

    def posun_o(self, s):
        self.u += dt.timedelta(seconds=s)

    def nastav(self, hodina=None, mesic=None, den=None):
        l = self.mistni()
        n = l.replace(month=mesic or l.month, day=min(den or l.day, 28 if (mesic or l.month) == 2 else 30))
        if hodina is not None:
            n = n.replace(hour=0, minute=0, second=0, microsecond=0) + dt.timedelta(hours=hodina)
        n = n.replace(tzinfo=UTC)
        self.u = n - dt.timedelta(hours=posun(n - dt.timedelta(hours=1)))

    def mistni(self):
        return (self.u + dt.timedelta(hours=posun(self.u))).replace(tzinfo=None)

    def sekunda(self):
        l = self.mistni()
        return l.hour * 3600 + l.minute * 60 + l.second + l.microsecond * 1e-6

    def hodina(self):
        return self.sekunda() / 3600

    def obdobi(self):
        """0 jaro, 1 léto, 2 podzim, 3 zima; plynulé přechody."""
        l = self.mistni()
        t = l.month - 1 + l.day / 30.5
        if t < 1.9: return 3.0
        if t < 3.0: return 3 + (t - 1.9) / 1.1 if t < 2.99 else 0.0
        if t < 4.6: return 0.0
        if t < 5.4: return (t - 4.6) / .8
        if t < 8.6: return 1.0
        if t < 9.6: return 1 + (t - 8.6)
        if t < 10.5: return 2.0
        if t < 11.2: return 2 + (t - 10.5) / .7
        return 3.0

    # --- obloha: směr k tělesu jako (azimut od severu po směru hodin, výška) v radiánech
    def _dny(self):
        return (self.u - dt.datetime(2000, 1, 1, 12, tzinfo=UTC)).total_seconds() / 86400

    def _obzor(self, ra, dec, d):
        lst = math.radians((280.46061837 + 360.98564736629 * d + DELKA) % 360)
        H = lst - ra
        alt = math.asin(math.sin(SIRKA) * math.sin(dec) + math.cos(SIRKA) * math.cos(dec) * math.cos(H))
        az = math.atan2(-math.sin(H), math.tan(dec) * math.cos(SIRKA) - math.sin(SIRKA) * math.cos(H))
        return az % (2 * math.pi), alt

    def slunce(self):
        d = self._dny()
        g, q = math.radians((357.529 + .98560028 * d) % 360), (280.459 + .98564736 * d) % 360
        L = math.radians(q + 1.915 * math.sin(g) + .020 * math.sin(2 * g))
        e = math.radians(23.439 - .00000036 * d)
        return self._obzor(math.atan2(math.cos(e) * math.sin(L), math.cos(L)), math.asin(math.sin(e) * math.sin(L)), d)

    def mesic(self):
        d = self._dny()
        L, M, F = (math.radians(v % 360) for v in (218.316 + 13.176396 * d, 134.963 + 13.064993 * d, 93.272 + 13.229350 * d))
        l, b, e = L + math.radians(6.289) * math.sin(M), math.radians(5.128) * math.sin(F), math.radians(23.439)
        ra = math.atan2(math.sin(l) * math.cos(e) - math.tan(b) * math.sin(e), math.cos(l))
        dec = math.asin(math.sin(b) * math.cos(e) + math.cos(b) * math.sin(e) * math.sin(l))
        return self._obzor(ra, dec, d)

    def faze_mesice(self):
        """Osvětlená část kotouče 0–1."""
        return .5 - .5 * math.cos(2 * math.pi * ((self._dny() - 5.597) % 29.530588) / 29.530588)
