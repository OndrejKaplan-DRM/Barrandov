// Svět: terén, budovy se skutečnými fasádami, okolní krajina; postupné načítání podrobností kolem kamery
import * as THREE from 'three';
import { mat, like, HGLSL as HT, WX } from './spolecne.js';
export { mat, like, HGLSL, WX } from './spolecne.js';
import * as A from './assets.js';
import { Povrch } from './povrch.js';
import { Domy } from './domy.js';
import { Balkony } from './balkony.js';
import { Stavby } from './stavby.js';
import { Uzly } from './uzly.js';

/** Třídy povrchu v rastru 1 m; pořadí určuje tools/gen2/spolecne.py T. */
export const TRIDA = { trava: 0, les: 1, pole: 2, vozovka: 3, chodnik: 4, parkoviste: 5, trat: 6, zpevnena: 7, hriste: 8, piskoviste: 9, voda: 10, dum: 11, ostatni: 12, obrubnik: 13, lem: 14, zeleznice: 15, cesta: 16, stavba: 17 };
const V3 = THREE.Vector3;
const RV = /* glsl */`
#include <batching_pars_vertex>
in vec4 pos4; in vec3 nor; in vec2 uv2; uniform float uSc,uLift; out vec3 vP; out vec3 vN; out vec3 vT;
void main(){
#include <batching_vertex>
 vec3 p=(batchingMatrix*vec4(pos4.xyz*uSc,1.)).xyz; p.y+=uLift; vP=p; vN=nor; vT=vec3(uv2,pos4.w); gl_Position=projectionMatrix*viewMatrix*vec4(p,1.); }`;
const RF = WX + /* glsl */`uniform float uLit,uVm; in vec3 vP; in vec3 vN; in vec3 vT; uniform sampler2DArray tR; void main(){ vec3 a=toLin(texture(tR,vT).rgb); if(inHero(heroUv(vP)))discard; vec3 V=uCam-vP,dPx=dFdx(vP),dPy=dFdy(vP); float d=length(V); V/=d; vec3 N=normalize(vN); if(dot(N,V)<-.35)N=-N; float g=smoothstep(.02,.10,(2.*a.g-a.r-a.b)/max(a.r+a.g+a.b,.02)); float l=dot(a,vec3(.3,.6,.1)); float n=fbm(vP.xz*.03); { float vm=smoothstep(1.06,1.42,a.g/max(a.r,.002))*smoothstep(.98,1.16,a.g/max(a.b,.002))*smoothstep(-.35,.25,N.y); vm=max(vm,uVm*smoothstep(.065,.025,l)*smoothstep(1.08,.98,a.b/max(a.g,.002))*smoothstep(-.1,.35,N.y)); float l2=l*mix(2.0,1.05,smoothstep(.03,.20,l))+.006; l2=mix(l2,max(l2,.042+.035*n),vm); vec3 fo=l2*mix(vec3(.80,1.15,.44),vec3(1.0,1.06,.52),n*.7); a=mix(a*(l2/max(l,.004)),fo,vm*.85); g=max(g*.5,vm*.9); l=l2; } vec3 as=a; float s=uSeason; as=mix(as,l*vec3(.78,1.32,.36),g*clamp(1.-abs(s),0.,1.)*.5); as=mix(as,l*mix(vec3(2.1,1.25,.32),vec3(1.9,.85,.28),n),g*clamp(1.-abs(s-2.),0.,1.)*(.30+.35*n)); as=mix(as,l*vec3(1.5,1.28,1.0),g*clamp(1.-abs(s-3.),0.,1.)*.85); as=mix(as,l*vec3(1.,1.2,.45)*1.05,(1.-g)*smoothstep(.35,.15,a.b/max(a.r,.01))*.35*clamp(1.-abs(s-1.),0.,1.));
  Mat m; m.a=as*1.22; m.n=N; m.r=.93; m.f0=.04; m.ao=mix(.72,1.,smoothstep(-.2,.8,N.y)); m.em=vec3(0); m.sh=1.; m.sss=.55; m.so=0.; float rf; wx(m,vP,1.-g,0.,0.,rf); if(uSnow>0.)m.a=mix(m.a,vec3(.75,.78,.83),g*uSnow*.42*smoothstep(-.1,.7,N.y)); if(uNight>.02&&g<.35&&abs(N.y)<.35){ vec2 td=normalize(vec2(-N.z,N.x)+1e-4); float t=dot(vP.xz,td); vec2 q=vec2(t/3.1,vP.y/2.85),i=floor(q),f=abs(fract(q)-.5); float fw=max((abs(dot(dPx.xz,td))+abs(dot(dPy.xz,td)))/3.1,(abs(dPx.y)+abs(dPy.y))/2.85); float on=step(h21(i+floor(N.xz*3.)*17.),uLit*.55); float w=smoothstep(.30,.26,f.x)*smoothstep(.27,.23,f.y); w=mix(w*on,uLit*.55*.28,smoothstep(.45,1.1,fw)); m.em+=mix(vec3(1.,.70,.40),vec3(.95,.92,.86),h21(i+7.))*.0085*uExp*uNight*w*(1.-g*2.8); } vec3 c=lit(m,vP,V,vP.y-1.); fin(c,vP,0.); }`;

export class World {
  constructor(U, q, r) { this.U = U; this.q = q; this.r = r; this.scene = new THREE.Scene(); this.cells = new Map(); this.shadowObjs = []; this.near = new Set(); this.budget = 0; }
  async load(prog) {
    const [ob, th, rg, rn, rf] = await Promise.all([A.json('oblast.json'), A.bin('vyska.bin'), A.json('ring.json'), A.bin('ringN.bin'), A.bin('ringF.bin')]);
    this.pocty = ob.pocty || {};
    this.ob = ob; const U = this.U, W = ob.tw, H = ob.th, d = new Int16Array(th), h = new Float32Array(W * H); let row = 0;
    for (let j = 0; j < H; j++) { row += d[j * W]; let v = row; h[j * W] = v * .02 - 50; for (let i = 1; i < W; i++) { v += d[j * W + i]; h[j * W + i] = v * .02 - 50; } }
    this.h = h; this.tw = W; this.th = H; this.X0 = ob.x0; this.Z0 = ob.z0; this.wx = ob.w; this.wz = ob.h; U.uRect.value.set(ob.x0, ob.z0, ob.w, ob.h);
    const ht = new THREE.DataTexture(h, W, H, THREE.RedFormat, THREE.FloatType); ht.needsUpdate = true; U.tH.value = ht;
    const pov = this.pov = new Povrch(this);
    const [tr, ao] = await Promise.all([A.raw('tridy.webp'), A.raw('obloha.webp'), pov.load()]);
    const c = this.tr = new Uint8Array(tr.w * tr.h); for (let i = 0; i < c.length; i++) c[i] = (tr.d[i * 4] >> 3) - 1; this.trw = tr.w; const a1 = new Uint8Array(ao.w * ao.h); for (let i = 0; i < a1.length; i++) a1[i] = ao.d[i * 4];
    const amt = new THREE.DataTexture(a1, ao.w, ao.h, THREE.RedFormat); amt.unpackAlignment = 1; amt.magFilter = THREE.LinearFilter; amt.minFilter = THREE.LinearMipmapLinearFilter; amt.generateMipmaps = true; amt.needsUpdate = true; U.tAO.value = amt;
    this.T = {}; this.uzly = await new Uzly().load(); this.domy = await new Domy(this).load(); this.balkony = new Balkony(this); this.stavby = await new Stavby(this).load(); const [st, ci, inf] = await Promise.all([A.raw('strechy.webp'), A.raw('cisla.webp'), A.json('domy_info.json'), this.pochozi()]); { const n = ci.w * ci.h, D = new Uint16Array(n); for (let i = 0; i < n; i++) D[i] = ci.d[i * 4 + 1] << 8 | ci.d[i * 4]; this.cisla = { D, w: ci.w, h: ci.h, info: inf, at: (x, z) => { const i = Math.floor((x - this.X0) / 2), j = Math.floor((z - this.Z0) / 2); if (i < 0 || j < 0 || i >= ci.w || j >= ci.h) return -1; for (const [a, b] of [[0, 0], [1, 0], [-1, 0], [0, 1], [0, -1], [1, 1], [-1, -1]]) { const v = D[Math.max(0, Math.min(n - 1, (j + b) * ci.w + i + a))]; if (v) return v - 1; } return -1; } }; } { const n = st.w * st.h, S = new Uint8Array(n), W = this, w = st.w, h = st.h; for (let i = 0; i < n; i++) S[i] = st.d[i * 4]; this.strecha = { w, h, S, at(x, z) { const i = Math.floor(x - W.X0), j = Math.floor(z - W.Z0); if (i < 0 || j < 0 || i >= w || j >= h) return -1e9; const v = S[j * w + i]; return v ? W.hR(x, z) + v / 4 : -1e9; } }; } this.ring(rg, rn, rf); A.json('strop.json').then(s => { s.D = Uint8Array.from(atob(s.d), c => c.charCodeAt(0)); this.strop = s; }).catch(() => {}); return this;
  }
  hR(x, z) { const W = this.tw, H = this.th; let a = (x - this.X0) / 2, b = (z - this.Z0) / 2; a = Math.max(0, Math.min(W - 1.001, a)); b = Math.max(0, Math.min(H - 1.001, b)); const i = a | 0, j = b | 0, f = a - i, g = b - j, h = this.h, k = j * W + i; return (h[k] * (1 - f) + h[k + 1] * f) * (1 - g) + (h[k + W] * (1 - f) + h[k + W + 1] * f) * g; }
  // třída povrchu podle tools/gen2/spolecne.py (0 tráva, 1 les, 3 vozovka, 4 chodník, 5 parkoviště, 6 trať …); mimo oblast -1
  trida(x, z) { const i = Math.floor(x - this.X0), j = Math.floor(z - this.Z0); return i < 0 || j < 0 || i >= this.wx || j >= this.wz ? -1 : this.tr[j * this.trw + i]; }
  // výška pochozího povrchu: zblízka přesně ze sítě, jinak z rastru a výšky obrubníku
  // y = výška nohou: pak se počítá i s mosty a lávkami, na které se dá vkročit; bez y jen nástupiště a schody do 1 m nad zemí
  // Pod úrovní země (podchod): když je povrch nad hlavou, platí jen pochozí plochy pod ním
  // Pozor: ne x >> 2. U záporných souřadnic řeže k nule a v pruzích 1 m pak chyběly schody i lávky.
  hAt(x, z, y) {
    let g = this.pov.presne(x, z); if (g === null) { const t = this.trida(x, z); g = this.hR(x, z) + (t === 3 || t === 5 || t < 0 ? 0 : .12); }
    const c = this.poch?.get(Math.floor(x / 4) * 4096 + Math.floor(z / 4)); if (!c) return g; const P = this.pochP, m = y === undefined ? g + 1 : y + .7; let o = g > m ? -1e9 : g;
    for (const t of c) {
      const ax = P[t], az = P[t + 2], bx = P[t + 3] - ax, bz = P[t + 5] - az, cx = P[t + 6] - ax, cz = P[t + 8] - az, D = bx * cz - cx * bz, px = x * 100 - ax, pz = z * 100 - az, e = (px * cz - cx * pz) / D, f = (bx * pz - px * bz) / D;
      if (!(e >= -.002 && f >= -.002 && e + f <= 1.002)) continue; const h = (P[t + 1] + e * (P[t + 4] - P[t + 1]) + f * (P[t + 7] - P[t + 1])) / 100; if (h > o && h <= m) o = h;
    }
    return o > -1e8 ? o : g;
  }
  async pochozi() { this.pochP = new Int32Array(0); this.poch = new Map(); this.pridejPochozi(new Int32Array(await A.bin('pochozi.bin'))); }
  /** Další pochozí trojúhelníky (podesty a schody u vchodů): devět čísel v cm na trojúhelník. */
  pridejPochozi(N) { const o = this.pochP.length, P = new Int32Array(o + N.length), M = this.poch; P.set(this.pochP); P.set(N, o); this.pochP = P; for (let t = o; t < P.length; t += 9) { const X = [P[t], P[t + 3], P[t + 6]], Z = [P[t + 2], P[t + 5], P[t + 8]]; for (let i = Math.floor(Math.min(...X) / 400); i <= Math.floor(Math.max(...X) / 400); i++) for (let j = Math.floor(Math.min(...Z) / 400); j <= Math.floor(Math.max(...Z) / 400); j++) { const k = i * 4096 + j; let c = M.get(k); if (!c) M.set(k, c = []); c.push(t); } } }
  /** Je tu vozovka? Čísla tříd z tools/gen2/spolecne.py T: 0 tráva, 1 les, 2 pole, 3 vozovka, 4 chodník, 5 parkoviště … */
  vozovka(x, z) { return this.trida(x, z) === TRIDA.vozovka; }
  dum(x, z) { return this.trida(x, z) === TRIDA.dum; }
  cls(x, z) { return [0, 9, 7, 1, 3, 2, 6, 3, 3, 4, 0, 0, 0, 3, 3, 6, 3, 3][this.trida(x, z)] ?? 0; }
  // hrubá výška povrchu i s korunami a domy (celé okolí), vzdálenost od sídliště a nejbližší místo uvnitř
  top(x, z) { const s = this.strop; if (!s) return -1e9; const a = Math.max(0, Math.min(s.w - 1.001, (x - s.x0) / s.s - .5)), b = Math.max(0, Math.min(s.h - 1.001, (z - s.z0) / s.s - .5)), i = a | 0, j = b | 0, f = a - i, g = b - j, d = s.D, k = j * s.w + i; return ((d[k] * (1 - f) + d[k + 1] * f) * (1 - g) + (d[k + s.w] * (1 - f) + d[k + s.w + 1] * f) * g) * s.k + s.o; }
  mimo(x, z) { const o = 30, a = Math.max(this.X0 + o - x, 0, x - this.X0 - this.wx + o), b = Math.max(this.Z0 + o - z, 0, z - this.Z0 - this.wz + o); return Math.hypot(a, b); }
  dovnitr(x, z) { const o = 34; return [Math.max(this.X0 + o, Math.min(this.X0 + this.wx - o, x)), Math.max(this.Z0 + o, Math.min(this.Z0 + this.wz - o, z))]; }
  inHero(x, z) { return this.mimo(x, z) === 0; }
  batch(j, buf, tr, lift) {
    const T = j.tiles; let nv = 0, ni = 0; for (const t of T) { nv += t[2]; ni += t[3]; } const m = mat(this.U, RV, RF, { ...this.U, tR: { value: tr }, uSc: { value: j.scale }, uLift: { value: lift }, uVm: { value: j.scale > .3 ? .12 : 1 } }, { defines: { SHQ: this.q.shq }, p: { side: THREE.DoubleSide } });
    const b = new THREE.BatchedMesh(T.length, nv, ni, m); b.sortObjects = false; b.perObjectFrustumCulled = true; b.frustumCulled = false; const M = new THREE.Matrix4(); const ids = [];
    for (const t of T) { const [i, o, v, n, wide, cx, cz, layer, d, yy, rr] = t, P = new Int16Array(buf.slice(o, o + v * 8)); for (let k = 3; k < P.length; k += 4) P[k] = layer; const N = new Int8Array(buf.slice(o + v * 8, o + v * 12)), Q = new Uint16Array(buf.slice(o + v * 12, o + v * 16)), I = wide ? new Uint32Array(buf.slice(o + v * 16, o + v * 16 + n * 4)) : new Uint16Array(buf.slice(o + v * 16, o + v * 16 + n * 2)); const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(3 * v), 3)); g.setAttribute('pos4', new THREE.BufferAttribute(P, 4)); g.setAttribute('nor', new THREE.BufferAttribute(N, 4, true)); g.setAttribute('uv2', new THREE.BufferAttribute(Q, 2, true)); g.setIndex(new THREE.BufferAttribute(I, 1)); g.boundingBox = new THREE.Box3(new V3(-rr[0], yy[0], -rr[1]), new V3(rr[0], yy[1], rr[1])); g.boundingSphere = g.boundingBox.getBoundingSphere(new THREE.Sphere()); const gi = b.addGeometry(g), id = b.addInstance(gi); M.makeTranslation(cx, 0, cz); b.setMatrixAt(id, M); ids.push(id); }
    b.geometry.deleteAttribute('position'); const pp = new THREE.BufferAttribute(new Float32Array(3), 3); b.geometry.setAttribute('position', b.geometry.getAttribute('pos4')); b.renderOrder = 8; b.ids = ids; b.tiles = T; b.ma = T.map(() => true); b.vi = T.map(() => true); b.perObjectFrustumCulled = false; return b;
  }
  async ring(rg, rn, rf) {
    this.rg = rg; const half = this.q.tex < 1 ? 1 : 0; const [tn, tf] = await Promise.all([A.pages('ringN', rg.near.pages, 512, half, rg.near.tiles.length), A.pages('ringF', rg.far.pages, 512, half, rg.far.tiles.length)]);
    this.rN = this.batch(rg.near, rn, tn, 0); this.rF = this.batch(rg.far, rf, tf, 0); this.scene.add(this.rN, this.rF);
    if (this.q.ringFine) { const [b, t] = await Promise.all([A.bin('ringD.bin'), A.pages('ringD', rg.fine.pages, 512, 0, rg.fine.tiles.length)]); this.rD = this.batch(rg.fine, b, t, 0); this.scene.add(this.rD); this.parOf = rg.fine.tiles.map(t => rg.par[t[0]]); this.nearIdx = new Map(rg.near.tiles.map((t, i) => [t[0], i])); this.fineState = new Map(rg.full.map(p => [p, false])); this.rD.ma.fill(false); }
  }
  // zjemnění okolí podle vzdálenosti kamery
  ringLod(cam) { if (!this.rD) return; const P = cam.position; for (const [p, on] of this.fineState) { const i = this.nearIdx.get(p); if (i === undefined) continue; const t = this.rg.near.tiles[i], d = Math.hypot(Math.max(0, Math.abs(P.x - t[5]) - t[10][0]), Math.max(0, Math.abs(P.z - t[6]) - t[10][1]), Math.max(0, P.y - t[9][1])), w = d < (on ? 760 : 640); if (w !== on) { this.fineState.set(p, w); this.rN.ma[i] = !w; this.rg.fine.tiles.forEach((f, k) => { if (this.parOf[k] === p) this.rD.ma[k] = w; }); } } }
  // výběr úrovní a dotahování podrobností
  update(cam) { this.ringLod(cam); this.pov.update(cam.position); this.stavby.update(cam.position); }
  get loading() { return this.pov.nacita + this.stavby.nacita + (this.stavby.hotovo ? 0 : 1); }
  cull(fr, P) { this.domy.cull(P); this.pov.cull(P); this.balkony.cull(P); this.stavby.cull(P); for (const b of [this.rN, this.rF, this.rD]) if (b) this.cullOkoli(b); }
  /** Dlaždice okolní krajiny: záběr, zakrytí hřebenem nebo domy a malost; úroveň podrobnosti (b.ma) drží ringLod. */
  cullOkoli(b) { const v = this.vid; b.ids.forEach((id, i) => { const t = b.tiles[i], n = b.ma?.[i] !== false && v.kvadr(t[5] - t[10][0], t[9][0], t[6] - t[10][1], t[5] + t[10][0], t[9][1], t[6] + t[10][1], t[3] / 3, 'okolí'); if (b.vi[i] !== n) { b.vi[i] = n; b.setVisibleAt(id, n); } }); }
}
