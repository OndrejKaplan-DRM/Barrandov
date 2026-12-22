"""Živá simulace v editoru: čas, počasí, tramvaje, auta, lidé, světla a kamery.

Běží v pravidelném volání z editoru. Funguje v náhledu editoru i po stisku Play (Python z editoru běží dál).
"""
import bisect
import json
import math
import os
import random
import time
import unicodedata

import unreal

from . import obloha as ob
from .hodiny import Hodiny
from .chodci import Chodci
from .data import Svet
from .provoz import Provoz
from .spolecne import HRA, ZDROJ, nacti, sub, zapis
from .tramvaje import Tramvaje

V, ROT = unreal.Vector, unreal.Rotator
STUPNE = 180 / math.pi
KROK = .1            # krok dopravy a chodců v sekundách; mezi kroky se poloha prokládá


class Akteri:
    """Aktéři jednoho světa (editor nebo spuštěná hra) podle značek."""

    def __init__(self, world):
        self.world, self._a, self._c = world, {}, {}
        self.volni, self.dyn = {}, {}
        for a in unreal.GameplayStatics.get_all_actors_with_tag(world, 'B:dyn'):
            j = next(str(t)[4:] for t in a.tags if str(t).startswith('dyn:'))
            self.dyn.setdefault(j, []).append((a, a.static_mesh_component))
        self.volni = {j: list(L) for j, L in self.dyn.items()}
        self.lampy = [(a.get_actor_location(), a.get_component_by_class(unreal.SpotLightComponent)) for a in unreal.GameplayStatics.get_all_actors_with_tag(world, 'B:Lampa')]
        self.lampy_sviti = None
        zn = lambda a, p: next(int(str(t)[2:]) for t in a.tags if str(t).startswith(p))
        self.semafory = [[a.static_mesh_component, zn(a, 'u:'), zn(a, 'p:'), None] for a in unreal.GameplayStatics.get_all_actors_with_tag(world, 'B:Semafor')]

    def akter(self, j):
        if j not in self._a:
            L = unreal.GameplayStatics.get_all_actors_with_tag(self.world, 'B:' + j)
            self._a[j] = L[0] if len(L) else None
        return self._a[j]

    def slozka(self, j, trida):
        if j not in self._c:
            a = self.akter(j)
            self._c[j] = a.get_component_by_class(trida) if a else None
        return self._c[j]

    def vezmi(self, j):
        L = self.volni.get(j)
        return L.pop() if L else None

    def vrat(self, j, x):
        x[0].set_actor_location(V(0, 0, -150000), False, True)
        self.volni[j].append(x)

    def uklid(self):
        for j, L in self.dyn.items():
            for i, (a, _) in enumerate(L): a.set_actor_location(V(i * 700.0, 0, -150000), False, True)
        self.volni = {j: list(L) for j, L in self.dyn.items()}


def smichej(a, b, t):
    return a + (b - a) * t


def uhel_mezi(a, b, t):
    d = (b - a + math.pi) % (2 * math.pi) - math.pi
    return a + d * t


class Simulace:
    def __init__(self):
        self.hod, self.svet, self.R = Hodiny(), Svet(ZDROJ), random.Random()
        self.tram = Tramvaje(self.svet)
        self.provoz = Provoz(self.svet, self.tram, 150)
        self.chodci = Chodci(self.svet, self.tram, self.provoz, 240)
        self.obloha, self.sada = ob.Obloha(), nacti(HRA + '/Materialy/M_Stav')
        self.akteri, self.zbytek, self.zbytek_lide, self.t, self.obnova, self.svetla, self.cas_svetla = None, 0.0, KROK / 2, 0.0, 0.0, None, 0.0
        self.kde, self.minule, self.kamera, self.stav_kam = (0, 60, 0), None, 'volna', {}
        self.vozy, self.lide, self.ms, self.chyb, self.handle = {}, {}, 0.0, 0, None
        self.obloha.nastav_pocasi('polojasno', True)

    # --- běh
    def start(self):
        if self.handle is None:
            self.handle = unreal.register_slate_post_tick_callback(self.tik)
            sub(unreal.LevelEditorSubsystem).editor_set_viewport_realtime(True)
            zapis('simulace běží')

    def stop(self):
        if self.handle is not None:
            unreal.unregister_slate_post_tick_callback(self.handle)
            self.handle = None
            if self.akteri: self.akteri.uklid()
            self.vozy, self.lide, self.akteri = {}, {}, None
            zapis('simulace zastavena')

    def _world(self):
        s = sub(unreal.UnrealEditorSubsystem)
        return s.get_game_world() or s.get_editor_world()

    def tik(self, dt):
        try:
            t = time.perf_counter()
            self._tik(min(dt, .25))
            self.ms += ((time.perf_counter() - t) * 1000 - self.ms) * .05
            self.chyb = 0
        except Exception as e:  # noqa: BLE001 – chyba jednoho snímku nesmí shodit editor
            self.chyb += 1
            if self.chyb in (1, 30):
                import traceback
                zapis('chyba simulace: %s\n%s' % (e, traceback.format_exc()[-900:]), 'x')
            if self.chyb >= 30:
                zapis('simulace se po opakované chybě zastavila; spustíš ji znovu z nabídky Barrandov', 'x')
                self.stop()

    def _pohled(self, w):
        """Poloha a natočení kamery, kterou se právě díváme (metry, osy simulace)."""
        s = sub(unreal.UnrealEditorSubsystem)
        if s.get_game_world():
            c = unreal.GameplayStatics.get_player_camera_manager(w, 0)
            if c: return c.get_camera_location(), c.get_camera_rotation()
        return s.get_level_viewport_camera_info() or (V(0, 0, 6000), ROT())

    def _tik(self, dt):
        w = self._world()
        if w is None: return
        if self.akteri is None or self.akteri.world != w:
            self.akteri, self.vozy, self.lide, self.svetla, self.provoz.minule, self.chodci.kde = Akteri(w), {}, {}, None, None, None
        L, r = self._pohled(w)
        self.kde = P = (L.x / 100, L.z / 100, L.y / 100)
        y, p = math.radians(r.yaw), math.radians(r.pitch)
        f = (math.cos(y) * math.cos(p), math.sin(p), math.sin(y) * math.cos(p))
        vidi = lambda q: (q[0] - P[0]) * f[0] + (q[1] - P[1]) * f[1] + (q[2] - P[2]) * f[2] > .55 * math.dist(q, P)
        sdt = 0.0 if self.hod.pauza else dt * self.hod.rychlost
        self.t += dt
        self.hod.posun_o(sdt)
        self.tram.krok(self.hod, sdt)
        # doprava a chodci jedou nejvýš třikrát zrychleně, jinak by jezdili jako blázni
        # auta a lidé počítají v různých snímcích, ať se práce rozloží
        krok = min(sdt, dt * 3)
        self.zbytek += krok
        self.zbytek_lide += krok
        for _ in range(4):
            if self.zbytek < KROK: break
            self.zbytek -= KROK
            self.provoz.krok(KROK, self.hod.sekunda())
            for c in self.provoz.auta: c.p0, c.p1 = c.p1, self.provoz.poloha(c) + (c.ujeto,)
        for _ in range(4):
            if self.zbytek_lide < KROK: break
            self.zbytek_lide -= KROK
            self.chodci.krok(KROK)
            self.chodci.zastavky(KROK, P, getattr(self.chodci, 'mira', .5))
            for c in self.chodci.lide: c.p0, c.p1 = c.p1, (c.x, c.y, c.z, c.a or 0.0)
        self.zbytek, self.zbytek_lide = min(self.zbytek, KROK), min(self.zbytek_lide, KROK)
        self.obnova -= dt
        if self.obnova < 0:
            self.obnova = .5
            o = self.obloha.w
            self.provoz.obnov(P, self.hod, vidi)
            self.chodci.obnov(P, self.hod, o['dest'], self.obloha.snih, vidi)
        h = self.obloha.krok(dt, sdt, self.hod, self.R)
        self.cas_svetla -= dt
        if self.cas_svetla < 0 or self.obloha.blesk > 0:
            self.cas_svetla = .1
            self.obloha.pouzij(self.akteri, h)
            for k, v in h['mpc'].items(): unreal.MaterialLibrary.set_scalar_parameter_value(w, self.sada, k, float(v))
            self._lampy(P)
            for x in self.akteri.semafory:
                s = self.provoz.navestidlo(x[1], x[2])
                if s != x[3]:
                    x[3] = s
                    x[0].set_custom_primitive_data_float(0, float(s))
        for j in ('Srazky', 'Hvezdy'):
            a = self.akteri.akter(j)
            if a: a.set_actor_location(L, False, True)
        self._vozidla(min(1.0, self.zbytek / KROK), P)
        self._lide(min(1.0, self.zbytek_lide / KROK))
        self._kamera(w, dt, P)

    # --- převod do Unrealu
    def _dej(self, x, X, Y, Z, yaw, pitch=0.0):
        x[0].set_actor_location_and_rotation(V(X * 100, Z * 100, Y * 100), ROT(roll=0.0, pitch=pitch * STUPNE, yaw=-yaw * STUPNE), False, True)

    def _vozidla(self, t, P):
        A, vid, sviti = self.akteri, set(), self.obloha.noc > .3 or self.obloha.w['dohled'] < 5
        zaklad = 1.0 if sviti else .25
        for c in self.provoz.auta:
            if c.p1 is None or c.k is None: continue
            k = ('a', c.id)
            x = self.vozy.get(k)
            if x is None:
                x = A.vezmi('auto_' + c.k)
                if x is None: continue
                x = self.vozy[k] = [x[0], x[1], 'auto_' + c.k, None]
                b = c.barva
                x[1].set_custom_primitive_data_vector4(0, unreal.Vector4(b[0], b[1], b[2], 1))
            vid.add(k)
            q, p = c.p1, c.p0 or c.p1
            self._dej(x, smichej(p[0], q[0], t), smichej(p[1], q[1], t), smichej(p[2], q[2], t), uhel_mezi(p[3], q[3], t), smichej(p[4], q[4], t))
            s = (zaklad + (2 if c.ac < -.7 or c.v < .2 else 0), c.dvere)
            if x[3] != s:
                x[3] = s
                x[1].set_custom_primitive_data_float(5, s[0])
                x[1].set_custom_primitive_data_float(6, float(s[1]))
            if abs(q[0] - P[0]) + abs(q[2] - P[2]) < 130: x[1].set_custom_primitive_data_float(4, smichej(p[5], q[5], t) / .33 % 6.283185)
        for w in self.tram.seznam:
            for i, (d, X, Y, Z, kurz, sklon, ot) in enumerate(self.tram.polohy(w)):
                k = ('t', w.id, i)
                x = self.vozy.get(k)
                if x is None:
                    x = A.vezmi(d)
                    if x is None: continue
                    x = self.vozy[k] = [x[0], x[1], d, None]
                vid.add(k)
                self._dej(x, X, Y, Z, kurz + (math.pi if ot else 0), -sklon if ot else sklon)
                s = (zaklad if i == 0 else 2.0, w.dvere)      # vpředu světlomety, vzadu jen červená světla
                if x[3] != s:
                    x[3] = s
                    x[1].set_custom_primitive_data_float(5, s[0])
                    x[1].set_custom_primitive_data_float(6, float(s[1]) * (-1 if ot else 1))
        for k in [k for k in self.vozy if k not in vid]: A.vrat(self.vozy[k][2], self.vozy.pop(k))

    def _lide(self, t):
        A, vid = self.akteri, set()
        for c in self.chodci.lide:
            if c.p1 is None: continue
            x = self.lide.get(c.id)
            if x is None:
                j = 'clovek_%d' % c.kdo
                x = A.vezmi(j)
                if x is None: continue
                x = self.lide[c.id] = [x[0], x[1], j, None]
                x[0].set_actor_scale3d(V(c.mer, c.mer, c.mer))
            vid.add(c.id)
            q, p = c.p1, c.p0 or c.p1
            self._dej(x, smichej(p[0], q[0], t), smichej(p[1], q[1], t), smichej(p[2], q[2], t), uhel_mezi(p[3], q[3], t))
            if x[3] != c.klip:             # klip: řádek kostí v textuře, počet snímků, délka podle rychlosti chůze
                x[3] = c.klip
                r, n, d, v = self.svet.lide['lide'][c.kdo]['klipy'][c.klip]
                if v > .05 and c.v > .05: d *= v * c.mer / c.v
                x[1].set_custom_primitive_data_vector4(0, unreal.Vector4(r, n, d, c.seed * 40))
        for i in [i for i in self.lide if i not in vid]: A.vrat(self.lide[i][2], self.lide.pop(i))

    def _lampy(self, P):
        """Rozsvícené jsou jen lampy do 420 m od pozorovatele."""
        n = self.obloha.noc > .45
        k = (n, round(P[0] / 60), round(P[2] / 60)) if n else (False,)
        if k == self.svetla: return
        self.svetla = k
        for l, c in self.akteri.lampy: c.set_visibility(n and abs(l.x / 100 - P[0]) + abs(l.y / 100 - P[2]) < 560)

    # --- kamery
    ZABERY = (((640, 185, 330), (285, 112, 205), (-40, 4, -140), (-190, 4, -150), 15), ((128, 36, -128), (38, 21, -146), (16, 3, -236), (-62, 3, -214), 12), ((60, 1.75, -271), (49, 1.7, -263), (-60, 3.4, -222), (-66, 3.6, -214), 12), ((-840, 74, 470), (-985, 44, 432), (-1090, 5, 330), (-1150, 5, 300), 13), ((-360, 64, 330), (-470, 40, 262), (-520, 12, 120), (-600, 10, 110), 12), ((-160, 77, 130), (-128, 72, 112), (60, 5, -150), (70, 6, -150), 15), ((640, 92, -196), (772, 88, -268), (2000, -40, -930), (2100, -40, -960), 13))

    def _kamera(self, w, dt, P):
        if self.kamera == 'volna': return
        s, H = self.stav_kam, self.svet.vyska
        if self.kamera == 'kabina':
            v = next((v for v in self.tram.seznam if v.id == s.get('id')), None)
            if v is None or v.smycka:
                C = [v for v in self.tram.seznam if not v.smycka and v.v > 3] or [v for v in self.tram.seznam if not v.smycka]
                if not C: return
                B = {v.id: self.tram.bod(v.p, v.s) for v in C}
                v = min(C, key=lambda v: math.hypot(B[v.id][0] - P[0], B[v.id][2] - P[2]))
                s['id'] = v.id
            a, b = self.tram.bod(v.p, v.s + .4), self.tram.bod(v.p, v.s + 11)
            if not a or not b: return
            e, c = (a[0], a[1] + 2.05, a[2]), (b[0], b[1] + 1.75, b[2])
        else:
            i, t = s.get('i', 0), s.get('t', 0.0) + dt
            a, b, la, lb, d = self.ZABERY[i]
            if t > d: i, t = (i + 1) % len(self.ZABERY), 0.0
            s['i'], s['t'] = i, t
            a, b, la, lb, d = self.ZABERY[i]
            u = t / d
            u = u * u * (3 - 2 * u) * .5 + u * .5
            e, c = ([smichej(p[k], q[k], u) for k in range(3)] for p, q in ((a, b), (la, lb)))
            e[1] += H(e[0], e[2])
            c[1] += H(c[0], c[2])
        dx, dy, dz = c[0] - e[0], c[1] - e[1], c[2] - e[2]
        yaw, pitch = math.atan2(dz, dx) * STUPNE, math.atan2(dy, math.hypot(dx, dz)) * STUPNE
        if self.kamera == 'kabina':
            y0, p0 = s.get('y', yaw), s.get('p', pitch)
            k = 1 - math.exp(-dt * 5)
            yaw, pitch = y0 + ((yaw - y0 + 180) % 360 - 180) * k, p0 + (pitch - p0) * k
            s['y'], s['p'] = yaw, pitch
        self._postav_se(w, V(e[0] * 100, e[2] * 100, e[1] * 100), ROT(roll=0.0, pitch=pitch, yaw=yaw))

    @staticmethod
    def _postav_se(w, L, r):
        u = sub(unreal.UnrealEditorSubsystem)
        if u.get_game_world():
            p = unreal.GameplayStatics.get_player_controller(w, 0)
            q = p.get_controlled_pawn() if p else None
            if q: q.set_actor_location(L, False, True); p.set_control_rotation(r)
        else: u.set_level_viewport_camera_info(L, r)

    @staticmethod
    def _vchody():
        with open(os.path.join(ZDROJ, 'vchody.json'), encoding='utf-8') as f: return json.load(f)

    def adresa(self, text):
        """Postaví pozorovatele před vchod domu. Hledá v názvu ulice i v číslech, bez ohledu na háčky a velikost písmen."""
        bez = lambda s: ''.join(c for c in unicodedata.normalize('NFD', s.lower()) if unicodedata.category(c) != 'Mn')
        t = bez(text).replace('/', ' ').split()
        N = [(v, bez(v[0]).replace('/', ' ').split()) for v in self._vchody()]
        L = [v for v, s in N if t and all(any(q == p or (not q.isdigit() and p.startswith(q)) for p in s) for q in t)] or [v for v, s in N if t and all(any(p.startswith(q) for p in s) for q in t)]
        if not L: return 'Adresu „%s“ jsem nenašla.' % text
        n, x, y, z, a = min(L, key=lambda v: len(v[0]))
        a = math.radians(a)
        self.nastav_kameru('volna')
        w = self._world()
        self._postav_se(w, V(x + math.sin(a) * 900, y + math.cos(a) * 900, z + 175), ROT(roll=0.0, pitch=4.0, yaw=math.atan2(-math.cos(a), -math.sin(a)) * STUPNE))
        return n + ('' if len(L) == 1 else ' (vyhovuje i %d dalších vchodů)' % (len(L) - 1))

    def nastav_kameru(self, jak):
        self.kamera, self.stav_kam = jak, {}

    def zprava(self):
        l = self.hod.mistni()
        return '%s, %s · tramvají %d, aut %d, lidí %d · výpočet %.1f ms na snímek' % (l.strftime('%d. %m. %Y %H:%M'), self.obloha.cil, len(self.tram.seznam), len(self.provoz.auta), len(self.chodci.lide), self.ms)
