"""Stavba materiálů z popisu v shadery.py: každý materiál je malý graf vstupů kolem uzlu Custom s HLSL."""
import unreal

from . import textury
from .shadery import MATERIALY
from .spolecne import HRA, aktualni, nacti, nastav, oznac, vyrob, zapis

ME = unreal.MaterialEditingLibrary
SLOZKA = HRA + '/Materialy'
STAV_VYCHOZI = {'Mokro': 0, 'Louze': 0, 'Snih': 0, 'Podzim': 0, 'Zima': 0, 'Holo': 0, 'Noc': 0, 'Den': 1, 'Okna': 0, 'VitrX': 2, 'VitrY': 1, 'Jas': 500, 'Dest': 0, 'SnehPada': 0, 'Hvezdy': 0, 'Oblacnost': .45, 'Zatazeno': 0, 'MrakSpod': 1400, 'MrakVyska': 2600}


def stav():
    """Sdílená sada čísel, kterou simulace mění za běhu (vlhkost, sníh, noc, vítr…)."""
    c = SLOZKA + '/M_Stav'
    if aktualni(c): return nacti(c)
    a = vyrob('M_Stav', 'Materialy', unreal.MaterialParameterCollection, unreal.MaterialParameterCollectionFactoryNew())
    L = []
    for k, v in STAV_VYCHOZI.items():
        p = unreal.CollectionScalarParameter()
        nastav(p, parameter_name=k, default_value=float(v))
        L.append(p)
    a.set_editor_property('scalar_parameters', L)
    oznac(a)
    unreal.EditorAssetLibrary.save_loaded_asset(a)
    return a


class Graf:
    def __init__(self, mat, sada, dvoustranny=False):
        self.m, self.sada, self.dvoustranny, self.uzly, self.y = mat, sada, dvoustranny, {}, 0

    def uzel(self, trida, x=-900, **vl):
        self.y += 90
        e = ME.create_material_expression(self.m, trida, x, self.y)
        if e is None: raise RuntimeError('uzel %s nevznikl' % trida)
        return nastav(e, **vl)

    def spoj(self, od, vystup, do, vstup):
        if not ME.connect_material_expressions(od, vystup, do, vstup):
            raise RuntimeError('spojení %s.%s → %s.%s selhalo' % (type(od).__name__, vystup, type(do).__name__, vstup))

    def zkrat(self, e):
        """Poloha ve světě je v UE5 dvojnásobně přesný typ; pro Custom ji převede na obyčejný float3."""
        t = getattr(unreal, 'MaterialExpressionTruncateLWC', None)
        if t is None: return e
        u = self.uzel(t, -720)
        self.spoj(e, '', u, '')
        return u

    def pres_vs(self, e, vystup=''):
        """Hodnota spočítaná ve vertex shaderu a předaná pixelům."""
        i = self.uzel(unreal.MaterialExpressionVertexInterpolator, -600)
        self.spoj(e, vystup, i, '')
        return i

    def zdroj(self, z, ve_vs):
        """Vrátí uzel dodávající vstup podle zápisu v shadery.py (viz tam)."""
        k = (z, ve_vs and z.split(':')[0] in ('ins', 'nahoda', 'N'))
        if k in self.uzly: return self.uzly[k]
        d, u = z.split(':'), unreal
        t = d[0]
        if t == 'uv1x':
            e = self.uzel(u.MaterialExpressionComponentMask, -700, r=True, g=False, b=False, a=False)
            self.spoj(self.zdroj('uv1', ve_vs), '', e, '')
        elif t.startswith('uv'): e = self.uzel(u.MaterialExpressionTextureCoordinate, coordinate_index=int(t[2:]))
        elif t == 'P': e = self.zkrat(self.uzel(u.MaterialExpressionWorldPosition))
        elif t == 'kam': e = self.zkrat(self.uzel(u.MaterialExpressionCameraPositionWS))
        elif t == 'N':
            e = self.uzel(u.MaterialExpressionVertexNormalWS)
            if self.dvoustranny and not ve_vs:      # normála vrcholu se na rubu sama neotáčí
                n, s, e = e, self.uzel(u.MaterialExpressionTwoSidedSign), self.uzel(u.MaterialExpressionMultiply, -700)
                self.spoj(n, '', e, 'A')
                self.spoj(s, '', e, 'B')
        elif t == 'V': e = self.uzel(u.MaterialExpressionCameraVectorWS)
        elif t == 'cas': e = self.uzel(u.MaterialExpressionTime)
        elif t == 'mpc': e = self.uzel(u.MaterialExpressionCollectionParameter, collection=self.sada, parameter_name=d[1])
        elif t == 'tex':
            S = u.MaterialSamplerType
            e = self.uzel(u.MaterialExpressionTextureObjectParameter, parameter_name=d[1], texture=textury.tex(d[2]))
            nastav(e, sampler_type=S.SAMPLERTYPE_COLOR if d[3].startswith('barva') else S.SAMPLERTYPE_LINEAR_COLOR)
        elif t == 'cpd': e = self.uzel(u.MaterialExpressionScalarParameter, parameter_name=d[1], default_value=float(d[3]), use_custom_primitive_data=True, primitive_data_index=int(d[2]))
        elif t == 'cpb':
            r, g, b = (float(v) for v in d[3].split(','))
            e = self.uzel(u.MaterialExpressionVectorParameter, parameter_name=d[1], default_value=u.LinearColor(r, g, b, 1), use_custom_primitive_data=True, primitive_data_index=int(d[2]))
        elif t == 'ins':
            r, g, b = (float(v) for v in d[2].split(','))
            e = self.uzel(u.MaterialExpressionPerInstanceCustomData3Vector, const_default_value=u.LinearColor(r, g, b, 1), data_index=int(d[1]))
            if not ve_vs: e = self.pres_vs(e)
        elif t == 'nahoda':
            e = self.uzel(u.MaterialExpressionPerInstanceRandom)
            if not ve_vs: e = self.pres_vs(e)
        elif t == 'par': e = self.uzel(u.MaterialExpressionScalarParameter, parameter_name=d[1], default_value=float(d[2]))
        else: raise KeyError(z)
        self.uzly[k] = e
        return e

    def custom(self, jmeno, vstupy, vystupy, kod, slozek, ve_vs=False):
        T = unreal.CustomMaterialOutputType
        typ = {1: T.CMOT_FLOAT1, 2: T.CMOT_FLOAT2, 3: T.CMOT_FLOAT3, 4: T.CMOT_FLOAT4}
        c = self.uzel(unreal.MaterialExpressionCustom, -250, description=jmeno, output_type=typ[slozek])
        I, O = [], []
        for j, _ in vstupy:
            i = unreal.CustomInput()
            nastav(i, input_name=j)
            I.append(i)
        for j, n, *_ in vystupy:
            o = unreal.CustomOutput()
            nastav(o, output_name=j, output_type=typ[n])
            O.append(o)
        c.set_editor_property('inputs', I)
        if O: c.set_editor_property('additional_outputs', O)
        # výstupy Custom uzlu jsou v HLSL „inout“, musí mít hodnotu na všech cestách
        c.set_editor_property('code', ''.join('%s=0;\n' % j for j, *_ in vystupy) + kod)
        for j, z in vstupy: self.spoj(self.zdroj(z, ve_vs), '', c, j)
        return c


def postav(jmeno):
    cesta = SLOZKA + '/' + jmeno
    if aktualni(cesta): return nacti(cesta)
    d, sada, P = MATERIALY[jmeno], stav(), unreal.MaterialProperty
    m = vyrob(jmeno, 'Materialy', unreal.Material, unreal.MaterialFactoryNew())
    ma_normalu = any(v[2] == 'MP_NORMAL' for v in d['vystupy']) or d.get('normala_z_vs')
    nastav(m, two_sided=bool(d.get('dvoustranny')), blend_mode=getattr(unreal.BlendMode, 'BLEND_' + d.get('michani', 'OPAQUE')), shading_model=getattr(unreal.MaterialShadingModel, 'MSM_' + d.get('stinovani', 'DEFAULT_LIT')), tangent_space_normal=not ma_normalu,
           used_with_instanced_static_meshes=True, used_with_nanite=not d.get('pruhledne') and d.get('michani') not in ('TRANSLUCENT', 'ADDITIVE'))
    if d.get('domena'): nastav(m, material_domain=getattr(unreal.MaterialDomain, 'MD_' + d['domena']), used_with_volumetric_cloud=True)
    if d.get('michani') == 'MASKED': nastav(m, opacity_mask_clip_value=0.33)
    if d.get('pruhledne'): nastav(m, translucency_lighting_mode=unreal.TranslucencyLightingMode.TLM_SURFACE)
    g = Graf(m, sada, bool(d.get('dvoustranny')))
    c = g.custom(jmeno, d['vstupy'], d['vystupy'], d['kod'], d['hlavni'][0])
    ME.connect_material_property(c, '', getattr(P, d['hlavni'][1]))
    for j, _, p in d['vystupy']:
        if not ME.connect_material_property(c, j, getattr(P, p)): raise RuntimeError('%s: výstup %s → %s' % (jmeno, j, p))
    v = d.get('vs')
    if v:
        vy = [('Smer', 3)] if v.get('vystup_normala') else []
        w = g.custom(jmeno + '_VS', v['vstupy'], vy, v['kod'], 3, True)

        def do_sveta(vystup):
            if v['prostor'] == 'WORLD': return w, vystup
            t = g.uzel(unreal.MaterialExpressionTransform, -60, transform_source_type=unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_LOCAL, transform_type=unreal.MaterialVectorCoordTransform.TRANSFORM_WORLD)
            g.spoj(w, vystup, t, '')
            return t, ''
        ME.connect_material_property(*do_sveta(''), P.MP_WORLD_POSITION_OFFSET)
        if vy: ME.connect_material_property(g.pres_vs(*do_sveta('Smer')), '', P.MP_NORMAL)
    ME.layout_material_expressions(m)
    ME.recompile_material(m)
    oznac(m)
    unreal.EditorAssetLibrary.save_loaded_asset(m)
    return m


_kes = {}


def material(jmeno):
    """Hlavní materiál podle jména; při chybě vrátí výchozí, aby stavba světa pokračovala."""
    if jmeno not in _kes:
        try: _kes[jmeno] = postav(jmeno)
        except Exception as e:  # noqa: BLE001
            zapis('materiál %s: %s' % (jmeno, e), 'x')
            from .spolecne import CHYBY
            CHYBY.append('materiál %s: %s' % (jmeno, e))
            _kes[jmeno] = nacti('/Engine/BasicShapes/BasicShapeMaterial')
    return _kes[jmeno]


def instance(jmeno, rodic, **tex):
    """Varianta materiálu s jinými texturami, např. pro jednu buňku terénu."""
    cesta = SLOZKA + '/Dily/' + jmeno
    if jmeno in _kes: return _kes[jmeno]
    if aktualni(cesta): a = nacti(cesta)
    else:
        a = vyrob(jmeno, 'Materialy/Dily', unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        ME.set_material_instance_parent(a, material(rodic))
        for k, t in tex.items():
            try: ME.set_material_instance_texture_parameter_value(a, k, textury.tex(t))
            except RuntimeError as e: zapis('%s: %s, použije se výchozí' % (jmeno, e), '!')
        ME.update_material_instance(a)
        oznac(a)
    _kes[jmeno] = a
    return a
