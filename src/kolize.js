// Překážky pro chodce: stěny domů, zdi, ploty a zábradlí jako úsečky, auta jako obdélníky, stromy a sloupy jako kruhy
import * as A from './assets.js'; import { prunik } from './prunik.js';
const B = 8, kl = (i, j) => (i + 4096) * 8192 + j + 4096;
/** Půdorys předmětu ve výšce těla (0,25–1,5 m) v jeho vlastních souřadnicích: { x, z, l, w, h }, nebo null, když nic nepřekáží (poklop, vpusť). */
export function pudorys(p, I) {
  let a = 1e9, b = -1e9, c = 1e9, d = -1e9, h = 0; const D = .25, H = 1.5, bod = (x, z) => { a = Math.min(a, x); b = Math.max(b, x); c = Math.min(c, z); d = Math.max(d, z); };
  for (let t = 0; t < I.length; t += 3) for (let k = 0; k < 3; k++) { const i = I[t + k] * 3, j = I[t + (k + 1) % 3] * 3, y0 = p[i + 1], y1 = p[j + 1]; h = Math.max(h, y0); if (Math.max(y0, y1) < D || Math.min(y0, y1) > H) continue; for (const y of [y0, y1, D, H]) { const s = y0 === y1 ? 0 : (y - y0) / (y1 - y0); if (y < D || y > H || s < 0 || s > 1) continue; bod(p[i] + (p[j] - p[i]) * s, p[i + 2] + (p[j + 2] - p[i + 2]) * s); } }
  return b < a ? null : { x: (a + b) / 2, z: (c + d) / 2, l: b - a, w: d - c, h };
}
/** Totéž po souvislých kusech. Jeden obdélník kolem celého tvaru by zazdil podestu pod stříškou i vnitřek přístřešku; spojí se jen kusy, které společný obdélník skoro vyplní. */
export function pudorysy(p, I) {
  const cely = pudorys(p, I); if (!cely || Math.max(cely.l, cely.w) < 1.3 || Math.min(cely.l, cely.w) < .7) return cely ? [cely] : [];
  const n = p.length / 3, O = Int32Array.from({ length: n }, (_, i) => i), M = new Map(), kor = i => { while (O[i] !== i) i = O[i] = O[O[i]]; return i; }; for (let i = 0; i < n; i++) { const k = Math.round(p[i * 3] * 500) + ',' + Math.round(p[i * 3 + 1] * 500) + ',' + Math.round(p[i * 3 + 2] * 500), j = M.get(k); j === undefined ? M.set(k, i) : O[kor(i)] = kor(j); }
  for (let t = 0; t < I.length; t += 3) { O[kor(I[t + 1])] = kor(I[t]); O[kor(I[t + 2])] = kor(I[t]); } const T = new Map(); for (let t = 0; t < I.length; t += 3) { const k = kor(I[t]), a = T.get(k); a ? a.push(I[t], I[t + 1], I[t + 2]) : T.set(k, [I[t], I[t + 1], I[t + 2]]); }
  let L = [...T.values()].map(J => pudorys(p, J)).filter(Boolean).map(q => ({ a: q.x - q.l / 2, b: q.x + q.l / 2, c: q.z - q.w / 2, d: q.z + q.w / 2, h: q.h })); const S = q => Math.max(.06, q.b - q.a) * Math.max(.06, q.d - q.c), sp = (q, r) => ({ a: Math.min(q.a, r.a), b: Math.max(q.b, r.b), c: Math.min(q.c, r.c), d: Math.max(q.d, r.d), h: Math.max(q.h, r.h) });
  if (L.length > 90) return [cely]; for (let zm = true; zm;) { zm = false; for (let i = 0; i < L.length && !zm; i++) for (let j = i + 1; j < L.length; j++) { const u = sp(L[i], L[j]); if (S(u) <= 1.3 * (S(L[i]) + S(L[j])) + .035) { L[i] = u; L.splice(j, 1); zm = true; break; } } }
  return L.map(q => ({ x: (q.a + q.b) / 2, z: (q.c + q.d) / 2, l: q.b - q.a, w: q.d - q.c, h: q.h }));
}
export class Kolize {
  async load() {
    const D = new Int32Array(await A.bin('kolize.bin')), n = this.n = D.length / 6, G = this.G = new Map(); this.D = D;
    for (let i = 0; i < n; i++) { const x0 = D[i] / 50, z0 = D[n + i] / 50, x1 = D[2 * n + i] / 50, z1 = D[3 * n + i] / 50; const L = Math.hypot(x1 - x0, z1 - z0), s = Math.max(1, Math.ceil(L / (B * .5))); let p = null; for (let q = 0; q <= s; q++) { const k = kl(Math.floor((x0 + (x1 - x0) * q / s) / B), Math.floor((z0 + (z1 - z0) * q / s) / B)); if (k !== p) { const a = G.get(k); a ? a[a.length - 1] !== i && a.push(i) : G.set(k, [i]); p = k; } } }
    this.K = new Map(); this.P = new Map(); return this;
  }
  // kruhové překážky: [{x, z, r, h}]
  kruhy(L, jm) { for (const o of L) { o.jm ??= jm; const k = kl(Math.floor(o.x / B), Math.floor(o.z / B)), a = this.K.get(k); a ? a.push(o) : this.K.set(k, [o]); } }
  /** Předměty stejného tvaru (stavebnice geo) na místech L: [{ x, y, z, a }]; malé jako kruh, ostatní jako natočený obdélník. */
  predmety(geo, L) {
    const t = pudorys(geo.p, geo.i); if (!t || t.h < .3) return; if (Math.max(t.l, t.w) < .5 && Math.hypot(t.x, t.z) < .15) return this.kruhy(L.map(o => ({ x: o.x, z: o.z, y: o.y, r: Math.max(t.l, t.w) / 2, h: t.h })), geo.jm);
    for (const t of pudorysy(geo.p, geo.i)) if (t.h > .3) for (const o of L) { const a = o.a || 0, c = Math.cos(a), s = Math.sin(a), q = { x: o.x + c * t.x + s * t.z, z: o.z - s * t.x + c * t.z, y: o.y, a, l: Math.max(.06, t.l), w: Math.max(.06, t.w), h: t.h, jm: geo.jm, zdroj: o }; this.obdelnik(q); }
  }
  obdelnik(q) { const R = Math.hypot(q.l, q.w) / 2; for (let i = Math.floor((q.x - R) / B); i <= Math.floor((q.x + R) / B); i++) for (let j = Math.floor((q.z - R) / B); j <= Math.floor((q.z + R) / B); j++) { const k = kl(i, j), e = this.P.get(k); e ? e.push(q) : this.P.set(k, [q]); } }
  /** Předmět o se přestěhoval na (x, z): překážky jdou s ním. */
  presun(o, x, z) { const S = new Set(); for (const L of this.P.values()) for (const q of L) if (q.zdroj === o) S.add(q); if (!S.size) return; for (const [k, L] of this.P) if (L.some(q => S.has(q))) this.P.set(k, L.filter(q => !S.has(q))); for (const q of S) { q.x += x - o.x; q.z += z - o.z; this.obdelnik(q); } }
  /** Jak hluboko [m] sahá obdélník { x, z, a, l, w } ve výšce y do zdí, předmětů, stromů a sloupů. */
  hloubka(q, y, vys = 1.4) {
    const R = Math.hypot(q.l, q.w) / 2, D = this.D, n = this.n; let m = 0; for (let i = Math.floor((q.x - R) / B); i <= Math.floor((q.x + R) / B); i++) for (let j = Math.floor((q.z - R) / B); j <= Math.floor((q.z + R) / B); j++) { const k = kl(i, j);
      for (const s of this.G.get(k) || []) { if (D[5 * n + s] / 50 < y + .4 || D[4 * n + s] / 50 > y + vys) continue; const x0 = D[s] / 50, z0 = D[n + s] / 50, x1 = D[2 * n + s] / 50, z1 = D[3 * n + s] / 50, L = Math.hypot(x1 - x0, z1 - z0); if (L > .05) m = Math.max(m, prunik(q, { x: (x0 + x1) / 2, z: (z0 + z1) / 2, a: Math.atan2(z0 - z1, x1 - x0), l: L, w: .04 })); }
      for (const b of this.P.get(k) || []) if (b.y + b.h > y + .3 && b.y < y + vys) m = Math.max(m, prunik(q, b)); for (const b of this.K.get(k) || []) if (b.h === undefined || (b.y ?? y) + b.h > y + .3) m = Math.max(m, prunik(q, b)); }
    return m;
  }
  /* Vytlačí kruh o poloměru r z překážek. y = výška nohou, vys = výška těla, krok = co se dá překročit, auta = další překážky:
     obdélníky { x, y, z, a, l, w, h } a kruhy { x, y, z, r, h } (lidé). Vrací [x, z, narazil]. */
  vytlac(x, z, r, y, vys = 1.75, krok = .45, auta = null) {
    const D = this.D, n = this.n; let nar = false;
    const obd = (o, zapis) => { const dx = x - o.x, dz = z - o.z, c = Math.cos(o.a), s = Math.sin(o.a), u = dx * c - dz * s, v = dx * s + dz * c, a = o.l / 2 + r - Math.abs(u), b = o.w / 2 + r - Math.abs(v); if (a <= 0 || b <= 0) return; if (a < b) { const g = Math.sign(u) || 1; zapis(c * g, -s * g, a); } else { const g = Math.sign(v) || 1; zapis(s * g, c * g, b); } };
    for (let it = 0; it < 4; it++) {
      let mx = 0, mz = 0, mp = 0; const i0 = Math.floor((x - r) / B) - (it ? 0 : 0), i1 = Math.floor((x + r) / B), j0 = Math.floor((z - r) / B), j1 = Math.floor((z + r) / B);
      const zkus = (dx, dz, d, R) => { const p = R - d; if (p > mp) { mp = p; if (d > 1e-5) { mx = dx / d * p; mz = dz / d * p; } else { mx = p; mz = 0; } } };
      for (let i = i0 - 1; i <= i1 + 1; i++) for (let j = j0 - 1; j <= j1 + 1; j++) {
        const k = kl(i, j), a = this.G.get(k); if (a) for (const q of a) { if (D[5 * n + q] / 50 < y + krok || D[4 * n + q] / 50 > y + vys) continue; const x0 = D[q] / 50, z0 = D[n + q] / 50, ux = D[2 * n + q] / 50 - x0, uz = D[3 * n + q] / 50 - z0, t = Math.max(0, Math.min(1, ((x - x0) * ux + (z - z0) * uz) / (ux * ux + uz * uz))), dx = x - x0 - ux * t, dz = z - z0 - uz * t; if (dx * dx + dz * dz < r * r) zkus(dx, dz, Math.hypot(dx, dz), r); }
        const b = this.K.get(k); if (b) for (const o of b) { if (o.h !== undefined && (o.y ?? y) + o.h < y + krok) continue; const dx = x - o.x, dz = z - o.z, R = r + o.r; if (dx * dx + dz * dz < R * R) zkus(dx, dz, Math.hypot(dx, dz), R); }
        const e = this.P.get(k); if (e) for (const o of e) if (o.y + o.h > y + krok && o.y < y + vys) obd(o, (nx, nz, p) => { if (p > mp) { mp = p; mx = nx * p; mz = nz * p; } });
      }
      if (auta) for (const o of auta) { const dx = x - o.x, dz = z - o.z; if (o.y + o.h < y + krok || o.y > y + vys) continue; if (o.r) { const R = r + o.r; if (dx * dx + dz * dz < R * R) zkus(dx, dz, Math.hypot(dx, dz), R); continue; } if (dx * dx + dz * dz > (o.l / 2 + 3) ** 2) continue; obd(o, (nx, nz, p) => { if (p > mp) { mp = p; mx = nx * p; mz = nz * p; } }); }
      if (mp <= 1e-4) break; x += mx; z += mz; nar = true;
    }
    return [x, z, nar];
  }
  // je v okolí volno?
  volno(x, z, y, r = .4) { const [a, b] = this.vytlac(x, z, r, y); return Math.hypot(a - x, b - z) < .02; }
}
