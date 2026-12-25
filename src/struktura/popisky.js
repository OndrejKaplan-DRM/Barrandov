// Technická mapa: popisky z tabulky vzdáleností (ostré v každé velikosti). Jedna instance = jeden znak; nejdřív se kreslí papír kolem písma, pak inkoust
import * as THREE from 'three';
import * as A from '../assets.js';
import { BLOK, NX, X0, Y0, Z0 } from './data.js';
import { BARVA, HL, OKRAJ, sitBloku } from './cary.js';

/** Režimy: 0 leží na zemi podle úhlu, 1 natáčí se ke čtenáři, 2 stálá velikost v bodech obrazu. */
export const LEZI = 0, KE_MNE = 1, STALY = 2;
const VS = HL + BARVA + /* glsl */`in vec3 position; in vec4 ta,tb,tc; uniform vec3 uBlk,uPr,uNa,uDo; uniform vec2 uAtl; uniform float uSkl; uniform sampler2D tZn; out vec2 vU; out vec4 vC; flat out float vW;
void main(){ gl_Position=vec4(2.,2.,2.,1.); vU=vec2(0.); vC=vec4(0.); vW=1.; int q=int(tc.x+.5),l=q&255,j=(q>>8)&3,m=(q>>10)&3; bool dru=(q>>12&1)==1; if(texelFetch(tVr,ivec2(l,0),0).x<.5||float(j)>uJist)return; vec3 P=ta.xyz*.01+uBlk; P.y+=rozloz(P.y,tc.y); float D=distance(P,uKam); vec4 C=uVP*vec4(P,1.); if(C.w<.5)return; float mpp=C.w*uK,s=tb.w*.01,px=s/mpp; if(m==2){ px=tb.w*.1; s=px*mpp; } else { px=min(px,tc.z); s=px*mpp; }
 float al=(m==2?1.:smoothstep(6.6,8.,px))*(1.-smoothstep(tc.w*.001*.8,tc.w*.001,mpp)); if(al<.02)return; vec3 r,u; if(m==0){ float a=ta.w*1e-4-3.2; r=vec3(cos(a),0.,sin(a)); u=vec3(r.z,0.,-r.x); if(dot(r,uPr)<-.05||abs(dot(r,uPr))<=.05&&dot(u,uDo)<0.){ r=-r; u=-u; } } else { r=uPr; u=m==2?uNa:normalize(mix(uDo,uNa,uSkl)); }
 ivec2 z=ivec2(int(tb.z+.5),0); vec4 g=texelFetch(tZn,z,0),e=texelFetch(tZn,z+ivec2(0,1),0); vec2 k=vec2(position.x,position.y*.5+.5),o=(tb.xy-32768.)/512.+vec2(e.x,e.y)+k*g.zw/40.; P+=(r*o.x+u*o.y)*s; float po=min((m==0?.15:.6)+D*.0035*uPred,D*.3); vec4 Q=uVP*vec4(P,1.),R=uVP*vec4(P+(uKam-P)*(po/D),1.); Q.z=dru?-Q.w*.999:R.z/R.w*Q.w; gl_Position=Q; vU=(g.xy+vec2(k.x,1.-k.y)*g.zw)/uAtl; vW=max(px*uDpr/40.,.05); vC=vec4(inkoust(l,j,tc.y,dru?0.:D),al); }`;
const FS = HL + /* glsl */`in vec2 vU; in vec4 vC; flat in float vW; uniform sampler2D tAt; uniform float uObr; out vec4 o; void main(){ float d=(texture(tAt,vU).r*255.-128.)/127.*6.*vW,a=clamp(d+.5+.12,0.,1.),b=clamp(d+min(3.2,1.1+vW*2.6)+.5,0.,1.); if(uObr>.5){ if(b*vC.a<.02)discard; o=vec4(uPap,b*vC.a*.92); } else { if(a*vC.a<.02)discard; o=vec4(vC.rgb,a*vC.a); } }`;

export class Popisky {
  constructor(U, sc, vr) { this.U = U; this.sc = sc; this.vr = vr; this.b = []; this.site = []; this.sm = { uPr: { value: new THREE.Vector3() }, uNa: { value: new THREE.Vector3() }, uDo: { value: new THREE.Vector3() }, uSkl: { value: 0 } }; }
  async nacti(M) {
    this.M = M; const q = await A.raw('vykres_pismo.webp'), n = q.w * q.h, d = new Uint8Array(n); for (let i = 0; i < n; i++) d[i] = q.d[i * 4]; const t = new THREE.DataTexture(d, q.w, q.h, THREE.RedFormat); t.unpackAlignment = 1; t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearFilter; t.needsUpdate = true;
    const Z = Object.keys(M.z), f = new Float32Array(Z.length * 8); this.zn = new Map(); Z.forEach((z, i) => { const [x, y, w, h, a, b, s] = M.z[z]; this.zn.set(z, [i, s, w]); f.set([x, y, w, h], i * 4); f.set([a, b, s, 0], (Z.length + i) * 4); }); const tz = new THREE.DataTexture(f, Z.length, 2, THREE.RGBAFormat, THREE.FloatType); tz.needsUpdate = true;
    const u = { ...this.U, ...this.sm, tAt: { value: t }, tZn: { value: tz }, uAtl: { value: new THREE.Vector2(q.w, q.h) } }, lat = o => new THREE.RawShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: VS, fragmentShader: FS, uniforms: { ...u, uObr: { value: o }, uBlk: { value: new THREE.Vector3() } }, transparent: true, depthWrite: false, side: THREE.DoubleSide }); this.L = [lat(1), lat(0)];
  }
  sirka(t, ro = 0) { let s = 0; for (const z of t) s += (this.zn.get(z)?.[1] ?? .4) + ro; return s - ro; }
  /** Popisek; vel = výška písma v metrech (režim 2: v bodech), zar = zarovnání 0 vlevo, .5 na střed, 1 vpravo; max = největší výška v bodech, dal = největší měřítko. */
  text(t, x, y, z, { vrstva, vel = 3, uhel = 0, rezim = KE_MNE, jist = 0, dum = 65535, max = 21, dal = 60, zar = .5, dy = -.36, ro = 0, daleko = false }) {
    const l = this.vr.id.get(vrstva), i = Math.floor((x - X0) / BLOK), k = Math.floor((z - Z0) / BLOK); if (l === undefined || i < 0 || k < 0 || i >= NX || k >= 11) return;
    const B = this.b[k * NX + i] ??= { d: new Uint16Array(3072), n: 0, y0: 1e9, y1: -1e9, i, k, dal: 0 }; let u = -this.sirka(t, ro) * zar; while (uhel > 3.2) uhel -= 6.283185; while (uhel < -3.2) uhel += 6.283185;
    for (const c of t) {
      const g = this.zn.get(c); if (!g) { u += .4 + ro; continue; } if (g[2]) {
        if (B.n + 12 > B.d.length) { const d = new Uint16Array(B.d.length * 2); d.set(B.d); B.d = d; } const D = B.d; let m = B.n; D[m++] = (x - X0 - i * BLOK + OKRAJ) * 100 + .5; D[m++] = (y - Y0) * 100 + .5; D[m++] = (z - Z0 - k * BLOK + OKRAJ) * 100 + .5; D[m++] = (uhel + 3.2) * 1e4 + .5;
        D[m++] = Math.max(0, Math.min(65535, u * 512 + 32768)); D[m++] = Math.max(0, Math.min(65535, dy * 512 + 32768)); D[m++] = g[0]; D[m++] = Math.min(65535, vel * (rezim === STALY ? 10 : 100) + .5); D[m++] = l | jist << 8 | rezim << 10 | (daleko ? 4096 : 0); D[m++] = dum; D[m++] = max; D[m++] = Math.min(65535, dal * 1000); B.n = m;
      } u += g[1] + ro;
    } B.y0 = Math.min(B.y0, y - 1); B.y1 = Math.max(B.y1, y + vel); B.dal = Math.max(B.dal, rezim === STALY ? dal : Math.min(dal, vel / 6.6));
  }
  /** Sítě z dosud přidaných popisků; vrací je pro ořez a řazení podle vzdálenosti. */
  hotovo() {
    const S = []; for (const B of this.b) {
      if (!B?.n) continue; const ib = new THREE.InstancedInterleavedBuffer(B.d.slice(0, B.n), 12, 1); for (const o of [0, 1]) { const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array([0, -1, 0, 1, -1, 0, 0, 1, 0, 1, 1, 0]), 3)); g.setIndex([0, 1, 2, 2, 1, 3]); ['ta', 'tb', 'tc'].forEach((a, q) => g.setAttribute(a, new THREE.InterleavedBufferAttribute(ib, 4, q * 4))); g.instanceCount = B.n / 12; const m = sitBloku(g, this.L[o], B, B.dal, 8 + o); this.sc.add(m); S.push(m); }
    } this.b = []; this.site.push(...S); return S;
  }
  krok(C, sk) { const e = C.matrixWorld.elements, s = this.sm; s.uPr.value.set(e[0], e[1], e[2]); s.uNa.value.set(e[4], e[5], e[6]); const f = new THREE.Vector3(e[4], 0, e[6]); if (f.lengthSq() < 1e-6) f.set(-e[8], 0, -e[10]); s.uDo.value.copy(f.normalize()); s.uSkl.value = 1 - Math.min(1, Math.max(0, (sk - .45) / .6)); }
}
