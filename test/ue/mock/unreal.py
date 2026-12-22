"""Náhražka modulu unreal vyrobená z popisu rozhraní (PyPI unreal-stub, UE 5.5+). Hlídá jména tříd, funkcí, parametrů, vlastností a výčtů;
chování jen v míře potřebné pro průchod stavbou a simulací. Neověřuje vykreslení ani import v enginu."""
import re, sys, types, math, os
_P = '/tmp/ust/x/unreal/unreal.py'
_L = open(_P, encoding='utf8').read().split('\n')
_I = {}
for _i, _l in enumerate(_L):
    _m = re.match(r'class (\w+)(?:\((.*?)\))?:', _l)
    if _m: _I[_m.group(1)] = (_i, (_m.group(2) or '').split(',')[0].strip())
_CH = {'chyby': [], 'varovani': [], 'volani': {}, 'assety': {}, 'akteri': [], 'cb': [], 'log': [], 'tagy': {}}
CHYBY = _CH['chyby']
def _vada(t):
    CHYBY.append(t); raise AttributeError(t)
class _Spec:
    __slots__ = ('metody', 'vlast', 'enum')
def _spec(n):
    i, b = _I[n]; s = _Spec(); s.metody, s.vlast, s.enum = {}, {}, []; j = i + 1
    while j < len(_L) and not re.match(r'\S', _L[j]):
        l = _L[j]; m = re.match(r'    def (\w+)\((.*)\) -> (.*):$', l) or re.match(r'    def (\w+)\((.*)\)():$', l)
        if m:
            dek = _L[j - 1].strip(); nm = m.group(1)
            if dek.startswith('@property'): s.vlast.setdefault(nm, 'rw?')
            elif '.setter' in dek: s.vlast[nm] = 'rw'
            else: s.metody[nm] = (m.group(2), m.group(3))
        m = re.match(r'    - ``(\w+)`` \((.*?)\):\s+\[(Read-Write|Read-Only)', l)
        if m: s.vlast[m.group(1)] = 'rw' if m.group(3) == 'Read-Write' else 'ro'
        m = re.match(r'    ([A-Z0-9_]+): %s = ' % n, l)
        if m: s.enum.append(m.group(1))
        j += 1
    return s
def _rozdel(p):
    o, d, c = [], 0, ''
    for ch in p:
        if ch in '[({': d += 1
        if ch in '])}': d -= 1
        if ch == ',' and d == 0: o.append(c.strip()); c = ''
        else: c += ch
    if c.strip(): o.append(c.strip())
    return o
def _par(sig):
    o = []
    for p in _rozdel(sig):
        if p in ('self', 'cls'): continue
        n = p.split(':')[0].split('=')[0].strip(); o.append((n, '=' in p, p.split(':', 1)[1].split('=')[0].strip() if ':' in p else ''))
    return o
RUCNE = {}   # chování: 'Trida.metoda' → funkce(self, *args)
def _navrat(r):
    r = r.strip()
    if r.startswith('Optional['): return None
    if r in ('None', ''): return None
    if r == 'bool': return True
    if r == 'int': return 0
    if r == 'float': return 0.0
    if r in ('str', 'Name', 'Text'): return ''
    if r.startswith('Array'): return []
    if r.startswith('Tuple'): return tuple(_navrat(x) for x in _rozdel(r[6:-1]))
    if r in _I: return _trida(r)()
    return None
def _zkontroluj(kde, par, a, k):
    if len(a) > len(par): _vada('%s: moc parametrů (%d z %d)' % (kde, len(a), len(par)))
    jm = [p[0] for p in par]
    for x in k:
        if x not in jm: _vada('%s: neznámý parametr %s, má %s' % (kde, x, jm))
    for i, (n, vych, t) in enumerate(par):
        if i >= len(a) and n not in k:
            if not vych: _vada('%s: chybí parametr %s' % (kde, n))
            continue
        v = a[i] if i < len(a) else k[n]; b = t.split('.')[-1]
        if t == 'int' and (isinstance(v, float) or isinstance(v, bool)): _vada('%s: %s má být int, je %r' % (kde, n, v))
        if t == 'float' and not isinstance(v, (int, float)): _vada('%s: %s má být float, je %r' % (kde, n, v))
        if t == 'bool' and not isinstance(v, bool): _vada('%s: %s má být bool, je %r' % (kde, n, v))
        if t in ('str', 'Name', 'Text') and not isinstance(v, str): _vada('%s: %s má být text, je %r' % (kde, n, v))
        if b in _I and _I[b][1] == 'EnumBase' and not (isinstance(v, _Hod) and v.t == b): _vada('%s: %s má být výčet %s, je %r' % (kde, n, b, v))
        if b in ('Vector', 'Rotator', 'Transform', 'LinearColor', 'Vector4') and v is not None and type(v).__name__ != b: _vada('%s: %s má být %s, je %r' % (kde, n, b, v))
class _Hod:
    def __init__(s, t, n): s.t, s.n = t, n
    def __repr__(s): return s.t + '.' + s.n
    def __eq__(s, o): return isinstance(o, _Hod) and (s.t, s.n) == (o.t, o.n)
    def __hash__(s): return hash((s.t, s.n))
_T = {}
class _Meta(type):
    def __getattr__(c, n):
        if n.startswith('__'): raise AttributeError(n)
        for q in c.__mro__:
            s = q.__dict__.get('_spec')
            if s and n in s.enum: return _Hod(q.__name__, n)
            if s and n in s.metody:
                sig, r = s.metody[n]; nm = q.__name__
                if not sig.startswith('cls'): _vada('%s.%s není statická' % (c.__name__, n))
                def f(*a, **k): return _volej(None, nm, n, sig, r, a, k)
                return f
        _vada('%s nemá %s' % (c.__name__, n))
def _volej(self, nm, n, sig, r, a, k):
    kl = nm + '.' + n; _CH['volani'][kl] = _CH['volani'].get(kl, 0) + 1; par = _par(sig); _zkontroluj(kl, par, a, k)
    if kl in RUCNE:
        pl = list(a) + [k[p[0]] for p in par[len(a):] if p[0] in k]; return RUCNE[kl](self, *pl)
    return _navrat(r)
class _Zaklad(metaclass=_Meta):
    _spec = None
    def __init__(self, *a, **k):
        object.__setattr__(self, '_v', {}); 
        for c in type(self).__mro__:
            s = c.__dict__.get('_spec')
            if s and '__init__' in s.metody and (a or k):
                par = _par(s.metody['__init__'][0])
                if not par: break
                _zkontroluj(type(self).__name__ + '()', par, a, k)
                for i, (n, vych, t) in enumerate(par):
                    if i < len(a): self._v[n] = a[i]
                    elif n in k: self._v[n] = k[n]
                break
        else:
            if a or k: _vada('%s() nečeká parametry' % type(self).__name__)
    def _ma(self, n):
        for c in type(self).__mro__:
            s = c.__dict__.get('_spec')
            if s and n in s.vlast: return s.vlast[n]
        return None
    def set_editor_property(self, n, v, *a):
        d = self._ma(n)
        if d is None: _vada('%s nemá vlastnost %s' % (type(self).__name__, n))
        if d == 'ro': _vada('%s.%s je jen pro čtení' % (type(self).__name__, n))
        self._v[n] = v
    def get_editor_property(self, n):
        if self._ma(n) is None: _vada('%s nemá vlastnost %s' % (type(self).__name__, n))
        return self.__getattr__(n)
    def set_editor_properties(self, d):
        for k, v in d.items(): self.set_editor_property(k, v)
    def get_name(self): return self._v.get('_jmeno', 'Barrandov')
    def __bool__(self): return True
    def __setattr__(self, n, v):
        if n.startswith('_'): object.__setattr__(self, n, v); return
        if self._ma(n) is None: _vada('%s nemá vlastnost %s' % (type(self).__name__, n))
        self._v[n] = v
    def __getattr__(self, n):
        if n.startswith('__'): raise AttributeError(n)
        v = self.__dict__.get('_v', {})
        if n in v: return v[n]
        for c in type(self).__mro__:
            s = c.__dict__.get('_spec')
            if s and n in s.metody:
                sig, r = s.metody[n]; nm = c.__name__
                return lambda *a, **k: _volej(self, nm, n, sig, r, a, k)
            if s and n in s.vlast:
                kl = c.__name__ + '.' + n
                if kl in RUCNE: v[n] = RUCNE[kl](self); return v[n]
                return {'x': 0.0, 'y': 0.0, 'z': 0.0, 'roll': 0.0, 'pitch': 0.0, 'yaw': 0.0, 'tags': []}.get(n)
        _vada('%s nemá %s' % (type(self).__name__, n))
_G = {   # Geometry Script není v popisu z PyPI; podpisy podle dokumentace dev.epicgames.com (python-api)
 'DynamicMesh': ('Object', {}, []),
 'GeometryScriptSimpleMeshBuffers': ('StructBase', {}, ['vertices', 'normals', 'uv0', 'uv1', 'uv2', 'uv3', 'uv4', 'uv5', 'uv6', 'uv7', 'vertex_colors', 'triangles', 'tri_group_i_ds']),
 'GeometryScriptCreateNewStaticMeshAssetOptions': ('StructBase', {}, ['enable_recompute_normals', 'enable_recompute_tangents', 'enable_nanite', 'nanite_settings', 'nanite_proxy_triangle_percent', 'enable_collision', 'collision_mode', 'use_original_vertex_order']),
 'GeometryScriptCopyMeshToAssetOptions': ('StructBase', {}, ['enable_recompute_normals', 'enable_recompute_tangents', 'enable_remove_degenerates', 'replace_materials', 'new_materials', 'apply_nanite_settings', 'new_nanite_settings', 'emit_transaction', 'defer_mesh_post_edit_change']),
 'GeometryScriptMeshWriteLOD': ('StructBase', {}, ['write_hi_res_source', 'lod_index']),
 'GeometryScript_MeshEdits': ('BlueprintFunctionLibrary', {'append_buffers_to_mesh': ('cls, target_mesh: DynamicMesh, buffers: GeometryScriptSimpleMeshBuffers, material_id: int = 0, defer_change_notifications: bool = False, debug: GeometryScriptDebug = None', 'None')}, []),
 'GeometryScript_NewAssetUtils': ('BlueprintFunctionLibrary', {'create_new_static_mesh_asset_from_mesh': ('cls, from_dynamic_mesh: DynamicMesh, asset_path_and_name: str, options: GeometryScriptCreateNewStaticMeshAssetOptions, debug: GeometryScriptDebug = None', 'None')}, []),
 'GeometryScript_AssetUtils': ('BlueprintFunctionLibrary', {'copy_mesh_to_static_mesh': ('cls, from_dynamic_mesh: DynamicMesh, to_static_mesh_asset: StaticMesh, options: GeometryScriptCopyMeshToAssetOptions, target_lod: GeometryScriptMeshWriteLOD, use_section_materials: bool = True, debug: GeometryScriptDebug = None', 'None')}, [])}
def _trida(n):
    if n in _T: return _T[n]
    if n in _G:
        b, me, vl = _G[n]; s = _Spec(); s.metody, s.vlast, s.enum = me, {v: 'rw' for v in vl}, []
    elif n in _I: b = _I[n][1]; s = _spec(n)
    else: _vada('unreal nemá ' + n)
    ba = _trida(b) if b in _I or b in _G else _Zaklad
    _T[n] = _Meta(n, (ba,), {'_spec': s}); return _T[n]
def __getattr__(n):
    if n.startswith('__'): raise AttributeError(n)
    return _trida(n)
# --- funkce modulu
def log(t): _CH['log'].append(t)
def log_warning(t): _CH['varovani'].append(t)
def log_error(t): _CH['log'].append('CHYBA ' + t); _CH['varovani'].append('CHYBA ' + t)
def new_object(t, *a, **k): o = t(); o._v['_deti'] = []; return o
def _singl(t): return _T.setdefault('*' + t.__name__, t())
def get_editor_subsystem(t):
    if not any(c.__name__ == 'EditorSubsystem' for c in t.__mro__): _vada('%s není EditorSubsystem' % t.__name__)
    return _singl(t)
def get_engine_subsystem(t):
    if not any(c.__name__ == 'EngineSubsystem' for c in t.__mro__): _vada('%s není EngineSubsystem' % t.__name__)
    return _singl(t)
def register_slate_post_tick_callback(f): _CH['cb'].append(f); return f
def unregister_slate_post_tick_callback(h): _CH['cb'].remove(h)
class ScopedSlowTask:
    def __init__(s, n, d='', e=True): s.n = n
    def __enter__(s): return s
    def __exit__(s, *a): return False
    def make_dialog(s, *a): pass
    def should_cancel(s): return False
    def enter_progress_frame(s, w=1.0, t=''): _CH['krok'] = t
# --- chování
A = _CH['assety']
def _asset(p, o): o._v['_cesta'] = p; o._v['_jmeno'] = p.split('/')[-1]; A[p] = o; return o
RUCNE['Paths.project_dir'] = lambda s: os.environ['UE_PROJEKT'] + '/'
RUCNE['Paths.convert_relative_path_to_full'] = lambda s, p, *a: p
RUCNE['EditorAssetLibrary.does_asset_exist'] = lambda s, p: p in A
RUCNE['EditorAssetLibrary.load_asset'] = lambda s, p: A.get(p) or (_trida('StaticMesh')() if 'Sphere' in p and p.startswith('/Engine') else _trida('Material')() if p.startswith('/Engine') else None)
RUCNE['EditorAssetLibrary.delete_asset'] = lambda s, p: A.pop(p, None) is not None
RUCNE['EditorAssetLibrary.set_metadata_tag'] = lambda s, o, t, v: _CH['tagy'].__setitem__((o._v['_cesta'], t), v)
RUCNE['EditorAssetLibrary.get_metadata_tag'] = lambda s, o, t: _CH['tagy'].get((o._v.get('_cesta'), t), '')
_AT = None
RUCNE['AssetToolsHelpers.get_asset_tools'] = lambda s: _singl(_trida('AssetTools'))
def _create(s, n, p, t, f, *a):
    if p + '/' + n in A: _vada('asset už existuje ' + n)
    return _asset(p + '/' + n, t())
RUCNE['AssetTools.create_asset'] = _create
def _imp(s, U):
    for u in U:
        if not os.path.exists(u._v['filename']): _vada('soubor není ' + u._v['filename'])
        _asset(u._v['destination_path'] + '/' + u._v['destination_name'], _trida('Texture2D')())
RUCNE['AssetTools.import_asset_tasks'] = _imp
TRI = {'n': 0, 'v': 0}
def _app(s, dm, b, mid=0, *a):
    v = b._v; n = len(v['vertices']); TRI['n'] += len(v['triangles']); TRI['v'] += n
    for k in ('normals', *[q for q in v if q.startswith('uv')]):
        if len(v[k]) != n: _vada('append_buffers: %s má %d, vrcholů %d' % (k, len(v[k]), n))
    mx = max(max(t._v['x'], t._v['y'], t._v['z']) for t in v['triangles'])
    if mx >= n: _vada('index mimo rozsah')
    dm._v.setdefault('_mat', set()).add(mid); return dm, None
RUCNE['GeometryScript_MeshEdits.append_buffers_to_mesh'] = _app
def _novy(s, dm, p, o, *a):
    m = _asset(p, _trida('StaticMesh')()); m._v['static_materials'] = [_trida('StaticMaterial')() for _ in dm._v['_mat']]; m._v['_m'] = {}; return m, None
RUCNE['GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh'] = _novy
RUCNE['GeometryScript_AssetUtils.copy_mesh_to_static_mesh'] = lambda s, dm, m, o, w, *a: (dm, None)
RUCNE['StaticMesh.set_material'] = lambda s, i, m: s._v['_m'].__setitem__(i, m) if m is not None and i < len(s._v['static_materials']) else _vada('set_material mimo')
UZLY = _CH['uzly'] = []
def _uzel(s, m, t, x=0, y=0):
    if not any(c.__name__ == 'MaterialExpression' for c in t.__mro__): _vada('%s není uzel' % t.__name__)
    e = t(); e._v['_sp'] = {}; UZLY.append(e); return e
RUCNE['MaterialEditingLibrary.create_material_expression'] = _uzel
def _vyst(e, o):
    if o == '': return True
    if type(e).__name__ == 'MaterialExpressionCustom': return o in [q._v['output_name'] for q in e._v.get('additional_outputs', [])]
    return False
def _spoj(s, a, o, b, i):
    if not _vyst(a, o): _vada('výstup %r uzel %s nemá' % (o, type(a).__name__))
    if type(b).__name__ == 'MaterialExpressionCustom':
        if i not in [q._v['input_name'] for q in b._v['inputs']]: _vada('vstup %r Custom nemá' % i)
    elif i != '' and not (type(b).__name__ == 'MaterialExpressionMultiply' and i in ('A', 'B')): _vada('vstup %r u %s neověřen' % (i, type(b).__name__))
    b._v['_sp'][i] = a; return True
RUCNE['MaterialEditingLibrary.connect_material_expressions'] = _spoj
RUCNE['MaterialEditingLibrary.connect_material_property'] = lambda s, e, o, p: _vyst(e, o) or _vada('výstup %r' % o)
W1 = {'edit': None, 'hra': None}
def _world(): W1['edit'] = W1['edit'] or _trida('World')(); return W1['edit']
RUCNE['UnrealEditorSubsystem.get_editor_world'] = lambda s: _world()
RUCNE['UnrealEditorSubsystem.get_game_world'] = lambda s: W1['hra']
KAM = {'l': None, 'r': None}
def _setk(s, l, r): KAM.update(l=l, r=r)
RUCNE['UnrealEditorSubsystem.set_level_viewport_camera_info'] = _setk
RUCNE['UnrealEditorSubsystem.get_level_viewport_camera_info'] = lambda s: (KAM['l'], KAM['r']) if KAM['l'] else None
RUCNE['LevelEditorSubsystem.new_level'] = lambda s, p, *a: bool(_asset(p, _trida('World')()))
SL = {'StaticMeshActor': ['StaticMeshComponent'], 'DirectionalLight': ['DirectionalLightComponent'], 'SkyLight': ['SkyLightComponent'], 'SpotLight': ['SpotLightComponent'], 'ExponentialHeightFog': ['ExponentialHeightFogComponent'], 'VolumetricCloud': ['VolumetricCloudComponent'], 'SkyAtmosphere': ['SkyAtmosphereComponent']}
def _spawn(s, t, l, r=None, tr=False):
    if not any(c.__name__ == 'Actor' for c in t.__mro__): _vada('%s není Actor' % t.__name__)
    a = t(); a._v['_slozky'] = [_trida(c)() for c in SL.get(t.__name__, [])]; a._v['_loc'] = l; _CH['akteri'].append(a); return a
RUCNE['EditorActorSubsystem.spawn_actor_from_class'] = _spawn
RUCNE['EditorActorSubsystem.get_all_level_actors'] = lambda s: list(_CH['akteri'])
RUCNE['EditorActorSubsystem.destroy_actors'] = lambda s, L: [_CH['akteri'].remove(a) for a in L] is not None
RUCNE['StaticMeshActor.static_mesh_component'] = lambda s: s._v['_slozky'][0]
RUCNE['Actor.get_component_by_class'] = lambda s, t=None: next((c for c in s._v['_slozky'] if isinstance(c, t)), None)
def _setl(s, l, *a): s._v['_loc'] = l
RUCNE['Actor.set_actor_location'] = _setl
def _setlr(s, l, r, *a): s._v['_loc'] = l; s._v['_rot'] = r
RUCNE['Actor.set_actor_location_and_rotation'] = _setlr
RUCNE['Actor.get_actor_location'] = lambda s: s._v['_loc']
RUCNE['GameplayStatics.get_all_actors_with_tag'] = lambda s, w, t: [a for a in _CH['akteri'] if t in a._v.get('tags', [])]
def _k2(s, a): h = _trida('SubobjectDataHandle')(); h._v['_a'] = a; return [h]
RUCNE['SubobjectDataSubsystem.k2_gather_subobject_data_for_instance'] = _k2
def _ans(s, p): c = p._v['new_class'](); c._v['_inst'] = 0; p._v['parent_handle']._v['_a']._v['_slozky'].append(c); h = _trida('SubobjectDataHandle')(); h._v['_o'] = c; return h, ''
RUCNE['SubobjectDataSubsystem.add_new_subobject'] = _ans
def _gd(s, h): d = _trida('SubobjectData')(); d._v['_o'] = h._v['_o']; return d
RUCNE['SubobjectDataBlueprintFunctionLibrary.get_data'] = _gd
RUCNE['SubobjectDataBlueprintFunctionLibrary.get_object'] = lambda s, d, *a: d._v['_o']
def _ai(s, L, r, ws=False, *a): s._v['_inst'] = s._v.get('_inst', 0) + len(L); return []
RUCNE['InstancedStaticMeshComponent.add_instances'] = _ai
RUCNE['InstancedStaticMeshComponent.set_custom_data_value'] = lambda s, i, k, v, m=False: i < s._v['_inst'] or _vada('instance mimo')
RUCNE['SystemLibrary.get_engine_version'] = lambda s: 'náhražka 5.x'
RUCNE['AssetRegistryHelpers.get_asset_registry'] = lambda s: _singl(_trida('AssetRegistry'))
RUCNE['AssetRegistry.is_loading_assets'] = lambda s: False
RUCNE['ToolMenus.get'] = lambda s: _singl(_trida('ToolMenus'))
def _om(s, t, z, d, *a): _CH['log'].append('OKNO ' + z.replace('\n', ' | ')[:400]); return _Hod('AppReturnType', 'YES')
RUCNE['EditorDialog.show_message'] = _om
RUCNE['SystemLibrary.is_unattended'] = lambda s: False
RUCNE['PostProcessVolume.settings'] = lambda s: _trida('PostProcessSettings')()
# rychlé náhrady nejčastějších struktur
def _rychla(n, pole):
    c = {'__slots__': pole}
    exec('def __init__(self, %s):\n    %s' % (', '.join('%s=0' % p for p in pole), '; '.join('self.%s = %s' % (p, p) for p in pole)), c)
    k = type(n, (), {'__slots__': pole, '__init__': c['__init__']}); _T[n] = k
_rychla('Vector', ('x', 'y', 'z')); _rychla('Vector2D', ('x', 'y')); _rychla('IntVector', ('x', 'y', 'z')); _rychla('Rotator', ('roll', 'pitch', 'yaw')); _rychla('Vector4', ('x', 'y', 'z', 'w'))
def _app(s, dm, b, mid=0, *a):
    v = b._v; n = len(v['vertices']); TRI['n'] += len(v['triangles']); TRI['v'] += n
    for k in ('normals', *[q for q in v if q.startswith('uv')]):
        if len(v[k]) != n: _vada('append_buffers: %s má %d, vrcholů %d' % (k, len(v[k]), n))
    if max(max(t.x, t.y, t.z) for t in v['triangles']) >= n: _vada('index mimo rozsah')
    if not all(math.isfinite(q.x + q.y + q.z) for q in v['vertices']): _vada('nekonečná souřadnice')
    dm._v.setdefault('_mat', set()).add(mid); return dm, None
RUCNE['GeometryScript_MeshEdits.append_buffers_to_mesh'] = _app
