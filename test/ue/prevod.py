# Převod HLSL z balíčku pro Unreal do GLSL ES 3.00: kontrola syntaxe a typů v prohlížeči (HLSL tu nemám čím přeložit)
import sys, re, json; sys.path.insert(0, '/home/claude/ue/BarrandovUE/Content/Python/barrandov'); import shadery as M
PRE = '''#version 300 es
precision highp float; precision highp int; precision highp sampler2D;
float sat(float x){return clamp(x,0.,1.);} vec2 sat(vec2 x){return clamp(x,0.,1.);} vec3 sat(vec3 x){return clamp(x,0.,1.);}
float lerp(float a,float b,float t){return mix(a,b,t);} vec2 lerp(vec2 a,vec2 b,float t){return mix(a,b,t);} vec3 lerp(vec3 a,vec3 b,float t){return mix(a,b,t);} vec3 lerp(vec3 a,float b,float t){return mix(a,vec3(b),t);} vec3 lerp(float a,vec3 b,float t){return mix(vec3(a),b,t);} vec4 lerp(vec4 a,vec4 b,float t){return mix(a,b,t);}
'''
TY = {'uv': 'vec2', 'P': 'vec3', 'kam': 'vec3', 'N': 'vec3', 'V': 'vec3', 'cas': 'float', 'mpc': 'float', 'tex': 'sampler2D', 'cpd': 'float', 'cpb': 'vec3', 'ins': 'vec3', 'par': 'float', 'nahoda': 'float'}
def typ(z): return 'float' if z == 'uv1x' else 'vec2' if z.startswith('uv') else TY[z.split(':')[0]]
def telo(k):
    g = []; ren = {}
    while True:
        m = re.search(r'struct (\w+)\s*\{', k)
        if not m: break
        i = m.end(); d = 1
        while d: d += {'{': 1, '}': -1}.get(k[i], 0); i += 1
        body = k[m.end():i - 1]; m2 = re.match(r'\s*;\s*%s (\w+);' % m.group(1), k[i:]); v = m2.group(1); fn = re.findall(r'(?:float\d?|int\d?)\s+(\w+)\s*\(', body)
        for f in fn: body = re.sub(r'(?<![\w.])%s\s*\(' % f, '%s_%s(' % (v, f), body)
        g.append(body); k = k[:m.start()] + k[i + m2.end():]
        for f in fn: k = re.sub(r'(?<!\w)%s\.%s\s*\(' % (v, f), '%s_%s(' % (v, f), k)
    g = [x.replace('Texture2D<float4>', 'sampler2D') for x in g]; k = k.replace('Texture2D<float4>', 'sampler2D')
    t = lambda s: re.sub(r'(\w+)\.Load\(([^()]*(?:\([^()]*\)[^()]*)*)\)', lambda m: 'texelFetch(%s,(%s).xy,0)' % (m.group(1), m.group(2)), re.sub(r'Texture2DSample\((\w+),\w+Sampler,', r'texture(\1,', re.sub(r'(\w+)\.GetDimensions\((\w+),(\w+)\);', r'{ivec2 q_=textureSize(\1,0);\2=uint(q_.x);\3=uint(q_.y);}', re.sub(r'(\w+)\.SampleLevel\(\w+Sampler,(\w+|vec2\([^()]*\)|float2\([^()]*\)),0\)', r'textureLod(\1,\2,0.)', s.replace('Texture2D<float4>', 'sampler2D')))))
    for a, b in ((r'\buint([23])\b', r'uvec\1'), (r'\bfloat([234])\b', r'vec\1'), (r'\bint([234])\b', r'ivec\1'), (r'\bfrac\b', 'fract'), (r'\bsaturate\b', 'sat'), (r'\batan2\b', 'atan'), (r'\bfmod\b', 'mod')): g = [re.sub(a, b, x) for x in g]; k = re.sub(a, b, k)
    return t('\n'.join(g)), t(k)
def fce(jm, vst, vyst, kod, nc):
    g, k = telo(kod); a = ','.join('%s %s' % (typ(z), j) for j, z in vst) + ''.join(',inout %s %s' % ('float' if n == 1 else 'vec%d' % n, j) for j, n, *_ in vyst); return g + '\n%s %s(%s){\n%s\n}\n' % ('float' if nc == 1 else 'vec%d' % nc, jm, a, k)
def cely(jm, m, hlavni=None):  # celý fragment shader; hodnoty jako uniformy
    o = PRE; vv = [(j, typ(z)) for j, z in m['vstupy']]; o += fce('F', m['vstupy'], m['vystupy'], m['kod'], m['hlavni'][0]); o += ''.join('uniform %s u_%s;' % (t, j) for j, t in vv) + 'out vec4 col;\n'
    o += (hlavni or 'void main(){ ' + ''.join('%s o_%s=%s;' % (('float', '0.') if n == 1 else ('vec%d' % n, 'vec%d(0.)' % n))[0:1] + (j, '0.' if n == 1 else 'vec%d(0.)' % n) if False else '%s o_%s=%s;' % ('float' if n == 1 else 'vec%d' % n, j, '0.' if n == 1 else 'vec%d(0.)' % n) for j, n, *_ in m['vystupy']) + 'col=vec4(F(' + ','.join('u_' + j for j, _ in vv) + ''.join(',o_' + j for j, *_ in m['vystupy']) + '),1.)' + ''.join('+vec4(o_%s)' % j if n == 1 else '+vec4(o_%s,0.)' % j for j, n, *_ in m['vystupy']) + '; }'); return o
if __name__ == '__main__':
    out = {}
    for jm, m in M.MATERIALY.items():
        out[jm] = cely(jm, m)
        if 'vs' in m:
            v = m['vs']; vy = [('Smer', 3)] if v.get('vystup_normala') else []; out[jm + '/vs'] = cely(jm, dict(vstupy=v['vstupy'], vystupy=vy, kod=v['kod'], hlavni=(3, '')))
    json.dump(out, open('/tmp/glsl.json', 'w')); print(len(out), 'shaderů')
