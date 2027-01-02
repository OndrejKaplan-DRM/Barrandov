// Vápencové skály: strmé stěny dostanou vlastní síť před terénem – pilíře, lavice a převisy vystouplé z výškopisu, v shaderu tenké zvrásněné vrstvy,
// pukliny, stékance a suchá tráva na římsách. Podklad (výšky po metru a váhu) píše tools/gen2/skaly.py, tvar se dopočítá při příchodu.
// Předloha: Barrandova skála nad Zbraslavskou silnicí a zářez ulice K Barrandovu (Wikimedia Commons, docs/PREDLOHY.md).
import * as THREE from 'three';
import * as A from './assets.js';
import { mat, WX } from './spolecne.js';

const { sin, floor, hypot, max, min } = Math;
// vrstevnatost: kolmice k vrstvám (sklon asi 55° k severozápadu) a dvě vlny vrásnění; totéž v shaderu
const NB = [-.52, .60, -.61], F1 = [.071, .045, -.058], F2 = [-.13, .21, .17], F3 = [.031, -.012, .026];
const vrstva = (x, y, z) => x * NB[0] + y * NB[1] + z * NB[2] + 2.6 * sin(x * F1[0] + y * F1[1] + z * F1[2]) + .9 * sin(x * F2[0] + y * F2[1] + z * F2[2]) + 5 * sin(x * F3[0] + y * F3[1] + z * F3[2]);
export const SKALA = /* glsl */`
float skV(vec3 p){ return dot(p,vec3(${NB}))+2.6*sin(dot(p,vec3(${F1})))+.9*sin(dot(p,vec3(${F2})))+5.*sin(dot(p,vec3(${F3}))); }
float skA(vec3 p){ return dot(p,vec3(.63,.18,-.75)); }
float sk1(float x){ float i=floor(x),f=x-i; f*=f*(3.-2.*f); return mix(h11(i),h11(i+1.),f); }
/* souřadnice ve skále: x = napříč vrstvami, y = podél nich, obojí zprohýbané */
vec2 skU(vec3 p){ return vec2(skV(p)+1.5*(fbm(p.xz*.19+p.y*.15)-.5)*2.+.16*(vn(p.xz*.95+p.y*.7)-.5),skA(p)+1.3*(vn(p.zy*.45+p.x*.3)-.5)); }
/* trhlina: nulová hladina šumu protaženého podél vrstev (nebo napříč), takže se větví, končí a nikdy netvoří mříž; w = polovina šířky v jednotkách šumu */
float skT(vec2 u,float w){ float n=abs(vn(u)-.5)*2.,k=vn(u*.37+9.); return 1.-(1.-smoothstep(w*.4,w,n))*smoothstep(.30,.60,k); }
/* barva: pruhy vrstev tří měřítek, místy narezlé, světlé čerstvé lomy; px = metrů na bod obrazu */
vec3 skB(vec3 p,vec2 u,float px){ float t=.14+sk1(u.x*.42)*.24+sk1(u.x*1.7+u.y*.02)*.26*smoothstep(1.2,.3,px)+h21(vec2(floor(u.x*3.1+2.4*sk1(u.x*.8)+.9*sk1(u.y*.33)),floor(u.y*.55+vn(u*vec2(2.,.7))+h11(floor(u.x*3.1+2.4*sk1(u.x*.8)+.9*sk1(u.y*.33)))*5.)))*.14*smoothstep(.35,.07,px)+.04*smoothstep(.35,.07,px)+.12*smoothstep(1.2,.3,px)+.11*smoothstep(.07,.35,px),z=fbm(p.xz*.045+p.y*.05),l=vn(u*vec2(.55,.21)+3.);
 vec3 a=mix(vec3(.105,.101,.094),vec3(.215,.199,.172),smoothstep(.18,.82,t)); a=mix(a,a*vec3(1.16,1.01,.84),smoothstep(.50,.72,z)*.8); a=mix(a,vec3(.262,.248,.220),smoothstep(.70,.86,l)*.55);
 float c=skT(u*vec2(.52,.055),.10+px*.9)*mix(1.,skT(u.yx*vec2(.26,.075)+17.,.07+px*.45),.8); return a*mix(1.,mix(.46,1.,c),smoothstep(2.2,.6,px)*smoothstep(.06,.30,px)); }
/* vrstva t m silná, rozpraskaná na bloky dlouhé asi l m; xy = sklon lícu bloku (podél u), z = spára a stín schodu, w = odstín bloku */
vec4 bloky(vec2 u,float t,float l,float px){ float a=u.x/t,c=floor(u.y/l*1.3+h11(floor(a*.5)+t*17.)*9.),q=a+.34*sin(a*2.1+t*40.)+.55*(vn(vec2(u.y/l*.5+t*9.,a*.21))-.5)+.42*(h21(vec2(c,t*91.))-.5),i=floor(q),f=q-i,r=h11(i*1.31+t*53.),d=l*(.35+1.5*r*r),s=u.y/d+r*23.+(r-.5)*1.9*f,j=floor(s),g=s-j,h=h21(vec2(i+t*71.,j)),h2=fract(h*91.7);
 float n=vn(vec2(u.y/l*3.1+t*5.,i*2.7)),e=min(f*t,min(g,1.-g)*d*(.5+2.5*h2*h2)),w=t*.05*n; return vec4((h-.5)*2.1,(h2-.5)*1.5,(1.-smoothstep(w,w+max(px,t*.03),e))*smoothstep(.30,.62,n)*.9+.55*(1.-smoothstep(0.,.10+.32*h2,f))*step(.35,fract(h*13.7)),fract(h*37.3)); }
/* rozpraskané vrstvy ve třech velikostech: barva vynásobená odstínem bloků a spárami, sk = sklon líců pro normálu, sp = spáry */
vec3 skD(vec3 a,vec3 p,vec2 u,float px,out vec2 sk,out float sp){ vec4 A=bloky(u,1.05,2.6,px),B=bloky(u+7.3,.33,.85,px),C=bloky(u+3.1,.105,.30,px); float ka=smoothstep(.55,.14,px),kb=smoothstep(.17,.045,px),kc=smoothstep(.05,.014,px)*smoothstep(.10,.50,vn(u*vec2(1.1,.4)+21.)),bl=smoothstep(.03,.006,px),hr=(vn(p.xy*9.+p.z*7.)-.5)*smoothstep(.06,.015,px)+((vn(p.zy*31.+p.x*27.)-.5)*.9+(vn(u*vec2(95.,22.))-.5)*.8)*bl; a*=1.+.30*hr;
 sk=A.xy*.55*ka+B.xy*.60*kb+C.xy*.42*kc+hr*.5; sp=min(max(A.z*ka,max(B.z*kb*.85,C.z*kc*.6)),1.); a*=1.+(A.w-.5)*.42*ka+(B.w-.5)*.46*kb+(C.w-.5)*.30*kc; a=mix(a,a*vec3(1.13,1.01,.84),step(.78,fract(A.w*7.7+B.w*3.3))*.5*kb); a=mix(a,vec3(.34,.325,.295),smoothstep(.80,.93,B.w)*.45*kb); return a*mix(1.,.34,sp); }      /* světlé čerstvé lomy, hnědé povlaky, tmavé spáry */
`;
const VS = /* glsl */`in vec2 ow; out vec3 vP; out vec3 vN; out vec2 vO; void main(){ vec4 w=modelMatrix*vec4(position,1.); vP=w.xyz; vN=normal; vO=ow; gl_Position=projectionMatrix*viewMatrix*w; }`;
const FS = WX + SKALA + /* glsl */`in vec3 vP; in vec3 vN; in vec2 vO;
void main(){ vec3 V=uCam-vP; float d=length(V); V/=d; vec3 N=normalize(vN),X=dFdx(vP),Y=dFdy(vP); float px=max(length(X),length(Y)); gNg=N; vec2 u=skU(vP),ux=dFdx(u),uy=dFdy(u); vec3 r1=cross(Y,N),r2=cross(N,X); float det=dot(X,r1),sd=sign(det)/max(abs(det),1e-7); vec3 g1=(ux.x*r1+uy.x*r2)*sd,g2=(ux.y*r1+uy.y*r2)*sd; g1/=max(1.,length(g1)); g2/=max(1.,length(g2));
 vec2 sk; float sp; vec3 a=skD(skB(vP,u,px),vP,u,px,sk,sp); vec3 Nb=normalize(N-g1*sk.x-g2*sk.y); a*=.84+.32*fbm(vP.xy*.9+vP.z*.7); a=mix(a,a*vec3(.52,.49,.45),smoothstep(.55,.85,vn(vec2(dot(vP.xz,vec2(.7,-.7))*1.3,vP.y*.09)))*.55); float ao=clamp(vO.x-sp*.3,.22,1.);      /* tmavé stékance */
 float rim=N.y*1.02+(vn(vP.xz*.8)-.5)*.34+(vn(vP.xz*3.7)-.5)*.16+(1.-vO.y)*.34,tr=smoothstep(.56,.74,rim); vec3 tv=mix(seasonG(vec3(.105,.108,.044),vP.xz),vec3(.168,.138,.070),.45+.35*vn(vP.xz*.37))*(.66+.6*vn(vP.xz*6.1))*mix(1.,.55+.9*vn(vP.xz*vec2(31.,23.)+vP.y*17.),smoothstep(.06,.012,px)); a=mix(a,mix(vec3(.17,.125,.075),tv,smoothstep(.60,.78,rim)),tr);      /* hlína a suchá tráva na římsách a při kraji */
 Mat m; m.a=a; m.n=normalize(mix(Nb,N,tr*.7)); m.r=.93; m.f0=.035; m.ao=ao; m.em=vec3(0); m.sh=1.; m.sss=.12*tr; m.so=.05; float rf; wx(m,vP,.2,0.,0.,rf); fin(lit(m,vP,V,vP.y),vP,0.); }`;

// trojrozměrný šum pro tvar stěny
const hs = (i, j, k) => { let n = Math.imul(i, 374761393) ^ Math.imul(j, 668265263) ^ Math.imul(k, 1274126177); n = Math.imul(n ^ n >>> 13, 1103515245); return ((n ^ n >>> 16) >>> 0) / 4294967296; };
const sum = (x, y, z) => { const i = floor(x), j = floor(y), k = floor(z); let a = x - i, b = y - j, c = z - k; a *= a * (3 - 2 * a); b *= b * (3 - 2 * b); c *= c * (3 - 2 * c); const l = (p, q, t) => p + (q - p) * t; return l(l(l(hs(i, j, k), hs(i + 1, j, k), a), l(hs(i, j + 1, k), hs(i + 1, j + 1, k), a), b), l(l(hs(i, j, k + 1), hs(i + 1, j, k + 1), a), l(hs(i, j + 1, k + 1), hs(i + 1, j + 1, k + 1), a), b), c); };
/** O kolik metrů stěna v bodě vystupuje: pilíře po 9 m, bloky po 3 m, lavice podle vrstev. */
const schod = (v, a) => { const i = floor(v), f = v - i, t = max(0, min(1, (f - .84) / .16)), r = hs(i, a, 3); return r + (hs(i + 1, a, 3) - r) * t; };
const tvar = (x, y, z) => { const s = vrstva(x, y, z), i = floor(s / 1.9), a = x * .63 + y * .18 - z * .75; return 1.7 * (sum(x * .11, y * .07, z * .11) - .35) + .85 * schod(s / 1.9, 7) + .7 * schod((a + hs(i, 1, 9) * 40) / (2.6 + 3.2 * hs(i, 5, 1)), i) + .3 * sum(x * .9, y * .8, z * .9) - .55; };
const KRAJ = -.45;                                                         // kraj sítě je pod terénem
export class Skaly {
  constructor(B) { this.B = B; this.D = { usporna: [0, 320], stredni: [70, 700], vysoka: [110, 1100], ultra: [170, 1600] }[B.q.id] || [110, 1100]; }
  async load() {
    const [j, b] = await Promise.all([A.json('skaly.json'), A.bin('skaly.bin')]), n = j.n, q = this.q = { d: j.d, n }; this.m = mat(this.B.U, VS, FS, {}, { defines: { SHQ: this.B.q.shq }, p: { side: THREE.DoubleSide } });
    this.t = j.t.map(([x, z, y0, y1, o]) => ({ x, z, y0, h: new Int16Array(b, o, n * n), w: new Uint8Array(b, o + n * n * 2, n * n), box: new THREE.Box3(new THREE.Vector3(x - 2, y0 - 2, z - 2), new THREE.Vector3(x + q.d + 2, y1 + 3, z + q.d + 2)), g: [null, null], l: -1, m: null })); this.M = new Map(this.t.map(t => [t.x + ',' + t.z, t])); return this;
  }
  /** Je v bodě skalní stěna? 0 až 1 (váha stěny). */
  je(x, z) { const { d } = this.q, t = this.M?.get(floor(x / d) * d + ',' + floor(z / d) * d); if (!t) return 0; return max(0, t.w[(Math.round(z - t.z) + 1) * this.q.n + Math.round(x - t.x) + 1] - 1) / 254; }
  /** Síť dlaždice: krok 1 m, zblízka 0,5 m; po kusech, aby nezastavila snímek. */
  *sit(t, k) {
    const { n, d } = this.q, N = d * k + 3, H = new Float32Array(N * N), V = new Float32Array(N * N), cub = (a, b, c, e, u) => b + .5 * u * (c - a + u * (2 * a - 5 * b + 4 * c - e + u * (3 * (b - c) + e - a))), ia = (v, m) => v < 0 ? 0 : v >= m ? m - 1 : v;
    for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) { const u = (i - 1) / k + 1, v = (j - 1) / k + 1, a = floor(u), b = floor(v), p = u - a, q = v - b, w = (x, y) => t.w[ia(y, n) * n + ia(x, n)], h = (x, y) => t.h[ia(y, n) * n + ia(x, n)]; V[j * N + i] = ((w(a, b) * (1 - p) + w(a + 1, b) * p) * (1 - q) + (w(a, b + 1) * (1 - p) + w(a + 1, b + 1) * p) * q) / 255; H[j * N + i] = t.y0 + .01 * (k === 1 ? h(a, b) : cub(...[-1, 0, 1, 2].map(y => cub(h(a - 1, b + y), h(a, b + y), h(a + 1, b + y), h(a + 2, b + y), p)), q)); }
    const P = new Float32Array(N * N * 3), O = new Float32Array(N * N * 2), id = new Int32Array(N * N).fill(-1), D = new Float32Array(N * N); let c = 0;
    for (let j = 1; j < N - 1; j++) { if (j % 6 === 0) yield; for (let i = 1; i < N - 1; i++) {
      const o = j * N + i; if (V[o] <= 0 && V[o - 1] <= 0 && V[o + 1] <= 0 && V[o - N] <= 0 && V[o + N] <= 0) continue; const gx = (H[o + 1] - H[o - 1]) * k / 2, gz = (H[o + N] - H[o - N]) * k / 2, l = hypot(gx, 1, gz), x = t.x + (i - 1) / k, z = t.z + (j - 1) / k, y = H[o], v = min(1, V[o] * 1.02), e = D[o] = KRAJ + (tvar(x, y, z) - KRAJ + .28) * v * v * (3 - 2 * v);
      P[c * 3] = x - t.x - gx / l * e; P[c * 3 + 1] = y + 1 / l * e * .55; P[c * 3 + 2] = z - t.z - gz / l * e; O[c * 2 + 1] = v; id[o] = c++; } } yield;
    for (let j = 1; j < N - 1; j++) for (let i = 1; i < N - 1; i++) { const o = j * N + i; if (id[o] < 0) continue; const r = k * 2, g = (a, b) => D[ia(j + b, N) * N + ia(i + a, N)]; O[id[o] * 2] = max(.38, min(1, .86 + .42 * (D[o] - (g(r, 0) + g(-r, 0) + g(0, r) + g(0, -r)) / 4))); }
    yield; const I = []; for (let j = 1; j < N - 2; j++) for (let i = 1; i < N - 2; i++) { const a = id[j * N + i], b = id[j * N + i + 1], e = id[(j + 1) * N + i], f = id[(j + 1) * N + i + 1]; if (a < 0 || b < 0 || e < 0 || f < 0) continue; I.push(a, e, b, b, e, f); }
    yield; if (!I.length) return null; const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(P.slice(0, c * 3), 3)); g.setAttribute('ow', new THREE.BufferAttribute(O.slice(0, c * 2), 2)); g.setIndex(c > 65535 ? new THREE.Uint32BufferAttribute(I, 1) : new THREE.Uint16BufferAttribute(I, 1)); g.computeVertexNormals(); return g;
  }
  /** Nejvýš asi 2 ms práce na sítích za snímek. */
  update(P) {
    if (!this.t) return; let b = null, bd = 1e9; const [d0, d1] = this.D;
    for (const t of this.t) { const d = t.d = t.box.distanceToPoint(P), l = d < d0 ? 1 : d < d1 ? 0 : -1; if (l >= 0 && t.g[l] === null && d < bd) { bd = d; b = [t, l]; } if (d > d0 * 1.6 + 60 && t.g[1]) { t.g[1].dispose(); t.g[1] = null; } const g = l < 0 ? null : t.g[l] || t.g[0]; if (g && !t.m) { t.m = new THREE.Mesh(g, this.m); t.m.position.set(t.x, 0, t.z); t.m.updateMatrix(); t.m.matrixWorld.copy(t.m.matrix); t.m.matrixAutoUpdate = false; t.m.frustumCulled = false; t.m.renderOrder = 4; this.B.world.scene.add(t.m); } if (t.m) { if (g) t.m.geometry = g; t.ma = !!g; } }
    if (!this.pr && b) this.pr = [b, this.sit(b[0], b[1] + 1)]; if (this.pr) { const a = performance.now(); let r; do r = this.pr[1].next(); while (!r.done && performance.now() - a < 2); if (r.done) { const [t, l] = this.pr[0]; t.g[l] = r.value || false; this.pr = null; } }
  }
  cull() { if (this.t) for (const t of this.t) if (t.m) t.m.visible = t.ma && this.B.vid.box(t.box, t.m.geometry.index ? t.m.geometry.index.count / 3 : 0, 'skály'); }
}
