"""Síťové modely: vlastní binární formát ze Zdroj/site → StaticMesh přes Geometry Script.

Souřadnice v souborech už jsou v cm a osách Unrealu (X východ, Y jih, Z nahoru). Barva a drsnost vrcholu jdou do UV1
a UV2, ne do vertex color: tam by je engine převáděl mezi sRGB a lineárním prostorem.
"""
import array
import gzip
import json
import os
import struct

import unreal

from .spolecne import HRA, ZDROJ, je, nacti, nastav, oznac, zapis


def _pole(typ, b, o, n):
    a = array.array(typ)
    a.frombytes(b[o:o + n * a.itemsize])
    return a


def nacti_sit(jmeno):
    """[(materiál, P, UV, I, N, C, E)] – pole čísel, C je RGBA 0–255, E doplňková data: osa x, poloměr, druh (1 kolo, 2 dveře)."""
    with gzip.open(os.path.join(ZDROJ, 'site', jmeno + '.msh.gz')) as f: b = f.read()
    n = struct.unpack('<I', b[:4])[0]
    o, zar = 4 + n, lambda x: (x + 3) & ~3
    dily = []
    for d in json.loads(b[4:4 + n])['dily']:
        q, nv, ni = o + d['o'], d['nv'], d['ni']
        P = _pole('f', b, q, nv * 3); q += nv * 12
        U = _pole('f', b, q, nv * 2); q += nv * 8
        I = _pole('I', b, q, ni); q += ni * 4
        N = _pole('b', b, q, nv * 3); q += zar(nv * 3)
        C = _pole('B', b, q, nv * 4); q += zar(nv * 4)
        dily.append((d['m'], P, U, I, N, C, _pole('f', b, q, nv * 4) if d.get('e') else None))
    return dily


def _prvni(r):
    return r[0] if isinstance(r, tuple) else r


def zasobnik(P, N, uv, I):
    """Naplní GeometryScriptSimpleMeshBuffers; uv je seznam seznamů Vector2D."""
    b, V, T = unreal.GeometryScriptSimpleMeshBuffers(), unreal.Vector, unreal.IntVector
    b.set_editor_property('vertices', [V(P[i], P[i + 1], P[i + 2]) for i in range(0, len(P), 3)])
    b.set_editor_property('normals', [V(N[i], N[i + 1], N[i + 2]) for i in range(0, len(N), 3)])
    for k, u in enumerate(uv): b.set_editor_property('uv%d' % k, u)
    b.set_editor_property('triangles', [T(I[i], I[i + 1], I[i + 2]) for i in range(0, len(I), 3)])
    return b


def dily_do_dm(dily):
    dm, W = unreal.new_object(unreal.DynamicMesh), unreal.Vector2D
    for k, (_, P, U, I, N, C, E) in enumerate(dily):
        r = 1 / 255
        uv = [[W(U[i], U[i + 1]) for i in range(0, len(U), 2)],
              [W(C[i] * r, C[i + 1] * r) for i in range(0, len(C), 4)],
              [W(C[i + 2] * r, C[i + 3] * r) for i in range(0, len(C), 4)]]
        if E is not None:
            # Nanite umí nejvýš čtyři sady UV: kolo má v druhé složce poloměr (cm), dveře −1, zbytek nulu
            uv.append([W(E[i], E[i + 1] if E[i + 2] == 1 else -1.0 if E[i + 2] == 2 else 0.0) if E[i + 2] else W(0.0, 0.0) for i in range(0, len(E), 4)])
        unreal.GeometryScript_MeshEdits.append_buffers_to_mesh(dm, zasobnik(P, [v / 127 for v in N], uv, I), k)
    return dm


def uloz_sit(dm, cesta, materialy, nanite=True, kolize=False, listi=False):
    """DynamicMesh → StaticMesh asset s materiály; vrací asset."""
    if je(cesta): unreal.EditorAssetLibrary.delete_asset(cesta)
    o = unreal.GeometryScriptCreateNewStaticMeshAssetOptions()
    nastav(o, enable_recompute_normals=False, enable_recompute_tangents=True, enable_nanite=nanite, enable_collision=kolize)
    if kolize: nastav(o, collision_mode=unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    if nanite:
        s = unreal.MeshNaniteSettings()
        nastav(s, enabled=True, preserve_area=listi, fallback_percent_triangles=1.0, fallback_relative_error=0.0)
        nastav(o, nanite_settings=s)
    sm = _prvni(unreal.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(dm, cesta, o))
    if sm is None: raise RuntimeError('model %s nevznikl' % cesta)
    if len(sm.get_editor_property('static_materials')) < len(materialy):
        L = []
        for i, m in enumerate(materialy):
            q = unreal.StaticMaterial()
            nastav(q, material_interface=m, material_slot_name='M%d' % i)
            L.append(q)
        sm.set_editor_property('static_materials', L)
    else:
        for i, m in enumerate(materialy): sm.set_material(i, m)
    if not kolize: nastav(sm, light_map_coordinate_index=0)
    oznac(sm)
    return sm


def dalsi_lod(dm, sm, lod):
    """Přidá hrubší úroveň detailu. Když ji verze enginu nepodporuje, model zůstane s jedinou úrovní."""
    o, w = unreal.GeometryScriptCopyMeshToAssetOptions(), unreal.GeometryScriptMeshWriteLOD()
    nastav(o, enable_recompute_normals=False, enable_recompute_tangents=True, replace_materials=False)
    nastav(w, lod_index=lod)
    unreal.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(dm, sm, o, w)


def clovek(i):
    """Úrovně detailu postavy i: [DynamicMesh]; kosti, váhy, poloha a normála v klidu jsou v UV1–UV6 pro shader."""
    with gzip.open(os.path.join(ZDROJ, 'site', 'clovek_%d.lid.gz' % i)) as f: b = f.read()
    n = struct.unpack('<I', b[:4])[0]
    q, o, W = 4 + n, [], unreal.Vector2D
    for l in json.loads(b[4:4 + n])['lod']:
        nv, ni = l['nv'], l['ni']
        A = _pole('f', b, q, nv * 14); q += nv * 56
        I = _pole('I', b, q, ni); q += ni * 4
        R = range(0, nv * 14, 14)
        P, N = array.array('f'), array.array('f')
        for k in R:
            P.extend((A[k] * 100, A[k + 2] * 100, A[k + 1] * 100))
            N.extend((A[k + 3], A[k + 5], A[k + 4]))
        uv = [[W(A[k + a], A[k + c]) for k in R] for a, c in ((6, 7), (8, 9), (10, 11), (12, 13), (0, 1), (2, 5), (3, 4))]
        dm = unreal.new_object(unreal.DynamicMesh)
        unreal.GeometryScript_MeshEdits.append_buffers_to_mesh(dm, zasobnik(P, N, uv, I), 0)
        o.append(dm)
    return o


def srazky(pocet=5200, seed=3):
    """Oblak čtverečků pro déšť a sníh: UV0 roh, UV1–UV2 náhodná poloha v krychli a zrno; pohyb dělá materiál."""
    import random
    R, W, P, N, I = random.Random(seed), unreal.Vector2D, array.array('f'), array.array('f'), array.array('I')
    u0, u1, u2 = [], [], []
    for k in range(pocet):
        x, y, z, s = (R.random() for _ in range(4))
        for a, c in ((0, 0), (1, 0), (1, 1), (0, 1)):
            P.extend(((x - .5) * 2000 + a, (y - .5) * 2000, (z - .5) * 2000 + c))
            N.extend((0, 0, 1))
            u0.append(W(a, c)); u1.append(W(x, y)); u2.append(W(z, s))
        I.extend((k * 4, k * 4 + 1, k * 4 + 2, k * 4, k * 4 + 2, k * 4 + 3))
    dm = unreal.new_object(unreal.DynamicMesh)
    unreal.GeometryScript_MeshEdits.append_buffers_to_mesh(dm, zasobnik(P, N, [u0, u1, u2], I), 0)
    return dm
