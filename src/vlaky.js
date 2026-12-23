// Vlaky v Prokopském údolí a u Vltavy podle jízdního řádu PID; železniční přejezdy s výstražníky a závorami.
// Poloha vlaku je čistou funkcí času jako u tramvají. Tvary jsou vlastní návrhy bez značek dopravců.
import { Geo } from './geo.js';
import { loft, lampsF, lampsR, zrcadli } from './vehicles.js';
import { DEN, run, hsh } from './trams.js';

const MODRA = [.012, .055, .20], SVETLE = [.17, .36, .58], BILA = [.66, .67, .66], ZLUTA = [.74, .50, .03], STRECHA = [.27, .28, .29], CERNA = [.022, .023, .025], SKLO = [.03, .035, .04];
const LAK = [.35, .05, 0, 0], MAT = [.8, .04, 0, 0];
const okna = (posun = 0) => [.07, .07, 1 + posun, 8];                    // posun = o kolik jsou hlavy cestujících výš než v tramvaji
const N = { x: 0, z: 0 };

// podvozek: rám, dvojkolí, ložiskové skříně
function podvozek(g, x, rozvor, lo, R = .46) {
  g.at().set(CERNA, [.9]).box(rozvor + 1.0, .34, 2.1, x, R - .02, 0);
  for (const u of rozvor ? [-rozvor / 2, rozvor / 2] : [0]) for (const s of [1, -1]) {
    g.at(x + u, R, s * .76, 0, Math.PI / 2).set([.17, .16, .155], [.45, .4]).cyl(R, R, .13, lo ? 8 : 18, 0, -.065, 0).at();
    if (!lo) g.set(CERNA, MAT).box(.34, .30, .16, x + u, R - .12, s * 1.06);
  }
}
// nárazníky a táhlové ústrojí
function narazniky(g, x, sm = 1) {
  for (const s of [1, -1]) { g.at(x, 1.05, s * .875, 0, 0, -sm * Math.PI / 2).set([.10, .10, .105], [.5, .3]).cyl(.09, .09, .46, 10, 0, 0, 0).cyl(.23, .23, .05, 14, 0, .46, 0).at(); }
  g.set(CERNA, MAT).box(.5, .16, .14, x + sm * .2, .98, 0);
}
function sberac(g, x, y, vys) {
  g.at().set([.10, .10, .10], [.5, .3]).box(1.7, .10, 1.2, x, y, 0).tube([[x - .7, y + .1, 0], [x + .75, y + vys * .5, 0], [x - .5, y + vys, 0]], .035, 5).box(.30, .06, 1.7, x - .5, y + vys, 0);
}
/** Skříň vozu z průřezu [[z, y, barva, materiál], …] od spodku ke hřebeni; nos = délka skloněného čela s kabinou (0 = rovné čelo s přechodem). */
function skrin(g, { L, W, H, prurez, nos = 0, yb, dvere = [], bez, lo }) {
  const X = new Set(lo ? [-L / 2, L / 2] : [...Array(13)].map((_, i) => -L / 2 + L * i / 12));
  if (nos) for (const t of [0, .12, .35, .7, 1]) X.add(L / 2 - t * nos);
  for (const [x, b] of dvere) { X.add(x - b / 2); X.add(x + b / 2); }
  if (bez) { X.add(bez); X.add(-bez); }
  const st = [...X].sort((a, b) => b - a).map(x => {
    const t = nos ? Math.min(1, (L / 2 - x) / nos) : 1, k = t >= 1 ? 1 : .86 + .14 * Math.sqrt(1 - (1 - t) ** 2), strop = t >= 1 ? 99 : yb + .10 + (H - yb - .10) * Math.sin(t * Math.PI / 2);
    return { x, ring: prurez.map(([z, y]) => [z * k, y > yb ? Math.min(y, strop) : y]) };
  });
  loft(g, st, (i, j, x, z, y, s) => {
    const p = prurez[j], d = dvere.find(q => Math.abs(x - q[0]) < q[1] / 2);
    if (d && s > 0 && y > d[2] && y < d[3]) return null;                 // otvor dveří na nástupní straně
    if (nos && x > L / 2 - nos * .98 && y > yb + .04) return [SKLO, okna()];
    if (p[3][3] === 8 && (d || bez && Math.abs(x) > bez)) return [p[4] || BILA, LAK];
    return [p[2], p[3]];
  });
  for (const sm of [1, -1]) {                                          // čela: kabina má barvu spodku, vnitřní čelo tmavý přechod
    const { x, ring } = st[sm > 0 ? 0 : st.length - 1], kab = sm > 0 && nos;
    for (const k of [1, -1]) for (let j = 0; j < ring.length - 1; j++) {
      const [z0, y0] = ring[j], [z1, y1] = ring[j + 1]; if (y1 - y0 < .004) continue;
      g.set(...(kab ? [y0 < 1 ? CERNA : prurez[1][2], LAK] : [CERNA, MAT]));
      const q = [[x, y0, z0 * k], [x, y1, z1 * k], [x, y1, 0], [x, y0, 0]]; if (k * sm > 0) q.reverse(); g.quad(...q);
    }
  }
  for (const [x, b, y0, y1, barva] of dvere) for (const s of [1, -1]) {
    const z = s * (W + .012), h = b / 2, yo = y0 + (y1 - y0) * .42, q = (x0, x1, a, c, zz) => { const P = [[x0, a, zz], [x1, a, zz], [x1, c, zz], [x0, c, zz]]; if (s < 0) P.reverse(); g.quad(...P); };
    if (s > 0) { g.set([.05, .05, .055], [.8, .04, 0, 10]); q(x - h, x + h, y0, y1, z - .32); g.quad([x - h, y0, z - .32], [x + h, y0, z - .32], [x + h, y0, z], [x - h, y0, z]); }
    for (const u of [-1, 1]) { const m = s > 0 ? [u * h * .96, 9] : [0, 0], a = u < 0 ? x - h : x + .01, c = u < 0 ? x - .01 : x + h; g.set(barva, [.35, .05, ...m]); q(a, c, y0, yo, z); q(a, c, y1 - .12, y1, z); g.set(SKLO, [.07, .07, ...m]); q(a, c, yo, y1 - .12, z); }
  }
}
// dvounápravový motorový vůz pro místní tratě
function motor(konec, lo) {
  const g = new Geo(), L = 14.2, W = 1.45, H = 3.62;
  skrin(g, { L, W, H, lo, nos: .95, yb: 1.62, dvere: [[-1.1, 1.5, .62, 2.98, ZLUTA]], prurez: [[1.28, .50, CERNA, MAT], [1.42, .72, MODRA, LAK], [W, 1.36, SVETLE, LAK], [W, 1.62, SKLO, okna(.28), BILA], [W - .01, 2.62, BILA, LAK], [W - .05, 2.98, STRECHA, [.7]], [1.02, 3.44, STRECHA, [.7]], [0, H, STRECHA, [.7]]] });
  podvozek(g, 4.2, 0, lo); podvozek(g, -4.2, 0, lo); if (!lo) narazniky(g, L / 2 - .1);
  g.at().set(CERNA, MAT).box(6.2, .5, 2.3, -.2, .42, 0).set([.34, .35, .36], [.7]).box(3.0, .24, 1.7, -3.6, 3.52, 0).box(1.6, .20, 1.5, 1.6, 3.54, 0);
  (konec ? lampsR : lampsF)(g, L / 2 + .012, 1.02, 1.12, .17, .30); if (!konec) { g.set([.85, .88, .92], [.12, .1, .6, 6]).box(.05, .12, .24, L / 2 - .62, 3.10, 0); }
  return konec ? zrcadli(g) : g;
}
// dvoupodlažní elektrická jednotka: řídicí nebo hnací čelní vůz a vložený vůz
function patro(druh, lo) {
  const g = new Geo(), L = 26.2, W = 1.41, H = 4.58, D = [[8.6, 1.5, .58, 2.62, ZLUTA], [-8.6, 1.5, .58, 2.62, ZLUTA]];
  skrin(g, { L, W, H, lo, nos: druh ? 1.9 : 0, yb: 1.86, dvere: D, bez: 9.7, prurez: [[1.26, .34, CERNA, MAT], [W, .56, MODRA, LAK], [W, 1.18, SKLO, okna(-.22), MODRA], [W, 2.02, MODRA, LAK], [W, 2.46, SVETLE, LAK], [W, 2.92, SKLO, okna(1.56), BILA], [W - .02, 3.66, BILA, LAK], [W - .16, 4.06, STRECHA, [.7]], [.80, 4.48, STRECHA, [.7]], [0, H, STRECHA, [.7]]] });
  podvozek(g, 9.3, 2.5, lo); podvozek(g, -9.3, 2.5, lo);
  g.at().set([.33, .34, .35], [.7]).box(3.4, .22, 1.5, -9.6, 4.5, 0); if (druh === 1) sberac(g, -8.4, 4.74, 1.1);
  if (druh) { (druh === 2 ? lampsR : lampsF)(g, L / 2 + .012, 1.06, 1.08, .18, .34); if (!lo) narazniky(g, L / 2 - .12); }
  return druh === 2 ? zrcadli(g) : g;
}
function lokomotiva(lo) {
  const g = new Geo(), L = 16.8, W = 1.48, H = 3.84, P = [[1.36, .86, CERNA, MAT], [W, 1.10, MODRA, LAK], [W, 2.06, SVETLE, LAK], [W, 2.24, BILA, LAK], [W - .02, 3.10, BILA, LAK], [W - .14, 3.42, STRECHA, [.7]], [.86, 3.74, STRECHA, [.7]], [0, H, STRECHA, [.7]]], h = new Geo();
  for (const q of [g, h]) skrinPul(q, L, W, H, P, lo);
  zrcadli(h); const b = g.p.length / 3; g.p.push(...h.p); g.n.push(...h.n); g.c.push(...h.c); g.m.push(...h.m); g.i.push(...h.i.map(v => v + b));
  podvozek(g, 4.15, 2.9, lo, .60); podvozek(g, -4.15, 2.9, lo, .60); g.at().set(CERNA, MAT).box(3.0, .7, 2.2, 0, .36, 0);
  for (const s of [1, -1]) { g.set([.10, .11, .12], [.5, .05, 0, 16]); for (const x of [-2.6, 0, 2.6]) { const q = [[x - .95, 2.3, s * (W + .012)], [x + .95, 2.3, s * (W + .012)], [x + .95, 2.98, s * (W + .006)], [x - .95, 2.98, s * (W + .006)]]; if (s < 0) q.reverse(); g.quad(...q); } }
  g.set([.33, .34, .35], [.7]).box(5.4, .30, 1.6, 0, 3.72, 0); sberac(g, 4.6, 3.84, .42); sberac(g, -4.6, 3.84, 1.62); lampsF(g, L / 2 + .012, 1.34, 1.16, .20, .34);
  return g;
}
function skrinPul(g, L, W, H, P, lo) {                                  // polovina lokomotivy s jednou kabinou
  const M = new Geo(); skrin(M, { L: L / 2, W, H, prurez: P, nos: .62, yb: 2.24, lo }); for (let i = 0; i < M.p.length; i += 3) M.p[i] += L / 4;
  const b = g.p.length / 3; g.p.push(...M.p); g.n.push(...M.n); g.c.push(...M.c); g.m.push(...M.m); g.i.push(...M.i.map(v => v + b)); if (!lo) narazniky(g, L / 2 - .1);
}
function vagon(lo) {
  const g = new Geo(), L = 26.2, W = 1.41, H = 4.02, D = [[11.9, .9, 1.02, 3.02, MODRA], [-11.9, .9, 1.02, 3.02, MODRA]];
  skrin(g, { L, W, H, lo, yb: 1.96, dvere: D, bez: 11.2, prurez: [[1.36, .92, CERNA, MAT], [W, 1.08, MODRA, LAK], [W, 1.76, SVETLE, LAK], [W, 1.96, SKLO, okna(.62), SVETLE], [W - .01, 2.86, BILA, LAK], [W - .08, 3.30, STRECHA, [.7]], [.88, 3.86, STRECHA, [.7]], [0, H, STRECHA, [.7]]] });
  podvozek(g, 9.5, 2.5, lo); podvozek(g, -9.5, 2.5, lo); g.at().set(CERNA, MAT).box(5.5, .5, 2.2, -1, .46, 0).box(2.6, .45, 2.0, 5, .5, 0).set([.045, .045, .05], [.95]); for (const s of [1, -1]) g.box(.36, 2.2, 1.3, s * (L / 2 + .16), 1.2, 0);
  lampsR(g, -L / 2 - .012, 1.3, 1.16, .2, .2); return g;
}
// výstražník s křížem, břevno závory a jedna čočka červeného světla
function vystraznik() {
  const g = new Geo(); g.set([.42, .43, .44], [.6, .3]).cyl(.055, .055, 3.1, 10).set([.36, .36, .37], [.7]).box(.42, .9, .34, -.05, 0, .42);
  g.set([.02, .02, .022], [.7]).box(.06, .52, .94, .06, 1.95, 0);
  for (const r of [.5, -.5]) for (const [w, b, c, x] of [[1.16, .20, [.60, .03, .03], .075], [1.06, .11, [.82, .82, .80], .095]]) g.at(x, 2.82, 0, Math.PI / 2, 0, r).set(c, [.5]).box(w, b, .02, 0, -b / 2, 0);
  return g.at();
}
function brevno() { const g = new Geo(); for (let i = 0; i < 12; i++) g.set(i & 1 ? [.62, .03, .03] : [.80, .80, .78], [.5]).box(.5, .11, .05, .45 + i * .5, -.055, 0); return g.set([.09, .09, .095], [.7]).box(1.0, .30, .16, -.5, -.15, 0); }
const cocka = () => new Geo().at(0, 0, 0, 0, 0, -Math.PI / 2).set([.42, .012, .01], [.15, .08, .30, 7]).cyl(.115, .115, .03, 16, 0, 0, 0).at();

const SESTAVY = {                                                      // [díl, střed od čela, půl rozteče podvozků]
  motor: [['vm1', 7.1, 4.2], ['vm2', 21.6, 4.2]], patro: [['vp1', 13.1, 9.3], ['vps', 39.5, 9.3], ['vp2', 65.9, 9.3]],
  souprava: [['vlok', 8.4, 4.15], ...[0, 1, 2, 3, 4].map(i => ['vvuz', 30.2 + i * 26.5, 9.5])],
}, DELKA = { motor: 28.7, patro: 79, souprava: 149.4 }, PREDSTIH = 26;

export class Vlaky {
  constructor(B) { this.B = B; this.list = []; this.P = {}; this.den = {}; this.prej = []; }
  async load() {
    const J = await this.B.A.json('vlaky.json').catch(() => null); if (!J) return this;       // starší data bez vlaků
    J.cesty.forEach((c, i) => { const n = c.x.length, s = [0], z = c.n.map(v => -v); for (let k = 1; k < n; k++) s.push(s[k - 1] + Math.hypot(c.x[k] - c.x[k - 1], z[k] - z[k - 1])); this.P['V' + i] = { x: c.x, y: c.y, z, s, L: s[n - 1], t: c.x.map(() => 'V') }; });
    this.cile = J.cile; for (const d in J.spoje) this.den[d] = J.spoje[d].map(([l, c, typ, h, o], id) => ({ id, l, k: 'V' + c, typ, h, o, t0: o[1], t1: o[o.length - 3] }));
    const F = this.B.fleet, r = (k, f, a, b) => F.reg(k, [f(false), f(true)], [a, b]);
    r('vm1', q => motor(0, q), 4, 8); r('vm2', q => motor(1, q), 4, 8); r('vp1', q => patro(1, q), 4, 8); r('vps', q => patro(0, q), 4, 8); r('vp2', q => patro(2, q), 4, 8); r('vlok', lokomotiva, 3, 6); r('vvuz', vagon, 10, 24);
    for (const [k, f] of [['vystr', vystraznik], ['brevno', brevno], ['cocka', cocka]]) F.reg(k, [f(), f()], [24, 48]); return this;
  }
  at(k, s) { const p = this.P[k]; if (!p || s < 0 || s > p.L) return null; let a = 0, b = p.s.length - 1; while (b - a > 1) { const m = (a + b) >> 1; p.s[m] <= s ? a = m : b = m; } const t = (s - p.s[a]) / (p.s[b] - p.s[a]); return { x: p.x[a] + (p.x[b] - p.x[a]) * t, y: p.y[a] + (p.y[b] - p.y[a]) * t, z: p.z[a] + (p.z[b] - p.z[a]) * t }; }
  /** Čelo vlaku v čase t: { s, v, i = příští zastávka, stoji }; mimo dobu jízdy null. */
  stav(v, t) {
    const o = v.o, n = o.length / 3, pul = DELKA[v.typ] / 2; if (t < v.t0 || t > v.t1 + 40) return null; let i = 0; while (i < n - 1 && o[i * 3 + 3] <= t) i++;
    const pr = o[i * 3], od = Math.max(o[i * 3 + 1], i && o[i * 3 + 1] - pr < 24 ? pr + 24 : 0), s = o[i * 3 + 2]; if (t <= od || i === n - 1) return { s: s + pul, v: 0, i, stoji: true, otevreno: t - pr > 3 && od - t > 4 };
    const [q, w] = run(o[i * 3 + 5] - s, Math.max(1, o[i * 3 + 3] - od), t - od, .55); return { s: s + pul + q, v: w, i: i + 1, stoji: false };
  }
  update(dt = 0) {
    const l = this.B.env.local(), sec = l.h * 3600, D = this.den[DEN(l)], L = this.list = []; if (!D) return L;
    const yd = new Date(Date.UTC(l.y, l.m, l.d - 1)), Y = this.den[DEN({ m: yd.getUTCMonth(), d: yd.getUTCDate(), dow: yd.getUTCDay() })];
    for (const [S, now, posun] of [[D, sec, 0], [Y, sec + 86400, 5e4]]) for (const v of S) {
      if (now < v.t0 || now > v.t1 + 40) continue; const q = this.stav(v, now), len = DELKA[v.typ]; if (!q || q.s < 0 || q.s - len > this.P[v.k].L) continue;
      const w = { id: v.id + posun, vlak: true, sp: v, now, ...q, len }, a = this.at(v.k, Math.min(this.P[v.k].L, Math.max(1, w.s - 6))); w.pos = a || N; L.push(w);
    }
    for (const p of this.prej) { const z = p.koleje.some(([k, s]) => this.near(k, s)), c = z ? 0 : 1.42; p.zavreno = z; p.uhel = Math.abs(l.h - (this.lh ?? 99)) > .01 ? c : p.uhel + Math.max(-dt * .24, Math.min(dt * .24, c - p.uhel)); } this.lh = l.h; return L;
  }
  /** Je místo s na koleji k obsazené, nebo k němu vlak dojede do 26 sekund? */
  near(k, s) { for (const w of this.list) { if (w.sp.k !== k || w.s - w.len > s + 3) continue; if (w.s > s - 6) return true; const q = this.stav(w.sp, w.now + PREDSTIH); if (q && q.s > s) return true; } return false; }
  /** Výstražníky a závory tam, kde pruh vozovky kříží trať v úrovni; volá se po načtení provozu. */
  prejezdy(lanes) {
    for (const l of lanes) if (l) { const T = l.tx.filter(q => q[1][0] === 'V').sort((a, b) => a[0] - b[0]); while (T.length) { const G = T.splice(0, T.filter(q => q[0] < T[0][0] + 16).length), s = G[0][0] - 5.4; if (s < 1) continue;
      let i = 1; while (i < l.n - 1 && l.S[i] < s) i++; const t = (s - l.S[i - 1]) / (l.S[i] - l.S[i - 1]), m = A => A[i - 1] + (A[i] - A[i - 1]) * t, dx = l.X[i] - l.X[i - 1], dz = l.Z[i] - l.Z[i - 1], h = Math.hypot(dx, dz), x = m(l.X) - dz / h * 2.35, z = m(l.Z) + dx / h * 2.35;
      if (this.prej.some(p => Math.hypot(p.x - x, p.z - z) < 3)) continue; this.prej.push({ x, z, y: this.B.world.hAt(x, z), celo: Math.atan2(dz, -dx), rameno: Math.atan2(dx, dz), koleje: G.map(q => [q[1], q[2]]), uhel: 1.42 }); } }
  }
  draw(F) {
    const P = F.P, h = this.B.env.local().h, plno = .15 + .6 * Math.exp(-(((h - 7.4) / 1.5) ** 2)) + .5 * Math.exp(-(((h - 16.4) / 2.2) ** 2));
    for (const w of this.list) { if ((w.pos.x - P.x) ** 2 + (w.pos.z - P.z) ** 2 > 2300 ** 2) continue; const S = SESTAVY[w.sp.typ];
      S.forEach(([k, f, b], i) => { const a = this.at(w.sp.k, w.s - f + b), q = this.at(w.sp.k, w.s - f - b); if (!a || !q) return; const dx = a.x - q.x, dz = a.z - q.z;
        F.add(k, (a.x + q.x) / 2, (a.y + q.y) / 2, (a.z + q.z) / 2, Math.atan2(-dz, dx), [1, 1, 1], i === 0 ? 1 : i === S.length - 1 ? 2 : 0, Math.atan2(a.y - q.y, Math.hypot(dx, dz)), hsh(w.id, i), plno, true, w.otevreno ? 1 : 0); }); }
    const blik = Math.floor(performance.now() / 500) & 1;
    for (const p of this.prej) { if ((p.x - P.x) ** 2 + (p.z - P.z) ** 2 > 700 ** 2) continue; const c = Math.cos(p.celo), s = Math.sin(p.celo); F.add('vystr', p.x, p.y, p.z, p.celo, [1, 1, 1], 0); F.add('brevno', p.x - c * .3, p.y + .95, p.z + s * .3, p.rameno, [1, 1, 1], 0, p.uhel);
      for (const u of [0, 1]) { const o = u ? .27 : -.27; F.add('cocka', p.x + c * .09 + s * o, p.y + 2.21, p.z - s * .09 + c * o, p.celo, [1, 1, 1], p.zavreno && u === blik ? 2 : 0); } }
  }
  najdi(id) { return this.list.find(w => w.id === id) || null; }
}
