// Pouliční lampy: výšky a počet ramen změřené ze stínů na leteckém snímku (tools/gen2/lampy.py), tvar podle uličních fotek (patka, stupňovitý stožár, oblouk, kapkové svítidlo)
import * as THREE from 'three';
import { Geo } from './geo.js';
const KOV = 0x9aa0a3,
  SKLO = 9; // SKLO = díl, který se zvedá s výškou stožáru (viz geo.js, druh 9)
const ZAKL = [5, 9.5, 12],
  RAMENO = [0, 1.55, 2.25],
  E0 = [1.2, 1.3, 1.45]; // výška, na kterou je tvar postavený; vyložení; osvětlení země pod lampou
// druh v datech 0 park, 1 ulice, 2 hlavní ulice, 3 rychlostní silnice; poslední dvě mají stejný tvar
const tvarDruh = t => Math.min(2, t);

// svítidlo: úzké u ramene, široké a vypouklé vpředu, dole sklo
function svitidlo(g, x, y, s, sklon, teple) {
  const c = Math.cos(sklon),
    q = Math.sin(sklon),
    P = (u, v, w) => [x + s * (u * c - v * q), y + u * q + v * c, w],
    R = [
      [0, 0.035, 0.045, 0.05],
      [0.24, 0.07, 0.075, 0.1],
      [0.52, 0.05, 0.095, 0.15],
      [0.74, 0.02, 0.055, 0.11]
    ];
  g.set(0xb9b6a6, [0.5, 0.06]);
  for (let i = 0; i < 3; i++) {
    const [u0, d0, h0, w0] = R[i],
      [u1, d1, h1, w1] = R[i + 1],
      A = [P(u0, -d0, -w0), P(u0, -d0, w0), P(u0, h0, w0 * 0.7), P(u0, h0, -w0 * 0.7)],
      B = [P(u1, -d1, -w1), P(u1, -d1, w1), P(u1, h1, w1 * 0.7), P(u1, h1, -w1 * 0.7)];
    for (let k = 0; k < 4; k++) {
      const n = (k + 1) % 4;
      s > 0 ? g.quad(A[k], B[k], B[n], A[n]) : g.quad(A[n], B[n], B[k], A[k]);
    }
  }
  const [u, d, h, w] = R[3];
  g.quad(P(u, -d, -w), P(u, -d, w), P(u, h, w * 0.7), P(u, h, -w * 0.7));
  g.set(teple ? 0xffd9a6 : 0xfff0dd, [0.25, 0.04, 0.42]);
  const S = [
    [0.27, -0.085, 0.085],
    [0.46, -0.115, 0.12],
    [0.66, -0.05, 0.1]
  ];
  for (let i = 0; i < 2; i++) {
    const [a, e, b] = S[i],
      [a1, e1, b1] = S[i + 1];
    g.quad(P(a, e, -b), P(a1, e1, -b1), P(a1, e1, b1), P(a, e, b));
  }
}
function sloup(t, ramen) {
  const g = new Geo(),
    h = ZAKL[t],
    a = RAMENO[t];
  if (!t) {
    // parková: štíhlý stožár a talířové svítidlo
    g.set(0x4a5450, [0.55, 0.3])
      .cyl(0.085, 0.08, 0.75, 10)
      .cyl(0.045, 0.032, h - 0.72, 8, 0, 0.72, 0)
      .cyl(0.05, 0.21, 0.1, 12, 0, h - 0.06, 0);
    g.set(0xfff2dc, [0.3, 0.04, 0.055]).cyl(0.17, 0.19, 0.27, 12, 0, h + 0.04, 0, false);
    g.set(0x4a5450, [0.5, 0.3]).cyl(0.3, 0.08, 0.13, 12, 0, h + 0.31, 0);
  } else {
    // litinová patka jako na fotce z Lohniského: válec s kulatým vrškem, dvířka
    g.set([0.17, 0.175, 0.175], [0.78, 0.05])
      .cyl(0.185, 0.18, 0.72, 12, 0, 0, 0, false)
      .cyl(0.18, 0.15, 0.13, 12, 0, 0.72, 0, false)
      .cyl(0.15, 0.1, 0.08, 12, 0, 0.85, 0)
      .set([0.12, 0.125, 0.125], [0.8])
      .box(0.012, 0.34, 0.16, 0.182, 0.22, 0);
    const z = h * 0.44,
      v = h - (t > 1 ? 1.25 : 0.95);
    g.set(KOV, [0.52, 0.28])
      .cyl(0.082, 0.075, z - 0.9, 10, 0, 0.9, 0, false)
      .cyl(0.084, 0.062, 0.1, 10, 0, z, 0, false)
      .cyl(0.06, 0.052, v - z - 0.1, 8, 0, z + 0.1, 0, false)
      .cyl(0.062, 0.045, 0.09, 8, 0, v - 0.55, 0, false);
    const r = t > 1 ? 0.95 : 0.72,
      sk = 0.14; // oblouk ze svislice do mírného stoupání
    for (const s of ramen > 1 ? [1, -1] : [1]) {
      const P = [[0, v - 0.5, 0]],
        n = 7;
      for (let k = 0; k <= n; k++) {
        const q = (k / n) * (Math.PI / 2 - sk);
        P.push([s * r * (1 - Math.cos(q)), v + r * Math.sin(q), 0]);
      }
      const [ex, ey] = P[P.length - 1],
        ax = Math.abs(ex),
        L = a - 0.1 - ax;
      P.push([s * (ax + L), ey + L * Math.tan(sk), 0]);
      g.set(KOV, [0.52, 0.28]).tube(P, 0.034, 7);
      svitidlo(g, s * (ax + L), ey + L * Math.tan(sk), s, sk, t === 1);
    }
    if (ramen > 1)
      g.set(KOV, [0.52, 0.28]).tube(
        [
          [-0.1, v + 0.4, 0],
          [0.1, v + 0.4, 0]
        ],
        0.018,
        5
      );
  }
  for (let i = 0; i < g.p.length; i += 3) if (g.p[i + 1] > 1.5) g.m[(i / 3) * 4 + 3] = SKLO;
  return g;
}
// postaví lampy a vrátí svítidla [{hx, hy, hz, y, t, e}] pro světelnou mapu a body v dálce
export function lampy(props, O, at) {
  const S = [],
    T = new Map();
  for (const l of O.lampy) {
    const t = tvarDruh(l[3]),
      h = l[4] ?? ZAKL[t],
      n = t ? (l[5] ?? 1) : 1,
      o = { ...at(l, -0.05), a: l[2], c: [1 + h - ZAKL[t], 1, 1] },
      k = t * 10 + n;
    (T.get(k) ?? T.set(k, []).get(k)).push(o);
    const a = t ? RAMENO[t] + 0.4 : 0,
      c = Math.cos(l[2]),
      s = Math.sin(l[2]);
    for (const z of n > 1 ? [1, -1] : [1])
      S.push({ hx: o.x + c * a * z, hz: o.z - s * a * z, hy: o.y + h + (t ? 0.1 : 0.2), y: o.y, t, e: E0[t] * (n > 1 ? 0.72 : 1) });
  }
  for (const [k, L] of T) {
    const g = sloup(Math.floor(k / 10), k % 10);
    g.jm = 'lampa';
    props.add(g, L, 420);
  }
  props.bodyLamp = body(props.B, S);
  mapa(props.B, S);
  return S;
}
// svítící body lamp do dálky
function body(B, S) {
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(S.flatMap(i => [i.hx, i.hy, i.hz])), 3));
  g.setAttribute('t', new THREE.BufferAttribute(new Float32Array(S.map(i => i.t)), 1));
  const m = new THREE.ShaderMaterial({
    glslVersion: THREE.GLSL3,
    uniforms: { ...B.U, uPx: { value: 700 }, uZar: { value: 1 } },
    transparent: true,
    depthWrite: false,
    blending: THREE.CustomBlending,
    blendSrc: THREE.OneFactor,
    blendDst: THREE.OneFactor,
    blendSrcAlpha: THREE.ZeroFactor,
    blendDstAlpha: THREE.OneFactor,
    vertexShader:
      'uniform vec3 uCam;uniform float uPx,uFogD;in float t;out vec3 c;void main(){vec4 p=viewMatrix*vec4(position,1.);float d=-p.z;gl_Position=projectionMatrix*p;float s=(t<.5?.45:.62)*uPx/max(d,.5);gl_PointSize=clamp(s*3.6,2.6,120.);float k=min(1.,s*3.6/2.6);c=(t>.5&&t<1.5?vec3(1.,.62,.30):vec3(1.,.86,.66))*k*k*exp(-uFogD*d);}',
    fragmentShader:
      'precision highp float;uniform float uLampK,uZar;in vec3 c;layout(location=0) out vec4 o;void main(){vec2 p=gl_PointCoord*2.-1.;float r=dot(p,p);if(r>1.)discard;float h=1.-r;o=vec4(c*uLampK*(exp(-r*34.)*mix(5.,16.,uZar)+uZar*.20*h*h*h/(1.+r*16.)),0.);}'
  });
  const p = new THREE.Points(g, m);
  p.frustumCulled = false;
  p.renderOrder = 60;
  B.world.scene.add(p);
  return p;
}
// osvětlenost od lamp po 2 m, dvě barvy (R sodík, G bílá): svítivost podle výšky, aby pod každou lampou bylo světla stejně
function mapa(B, S) {
  const W = B.world,
    w = Math.ceil(W.wx / 2),
    h = Math.ceil(W.wz / 2),
    f = new Float32Array(w * h * 2);
  for (const l of S) {
    const H = l.hy - l.y,
      I = l.e * H * H,
      R = 9 + H * 2.6,
      cx = (l.hx - W.X0) / 2,
      cz = (l.hz - W.Z0) / 2,
      k = R / 2,
      ch = l.t === 1 ? 0 : 1;
    for (let j = Math.max(0, (cz - k) | 0); j <= Math.min(h - 1, cz + k); j++)
      for (let i = Math.max(0, (cx - k) | 0); i <= Math.min(w - 1, cx + k); i++) {
        const dx = (i + 0.5 - cx) * 2,
          dz = (j + 0.5 - cz) * 2,
          r2 = dx * dx + dz * dz;
        if (r2 > R * R) continue;
        const q = r2 + H * H;
        f[(j * w + i) * 2 + ch] += ((I * H) / (q * Math.sqrt(q))) * (1 - r2 / (R * R));
      }
  }
  const d = new Uint8Array(w * h * 2);
  for (let i = 0; i < d.length; i++) d[i] = Math.min(255, Math.sqrt(Math.min(1, f[i] / 2.2)) * 255);
  const t = new THREE.DataTexture(d, w, h, THREE.RGFormat);
  t.unpackAlignment = 1;
  t.minFilter = t.magFilter = THREE.LinearFilter;
  t.needsUpdate = true;
  B.U.tLamp.value = t;
  B.U.uLampA.value.set(1, 0.6, 0.27).multiplyScalar(2.2);
  B.U.uLampB.value.set(1, 0.84, 0.64).multiplyScalar(2.2);
}
