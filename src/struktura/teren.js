// Technická mapa: papír ve tvaru terénu. Dlaždice 128 m ve čtyřech hustotách, výšky z textury, jemné stínování svahů a tóny druhů povrchu
import * as THREE from 'three';
import * as A from '../assets.js';
import { DEL, SIR, X0, Z0 } from './data.js';
import { HL } from './cary.js';

const D = 128, NI = SIR / D, NK = DEL / D;
const VS = HL + /* glsl */`in vec3 position; in vec3 ad; uniform sampler2D tH; uniform float uKrok; out vec3 vP; out float vS;
void main(){ vec2 g=ad.xy*64.+position.xy*uKrok; float y=texelFetch(tH,ivec2(min(g,vec2(2240.,1408.))+.5),0).r; vS=position.z; vP=vec3(${X0}.+g.x*2.,y-position.z*(4.+uKrok*2.),${Z0}.+g.y*2.); gl_Position=uVP*vec4(vP,1.); }`;
const FS = HL + /* glsl */`in vec3 vP; in float vS; uniform sampler2D tH,tTr; uniform highp usampler2D tPa; uniform float uTrd,uPv; out vec4 o;
float h(ivec2 i){ return texelFetch(tH,clamp(i,ivec2(0),ivec2(2240,1408)),0).r; }
void main(){ vec2 g=(vP.xz-vec2(${X0}.,${Z0}.))*.5; ivec2 i=ivec2(g); vec2 f=g-vec2(i); float a=h(i),b=h(i+ivec2(1,0)),c=h(i+ivec2(0,1)),d=h(i+ivec2(1,1)); vec2 s=vec2(mix(b-a,d-c,f.y),mix(c-a,d-b,f.x))*.5; vec3 N=normalize(vec3(-s.x,1.,-s.y)); float t=.955+.05*clamp(dot(N,normalize(vec3(-.62,.62,-.48)))*1.35-.15,0.,1.);
 float D=distance(vP,uKam),m=D*uK; int k=int(texture(tTr,(vP.xz-vec2(${X0}.,${Z0}.))/vec2(${SIR}.,${DEL}.)).r*255.+.5)/8-1; float q=0.;
 if(k==3||k==13)q=.055; else if(k==5)q=.045; else if(k==4||k==16||k==7)q=.022; else if(k==1)q=.030; else if(k==10)q=.075; else if(k==11||k==17)q=.02; else if(k==6||k==15)q=.035; t-=q*uTrd;
 if(k==10&&m<1.2){ float w=abs(fract(vP.z/2.4+.12*sin(vP.x*.35))-.5)*2.; t-=.10*uTrd*smoothstep(.86+m*.05,.96,w)*(1.-smoothstep(.5,1.2,m)); }
 vec3 kc=uPap*t; if(uPv>.5){ uint p=texelFetch(tPa,ivec2(vP.xz-vec2(${X0}.,${Z0}.)),0).r; if(float(p)==uPv)kc*=vec3(1.,.90,.88); } o=vec4(kc,1.); }`;

export class Teren {
  constructor(U, V, sc) {
    this.U = U; this.V = V; const t = new THREE.DataTexture(V.h, V.W, V.H, THREE.RedFormat, THREE.FloatType); t.needsUpdate = true; U.tH.value = t; this.uTr = { value: null }; this.uTrd = { value: 1 }; this.uPv = { value: 0 }; const pr = new THREE.DataTexture(new Uint16Array(1), 1, 1, THREE.RedIntegerFormat, THREE.UnsignedShortType); pr.internalFormat = 'R16UI'; pr.needsUpdate = true; this.uPa = { value: pr }; this.stupne = [];
    this.vyska = new Float32Array(NI * NK * 2); for (let k = 0; k < NK; k++) for (let i = 0; i < NI; i++) { let a = 1e9, b = -1e9; for (let z = 0; z <= 64; z += 2) for (let x = 0; x <= 64; x += 2) { const h = V.h[(k * 64 + z) * V.W + i * 64 + x]; if (h < a) a = h; if (h > b) b = h; } this.vyska[(k * NI + i) * 2] = a - 2; this.vyska[(k * NI + i) * 2 + 1] = b + 2; }
    for (const n of [64, 32, 16, 8]) {
      const P = [], I = [], W = n + 1; for (let z = 0; z <= n; z++) for (let x = 0; x <= n; x++) P.push(x, z, 0); const id = (x, z) => z * W + x; for (let z = 0; z < n; z++) for (let x = 0; x < n; x++) I.push(id(x, z), id(x, z + 1), id(x + 1, z), id(x + 1, z), id(x, z + 1), id(x + 1, z + 1));
      for (const f of [q => [q, 0], q => [q, n], q => [0, q], q => [n, q]]) { const o = P.length / 3; for (let q = 0; q <= n; q++) { const [x, z] = f(q); P.push(x, z, 0, x, z, 1); if (q) { const a = o + q * 2 - 2; I.push(a, a + 1, a + 2, a + 2, a + 1, a + 3); } } }      // lem přes spáry mezi hustotami
      const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(P), 3)); g.setIndex(I); const a = new THREE.InstancedBufferAttribute(new Float32Array(NI * NK * 3), 3); a.setUsage(THREE.DynamicDrawUsage); g.setAttribute('ad', a); g.instanceCount = 0;
      const M = new THREE.RawShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: VS, fragmentShader: FS, uniforms: { ...U, tTr: this.uTr, uTrd: this.uTrd, uPv: this.uPv, tPa: this.uPa, uKrok: { value: 64 / n } }, side: THREE.DoubleSide, polygonOffset: true, polygonOffsetFactor: 1, polygonOffsetUnits: 2 });
      const m = new THREE.Mesh(g, M); m.frustumCulled = false; m.renderOrder = 0; sc.add(m); this.stupne.push(m);
    }
  }
  /** Druhy povrchu jako jemné tóny papíru. */
  async tridy() { const q = await A.raw('tridy.webp'), n = q.w * q.h, d = new Uint8Array(n); for (let i = 0; i < n; i++) d[i] = q.d[i * 4]; const t = new THREE.DataTexture(d, q.w, q.h, THREE.RedFormat); t.unpackAlignment = 1; t.magFilter = t.minFilter = THREE.NearestFilter; t.needsUpdate = true; this.uTr.value = t; }
  /** Čísla parcel po metru: podbarvení vybrané parcely. */
  parcely(p) { const t = new THREE.DataTexture(p.d, p.w, p.h, THREE.RedIntegerFormat, THREE.UnsignedShortType); t.internalFormat = 'R16UI'; t.unpackAlignment = 2; t.needsUpdate = true; this.uPa.value = t; }
  krok(kam, fr) {
    const n = [0, 0, 0, 0], b = new THREE.Box3(), K = this.U.uK.value;
    for (let k = 0; k < NK; k++) for (let i = 0; i < NI; i++) {
      const q = (k * NI + i) * 2; b.min.set(X0 + i * D, this.vyska[q], Z0 + k * D); b.max.set(X0 + (i + 1) * D, this.vyska[q + 1], Z0 + (k + 1) * D); if (!fr.intersectsBox(b)) continue;
      const m = b.distanceToPoint(kam) * K, s = m < .32 ? 0 : m < .9 ? 1 : m < 2.6 ? 2 : 3, a = this.stupne[s].geometry.attributes.ad; a.array.set([i, k, 0], n[s]++ * 3);
    }
    this.stupne.forEach((m, s) => { m.geometry.instanceCount = n[s]; m.visible = n[s] > 0; const a = m.geometry.attributes.ad; a.clearUpdateRanges(); a.addUpdateRange(0, n[s] * 3); a.needsUpdate = true; });
  }
}
