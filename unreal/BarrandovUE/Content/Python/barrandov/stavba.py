"""Postaví svět: textury, materiály, modely, mapu, instance, osvětlení a zásobu pohyblivých aktérů.

Stavba jde kdykoli přerušit a pustit znovu; hotové assety pozná podle značky verze a přeskočí je.
"""
import array
import glob
import gzip
import json
import math
import os
import time

import unreal

from . import geometrie, obloha, textury
from .materialy import instance as varianta, material, stav
from .shadery import MATERIALY
from .spolecne import CHYBY, HRA, KOREN, ZDROJ, Krok, aktualni, nacti, nastav, sub, uklid, uloz, zapis

SITE, MAPA = HRA + '/Site', HRA + '/Barrandov'
JEDNODUCHE = {'barva': 'M_Vrchol', 'okna': 'M_Okna', 'vrchol': 'M_Vrchol', 'svit': 'M_Svit', 'sklo': 'M_Sklo', 'plot': 'M_Plot', 'kolej': 'M_Kolej', 'lak': 'M_Lak', 'svetlo': 'M_Svetlo', 'brzda': 'M_Brzda', 'okno_vozu': 'M_OknoVozu', 'listi': 'M_Listi', 'voda': 'M_Voda', 'cisla': 'M_Cisla', 'semafor': 'M_Semafor'}
AUTA = ('hatch', 'kombi', 'suv', 'sedan', 'mpv', 'van')
# zásoba pohyblivých vozů a lidí; počty odpovídají nastavení v jadro.py
ZASOBA = {'auto_hatch': 70, 'auto_kombi': 48, 'auto_suv': 42, 'auto_sedan': 26, 'auto_mpv': 24, 'auto_van': 24, 'auto_bus': 14, 'tram_cab': 20, 'tram_cab2': 20, 'tram_mid': 20, 'tram_old': 20}
LIDI_NA_POSTAVU = 13


def json_(j):
    with open(os.path.join(ZDROJ, j + '.json'), encoding='utf-8') as f: return json.load(f)


def soubory(vzor):
    return sorted(os.path.basename(f).split('.')[0] for f in glob.glob(os.path.join(ZDROJ, 'site', vzor)))


def materialy_dilu(jmeno, dily):
    o, ij = [], '_'.join(jmeno.split('_')[1:])
    for d in dily:
        k = d[0]
        if k == 'zem': m = varianta('MI_Zem_' + ij, 'M_Zem', Zem='zem_' + ij, Maska='zemm_' + ij)
        elif k == 'fasada': m = varianta('MI_Fasada_' + ij, 'M_Fasada', Fasada='fas_' + ij)
        elif k == 'fasada2': m = varianta('MI_Fasada2_' + ij, 'M_Fasada2', Fasada='fas_' + ij)
        elif k == 'strecha': m = varianta('MI_Strecha_' + ij, 'M_Strecha', Zem='zem_' + ij)
        elif k == 'okoli': m = varianta('MI_' + jmeno, 'M_Okoli', Okoli=jmeno)
        elif k == 'kura':
            s = min(3, round(d[5][0] / 255 * 4))
            m = varianta('MI_Kura_%d' % s, 'M_Kura', Kura='kura_%d' % s)
        elif k == 'vrchol' and jmeno.startswith(('auto_', 'tram_')): m = material('M_VrcholVuz')
        else: m = material(JEDNODUCHE[k])
        o.append(m)
    return o


def model(jmeno):
    """Vyrobí nebo načte jeden model ze Zdroj/site."""
    cesta = SITE + '/' + jmeno
    if aktualni(cesta): return nacti(cesta)
    if jmeno.startswith('clovek_'):
        i = int(jmeno.split('_')[1])
        L = geometrie.clovek(i)
        m = varianta('MI_Lide_%d' % json_('lide')['lide'][i]['tex'], 'M_Lide', Obleceni='lide_%d' % json_('lide')['lide'][i]['tex'])
        sm = geometrie.uloz_sit(L[0], cesta, [m], nanite=False)
        for l in (1, 2):
            with Krok('%s, úroveň detailu %d' % (jmeno, l)): geometrie.dalsi_lod(L[l], sm, l)
        with Krok(jmeno + ', přepínání detailu'): sub(unreal.StaticMeshEditorSubsystem).set_lod_screen_sizes(sm, [1.0, .16, .055])
        return sm
    if jmeno == 'srazky': return geometrie.uloz_sit(geometrie.srazky(), cesta, [material('M_Dest')], nanite=False)
    dily = geometrie.nacti_sit(jmeno)
    m = materialy_dilu(jmeno, dily)
    if jmeno.startswith('strom_'):     # výška nad zemí (0–1) do UV1.x: podle ní se strom ohýbá ve větru
        for _, P, _, _, _, C, _ in dily:
            for i in range(len(C) // 4): C[i * 4] = max(0, min(255, int(P[i * 3 + 2] * 2.55)))
    pevny = jmeno.startswith(('teren_', 'dum_', 'pevne_', 'okoli'))
    return geometrie.uloz_sit(geometrie.dily_do_dm(dily), cesta, m, nanite=jmeno not in ('voda', 'semafor') and not any(d[0] == 'sklo' for d in dily), kolize=pevny, listi=jmeno.startswith('strom_'))


def seznam_modelu():
    L = soubory('teren_*') + soubory('dum_*') + soubory('pevne_*') + soubory('okoli*') + ['voda', 'semafor'] + soubory('auto_*') + soubory('tram_*') + soubory('strom_*')
    L += [j for j, a in json_('rozmisteni')['inst'].items() if a]
    return L + soubory('clovek_*') + ['srazky']


# ---------------------------------------------------------------- mapa
def polozi(mesh, jmeno, slozka, pohyb=False, znacky=()):
    a = sub(unreal.EditorActorSubsystem).spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(0, 0, 0))
    c = a.static_mesh_component
    c.set_mobility(unreal.ComponentMobility.MOVABLE if pohyb else unreal.ComponentMobility.STATIC)
    c.set_static_mesh(mesh)
    a.set_actor_label(jmeno)
    a.set_folder_path('Barrandov/' + slozka)
    a.set_editor_property('tags', ['Barrandov', *znacky])
    return a


def poloz_davku(L):
    for slozka, j in L:
        with Krok('Pokládám ' + j): polozi(model(j), j, slozka)


def komponenta(akter, trida):
    s, F = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem), unreal.SubobjectDataBlueprintFunctionLibrary
    h = s.k2_gather_subobject_data_for_instance(akter)
    p = unreal.AddNewSubobjectParams()
    nastav(p, parent_handle=h[0], new_class=trida)
    r = s.add_new_subobject(p)
    o = F.get_object(F.get_data(r[0] if isinstance(r, tuple) else r))
    if o is None: raise RuntimeError('komponentu %s se nepodařilo přidat' % trida)
    return o


def rozmisti(jmeno, mesh, polohy, dohled=0, barvy=None, materialy=None, kolize=False):
    """Mnoho kopií jednoho modelu v jediné komponentě. polohy: [unreal.Transform]."""
    if not polohy: return
    a = polozi(None, jmeno, 'Instance')
    c = komponenta(a, unreal.HierarchicalInstancedStaticMeshComponent)
    c.set_mobility(unreal.ComponentMobility.STATIC)
    c.set_static_mesh(mesh)
    for i, m in (materialy or {}).items(): c.set_material(i, m)
    if not kolize: c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    if dohled: c.set_cull_distances(int(dohled * .85), int(dohled))
    if barvy: c.set_num_custom_data_floats(3)
    for k in range(0, len(polohy), 5000): c.add_instances(polohy[k:k + 5000], False, True)
    if barvy:
        n = len(barvy)
        for i, b in enumerate(barvy):
            for k in range(3): c.set_custom_data_value(i, k, float(b[k]), i == n - 1 and k == 2)


def T(x, y, z, yaw=0.0, sxy=1.0, sz=1.0, pitch=0.0):
    return unreal.Transform(location=unreal.Vector(x, y, z), rotation=unreal.Rotator(roll=0.0, pitch=pitch, yaw=yaw), scale=unreal.Vector(sxy, sxy, sz))


def lampy():
    """Pouliční osvětlení na skutečných místech; svítí až po setmění (řídí jadro.py)."""
    E, U = sub(unreal.EditorActorSubsystem), unreal.LightUnits.LUMENS
    lm, tep, dos = (3600, 5600, 11500, 15000), (3000, 3000, 4000, 4000), (1300, 1700, 2300, 2600)
    for i, (x, y, z, t) in enumerate(json_('svetla')):
        a = E.spawn_actor_from_class(unreal.SpotLight, unreal.Vector(x, y, z), unreal.Rotator(roll=0.0, pitch=-90.0, yaw=0.0))
        c = a.get_component_by_class(unreal.SpotLightComponent)
        c.set_mobility(unreal.ComponentMobility.MOVABLE)
        nastav(c, intensity_units=U, intensity=float(lm[t]), use_temperature=True, temperature=float(tep[t]), attenuation_radius=float(dos[t]), inner_cone_angle=48.0, outer_cone_angle=78.0, cast_shadows=False, max_draw_distance=42000.0, max_distance_fade_range=9000.0, volumetric_scattering_intensity=.6)
        c.set_visibility(False)
        a.set_actor_label('Lampa_%d' % i)
        a.set_folder_path('Barrandov/Lampy')
        a.set_editor_property('tags', ['Barrandov', 'B:Lampa'])


def semafory():
    """Svítící kotouče návěstidel; sloupky jsou mezi instancemi, světla přepíná jadro.py podle fází křižovatky."""
    for i, (x, y, z, yaw, uzel, pruh) in enumerate(json_('semafory')):
        a = polozi(model('semafor'), 'Semafor_%d' % i, 'Semafory', True, ('B:Semafor', 'u:%d' % uzel, 'p:%d' % pruh))
        a.static_mesh_component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
        nastav(a.static_mesh_component, cast_shadow=False)
        a.set_actor_location_and_rotation(unreal.Vector(x, y, z), unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw), False, True)


def otevri_mapu():
    L = sub(unreal.LevelEditorSubsystem)
    if unreal.EditorAssetLibrary.does_asset_exist(MAPA):
        L.load_level(MAPA)
        E = sub(unreal.EditorActorSubsystem)
        stare = [a for a in E.get_all_level_actors() if a and 'Barrandov' in [str(t) for t in a.get_editor_property('tags')]]
        if stare: E.destroy_actors(stare)
    elif not L.new_level(MAPA): raise RuntimeError('mapu nejde založit')


def kroky():
    """Celá práce rozdělená na kousky: (popis, funkce)."""
    J, R = textury.seznam(), json_('rozmisteni')
    for k in range(0, len(J), 16):
        yield 'Textury %d z %d' % (min(k + 16, len(J)), len(J)), lambda k=k: textury.importuj(J[k:k + 16])
    yield 'Sdílené hodnoty', stav
    for m in MATERIALY: yield 'Materiál ' + m, lambda m=m: material(m)
    M = seznam_modelu()
    for i, j in enumerate(M):
        yield 'Modely %d z %d (%s)' % (i + 1, len(M), j), lambda j=j: model(j)
        if i % 25 == 24: yield 'Ukládám', lambda: (uklid(), uloz())
    yield 'Ukládám', lambda: (uklid(), uloz())
    yield 'Mapa', otevri_mapu
    P = [('Terén', j) for j in soubory('teren_*')] + [('Domy', j) for j in soubory('dum_*')] + [('Ulice', j) for j in soubory('pevne_*')] + [('Okolí', j) for j in soubory('okoli*') + ['voda']]
    for k in range(0, len(P), 40):
        yield 'Pokládám %d z %d' % (min(k + 40, len(P)), len(P)), lambda k=k: poloz_davku(P[k:k + 40])
    for j, a in R['inst'].items():
        if a: yield 'Vybavení ulic', lambda j=j, a=a: rozmisti(j, model(j), [T(q[0], q[1], q[2], q[3]) for q in a], 60000, kolize=True)
    for j, a in R['park'].items():
        def parkuj(j=j, a=a):
            s = model('auto_' + j)
            jine = {'lak': 'M_LakStojici', 'vrchol': 'M_Vrchol'}      # stojící auta: barva z instance, žádné otáčení kol
            M = {i: material(jine[d[0]]) for i, d in enumerate(geometrie.nacti_sit('auto_' + j)) if d[0] in jine}
            rozmisti('Zaparkovaná auta ' + j, s, [T(q[0], q[1], q[2], q[3], pitch=q[4]) for q in a], 90000, [q[5:8] for q in a], M, True)
        yield 'Zaparkovaná auta', parkuj
    for j, a in R['stromy'].items():
        yield 'Stromy', lambda j=j, a=a: rozmisti('Stromy %s' % j, model('strom_%s_0' % j), [T(q[0], q[1], q[2], q[3], q[5], q[4]) for q in a])
    yield 'Keře', lambda: rozmisti('Keře', model('strom_8_0'), [T(q[0], q[1], q[2], q[3], q[5], q[4]) for q in R['kere']], 45000)
    yield 'Lesy v okolí', lesy
    yield 'Lampy', lampy
    yield 'Semafory', semafory
    yield 'Obloha', obloha.postav
    yield 'Srážky a hvězdy', ovzdusi
    for j, n in ZASOBA.items(): yield 'Vozidla ' + j, lambda j=j, n=n: zasoba(j, n)
    for i in range(len(soubory('clovek_*'))): yield 'Lidé', lambda i=i: zasoba('clovek_%d' % i, LIDI_NA_POSTAVU)
    yield 'Začátek', zacatek
    yield 'Ukládám mapu', lambda: (sub(unreal.LevelEditorSubsystem).save_current_level(), uloz())


def lesy():
    with gzip.open(os.path.join(ZDROJ, 'okolni_stromy.f32.gz')) as f: b = f.read()
    H, A = json.loads(b[:256]), array.array('f')
    A.frombytes(b[256:])
    o = 0
    for k, n in H.items():
        rozmisti('Lesy %s' % k, model('strom_%s_1' % k), [T(A[i], A[i + 1], A[i + 2], A[i + 3], A[i + 5], A[i + 4]) for i in range(o, o + n * 6, 6)])
        o += n * 6


def ovzdusi():
    a = polozi(model('srazky'), 'Srazky', 'Obloha', True, ('B:Srazky',))
    c = a.static_mesh_component
    nastav(c, cast_shadow=False, bounds_scale=80.0, translucency_sort_priority=5)
    c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    a = polozi(nacti('/Engine/BasicShapes/Sphere'), 'Hvezdy', 'Obloha', True, ('B:Hvezdy',))
    c = a.static_mesh_component
    c.set_material(0, material('M_Hvezdy'))
    nastav(c, cast_shadow=False)
    c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    a.set_actor_scale3d(unreal.Vector(38000, 38000, 38000))


def zasoba(jmeno, pocet):
    s = model(jmeno)
    for i in range(pocet):
        a = polozi(s, '%s_%02d' % (jmeno, i), 'Pohyb/' + jmeno.split('_')[0], True, ('B:dyn', 'dyn:' + jmeno))
        a.static_mesh_component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
        a.set_actor_location(unreal.Vector(i * 700.0, 0.0, -150000.0), False, True)


def zacatek():
    a = sub(unreal.EditorActorSubsystem).spawn_actor_from_class(unreal.PlayerStart, unreal.Vector(6000, -27100, 1400), unreal.Rotator(roll=0.0, pitch=0.0, yaw=158.0))
    a.set_editor_property('tags', ['Barrandov'])
    sub(unreal.UnrealEditorSubsystem).set_level_viewport_camera_info(unreal.Vector(12800, -12800, 4600), unreal.Rotator(roll=0.0, pitch=-13.0, yaw=-136.0))


def postav():
    """Postaví celý projekt s ukazatelem postupu. Vrací počet chyb."""
    CHYBY.clear()
    t, K = time.time(), list(kroky())
    zapis('stavba začíná: %d kroků, engine %s' % (len(K), unreal.SystemLibrary.get_engine_version()))
    with unreal.ScopedSlowTask(len(K), 'Stavím Barrandov…') as u:
        u.make_dialog(True)
        for popis, f in K:
            if u.should_cancel():
                zapis('stavba přerušena, příště naváže', '!')
                CHYBY.append('stavba byla přerušena; spusť ji znovu, naváže tam, kde skončila')
                break
            u.enter_progress_frame(1, popis)
            with Krok(popis): f()
    zapis('stavba hotová za %.0f s, chyb %d' % (time.time() - t, len(CHYBY)))
    with open(os.path.join(KOREN, 'Saved', 'Barrandov', 'vysledek.txt'), 'w', encoding='utf-8') as f:
        f.write('engine %s\nčas %.0f s\nchyb %d\n\n%s\n' % (unreal.SystemLibrary.get_engine_version(), time.time() - t, len(CHYBY), '\n'.join(CHYBY)))
    return len(CHYBY)
