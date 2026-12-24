// Tvary tramvají podle fotografií (docs/PREDLOHY.md), bez značek a nápisů výrobce: článková nízkopodlažní 15T a modernizovaná dvojice T3R.P.
// Plášť je mřížka: sloupce obíhají vůz (bok, zaoblené čelo), řádky jdou po výšce; okna, dveře, rámy a pruhy laku jsou její buňky.
import * as THREE from 'three';
import { Geo } from './geo.js';

const cl = (x, a, b) => Math.max(a, Math.min(b, x)), hl = (a, b, x) => { x = cl((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x); };
const T = (P, y) => { if (y <= P[0][0]) return P[0][1]; for (let i = 1; i < P.length; i++) if (y <= P[i][0]) { const a = P[i - 1], b = P[i], t = (y - a[0]) / (b[0] - a[0]); return a[1] + (b[1] - a[1]) * t; } return P[P.length - 1][1]; };
// barvy lineárně: [barva, [drsnost, odrazivost, záře, druh]]
const L = { cerv: [[.42, .020, .020], [.30, .05, 0, 0]], kre: [[.66, .60, .47], [.34, .05, 0, 0]], stri: [[.50, .52, .53], [.30, .06, 0, 0]], bila: [[.72, .73, .73], [.32, .05, 0, 0]], cerny: [[.012, .013, .015], [.10, .06, 0, 0]], guma: [[.018, .018, .019], [.75, .03, 0, 0]], spod: [[.030, .030, .032], [.9, .03, 0, 0]],
  tmsed: [[.055, .058, .062], [.45, .05, 0, 0]], strecha: [[.30, .30, .285], [.75, .04, 0, 0]], bedna: [[.40, .41, .41], [.6, .05, 0, 0]], kov: [[.36, .37, .38], [.35, .35, 0, 0]], hneda: [[.070, .038, .030], [.55, .04, 0, 0]], zluta: [[.62, .40, .035], [.45, .06, 0, 0]], chrom: [[.62, .63, .64], [.12, .6, 0, 0]] };
const sklo = typ => [[.020, .024, .028], [.07, typ, 1, 8]], led = [[.01, .01, .01], [.2, .05, 0, 11]];

/** Plášť: S = sloupce, R = výšky, bod(sloupec, výška, strana) → [x, y, z], latka(a, b, y0, y1, strana) → materiál nebo null (otvor). */
function plast(g, S, R, bod, latka) {
  const n = S.length, m = R.length;
  for (const s of [1, -1]) {
    const P = S.map(c => R.map(y => new THREE.Vector3(...bod(c, y, s)))), N = [];
    for (let i = 0; i < n; i++) { N[i] = []; for (let j = 0; j < m; j++) { const a = P[Math.max(0, i - 1)][j], b = P[Math.min(n - 1, i + 1)][j], c = P[i][Math.max(0, j - 1)], d = P[i][Math.min(m - 1, j + 1)], u = b.clone().sub(a); if (i === n - 1) u.set(0, 0, -s); const k = u.cross(d.clone().sub(c)).multiplyScalar(-s); if (k.lengthSq() < 1e-12) k.set(0, 1, 0); N[i][j] = k.normalize(); } }
    for (let i = 0; i < n - 1; i++) for (let j = 0; j < m - 1; j++) {
      const q = latka(S[i], S[i + 1], R[j], R[j + 1], s); if (!q) continue; const K = [[i, j], [i + 1, j], [i + 1, j + 1], [i, j + 1]]; if (P[i][j].distanceToSquared(P[i + 1][j + 1]) < 1e-6) continue;
      g.set(q[0], q[1]); const v = K.map(([a, b]) => { const p = P[a][b], k = N[a][b]; return g.v(p.x, p.y, p.z, k.x, k.y, k.z); }); s > 0 ? g.i.push(v[0], v[1], v[2], v[0], v[2], v[3]) : g.i.push(v[0], v[2], v[1], v[0], v[3], v[2]);
    }
  }
}
const razeni = (A, e = 1e-4) => { A = [...A].sort((a, b) => a - b); return A.filter((v, i) => !i || v - A[i - 1] > e); };

/** Zapuštěný vstup a dvě posuvná křídla (druh 9 se posouvá podle otevření dveří). */
function dvere(g, x, w, z, y0, y1, typ, kridlo, dolu) {
  const h = w / 2; g.set([.05, .05, .055], [.8, typ, 0, 10]).quad([x - h, y0, z - .30], [x + h, y0, z - .30], [x + h, y1, z - .30], [x - h, y1, z - .30]).quad([x - h, y0, z], [x + h, y0, z], [x + h, y0, z - .3], [x - h, y0, z - .3]).quad([x - h, y0, z - .3], [x - h, y1, z - .3], [x - h, y1, z], [x - h, y0, z]).quad([x + h, y0, z], [x + h, y1, z], [x + h, y1, z - .3], [x + h, y0, z - .3]);
  for (const q of [-1, 1]) {
    const a = q < 0 ? x - h : x, b = q < 0 ? x : x + h, zz = z + .006, p = q * h * .96, d = (x0, x1, ya, yb, c, m, o = 0) => g.set(c, m).quad([x0, ya, zz + o], [x1, ya, zz + o], [x1, yb, zz + o], [x0, yb, zz + o]);
    d(a, b, y0, dolu, kridlo[0], [kridlo[1][0], .05, p, 9]); d(a + .045, b - .045, dolu, y1 - .05, [.022, .026, .030], [.07, typ, p, 9]);
    for (const [u, v] of [[a, a + .045], [b - .045, b]]) d(u, v, dolu, y1, kridlo[0], [kridlo[1][0], .05, p, 9]); d(a, b, y1 - .05, y1, kridlo[0], [kridlo[1][0], .05, p, 9]);
    d(q < 0 ? b - .012 : a, q < 0 ? b : a + .012, y0, y1, [.01, .01, .01], [.8, .03, p, 9], .004);
    d(q < 0 ? b - .16 : a + .10, q < 0 ? b - .10 : a + .16, dolu + .25, dolu + .95, [.55, .40, .03], [.4, .08, p, 9], .012);                                 // žluté madlo
  }
}
const sberacBoky = (g, P, r) => { for (const z of [-.46, .46]) g.tube(P.map(([x, y]) => [x, y, z * (y > 4.6 ? .5 : 1)]), r, 5); };
const podvozek = (g, x, lo, r = .33) => { g.set(...L.spod).box(2.4, .36, 1.7, x, .12, 0); if (!lo) for (const s of [1, -1]) g.box(1.5, .16, .10, x, .36, s * .98); for (const u of [-.93, .93]) for (const s of [1, -1]) g.at(x + u, r, s * .78, 0, Math.PI / 2).set([.16, .15, .15], [.5, .35]).cyl(r, r, .1, lo ? 8 : 16, 0, -.05, 0).at(); };
/** Kulatý nebo podlouhlý světlomet s chromovým rámečkem. */
function svetlo(g, x, y, z, r, lo, druh, zad = false) { const s = lo ? 8 : 16; g.at(zad ? -x : x, y, z, zad ? Math.PI : 0, 0, -Math.PI / 2); if (!lo) g.set(...L.chrom).cyl(r * 1.22, r * 1.12, .03, s, 0, 0, 0); g.set(...(druh === 6 ? [[.85, .88, .92], [.12, .1, .6, 6]] : druh === 7 ? [[.42, .012, .01], [.15, .08, .12, 7]] : [[.60, .20, .01], [.2, .08, .1, 0]])).cyl(r, r * .72, .045, s, 0, .01, 0).at(); }

// ------------------------------------------------------------------ 15T
const W15 = [[.30, 1.15], [.42, 1.20], [.80, 1.23], [2.62, 1.215], [2.98, 1.175], [3.14, 1.10], [3.30, .94], [3.40, .70], [3.45, .40], [3.47, 0]];
const F15 = [[.30, 4.96], [.42, 5.20], [.74, 5.30], [1.10, 5.285], [1.30, 5.225], [2.0, 4.99], [2.6, 4.74], [2.98, 4.55], [3.14, 4.40], [3.30, 4.12], [3.40, 3.75], [3.45, 3.3], [3.47, 2.9]];
export function tramMod(part, lo) {
  const g = new Geo(), cab = part !== 'mid', D = cab ? 10.6 : 9.0, xz = -D / 2, xs = cab ? 3.62 : D / 2, typ = cab ? 1 : 2, dv = cab ? [[2.35, .82], [-.9, 1.35], [-3.9, 1.35]] : [[-2.4, 1.35], [2.4, 1.35]], Y0 = .40, YB = 1.12, YT = 2.66;
  const okna = cab ? [[-5.05, -4.68], [-3.12, -1.68], [-.12, 1.82]] : [[-4.28, -3.18], [-1.62, 1.62], [3.18, 4.28]], levo = cab ? [[-5.05, -3.75], [-3.65, -2.20], [-2.10, -.65], [-.55, .90], [1.0, 2.45], [2.62, 3.50]] : [[-4.28, -2.93], [-2.83, -1.48], [-1.38, 1.38], [1.48, 2.83], [2.93, 4.28]];
  const X = new Set([xz, xs]); for (const [x, w] of dv) { X.add(x - w / 2); X.add(x + w / 2); } if (!lo) for (const [a, b] of [...okna, ...levo]) { X.add(a); X.add(b); X.add((a + b) / 2); }
  const S = razeni(X).map(x => ({ x })), U = lo ? [22, 48, 90] : [5, 10, 15, 22, 32, 43, 55, 66, 78, 90]; if (cab) for (const a of U) S.push({ a: a * Math.PI / 180, d: a });
  const R = lo ? [.30, .42, .74, 1.10, 2.72, 2.98, 3.14, 3.40, 3.47] : [.30, .36, .42, .50, .57, .74, .92, 1.10, 1.16, 1.5, 2.0, 2.4, 2.70, 2.96, 3.02, 3.08, 3.14, 3.22, 3.30, 3.36, 3.40, 3.44, 3.47];
  const bod = (c, y, s) => { const w = T(W15, y); if (c.a === undefined) return [c.x, y, s * w]; const f = Math.max(T(F15, y), xs + .02), k = 2 / 2.55; return [xs + (f - xs) * Math.pow(Math.sin(c.a), k), y, s * w * (c.d > 89 ? 0 : Math.pow(Math.cos(c.a), k))]; };
  const sk = sklo(typ);
  plast(g, S, R, bod, (a, b, y0, y1, s) => {
    const y = (y0 + y1) / 2, d = b.d;
    if (y < Y0 - .02) return L.spod;
    if (d === undefined) {
      const x = (a.x + b.x) / 2, vd = s > 0 && dv.some(q => Math.abs(x - q[0]) < q[1] / 2); if (vd && y < 2.70) return y < .42 ? L.guma : null;
      if (y < .74) return L.cerv; if (y < 1.10) return L.stri; if (y > 2.98) return y < 3.06 ? L.bila : y < 3.30 ? L.tmsed : L.strecha;
      return y > 1.13 && y < 2.71 && (lo || (s > 0 ? okna : levo).some(q => x > q[0] && x < q[1])) ? sk : L.cerny;
    }
    if (y < .74) return !lo && y > .50 && y < .57 && d > 30 ? L.guma : L.cerv;
    if (!lo && d > 5 && d <= 15 && y > .92 && y < 3.22) return L.cerv; if (y < 1.10) return L.stri; if (y > 3.14) return y < 3.30 && d > 5 ? L.cerv : y < 3.30 ? L.tmsed : L.strecha;                                                 // červený rám kolem skla
    if (y > 3.02) return L.cerv; if (lo && d < 30) return y < 2.98 ? sk : L.cerv; if (d <= 5) return L.cerny; return y > 2.70 || d < 23 ? L.cerny : sk;
  });
  for (const [x, w] of dv) dvere(g, x, w, 1.232, Y0 + .01, 2.70, typ, [[.03, .032, .035], [.3]], .55);
  podvozek(g, cab ? 1.0 : 0, lo);
  // střecha: kryty zařízení se zkosením, sběrač na středním článku
  const kryt = (x, l, v, w = 1.5) => { g.set(...L.bedna).box(l, v, w, x, 3.42, 0); if (!lo) { g.set([.25, .26, .26], [.7]); for (let k = 0; k < l / .32 - 1; k++) g.box(.05, v * .6, w + .02, x - l / 2 + .3 + k * .32, 3.42 + v * .2, 0); g.set(...L.tmsed); for (const s of [1, -1]) g.box(l + .3, .16, .04, x, 3.36, s * .93); } };
  if (cab) { kryt(-2.0, 4.2, .34); kryt(1.7, 1.7, .26, 1.3); } else {
    kryt(.4, 3.6, .34); kryt(3.35, 1.5, .28, 1.3); g.set([.08, .08, .085], [.5, .3]).box(.6, .10, 1.2, -3.2, 3.42, 0);
    sberacBoky(g, [[-3.3, 3.52], [-2.35, 4.40]], .032); g.tube([[-2.35, 4.40, 0], [-3.25, 5.28, 0]], .038, 5).tube([[-2.35, 4.40, -.46], [-2.35, 4.40, .46]], .03, 5); for (const x of [-3.38, -3.12]) g.set([.06, .06, .065], [.6, .2]).tube([[x, 5.18, -.86], [x, 5.32, -.62], [x, 5.33, .62], [x, 5.18, .86]], .022, 4);
  }
  if (cab) {
    const p = (y, z) => { const f = T(F15, y), w = T(W15, y), k = 2 / 2.55, c = Math.pow(Math.min(1, Math.abs(z) / w), 1 / k); return xs + (f - xs) * Math.pow(Math.sqrt(1 - Math.min(1, c * c)), k); };
    for (const s of [1, -1]) {                                                                                                      // světlomety: tmavý blok s třemi čočkami, dole denní světlo
      const q = (za, zb, ya, yb, m, o) => { const A = [p(ya, za) + o, ya, s * za], B = [p(ya, zb) + o, ya, s * zb], C = [p(yb, zb) + o, yb, s * zb], E = [p(yb, za) + o, yb, s * za]; g.set(...m); s > 0 ? g.quad(B, A, E, C) : g.quad(A, B, C, E); };
      for (let k = 0; k < 5; k++) q(.50 + k * .10, .60 + k * .10, .84, 1.00, L.cerny, .012); for (const z of [.60, .74, .88]) q(z - .052, z + .052, .872, .968, [[.85, .88, .92], [.12, .1, .6, 6]], .022);
      q(.56, .86, .60, .66, [[.85, .88, .92], [.12, .1, .5, 6]], .014); q(.92, 1.06, .62, .72, [[.42, .012, .01], [.15, .08, .12, 7]], .014);
      if (!lo) { g.set(...L.cerny).box(.10, .44, .20, 4.36, 2.32, s * 1.43).tube([[4.20, 2.86, s * 1.12], [4.34, 2.84, s * 1.34], [4.36, 2.74, s * 1.42]], .022, 5); }
    }
    const v = (y, z, o = .02) => [p(y, z) + o, y, z]; g.set(...led); for (let q = 0, n = lo ? 2 : 8; q < n; q++) { const a = .66 - 1.32 * q / n, b = .66 - 1.32 * (q + 1) / n; g.quad(v(2.72, a), v(2.72, b), v(2.95, b), v(2.95, a)); }        // tabule linky a cíle
    if (!lo) { g.set(...L.guma).tube([v(1.18, .10, .03), v(1.62, -.28, .035), v(2.10, -.62, .035)], .013, 5).tube([v(1.72, -.05, .035), v(2.02, -.46, .04), v(2.42, -.66, .035)], .012, 4); g.set([.10, .10, .105], [.8]).box(.30, .14, .9, 4.80, .22, 0); }
  }
  // měch kloubu: záhyby
  const mech = x => { if (lo) { g.set([.075, .070, .062], [.95]).box(.34, 2.72, 2.18, x, .46, 0); return; } for (let k = 0; k < 5; k++) { const o = k % 2 ? 0 : .07; g.set(k % 2 ? [.035, .033, .030] : [.105, .097, .082], [.92]).box(.068, 2.72 + o, 2.14 + o * 1.5, x - .136 + k * .068, .46, 0); } };
  mech(xz - .16); if (!cab) mech(D / 2 + .16);
  for (const [x, sg] of cab ? [[xz, -1]] : [[xz, -1], [D / 2, 1]]) { g.set(...L.spod); const y0 = .34, y1 = 3.3; sg > 0 ? g.quad([x, y0, 1.18], [x, y0, -1.18], [x, y1, -.95], [x, y1, .95]) : g.quad([x, y0, -1.18], [x, y0, 1.18], [x, y1, .95], [x, y1, -.95]); }
  return g;
}

// ------------------------------------------------------------------ T3R.P
const W3 = [[.40, 1.17], [.62, 1.22], [1.20, 1.25], [1.45, 1.248], [2.35, 1.20], [2.56, 1.165], [2.72, 1.07], [2.84, .92], [2.93, .70], [2.99, .42], [3.01, 0]];
const F3 = [[.40, 6.58], [.58, 6.80], [.74, 6.90], [1.0, 6.94], [1.30, 6.90], [1.45, 6.85], [2.35, 6.46], [2.56, 6.34], [2.72, 6.12], [2.84, 5.82], [2.93, 5.45], [2.99, 5.0], [3.01, 4.6]];
export function tramOld(lo) {
  const g = new Geo(), xs = 5.42, typ = 3, dv = [[4.65, 1.25], [0, 1.25], [-4.65, 1.25]], YB = 1.44, YT = 2.36;
  const pr = [[.75, 2.27], [2.39, 3.91], [-2.27, -.75], [-3.91, -2.39]], le = []; for (let k = 0; k < 7; k++) le.push([-5.20 + k * 1.435, -5.20 + k * 1.435 + 1.29]);
  const X = new Set([-xs, xs]); for (const [x, w] of dv) { X.add(x - w / 2); X.add(x + w / 2); } if (!lo) for (const [a, b] of [...pr, ...le]) for (const v of [a - .03, a, b, b + .03]) X.add(v); else for (const [a, b] of le) { X.add(a); X.add(b); }
  const U = lo ? [20, 52, 90] : [6, 9, 30, 33, 44, 54, 57, 70, 90], celo = U.map(a => ({ a: a * Math.PI / 180, d: a })), S = [...celo.slice().reverse().map(c => ({ ...c, z: 1 })), ...razeni(X).map(x => ({ x })), ...celo];
  const R = lo ? [.40, .62, .74, 1.30, 1.45, 2.35, 2.56, 2.84, 3.01] : [.40, .50, .58, .62, .74, 1.0, 1.26, 1.32, 1.42, 1.45, 1.8, 2.10, 2.125, 2.35, 2.38, 2.46, 2.56, 2.64, 2.72, 2.78, 2.84, 2.89, 2.93, 2.97, 2.99, 3.01];
  const uz = x => 1 - .115 * hl(3.7, 5.42, Math.abs(x)), k = 2 / 2.35;
  const bod = (c, y, s) => { const w = T(W3, y); if (c.a === undefined) return [c.x, y, s * w * uz(c.x)]; const f = T(F3, y), x = xs + (Math.max(f, xs + .01) - xs) * Math.pow(Math.sin(c.a), k); return [c.z ? -x : x, y, s * w * uz(xs) * (c.d > 89 ? 0 : Math.pow(Math.cos(c.a), k))]; };
  const sk = sklo(typ);
  plast(g, S, R, bod, (a, b, y0, y1, s) => {
    const y = (y0 + y1) / 2, bk = a.d === undefined && b.d === undefined, d = Math.max(a.d ?? 0, b.d ?? 0), d0 = Math.min(a.d ?? 0, b.d ?? 0), zad = a.z || b.z, x = bk ? (a.x + b.x) / 2 : 0;
    if (bk && s > 0 && dv.some(q => Math.abs(x - q[0]) < q[1] / 2) && y < YT + .02) return y < .50 ? L.guma : null;
    if (y > 2.72) return y < 2.84 ? L.kre : L.strecha; if (y < .62) return y < .50 ? L.spod : L.kre; if (!bk && y < .74 && d > 9) return L.hneda;                         // nárazník obíhá čelo
    if (y < 1.29) return L.cerv; if (y < YB - .03 || y > YT + .02) return L.kre;
    if (bk) { const W = s > 0 ? pr : le, u = W.find(q => x > q[0] && x < q[1]); if (u) return y > YB && y < YT ? (!lo && y > 2.10 && y < 2.126 ? L.guma : sk) : lo ? L.kre : L.guma; return !lo && y > YB - .03 && y < YT + .03 && W.some(q => x > q[0] - .03 && x < q[1] + .03) ? L.guma : L.kre; }
    if (lo) return d > 20 ? sk : L.kre; if (y < YB || y > YT) return d > 6 ? L.guma : L.kre;                                                                               // rám čelních skel
    if (zad) return d0 >= 57 || d <= 54 && d0 >= 33 ? sk : d0 >= 30 ? L.guma : d <= 6 ? L.kre : d0 >= 9 && d <= 30 ? sk : L.guma;
    return d0 >= 33 ? (d0 >= 54 && d <= 57 && 0 ? L.guma : sk) : d0 >= 30 ? L.guma : d0 >= 9 ? sk : d0 >= 6 ? L.guma : L.kre;
  });
  const zd = x => 1.244 * uz(x); for (const [x, w] of dv) { const z = (zd(x - w / 2) + zd(x + w / 2)) / 2 + .004; dvere(g, x, w, z, .52, 2.36, typ, L.cerv, .95); }
  if (!lo) for (const s of [1, -1]) g.set(...L.kre).box(2 * 3.7, .025, .016, 0, 1.285, s * 1.252);
  podvozek(g, 3.2, lo, .35); podvozek(g, -3.2, lo, .35);
  // ostatní díly se staví přímo v souřadnicích vozu
  const v = (y, z, o = .03) => { const f = T(F3, y), w = T(W3, y) * uz(xs), c = Math.pow(Math.min(1, Math.abs(z) / w), 1 / k); return [xs + (f - xs) * Math.pow(Math.sqrt(1 - Math.min(1, c * c)), k) + o, y, z]; };
  for (const s of [1, -1]) {                                                                                                               // kulaté světlomety, vedle oranžové směrovky; vzadu koncová a brzdová
    svetlo(g, v(1.0, .70, -.02)[0], 1.00, s * .70, .108, lo, 6); svetlo(g, v(1.02, 1.0, -.03)[0], 1.02, s * 1.0, .052, lo, 0);
    svetlo(g, v(.98, .66, -.02)[0], .98, s * .66, .078, lo, 7, true); svetlo(g, v(1.18, .66, -.02)[0], 1.18, s * .66, .05, lo, 7, true); svetlo(g, v(1.02, 1.0, -.03)[0], 1.02, s * 1.0, .052, lo, 0, true);
  }
  g.set(...L.cerny).box(.20, .27, 1.46, 6.36, 2.42, 0); g.set(...led).quad([6.462, 2.44, .66], [6.462, 2.44, -.66], [6.462, 2.67, -.66], [6.462, 2.67, .66]);                      // skříň s tabulí nad čelem
  g.set(...L.kre).box(.30, .05, 1.54, 6.28, 2.69, 0);
  if (!lo) {
    g.set(...L.guma).tube([v(1.40, .55), v(1.75, .30), v(2.05, .10)], .012, 4).tube([v(1.40, -.25), v(1.75, -.48), v(2.05, -.66)], .012, 4);                                       // stěrače
    g.tube([[6.05, 2.60, 1.02], [6.35, 2.66, 1.34], [6.40, 2.10, 1.42]], .016, 5).box(.07, .36, .17, 6.40, 1.86, 1.42).tube([[6.05, 2.50, -1.02], [6.32, 2.46, -1.30]], .016, 5).box(.07, .30, .15, 6.34, 2.12, -1.32);
    for (const s of [1, -1]) { g.set(...L.spod).box(.62, .12, .16, s * 6.92, .40, 0).box(.12, .22, .22, s * 7.20, .35, 0); g.set(...L.kov).tube([[s * 6.7, .44, .20], [s * 7.05, .40, .12]], .03, 5); }
    g.set(...L.tmsed); for (let q = 0; q < 6; q++) g.box(.42, .012, .012, -1.15, .84 + q * .035, -1.256);                                                                         // větrací mřížka na boku
  }
  g.set(...L.bedna).box(3.1, .20, 1.25, -2.0, 2.96, 0).box(1.5, .16, 1.1, 3.6, 2.95, 0); if (!lo) { g.set([.22, .22, .215], [.75]); for (let q = 0; q < 9; q++) g.box(.06, .16, 1.27, -3.3 + q * .33, 2.98, 0); }
  // žlutý pantograf: dva kosočtverce, mezi nimi hlava s lištami
  g.set(...L.tmsed).box(2.1, .10, 1.15, 1.05, 3.02, 0); g.set(...L.zluta); for (const q of [1, -1]) { sberacBoky(g, [[1.05 + q * .30, 3.14], [1.05 + q * 1.10, 4.10]], .028); g.tube([[1.05 + q * 1.10, 4.10, -.46], [1.05 + q * .16, 5.18, -.30]], .022, 5).tube([[1.05 + q * 1.10, 4.10, .46], [1.05 + q * .16, 5.18, .30]], .022, 5); if (!lo) g.tube([[1.05 + q * 1.10, 4.10, -.46], [1.05 + q * .62, 4.65, .38]], .010, 4); g.tube([[1.05 + q * 1.10, 4.10, -.46], [1.05 + q * 1.10, 4.10, .46]], .022, 5); }
  g.set([.05, .05, .055], [.6, .2]); for (const q of [-.16, .16]) g.tube([[1.05 + q, 5.16, -.88], [1.05 + q, 5.31, -.62], [1.05 + q, 5.33, .62], [1.05 + q, 5.16, .88]], .020, 4);
  return g;
}
