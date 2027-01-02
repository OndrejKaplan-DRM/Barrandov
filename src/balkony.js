// Lodžie a balkony: deska, zábradlí a sloupky jako instance po buňkách; rozměr a barva z tabulky domů
import * as THREE from 'three';
import { mat, WX } from './spolecne.js';

// základ: x v podílu šířky (0–1) + pevný posun, z v podílu vyložení + posun; druh povrchu: 0 výplň, 1 kov, 2 beton
function zaklad() {
  const p = [], o = [], n = [], d = [], I = [];
  const kvadr = (x0, dx0, x1, dx1, y0, y1, z0, dz0, z1, dz1, dr) => { // každá souřadnice = podíl + posun
    const V = [[x0, dx0], [x1, dx1]], Y = [y0, y1], Z = [[z0, dz0], [z1, dz1]], F = [[[0, 0, 1], [1, 0, 1], [1, 1, 1], [0, 1, 1], [0, 0, 1]], [[1, 0, 0], [0, 0, 0], [0, 1, 0], [1, 1, 0], [0, 0, -1]], [[1, 0, 1], [1, 0, 0], [1, 1, 0], [1, 1, 1], [1, 0, 0]], [[0, 0, 0], [0, 0, 1], [0, 1, 1], [0, 1, 0], [-1, 0, 0]], [[0, 1, 1], [1, 1, 1], [1, 1, 0], [0, 1, 0], [0, 1, 0]], [[0, 0, 0], [1, 0, 0], [1, 0, 1], [0, 0, 1], [0, -1, 0]]];
    for (const f of F) { const b = p.length / 3; for (let k = 0; k < 4; k++) { const [i, j, l] = f[k]; p.push(V[i][0], Y[j], Z[l][0]); o.push(V[i][1], Z[l][1]); n.push(...f[4]); d.push(dr); } I.push(b, b + 1, b + 2, b, b + 2, b + 3); }
  };
  kvadr(0, .03, 1, -.03, .06, .98, 1, -.035, 1, -.005, 0);                  // čelní výplň
  kvadr(0, 0, 0, .03, .06, .98, 0, 0, 1, -.02, 0); kvadr(1, -.03, 1, 0, .06, .98, 0, 0, 1, -.02, 0); // boky
  kvadr(0, 0, 1, 0, .98, 1.04, 1, -.055, 1, .01, 1);                       // madlo
  kvadr(0, 0, 1, 0, .04, .075, 1, -.045, 1, 0, 1);                         // spodní profil
  kvadr(0, 0, 0, .05, -.02, 1.04, 1, -.05, 1, 0, 1); kvadr(1, -.05, 1, 0, -.02, 1.04, 1, -.05, 1, 0, 1); kvadr(.5, -.02, .5, .02, .04, 1., 1, -.045, 1, -.002, 1);
  kvadr(0, -.02, 1, .02, -.17, .015, 0, -.02, 1, -.01, 2);                 // hrana desky
  return { p: new Float32Array(p), o: new Float32Array(o), n: new Int8Array(n.map(v => v * 127)), d: new Float32Array(d), I: new Uint16Array(I) };
}
const VS = /* glsl */`in vec2 of; in float dr; in vec4 iA; in vec4 iB; uniform highp sampler2D tPal; out vec3 vP; out vec3 vN; out vec3 vQ; flat out vec3 vC; flat out vec4 vS; out float vD;
void main(){ float w=iB.x,pr=max(iB.y,.07); vec3 l=vec3((position.x-.5)*w+of.x,position.y,position.z*pr+of.y); if(iB.w>199.){ if(dr<.5){ l.y=mix(-.17,.94,(position.y-.06)/.92); if(position.z>.5)l.z+=of.y<-.01?-.10:.02; } else if(dr<1.5&&!(position.y>.97&&normal.y>-.5))l.y=min(l.y,.93); } float a=cos(iA.w),b=sin(iA.w); vP=vec3(a*l.x+b*l.z,l.y,-b*l.x+a*l.z)+iA.xyz; vN=vec3(a*normal.x+b*normal.z,normal.y,-b*normal.x+a*normal.z); vQ=vec3(position.x*w,position.y,position.z*pr); int i=int(iB.z+.5); vC=texelFetch(tPal,ivec2(i&63,i>>6),0).rgb; vS=vec4(w,pr,iB.w,dr); vD=dr; gl_Position=projectionMatrix*viewMatrix*vec4(vP,1.); }`;
const FS = WX + /* glsl */`in vec3 vP; in vec3 vN; in vec3 vQ; flat in vec3 vC; flat in vec4 vS; in float vD; void main(){ vec3 V=uCam-vP; float d=length(V); V/=d; vec3 N=normalize(vN); if(dot(N,V)<0.)N=-N; float s=fract(vS.z*.137),px=fwidth(vQ.x)+fwidth(vQ.z)+fwidth(vQ.y); Mat m; m.a=vC; m.n=N; m.r=.7; m.f0=.04; m.ao=.92; m.em=vec3(0); m.sh=1.; m.sss=0.; m.so=0.; float u=abs(vN.y)>.5?vQ.x:vQ.x+vQ.z;
 if(vD<.5&&vS.z>199.){ m.a*=.90+.14*fbm(vec2(u*.8,vP.y*.5)); m.r=.9; }
 else if(vD<.5){ float t=fract(vS.z*.0513); float n=max(1.,floor(vS.x/.95+.5)),j=abs(fract(u/vS.x*n+.5)-.5)*vS.x/n; 
  if(t<.30){ // svislé tyče
   float d0=.0575-abs(fract(u/.115)-.5)*.115,pw=max(px,.001),a=mix(clamp((.008-d0)/pw+.5,0.,1.)*min(1.,.016/pw),.14,smoothstep(.03,.07,px)); if(a<ign(gl_FragCoord.xy)*.94+.03)discard; m.a=vec3(.42); m.r=.45; m.f0=.12; }
  else if(t<.52){ // mléčné sklo
   vec3 R=reflect(-V,N); float F=.05+.95*pow(clamp(1.-dot(V,N),0.,1.),5.); m.a=mix(vC,vec3(.62,.66,.66),.6); m.r=.25; m.a*=1.-.5*(1.-smoothstep(.012,.012+px,j)); }
  else { m.a*=1.-.35*(1.-smoothstep(.006,.006+px,j)); m.a*=.94+.1*fbm(vP.xz*.7+vP.y); } }
 else if(vD<1.5){ m.a=vec3(.50,.505,.51); m.r=.42; m.f0=.14; }
 else { m.a=vec3(.36,.35,.33)*(.9+.2*fbm(vec2(u*1.3,vP.y))); if(vN.y<-.5)m.ao=.45; }
 float rf; wx(m,vP,.5,0.,0.,rf); fin(lit(m,vP,V,vP.y-6.),vP,0.); }`;

export class Balkony {
  constructor(W) {
    this.W = W; const L = this.L = W.domy.L, C = new Map(), P = 32; for (let i = 0; i < L.length; i += 8) { const k = Math.floor(L[i] / P) + ',' + Math.floor(L[i + 2] / P); (C.get(k) || C.set(k, []).get(k)).push(i); }
    this.m = mat(W.U, VS, FS, { tPal: W.domy.T.tPal }, { defines: { SHQ: W.q.shq }, p: { side: THREE.DoubleSide } }); this.D = { usporna: 130, stredni: 260, vysoka: 420, ultra: 650 }[W.q.id] || 260; W.domy.T.uBal.value = this.D;
    this.dm = new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, side: THREE.DoubleSide, vertexShader: 'in vec2 of; in vec4 iA; in vec4 iB; void main(){ float w=iB.x,pr=max(iB.y,.07); vec3 l=vec3((position.x-.5)*w+of.x,position.y,position.z*pr+of.y); float a=cos(iA.w),b=sin(iA.w); gl_Position=projectionMatrix*viewMatrix*vec4(vec3(a*l.x+b*l.z,l.y,-b*l.x+a*l.z)+iA.xyz,1.); }', fragmentShader: 'out vec4 o; void main(){ o=vec4(1.); }' });
    const z = this.z = zaklad(); this.t = z.I.length / 3; this.b = [...C.values()].map((q, id) => { const bx = new THREE.Box3(), v = new THREE.Vector3(); let r = 0; for (const i of q) { bx.expandByPoint(v.set(L[i], L[i + 1], L[i + 2])); r = Math.max(r, this.polomer(i)); } bx.expandByScalar(r + .3); bx.max.y += 1; return { id, q, bx }; });
    this.a = [new THREE.BufferAttribute(z.p, 3), new THREE.BufferAttribute(z.n, 3, true), new THREE.BufferAttribute(z.o, 2), new THREE.BufferAttribute(z.d, 1), new THREE.BufferAttribute(z.I, 1)]; this.o = this.sit(this.m, 1024); W.scene.add(this.o);
  }
  /** Nejdelší vodorovný rozměr balkonu od jeho bodu (šířka i hloubka s rezervou na zábradlí). */
  polomer(i) { return Math.hypot(this.L[i + 4] / 2, this.L[i + 5]) + .4; }
  /** Síť s vlastním seznamem balkonů: jedna pro obraz, druhá pro stín, protože ve stínu bývají i balkony mimo záběr. */
  sit(m, n) { const [p, no, of, dr, ix] = this.a, g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', p); g.setAttribute('normal', no); g.setAttribute('of', of); g.setAttribute('dr', dr); g.setIndex(ix); for (const k of ['iA', 'iB']) g.setAttribute(k, new THREE.InstancedBufferAttribute(new Float32Array(n * 4), 4).setUsage(THREE.DynamicDrawUsage)); g.instanceCount = 0; const e = new THREE.Mesh(g, m); e.frustumCulled = false; e.matrixAutoUpdate = false; e.renderOrder = 2; e.visible = false; e.max = n; return e; }
  napln(e, S) {
    const n = S.length, L = this.L; if (n > e.max) { e.max = n * 2; for (const k of ['iA', 'iB']) e.geometry.setAttribute(k, new THREE.InstancedBufferAttribute(new Float32Array(e.max * 4), 4).setUsage(THREE.DynamicDrawUsage)); }
    const A = e.geometry.attributes.iA, B = e.geometry.attributes.iB, a = A.array, b = B.array; for (let k = 0; k < n; k++) { const i = S[k]; for (let c = 0; c < 4; c++) { a[k * 4 + c] = L[i + c]; b[k * 4 + c] = L[i + 4 + c]; } }
    for (const q of [A, B]) { q.clearUpdateRanges(); q.addUpdateRange(0, n * 4); q.needsUpdate = true; } e.geometry.instanceCount = n; e.visible = n > 0;
  }
  /** Balkony, které by zavazely ve vchodu (čísla řádků seznamu): pryč z kreslení i ze seznamu, aby na nich nezbyly květiny a paraboly. */
  vyrad(S) { if (!S.size) return; for (const e of this.b) e.q = e.q.filter(i => !S.has(i)); const L = this.W.domy.L; this.W.domy.L = L.filter((_, i) => !S.has(i - i % 8)); this.klic = 0; }
  stiny(sh) { const e = this.s = this.sit(this.dm, 1024), S = []; sh.scene.add(e); sh.plni.push((c, F) => { S.length = 0; const P = this.P, D = this.W.q.shStav || 90; if (P && c.i < 2) for (const b of this.b) if (b.bx.distanceToPoint(P) < D && F.intersectsBox(b.bx)) S.push(...b.q); this.napln(e, S); }); }
  cull(P) {
    this.P = P; const v = this.W.vid, S = this.S ??= [], L = this.L; S.length = 0; let h = 7;
    for (const e of this.b) { if (!e.q.length) continue; const t = e.q.length * this.t; if (e.bx.distanceToPoint(P) > this.D) { v.daleko(t); continue; } if (!v.box(e.bx, 0, 'balkony')) { v.pripis(e.q.length, t); continue; } for (const i of e.q) { const r = this.polomer(i), x = L[i], y = L[i + 1], z = L[i + 2]; if (v.kvadr(x - r, y - .4, z - r, x + r, y + 1.4, z + r, this.t, 'balkon')) { S.push(i); h = (h * 31 + i) | 0; } } }
    if (h === this.klic && S.length === this.n) return; this.klic = h; this.n = S.length; this.napln(this.o, S);
  }
}
