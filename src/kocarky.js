// Dětské kočárky: hluboký s korbou, sportovní s dítětem a golfky; kola se otáčejí podle ujeté dráhy, látka má barvu podle kusu
/* Rozměry podle prodejních listů (docs/CHODCI.md): hluboký 102 × 60 × 116 cm, korba 80 × 37 cm, kola 19–20 a 28,5–29 cm, rukojeť 96–111 cm; golfky 85 × 45 × 105 cm, kola 13 cm.
   Místní osy: x dopředu, y nahoru; počátek je v půli rozvoru na zemi. Rukojeť je u všech v x = RUKOJET, y = VYSKA. */
import * as THREE from 'three';
import { mat, HGLSL } from './world.js';
import { Geo, PF } from './geo.js';
export const RUKOJET = -.50, VYSKA = 1.02, DRUHY = ['hluboky', 'sportovni', 'golfky'];
/** Půdorys a výška pro srážky a vyhýbání: délka, šířka, výška, posun středu dopředu. */
export const PUDORYS = [{ l: .92, w: .60, h: 1.1, x: -.03 }, { l: .90, w: .60, h: 1.08, x: -.04 }, { l: .80, w: .46, h: 1.04, x: -.08 }];
const { sin, cos, PI, abs, sign, pow, min, max } = Math, KOV = [.42, .43, .45], CERNA = [.022, .022, .024], GUMA = [.028, .027, .027];
class Stavba extends Geo {
  constructor() { super(); this.ko = []; }
  /** Vrcholy od pořadí z patří kolu se středem (x, y, z) a poloměrem r. */
  kolo(z, x, y, r) { for (let i = this.ko.length / 4; i < this.p.length / 3; i++) this.ko.push(...(i < z ? [0, 0, 0, 0] : [x, y, 0, r])); }
  /** Plášť z oválných řezů [x, dole, nahoře, polovina šířky, hranatost]; n bodů po obvodu, víka na koncích. */
  plast(R, n = 18, vika = true) {
    const b = this.p.length / 3, P = R.map(([x, d, h, w, e = 2.6]) => Array.from({ length: n }, (_, j) => { const t = j / n * 2 * PI, c = cos(t), s = sin(t); return [x, (d + h) / 2 + sign(s) * pow(abs(s), 2 / e) * (h - d) / 2, sign(c) * pow(abs(c), 2 / e) * w]; }));
    P.forEach((r, i) => r.forEach((q, j) => { const a = r[(j + 1) % n], c = r[(j + n - 1) % n], u = P[min(P.length - 1, i + 1)][j], v = P[max(0, i - 1)][j], A = [a[0] - c[0], a[1] - c[1], a[2] - c[2]], B = [u[0] - v[0], u[1] - v[1], u[2] - v[2]]; let N = [A[1] * B[2] - A[2] * B[1], A[2] * B[0] - A[0] * B[2], A[0] * B[1] - A[1] * B[0]]; const l = Math.hypot(...N) || 1, m = [(R[i][1] + R[i][2]) / 2], o = N[1] * (q[1] - m[0]) + N[2] * q[2] < 0 ? -1 : 1; N = N.map(k => k / l * o); this.v(...q, ...N); }));
    for (let i = 0; i < P.length - 1; i++) for (let j = 0; j < n; j++) { const a = b + i * n + j, c = b + i * n + (j + 1) % n; this.i.push(a, c, a + n, c, c + n, a + n); }
    if (vika) for (const [i, s] of [[0, -1], [P.length - 1, 1]]) { const r = R[i], k = this.v(r[0], (r[1] + r[2]) / 2, 0, s, 0, 0), q = P[i].map(p => this.v(...p, s, 0, 0)); for (let j = 0; j < n; j++) this.i.push(k, q[j], q[(j + 1) % n]); } return this;
  }
  /** Skládací stříška: oblouky kolem čepu (x, y) od úhlu a do b, poloměr r, polovina šířky w; žebra a prověšená látka mezi nimi. */
  striska(x, y, r, w, a, b, zeber = 3) {
    const n = zeber * 5, m = 16, z0 = this.p.length / 3, P = []; for (let i = 0; i <= n; i++) { const f = a + (b - a) * i / n, zb = abs(sin(PI * i / n * zeber)), k = 1 - .045 * zb; for (let j = 0; j <= m; j++) { const t = -1 + 2 * j / m, R = r * k * pow(max(0, 1 - pow(abs(t), 3.6)), 1 / 2.4); P.push([x + cos(f) * R, y + sin(f) * R, t * w]); } }
    P.forEach((q, i) => { const l = i / (m + 1) | 0, j = i % (m + 1), g = (d, e) => P[max(0, min(n, l + d)) * (m + 1) + max(0, min(m, j + e))], u = g(1, 0), v = g(-1, 0), c = g(0, 1), d = g(0, -1), A = [u[0] - v[0], u[1] - v[1], u[2] - v[2]], B = [c[0] - d[0], c[1] - d[1], c[2] - d[2]]; let N = [A[1] * B[2] - A[2] * B[1], A[2] * B[0] - A[0] * B[2], A[0] * B[1] - A[1] * B[0]]; const L = Math.hypot(...N) || 1, o = N[0] * (q[0] - x) + N[1] * (q[1] - y) + N[2] * q[2] < 0 ? -1 : 1; this.v(...q, ...N.map(k => k / L * o)); });
    for (let i = 0; i < n; i++) for (let j = 0; j < m; j++) { const k = z0 + i * (m + 1) + j; this.i.push(k, k + 1, k + m + 1, k + 1, k + m + 2, k + m + 1); } return this;
  }
  /** Kolo s pneumatikou, ráfkem, paprsky a nábojem; z = kde stojí, s = šířka. */
  sKolem(x, r, z, s, paprsku) {
    const b = this.p.length / 3, kr = (R, n) => Array.from({ length: n + 1 }, (_, i) => [x + cos(i / n * 2 * PI) * R, r + sin(i / n * 2 * PI) * R, z]); this.at().set(GUMA, [.85, .035]).tube(kr(r - s * .5, 20), s * .5, 7); this.set(KOV, [.45, .25]).tube(kr(r - s * 1.05, 18), s * .16, 5);
    for (let i = 0; i < paprsku; i++) { const a = i / paprsku * 2 * PI; this.tube([[x + cos(a) * .012, r + sin(a) * .012, z], [x + cos(a) * (r - s), r + sin(a) * (r - s), z]], paprsku > 6 ? .0055 : .011, 5); } this.set(CERNA, [.5, .05]).at(x, r, z, 0, PI / 2).cyl(.022, .022, s * 1.15, 10, 0, -s * .575, 0); this.at(); this.kolo(b, x, r, r); return this;
  }
  hotovo() { this.kolo(1e9, 0, 0, 0); const g = this.build(true); g.setAttribute('ko', new THREE.BufferAttribute(new Float32Array(this.ko), 4)); return g; }
}
const oboje = (g, P, r, s = 7) => { for (const k of [1, -1]) g.tube(P.map(([x, y, z]) => [x, y, z * k]), r, s); };
const LATKA = [.88, .035, 0, 1], SEDA = [.12, .122, .128];                  // druh 1 = barva podle kusu
function rukojet(g, w) { g.set(CERNA, [.6, .05]).tube([[RUKOJET + .05, VYSKA - .045, -w], [RUKOJET + .012, VYSKA - .008, -w + .015], [RUKOJET, VYSKA, -w + .05], [RUKOJET, VYSKA, w - .05], [RUKOJET + .012, VYSKA - .008, w - .015], [RUKOJET + .05, VYSKA - .045, w]], .0165, 8); }
/** Podvozek kombinovaného kočárku: madlo, kříž, košík, brzda a kola. */
function podvozek(g) {
  rukojet(g, .255); g.set(KOV, [.42, .28]); oboje(g, [[RUKOJET + .05, VYSKA - .045, .255], [-.05, .53, .250], [.30, .155, .215]], .0135); oboje(g, [[-.02, .56, .235], [-.25, .160, .245]], .0125); g.tube([[-.25, .160, -.262], [-.25, .160, .262]], .011).tube([[.10, .365, -.235], [.10, .365, .235]], .010); g.set(CERNA, [.6, .05]); oboje(g, [[.30, .175, .215], [.335, .165, .215], [.345, .10, .215]], .016); g.box(.10, .012, .16, -.31, .170, 0);
  // košík ze síťoviny
  g.set([.035, .036, .038], [.9]); g.plast([[-.215, .20, .34, .15, 5], [-.20, .175, .345, .19, 5], [.10, .165, .33, .19, 5], [.215, .19, .32, .165, 5]], 14);
  for (const z of [.275, -.275]) g.sKolem(-.25, .1435, z, .042, 8); for (const z of [.238, .192, -.238, -.192]) g.sKolem(.345, .0975, z, .026, 5);
}
function hluboky() {
  const g = new Stavba(); podvozek(g);
  // korba: skořepina, lem, nánožník přetažený přes nohy, stříška otevřená k rodiči
  g.set([1, 1, 1], LATKA).plast([[-.385, .66, .80, .10, 2.4], [-.365, .605, .825, .165, 2.8], [-.29, .565, .835, .198, 3], [-.05, .548, .835, .205, 3.2], [.22, .552, .840, .203, 3.2], [.355, .585, .842, .180, 3], [.415, .65, .825, .115, 2.4]], 22);
  g.set(CERNA, [.7, .04]); const lem = Array.from({ length: 29 }, (_, i) => { const t = i / 28 * 2 * PI, c = cos(t), s = sin(t); return [.015 + sign(c) * pow(abs(c), .72) * .402, .842, sign(s) * pow(abs(s), .72) * .207]; }); g.tube(lem, .0085, 5);
  g.set([.55, .56, .58], [.92, .035, 0, 0]).plast([[.03, .80, .872, .165, 2.6], [.20, .80, .868, .170, 2.6], [.36, .80, .850, .120, 2.4]], 16);                      // polštářek a deka uvnitř
  g.set([.90, .90, .90], LATKA).plast([[-.392, .74, .845, .10, 2.4], [-.34, .75, .880, .185, 2.6], [-.18, .76, .900, .208, 2.6], [.01, .76, .898, .210, 2.6], [.045, .76, .880, .205, 2.6]], 20);
  g.set([1, 1, 1], LATKA).striska(.085, .845, .315, .213, -.02, 1.86, 3); g.set(KOV, [.4, .25]); g.tube([[.085, .85, .218], [.02, 1.02, .16], [-.005, 1.13, .06], [-.005, 1.145, 0], [-.005, 1.13, -.06], [.02, 1.02, -.16], [.085, .85, -.218]], .007, 5);
  return g.hotovo();
}
/** Dítě v sedačce, ruce na madle: v zimě nánožník po pás, bunda a čepice s bambulí, v létě tričko, kraťasy a klobouček. */
function dite(g, x, y, s = 1, madlo = .20, leto = false) {
  const q = (R, n) => g.plast(R.map(([a, b, c, d, e]) => [x + a * s, y + b * s, y + c * s, d * s, e]), n), koule = (a, b, z, r, n = 8) => { const z0 = g.p.length / 3; g.plast([-.97, -.7, -.3, .15, .6, .97].map(k => { const h = Math.sqrt(1 - k * k) * r; return [a + k * r, b - h, b + h, h, 2]; }), n); for (let i = z0; i < g.p.length / 3; i++) g.p[i * 3 + 2] += z; };
  if (leto) { g.set([.10, .14, .22], [.8]); q([[-.055, -.005, .11, .07, 2.4], [-.01, -.02, .115, .115, 2.6], [.08, -.025, .085, .118, 2.8], [.135, -.02, .070, .110, 2.8]], 14); for (const z of [1, -1]) { g.set([.60, .37, .27], [.62, .035]).tube([[x + .11 * s, y + .022 * s, .058 * s * z], [x + .205 * s, y + .012 * s, .062 * s * z], [x + .245 * s, y - .055 * s, .062 * s * z], [x + .265 * s, y - .165 * s, .060 * s * z]], .0245 * s, 8); g.set([.60, .58, .54], [.7]); const z0 = g.p.length / 3; g.plast([[x + .245 * s, y - .200 * s, y - .155 * s, .022 * s, 3], [x + .28 * s, y - .205 * s, y - .160 * s, .027 * s, 3], [x + .335 * s, y - .205 * s, y - .178 * s, .022 * s, 2.6]], 10); for (let i = z0; i < g.p.length / 3; i++) g.p[i * 3 + 2] += .060 * s * z; } }
  else g.set([.62, .60, .58], LATKA); if (!leto) q([[-.050, .02, .10, .06, 2.3], [-.015, -.015, .165, .125, 2.4], [.07, -.03, .165, .132, 2.5], [.17, -.045, .120, .128, 2.6], [.255, -.135, .080, .118, 2.6], [.305, -.215, -.02, .105, 2.5], [.335, -.235, -.09, .06, 2.3]], 16);
  const BU = leto ? (s < 1 ? [.52, .42, .10] : [.60, .58, .54]) : s < 1 ? [.05, .09, .20] : [.20, .035, .045]; g.set(BU, [.75, .04]); q([[-.085, .10, .20, .06, 2.4], [-.060, .06, .262, .108, 2.5], [-.010, .05, .268, .118, 2.5], [.040, .06, .225, .098, 2.5], [.062, .10, .18, .05, 2.3]], 14);        // bunda
  for (const z of [1, -1]) { g.tube([[x - .020 * s, y + .225 * s, .100 * s * z], [x + .035 * s, y + .165 * s, .128 * s * z], [x + .115 * s, y + .150 * s, .100 * s * z], [x + madlo * s, y + .158 * s, .070 * s * z]], .0255 * s, 7); g.set([.55, .33, .24], [.6]); koule(x + (madlo + .012) * s, y + .160 * s, .066 * s * z, .021 * s, 7); g.set(BU, [.75, .04]); }
  g.set([.60, .37, .27], [.62, .035]); q([[-.052, .302, .372, .032, 2.1], [-.030, .275, .398, .058, 2.1], [.010, .264, .410, .067, 2.1], [.042, .270, .400, .059, 2.1], [.062, .295, .365, .032, 2]], 14); koule(x + .070 * s, y + .325 * s, 0, .0095 * s, 6);                                       // hlava a nos
  g.set([.018, .012, .010], [.25, .04]); for (const z of [1, -1]) koule(x + .0585 * s, y + .346 * s, .024 * s * z, .0075 * s, 6); g.set([.42, .13, .12], [.5]); g.at(x + .0605 * s, y + .299 * s, 0).box(.006 * s, .006 * s, .026 * s).at();
  if (leto) { g.set(s < 1 ? [.30, .42, .55] : [.66, .60, .50], [.9]); q([[-.066, .335, .408, .042, 2.1], [-.040, .330, .432, .068, 2.1], [.004, .334, .438, .073, 2.1], [.040, .345, .428, .062, 2.1], [.060, .360, .405, .040, 2]], 14); g.at(x, y + .342 * s, 0, 0, 0, -.10).cyl(.112 * s, .078 * s, .020 * s, 18).cyl(.078 * s, .112 * s, .002 * s, 18, 0, -.002 * s, 0).at(); return; }
  g.set([.34, .06, .07], [.9]); q([[-.066, .325, .410, .042, 2.1], [-.040, .300, .436, .069, 2.1], [.004, .335, .446, .074, 2.1], [.036, .366, .434, .064, 2.1], [.056, .380, .412, .042, 2]], 14); koule(x - .004 * s, y + .452 * s, 0, .018 * s, 8);                                     // čepice s bambulí
}
function sportovni(leto) {
  const g = new Stavba(); podvozek(g);
  // sedačka: opěrka, sedák, opěrka nohou, bočnice, madlo; stříška od rodiče dopředu
  g.set([1, 1, 1], LATKA); const deska = (P, w, t) => { const a = P[0], b = P[1], u = [b[0] - a[0], b[1] - a[1]], l = Math.hypot(...u), n = [-u[1] / l * t, u[0] / l * t]; g.quad([a[0], a[1], w], [b[0], b[1], w], [b[0], b[1], -w], [a[0], a[1], -w]).quad([a[0] - n[0], a[1] - n[1], -w], [b[0] - n[0], b[1] - n[1], -w], [b[0] - n[0], b[1] - n[1], w], [a[0] - n[0], a[1] - n[1], w]); for (const s of [1, -1]) g.quad([a[0], a[1], w * s], [a[0] - n[0], a[1] - n[1], w * s], [b[0] - n[0], b[1] - n[1], w * s], [b[0], b[1], w * s]); };
  deska([[-.235, 1.00], [-.075, .565]], .165, .035); deska([[-.075, .565], [.155, .600]], .165, .035); deska([[.155, .600], [.300, .375]], .155, .025);
  for (const s of [1, -1]) { g.at(0, 0, .172 * s); g.quad([-.10, .56, 0], [.15, .60, 0], [.10, .74, 0], [-.165, .80, 0]); g.at(); }
  g.set(CERNA, [.6, .05]).tube([[-.10, .74, .185], [.10, .765, .185], [.185, .775, .12], [.20, .778, 0], [.185, .775, -.12], [.10, .765, -.185], [-.10, .74, -.185]], .013, 6); oboje(g, [[-.05, .53, .245], [-.10, .74, .188]], .012);
  dite(g, -.055, .605, 1, .235, leto); g.set([1, 1, 1], LATKA).striska(-.165, .845, .300, .200, 1.02, 2.70, 3); return g.hotovo();
}
function golfky(leto) {
  const g = new Stavba(); g.set(CERNA, [.55, .05]);
  for (const s of [1, -1]) { g.tube([[RUKOJET - .015, VYSKA - .02, .205 * s], [RUKOJET + .035, VYSKA + .005, .205 * s], [RUKOJET + .075, VYSKA - .03, .205 * s]], .0165, 7); } g.set(KOV, [.42, .28]); oboje(g, [[RUKOJET + .075, VYSKA - .03, .205], [-.12, .52, .195], [.25, .115, .180]], .0115); oboje(g, [[-.30, .115, .195], [.02, .53, .185]], .0105); g.tube([[-.30, .115, -.20], [-.30, .115, .20]], .009).tube([[-.13, .53, -.19], [.03, .53, .19]], .009).tube([[-.13, .53, .19], [.03, .53, -.19]], .009);
  g.set([1, 1, 1], LATKA); const P = [[-.265, .98], [-.20, .74], [-.115, .545], [-.02, .515], [.095, .565], [.165, .43], [.205, .32]]; for (let i = 0; i < P.length - 1; i++) { const a = P[i], b = P[i + 1], w = .165, k = i === 2 || i === 3 ? .02 : 0; for (const [z0, z1, d0, d1] of [[w, .07, 0, -k], [.07, -.07, -k, -k], [-.07, -w, -k, 0]]) g.quad([a[0], a[1] + d0, z0], [b[0], b[1] + d0, z0], [b[0], b[1] + d1, z1], [a[0], a[1] + d1, z1]); }
  g.set([.04, .04, .042], [.9]).plast([[-.24, .22, .33, .13, 4], [-.10, .19, .34, .15, 4], [.04, .20, .33, .14, 4]], 12); dite(g, -.080, .565, .96, .13, leto); g.set([1, 1, 1], LATKA).striska(-.19, .845, .272, .180, 1.10, 2.65, 2);
  for (const x of [-.30, .26]) for (const z of [.208, .176, -.208, -.176]) g.sKolem(x, .066, z, .024, 5); return g.hotovo();
}
// barvy látek: tmavě šedá, námořnická, béžová, vínová, lesní zeleň, černá, starorůžová, tyrkysová, světle šedá, hnědá
const LATKY = [[.085, .087, .092], [.030, .045, .095], [.42, .35, .26], [.16, .025, .040], [.045, .085, .055], [.024, .024, .026], [.40, .20, .21], [.035, .20, .22], [.30, .305, .31], [.13, .080, .050]];
export const barvaLatky = s => LATKY[Math.floor(s * 9.99)];
const PV = HGLSL + /* glsl */`in vec3 col; in vec4 mt; in vec4 ko; in vec4 iP; in vec4 iC; in vec2 iR; out vec3 vP; out vec3 vN; out vec3 vC; out vec4 vM; out float vG; out vec3 vL;
vec3 ot(vec3 p,float t){ float c=cos(t),s=sin(t); return vec3(p.x*c-p.y*s,p.x*s+p.y*c,p.z); } vec3 stoc(vec3 p){ float a=cos(iP.w),b=sin(iP.w); return vec3(a*p.x+b*p.z,p.y,-b*p.x+a*p.z); }
void main(){ vec3 p=position,n=normal; vec4 m=mt; if(ko.w>0.){ float t=-iR.y/ko.w; p=ot(p-vec3(ko.xy,0.),t)+vec3(ko.xy,0.); n=ot(n,t); } vL=position; p=ot(p,iR.x); n=ot(n,iR.x); vC=mt.w>.5&&mt.w<1.5?col*iC.rgb:col; if(mt.w<1.5)m.w=mt.w>.5?21.:0.; vM=m; vG=iP.y; vP=stoc(p)+iP.xyz; vN=stoc(n); gl_Position=projectionMatrix*viewMatrix*vec4(vP,1.); }`;
// látka: tkanina, záhyby a švy; uvnitř stříšky a korby tma
const LAT = /* glsl */`if(k>20.5){ vec2 t=vec2(vL.x*1.3+vL.y,vL.z+vL.y*.6)*420.; float fw=max(fwidth(t.x),fwidth(t.y)),j=1.-smoothstep(.3,1.1,fw),tk=(vn(t)-.5)*j,za=vn(vec2(vL.x*9.+vL.y*5.,vL.z*13.))-.5; m.a*=1.+tk*.34+za*.16; m.n=normalize(m.n+vec3(za*.30,(vn(vL.zy*17.)-.5)*.24,za*.22)); m.sss=.06; }
 float rf; wx(`;
export class Kocarky {
  constructor(B) {
    this.B = B; const U = B.U, q = B.q; if (!PF.includes('float rf; wx(')) throw new Error('kocarky: shader předmětů se změnil'); const m = mat(U, PV, PF.replace('float rf; wx(', LAT), {}, { defines: { SHQ: q.shq }, p: { side: THREE.DoubleSide } });
    const dm = new THREE.ShaderMaterial({ side: THREE.DoubleSide, vertexShader: 'attribute vec4 iP;attribute vec2 iR;void main(){float c=cos(iR.x),s=sin(iR.x),a=cos(iP.w),b=sin(iP.w);vec3 q=vec3(position.x*c-position.y*s,position.x*s+position.y*c,position.z);gl_Position=projectionMatrix*viewMatrix*vec4(vec3(a*q.x+b*q.z,q.y,-b*q.x+a*q.z)+iP.xyz,1.);}', fragmentShader: 'void main(){gl_FragColor=vec4(1.);}' });
    this.L = [hluboky(), sportovni(), golfky(), sportovni(true), golfky(true)].map(g => { const a = {}, cap = 16; for (const [k, c] of [['iP', 4], ['iC', 4], ['iR', 2]]) { a[k] = new THREE.InstancedBufferAttribute(new Float32Array(cap * c), c); a[k].setUsage(THREE.DynamicDrawUsage); g.setAttribute(k, a[k]); } g.instanceCount = 0; const e = { g, a, n: 0, cap, m: new THREE.Mesh(g, m), s: new THREE.Mesh(g, dm) }; for (const o of [e.m, e.s]) { o.frustumCulled = false; o.visible = false; } e.m.renderOrder = 3; B.world.scene.add(e.m); B.sh.scene.add(e.s); return e; });
  }
  begin(cam) { this.leto = !this.B.walkers?.cold?.(); this.cam = cam.position; for (const e of this.L) { e.n = 0; e.vid = e.bl = false; } }
  // w: { d druh, x, y, z, a, sk sklon, dr ujetá dráha, c barva }
  add(w) { const e = this.L[w.d + (w.d && this.leto ? 2 : 0)]; const d = Math.hypot(w.x - this.cam.x, w.y - this.cam.y, w.z - this.cam.z); if (e.n >= e.cap || d > 190) return; if (d < 70) e.bl = true;      /* stín jen zblízka */ const s = e.g.index.count / 3; e.vid ||= this.B.vid.kvadr(w.x - 1.1, w.y - .2, w.z - 1.1, w.x + 1.1, w.y + 1.4, w.z + 1.1, s, 'kočárek'); const i = e.n++; e.a.iP.array.set([w.x, w.y, w.z, w.a], i * 4); e.a.iC.array.set([...w.c, 1], i * 4); e.a.iR.array.set([w.sk || 0, w.dr || 0], i * 2); }
  stiny(on) { for (const e of this.L) e.s.visible = on && e.bl; }
  end() { for (const e of this.L) { e.g.instanceCount = e.n; e.s.visible = e.bl; e.m.visible = e.vid; if (e.n) for (const k in e.a) { const a = e.a[k]; a.clearUpdateRanges(); a.addUpdateRange(0, e.n * a.itemSize); a.needsUpdate = true; } } }
}
