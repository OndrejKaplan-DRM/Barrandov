"""Slunce, Měsíc, atmosféra, mraky, mlha a expozice; výpočet světla podle času a počasí."""
import math

import unreal

from .materialy import material
from .spolecne import nastav, sub

POCASI = {   # oblačnost 0–1, zataženo 0–1, déšť, sníh, dohled km, vítr m/s
    'jasno': dict(obl=.10, zat=0, dest=0, snih=0, dohled=60, vitr=2.0),
    'polojasno': dict(obl=.45, zat=0, dest=0, snih=0, dohled=45, vitr=3.5),
    'zatazeno': dict(obl=.95, zat=1, dest=0, snih=0, dohled=18, vitr=4.0),
    'dest': dict(obl=1, zat=1, dest=.65, snih=0, dohled=6, vitr=6.0),
    'bourka': dict(obl=1, zat=1, dest=1, snih=0, dohled=3.5, vitr=10.0),
    'snezeni': dict(obl=1, zat=1, dest=0, snih=.8, dohled=2.2, vitr=3.0),
    'mlha': dict(obl=.8, zat=.8, dest=0, snih=0, dohled=.28, vitr=.6)}


def hladce(a, b, x):
    x = min(1, max(0, (x - a) / (b - a)))
    return x * x * (3 - 2 * x)


def znacka(a, jmeno, slozka='Obloha'):
    a.set_actor_label(jmeno)
    a.set_folder_path('Barrandov/' + slozka)
    a.set_editor_property('tags', ['Barrandov', 'B:' + jmeno])
    return a


def slozka_svetla(a, trida):
    return a.get_component_by_class(trida)


def postav():
    """Založí osvětlení do otevřené mapy."""
    E, V, R = sub(unreal.EditorActorSubsystem), unreal.Vector, unreal.Rotator
    s = znacka(E.spawn_actor_from_class(unreal.DirectionalLight, V(0, 0, 60000), R(0, -40, 0)), 'Slunce')
    c = slozka_svetla(s, unreal.DirectionalLightComponent)
    c.set_mobility(unreal.ComponentMobility.MOVABLE)
    nastav(c, atmosphere_sun_light=True, atmosphere_sun_light_index=0, light_source_angle=.5357, cast_cloud_shadows=True, cloud_shadow_extent=12.0, intensity=110000.0, dynamic_shadow_distance_movable_light=60000.0)
    m = znacka(E.spawn_actor_from_class(unreal.DirectionalLight, V(0, 0, 61000), R(0, -40, 0)), 'Mesic')
    c = slozka_svetla(m, unreal.DirectionalLightComponent)
    c.set_mobility(unreal.ComponentMobility.MOVABLE)
    nastav(c, atmosphere_sun_light=True, atmosphere_sun_light_index=1, light_source_angle=.52, intensity=0.0, light_color=unreal.Color(r=205, g=220, b=255, a=255))
    znacka(E.spawn_actor_from_class(unreal.SkyAtmosphere, V(0, 0, 0)), 'Atmosfera')
    o = znacka(E.spawn_actor_from_class(unreal.SkyLight, V(0, 0, 62000)), 'SvetloOblohy')
    c = slozka_svetla(o, unreal.SkyLightComponent)
    c.set_mobility(unreal.ComponentMobility.MOVABLE)
    nastav(c, real_time_capture=True, intensity=1.0, lower_hemisphere_is_black=False)
    f = znacka(E.spawn_actor_from_class(unreal.ExponentialHeightFog, V(0, 0, 0)), 'Mlha')
    c = slozka_svetla(f, unreal.ExponentialHeightFogComponent)
    nastav(c, fog_density=.004, fog_height_falloff=.06, enable_volumetric_fog=True, volumetric_fog_scattering_distribution=.45, volumetric_fog_distance=30000.0)
    a = znacka(E.spawn_actor_from_class(unreal.VolumetricCloud, V(0, 0, 0)), 'Mraky')
    nastav(slozka_svetla(a, unreal.VolumetricCloudComponent), layer_bottom_altitude=1.4, layer_height=2.6, material=material('M_Mraky'))
    p = znacka(E.spawn_actor_from_class(unreal.PostProcessVolume, V(0, 0, 0)), 'Expozice')
    nastav(p, unbound=True)
    q = p.get_editor_property('settings')
    for k, v in dict(auto_exposure_method=unreal.AutoExposureMethod.AEM_HISTOGRAM, auto_exposure_min_brightness=-1.5, auto_exposure_max_brightness=14.5, auto_exposure_bias=.35, auto_exposure_speed_up=2.5, auto_exposure_speed_down=1.2, bloom_intensity=.45, vignette_intensity=.25, film_grain_intensity=.08, motion_blur_amount=.35, ambient_occlusion_intensity=.6).items():
        nastav(q, **{'override_' + k: True, k: v})
    p.set_editor_property('settings', q)


class Obloha:
    """Řídí světlo za běhu. Aktéry hledá podle značek, takže funguje v editoru i při spuštěné hře."""

    def __init__(self):
        self.w, self.cil = dict(POCASI['polojasno']), 'polojasno'
        self.mokro = self.louze = self.snih = 0.0
        self.blesk, self.dalsi, self.noc, self.okna = 0.0, 8.0, 0.0, 0.0

    def nastav_pocasi(self, jmeno, hned=False):
        self.cil = jmeno
        if hned:
            w = POCASI[jmeno]
            self.w, self.mokro, self.louze, self.snih = dict(w), 1.0 if w['dest'] else 0.0, .75 if w['dest'] else 0.0, .85 if w['snih'] else 0.0

    def krok(self, dt, sim_dt, hod, R):
        """Posune počasí a vrátí slovník hodnot pro materiály a světla."""
        w, c = self.w, POCASI[self.cil]
        k = 1 - math.exp(-dt / 6)
        for q in w: w[q] += (c[q] - w[q]) * k
        az, v = hod.slunce()
        maz, mv = hod.mesic()
        self.mokro = min(1, max(0, self.mokro + sim_dt * (w['dest'] / 40 if w['dest'] > .05 else -(1 / 420 if v > .1 else 1 / 1500) * (1 - w['zat'] * .7))))
        self.louze = min(1, max(0, self.louze + sim_dt * (w['dest'] / 70 if w['dest'] > .05 else -1 / 900)))
        self.snih = min(1, max(0, self.snih + sim_dt * (w['snih'] / 110 if w['snih'] > .05 else -1 / (9000 if hod.obdobi() > 2.5 else 240))))
        self.noc = 1 - hladce(-.10, .035, v)
        o = hod.obdobi()
        podzim, zima = max(0, 1 - abs(o - 2)), max(0, 1 - abs(o - 3)) if o <= 3 else max(0, 4 - o)
        holo = hladce(2.25, 2.9, o) if o <= 3 else max(0, 4 - o)
        h = hod.hodina()
        T = ((0, .20), (1, .09), (4, .03), (5.2, .10), (6.5, .34), (8, .22), (9, .06), (15, .05), (17, .38), (19, .62), (21, .66), (22.5, .48), (24, .20))
        s = next(p + (q - p) * (h - a) / (b - a) for (a, p), (b, q) in zip(T, T[1:]) if a <= h <= b)
        self.okna = s * max(self.noc, .12 + .3 * w['zat'])
        # oblohový jas v nitech pro déšť a sníh, hrubý odhad
        jas = max(.02, 6500 * hladce(-.12, .9, v) * (1 - .55 * w['zat']))
        self.blesk = max(0, self.blesk - dt * 5)
        if self.cil == 'bourka':
            self.dalsi -= dt
            if self.dalsi < 0: self.dalsi, self.blesk = 4 + R.random() * 11, 1.0
        smer = 1.9
        return dict(az=az, v=v, maz=maz, mv=mv, faze=hod.faze_mesice(), w=w,
                    mpc=dict(Mokro=self.mokro, Louze=self.louze, Snih=self.snih, Podzim=podzim, Zima=zima, Holo=holo, Noc=self.noc, Den=hladce(-.05, .35, v) * (1 - .45 * w['zat']), Okna=self.okna, VitrX=math.cos(smer) * w['vitr'], VitrY=math.sin(smer) * w['vitr'], Jas=jas * .22 + 900 * self.blesk, Dest=w['dest'], SnehPada=w['snih'], Hvezdy=self.noc * (1 - w['zat']) * .9,
                             Oblacnost=w['obl'], Zatazeno=w['zat'], MrakSpod=1400 - 750 * w['zat'], MrakVyska=2600 - 1500 * w['zat']))

    @staticmethod
    def rotace(az, v):
        """Směr, kterým světlo svítí: opak směru k tělesu; azimut od severu, sever je −Y."""
        x, y, z = math.sin(az) * math.cos(v), -math.cos(az) * math.cos(v), math.sin(v)
        return unreal.Rotator(roll=0.0, pitch=-math.degrees(math.asin(z)), yaw=math.degrees(math.atan2(-y, -x)))

    def pouzij(self, svet, h):
        """Přenese hodnoty do světa. svet: Aktéři ze jadro.py."""
        w = h['w']
        c = svet.slozka('Slunce', unreal.DirectionalLightComponent)
        if c:
            svet.akter('Slunce').set_actor_rotation(self.rotace(h['az'], h['v']), True)
            c.set_intensity(max(0, 118000 * hladce(-.06, .03, h['v']) * (1 - .35 * w['zat'])))
        c = svet.slozka('Mesic', unreal.DirectionalLightComponent)
        if c:
            svet.akter('Mesic').set_actor_rotation(self.rotace(h['maz'], h['mv']), True)
            c.set_intensity(.32 * h['faze'] * hladce(-.03, .08, h['mv']) * hladce(.05, -.12, h['v']) * (1 - .97 * w['zat']) + 6000 * self.blesk)
        c = svet.slozka('SvetloOblohy', unreal.SkyLightComponent)
        if c: c.set_intensity(1.0 + .35 * w['zat'] * (1 - self.noc))
        c = svet.slozka('Mlha', unreal.ExponentialHeightFogComponent)
        if c:
            c.set_fog_density(min(1.6, .16 / w['dohled'] + .25 * max(0, .5 - w['dohled'])))
            c.set_fog_height_falloff(.05 if w['dohled'] > 1 else .12)
        c = svet.slozka('Mraky', unreal.VolumetricCloudComponent)
        if c:
            c.set_layer_bottom_altitude(h['mpc']['MrakSpod'] / 1000)
            c.set_layer_height(h['mpc']['MrakVyska'] / 1000)
