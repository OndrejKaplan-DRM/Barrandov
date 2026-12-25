// Překážky pro chodce: stěny domů, zdi, ploty a zábradlí jako úsečky, auta jako obdélníky, stromy a sloupy jako kruhy
import * as A from './assets.js';
const B = 8, kl = (i, j) => (i + 4096) * 8192 + j + 4096;
/** Půdorys předmětu ve výšce těla (0,25–1,5 m) v jeho vlastních souřadnicích: { x, z, l, w, h }, nebo null, když nic nepřekáží (poklop, vpusť). */
export function pudorys(p, I) {
  let a = 1e9, b = -1e9, c = 1e9, d = -1e9, h = 0; const D = .25, H = 1.5, bod = (x, z) => { a = Math.min(a, x); b = Math.max(b, x); c = Math.min(c, z); d = Math.max(d, z); };
  for (let t = 0; t < I.length; t += 3) for (let k = 0; k < 3; k++) { const i = I[t + k] * 3, j = I[t + (k + 1) % 3] * 3, y0 = p[i + 1], y1 = p[j + 1]; h = Math.max(h, y0); if (Math.max(y0, y1) < D || Math.min(y0, y1) > H) continue; for (const y of [y0, y1, D, H]) { const s = y0 === y1 ? 0 : (y - y0) / (y1 - y0); if (y < D || y > H || s < 0 || s > 1) continue; bod(p[i] + (p[j] - p[i]) * s, p[i + 2] + (p[j + 2] - p[i + 2]) * s); } }
  return b < a ? null : { x: (a + b) / 2, z: (c + d) / 2, l: b - a, w: d - c, h };
}
export class Kolize {
  async load() {
    const D = new Int32Array(await A.bin('kolize.bin')), n = this.n = D.length / 6, G = this.G = new Map(); this.D = D;
    for (let i = 0; i < n; i++) { const x0 = D[i] / 50, z0 = D[n + i] / 50, x1 = D[2 * n + i] / 50, z1 = D[3 * n + i] / 50; const L = Math.hypot(x1 - x0, z1 - z0), s = Math.max(1, Math.ceil(L / (B * .5))); let p = null; for (let q = 0; q <= s; q++) { const k = kl(Math.floor((x0 + (x1 - x0) * q / s) / B), Math.floor((z0 + (z1 - z0) * q / s) / B)); if (k !== p) { const a = G.get(k); a ? a[a.length - 1] !== i && a.push(i) : G.set(k, [i]); p = k; } } }
    this.K = new Map(); this.P = new Map(); return this;
  }
  // kruhové překážky: [{x, z, r, h}]
  kruhy(L) { for (const o of L) { const k = kl(Math.floor(o.x / B), Math.floor(o.z / B)), a = this.K.get(k); a ? a.push(o) : this.K.set(k, [o]); } }
  /** Předměty stejného tvaru (stavebnice geo) na místech L: [{ x, y, z, a }]; malé jako kruh, ostatní jako natočený obdélník. */
  predmety(geo, L) {
    const t = pudorys(geo.p, geo.i); if (!t || t.h < .3) return; if (Math.max(t.l, t.w) < .5 && Math.hypot(t.x, t.z) < .15) return this.kruhy(L.map(o => ({ x: o.x, z: o.z, y: o.y, r: Math.max(t.l, t.w) / 2, h: t.h })));
    for (const o of L) { const a = o.a || 0, c = Math.cos(a), s = Math.sin(a), q = { x: o.x + c * t.x + s * t.z, z: o.z - s * t.x + c * t.z, y: o.y, a, l: t.l, w: Math.max(.06, t.w), h: t.h }, R = Math.hypot(q.l, q.w) / 2; for (let i = Math.floor((q.x - R) / B); i <= Math.floor((q.x + R) / B); i++) for (let j = Math.floor((q.z - R) / B); j <= Math.floor((q.z + R) / B); j++) { const k = kl(i, j), e = this.P.get(k); e ? e.push(q) : this.P.set(k, [q]); } }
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
