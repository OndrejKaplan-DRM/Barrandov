"""Data světa: terén, trať, silniční a pěší síť, jízdní řády.

Souřadnice simulace: x na východ, z na jih, y nahoru, vše v metrech od počátku
(UTM 33N 455400 E, 5542500 N, 300 m n. m.). Unreal: X = 100·x, Y = 100·z, Z = 100·y.
Modul nezávisí na Unrealu, jde zkoušet v obyčejném Pythonu.
"""
import array
import gzip
import json
import math
import os

X0, Z0, KROK, SIRKA, HLOUBKA = -1664.0, -768.0, 2.0, 1537, 897


def nacti_json(koren, jmeno):
    with open(os.path.join(koren, jmeno + '.json'), encoding='utf-8') as f:
        return json.load(f)


class Trat:
    """Jedna kolej: lomená čára s délkou, zastávkami a značkami T (tunel), M (most)."""

    def __init__(self, klic, d):
        self.klic, self.x, self.z, self.y, self.t = klic, d['x'], d['z'], d['y'], d['t']
        self.stops, self.names = d['stops'], d['names']
        s, c = 0.0, [0.0]
        for i in range(1, len(self.x)):
            s += math.hypot(self.x[i] - self.x[i - 1], self.z[i] - self.z[i - 1])
            c.append(s)
        self.s, self.L = c, s


class Svet:
    def __init__(self, koren):
        self.koren = koren
        with gzip.open(os.path.join(koren, 'vysky.i16.gz')) as f:
            self.vysky = array.array('h')
            self.vysky.frombytes(f.read())
        self.trate = {k: Trat(k, v) for k, v in nacti_json(koren, 'trat').items()}
        self.jr = nacti_json(koren, 'jizdnirad')
        self.pruhy = nacti_json(koren, 'pruhy')
        self.sit = nacti_json(koren, 'sit')
        self.chodniky = nacti_json(koren, 'chodniky')
        self.lide = nacti_json(koren, 'lide')

    def vyska(self, x, z):
        """Výška terénu v metrech, dvojlineárně z mřížky 2 m."""
        u, v = (x - X0) / KROK, (z - Z0) / KROK
        u = 0.0 if u < 0 else SIRKA - 1.001 if u > SIRKA - 1.001 else u
        v = 0.0 if v < 0 else HLOUBKA - 1.001 if v > HLOUBKA - 1.001 else v
        i, j = int(u), int(v)
        a, b, k, H = u - i, v - j, j * SIRKA + i, self.vysky
        return ((H[k] * (1 - a) + H[k + 1] * a) * (1 - b) + (H[k + SIRKA] * (1 - a) + H[k + SIRKA + 1] * a) * b + 32768) * .005 - 150
