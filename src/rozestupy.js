// Rozestupy tramvají: které koleje jsou fyzicky tytéž, kde se sbíhají a kříží, a jak vůz zabrzdí před vozem, člověkem nebo autem.
// Linky z Barrandova (C, D) jezdí po stejné koleji jako linky ze Slivence (A, B); odstavné koleje smyček se u výhybek stýkají.
export const DW = 21, PREDEM = 38, KROK = 33.6;                           // stání v zastávce a přistavení před odjezdem z konečné [s]; rozteč odstavených vozů [m]
export const SMYCKY = [{ z: 'B', na: 'A', kol: ['LS', 'LS2', 'LS3'] }, { z: 'D', na: 'C', kol: ['LB', 'LB2', 'LB3'] }];
export const delka = v => v.old ? 28.7 : 30.84;                           // dvojče T3 a 15T [m]
const BLIZKO = 2.75;                                                      // osy blíž než tolik = dva vozy vedle sebe se nevejdou [m]
const NEJVIC = 16.9;                                                      // 61 km/h
const MEZERA = 2, PROVOZNI = 1.1, NOUZOVE = 2.8, ROZJEZD = 1;             // odstup stojících vozů [m], brzdění a rozjezd [m/s²]

export class Rozestupy {
  constructor(T) {
    this.T = T; const P = T.P, naj = (k, q) => { const p = P[k]; let b = 0, bd = 1e9; for (let i = 0; i < p.x.length; i++) { const d = Math.hypot(p.x[i] - q.x, p.z[i] - q.z); if (d < bd) { bd = d; b = i; } } return p.s[b] + ((q.x - p.x[b]) * (p.x[b + 1] - p.x[b]) + (q.z - p.z[b]) * (p.z[b + 1] - p.z[b])) / Math.max(.01, p.s[b + 1] - p.s[b]); };
    const st = T.at('C', 200); this.offC = naj('A', st) - 200;                // staničení začátku linek z Barrandova na koleji A
    this.koleje = Object.keys(P).filter(k => k !== 'C' && k !== 'D');
    this.body = Object.fromEntries(this.koleje.map(k => [k, this.vzorky(k)])); this.zony = Object.fromEntries(this.koleje.map(k => [k, []]));
    for (const a of this.koleje) for (const b of this.koleje) if (a !== b && !this.navazuje(a, b)) this.zony[a].push(...this.stret(a, b));
    this.cista = {}; for (const S of SMYCKY) for (const k of S.kol) this.cista[k] = this.cisty(k);
  }
  navazuje(a, b) { const S = SMYCKY[0], j = (x, y) => S.kol.includes(x) && (y === S.z || y === S.na); return j(a, b) || j(b, a); }
  vzorky(k) { const n = Math.floor(this.T.P[k].L), o = new Float32Array(3 * (n + 1)); for (let s = 0; s <= n; s++) { const p = this.T.at(k, s); o.set([p.x, p.y, p.z], s * 3); } return o; }
  /** Úseky koleje a, kde by se vůz dotkl vozu na koleji b: [od, do, od na b, do na b, stejný směr?]. */
  stret(a, b) {
    const A = this.body[a], B = this.body[b], G = new Map(), k = (x, z) => Math.floor(x / 4) * 65536 + Math.floor(z / 4), Z = []; let z = null;
    for (let j = 0; j < B.length; j += 3) { const q = k(B[j], B[j + 2]); (G.get(q) || G.set(q, []).get(q)).push(j / 3); }
    for (let i = 0; i < A.length / 3; i++) {
      const x = A[i * 3], y = A[i * 3 + 1], w = A[i * 3 + 2]; let bd = BLIZKO, bj = -1;
      for (let u = -1; u < 2; u++) for (let v = -1; v < 2; v++) for (const j of G.get(k(x + u * 4, w + v * 4)) || []) { const d = Math.hypot(B[j * 3] - x, B[j * 3 + 2] - w); if (d < bd && Math.abs(B[j * 3 + 1] - y) < 3) { bd = d; bj = j; } }
      if (bj < 0) { if (z && i - z[1] > 3) z = null; continue; }
      if (z && Math.abs(bj - z[4]) < 12) { z[1] = i; z[2] = Math.min(z[2], bj); z[3] = Math.max(z[3], bj); z[4] = bj; } else Z.push(z = [i, i, bj, bj, bj]);
    }
    return Z.map(([a0, a1, b0, b1]) => { const u = this.smer(a, (a0 + a1) / 2), v = this.smer(b, (b0 + b1) / 2); return { b, a0, a1, b0, b1, smer: u[0] * v[0] + u[1] * v[1] > .9 && a1 - a0 > 8 }; });
  }
  smer(k, s) { const L = this.T.P[k].L, a = this.T.at(k, Math.min(L, s + 1)), b = this.T.at(k, Math.max(0, s - 1)), l = Math.hypot(a.x - b.x, a.z - b.z) || 1; return [(a.x - b.x) / l, (a.z - b.z) / l]; }
  /** Kus odstavné koleje, na kterém stojící vůz nikomu nepřekáží: [od, do]. */
  cisty(k) {
    const L = this.T.P[k].L; let od = 1, doo = L - 1;
    for (const z of this.zony[k]) { if (z.a0 < 60 && z.a1 < L / 2) od = Math.max(od, z.a1 + 1.5); if (z.a1 > L - 95 && z.a0 > L / 2) doo = Math.min(doo, z.a0 - 2.5); }
    return [od, doo];
  }
  /** Na kterých kolejích leží skříň vozu: [{ k, a = konec, b = začátek, celo }]. */
  useky(v) {
    const l = delka(v), T = this.T, s = v.s;
    if (v.k === 'B' || v.k === 'D') return [{ k: 'B', a: s - l, b: s, celo: true }];
    if (v.k === 'C') return [{ k: 'A', a: this.offC + s - l, b: this.offC + s, celo: true }];
    if (v.k === 'A') { const o = [{ k: 'A', a: Math.max(0, s - l), b: s, celo: true }], q = T.prev.A, L = q && T.P[q].L; if (s < l && q) { o.push({ k: q, a: L + s - l, b: Math.min(L, L + s) }); if (s <= 0) o.shift(); } return o; }
    const o = [{ k: v.k, a: Math.max(0, s - l), b: s, celo: true }], L = T.P[T.prev[v.k]].L; if (s < l) o.push({ k: 'B', a: L + s - l, b: L + Math.min(0, s), celo: s <= 0 }); if (s <= 0) o.shift(); return o;
  }
  // čelo vozu na fyzické koleji
  celo(v) { return v.k === 'C' ? ['A', this.offC + v.s] : v.k === 'D' ? ['B', v.s] : v.loop && v.s < 0 ? ['B', this.T.P[this.T.prev[v.k]].L + v.s] : [v.k, v.s]; }
  /** Volná dráha před čelem vozu k jiné tramvaji: [metry, rychlost překážky, vůz]. */
  volno(v, L) {
    const [k, q] = this.celo(v); let d = 1e4, w = 0, kdo = null; const dej = (x, r, u) => { if (x < d) { d = x; w = r; kdo = u; } };
    for (const u of L) {
      if (u === v) continue;
      for (const i of u.us) {
        if (i.k === k) { if (i.b > q + .01 || i.b > q - .5 && u.id < v.id && i.celo) dej(i.a - q, u.v, u); continue; }
        for (const z of this.zony[k] || []) {
          if (z.b !== i.k || i.b < z.b0 || i.a > z.b1 || z.a1 < q) continue;
          if (!z.smer) { if (q < z.a0) dej(z.a0 - 1 - q, 0, u); continue; }
          const m = x => z.a0 + (x - z.b0), pr = m(i.b), za = m(i.a);
          if (q < z.a0) dej(za > z.a0 ? za - q : z.a0 - .5 - q, za > z.a0 ? u.v : 0, u); else if (pr > q + .01) dej(za - q, u.v, u);
        }
      }
    }
    // vůz ze smyčky pouští před sebe vlaky, které už k výhybce přijíždějí
    if (v.loop) for (const z of this.zony[k] || []) if ((z.b === 'A' || z.b === 'B') && z.a0 > q && z.a0 - q < 25 && z.a0 > 60) for (const u of L) if (!u.loop) for (const i of u.us) if (i.k === z.b && i.b < z.b0 && i.b > z.b0 - 25 - u.v * 7 && u.v > .5) dej(z.a0 - 1 - q, 0, u);
    return [d, w, kdo];
  }
  /** Po skoku v čase: kdo by stál v jiném voze, vyjede o něco později. */
  rozestav() {
    const T = this.T, poradi = [...T.list].sort((a, b) => (b.loop ? 1 : 0) - (a.loop ? 1 : 0) || b.s - a.s), hotove = [];
    for (const v of poradi) {
      if (!v.loop) for (let i = 0; i < 90 && this.kryje(v, hotove); i++) {
        const z = T.zp.get(v.id) || { d: 0, r: 1 }; z.d += 2; T.zp.set(v.id, z); const te = v.now - z.d; if (te < v.trip.t0 - PREDEM) { v.pryc = true; break; }
        Object.assign(v, T.state(v.trip, te)); v.V = v.v; v.us = this.useky(v);
      }
      if (!v.pryc) hotove.push(v);
    }
    T.list = hotove;
  }
  kryje(v, L) { if (this.volno(v, L)[0] < MEZERA) return true; for (const u of L) if (this.volno(u, [v])[0] < MEZERA) return true; return false; }
  /** Brzdění, rozjezd a dohánění zpoždění pro další krok. */
  krok(dt) {
    const T = this.T, S = T.B.srazky; if (!(dt > 0)) return; const L = T.list = this.vjezd(T.list, dt);
    for (const v of L) {
      let [d, w, kdo] = this.volno(v, L); d -= MEZERA; const c = S?.predTramvaji(v, dt); let nouze = false, clovek = false;
      if (c && c.d - 2.5 < d) { d = c.d - 2.5; w = 0; kdo = c.kdo; nouze = true; clovek = c.vidi === false; }
      if (v.loop) { v.sm.max = clovek ? undefined : Math.min(d <= .1 ? 0 : 99, Math.sqrt(2 * .9 * Math.max(0, d) + w * w), Math.max(0, d) / dt); continue; }
      let z = T.zp.get(v.id); const smi = Math.sqrt(2 * PROVOZNI * Math.max(0, d) + w * w);
      if (!z) { if (v.V < 15 && (v.v <= smi && v.v * dt <= Math.max(0, d) || clovek)) continue; T.zp.set(v.id, z = { d: 0, r: 1 }); }
      const V = Math.max(v.V, 1.5); z.brzdi = false;
      if (clovek) { /* řidič ještě nezareagoval */ } else if (v.v > smi) {
        const b = nouze ? NOUZOVE * (S.zima ?? 1) : Math.min(NOUZOVE, Math.max(PROVOZNI, (v.v * v.v - w * w) / (2 * Math.max(.5, d)))); z.r = Math.max(0, z.r - b * dt / V); z.brzdi = true;
      } else if (z.r < 1) z.r = Math.min(1, z.r + ROZJEZD * dt / V);
      else z.r = z.d > .5 ? (v.trip.t0 > v.now - z.d ? 4 : v.V < .05 ? (v.i > 0 || v.dwell ? 1.6 : 1) : 1.06) : 1;   // zpoždění se dohání hlavně kratším stáním
      if (!nouze && v.V * z.r * dt > Math.max(0, d)) z.r = Math.max(0, d) / (v.V * dt);
      if (v.V > 14) { const Vn = Math.max(v.V, T.state(v.trip, v.now - z.d + dt, z.ps).v); if (Vn * z.r > NEJVIC) z.r = NEJVIC / Vn; }
      if (z.brzdi && z.r < .02) z.r = 0;
      if (z.ps) { for (const i in z.ps) if (+i < v.i) delete z.ps[i]; if (!Object.keys(z.ps).length) z.ps = undefined; }
      if (kdo?.k && z.r === 0 && v.V > 0 && !v.dwell) this.druhy(v, z, kdo);
      z.d = Math.max(0, z.d + dt * (1 - z.r)); if (z.d <= 0 && z.r >= 1 && !z.ps) T.zp.delete(v.id);
    }
  }
  // na okraji modelu se vůz objeví, až když je před ním volno
  vjezd(L, dt) {
    return L.filter(v => {
      if (v.loop || v.k !== 'B' && v.k !== 'D' || v.s > .5 || this.volno(v, L)[0] >= MEZERA) return true;
      const z = this.T.zp.get(v.id) || { d: 0, r: 1 }; z.d += dt; this.T.zp.set(v.id, z); return false;
    });
  }
  // v zastávce stojí jiný vůz a za ním je místo: otevřít dveře tady, ne až po jeho odjezdu
  druhy(v, z, u) {
    if (!u.dwell || u.loop && !u.v) return; const T = this.T, p = T.P[v.k], i = v.i + 1, zb = p.stops[i] - (z.ps?.[i] || 0) - v.s, n = v.trip.o.length;
    if (!(zb > 20 && zb < 42) || i >= n) return;
    (z.ps ??= {})[i] = zb; const { span, T: jizda } = T.usek(v.trip, i - 1, z.ps); z.d = Math.max(0, v.now - (v.trip.t0 + v.trip.o[i] - span + jizda)); z.r = 1;
  }
}
