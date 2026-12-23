// Překážky pro chodce: stěny domů, zdi, ploty a zábradlí jako úsečky, auta jako obdélníky, stromy a sloupy jako kruhy
import * as A from './assets.js';
const B = 8, kl = (i, j) => (i + 4096) * 8192 + j + 4096;
export class Kolize {
  async load() {
    const D = new Int32Array(await A.bin('kolize.bin')), n = this.n = D.length / 6, G = this.G = new Map(); this.D = D;
    for (let i = 0; i < n; i++) { const x0 = D[i] / 50, z0 = D[n + i] / 50, x1 = D[2 * n + i] / 50, z1 = D[3 * n + i] / 50; const L = Math.hypot(x1 - x0, z1 - z0), s = Math.max(1, Math.ceil(L / (B * .5))); let p = null; for (let q = 0; q <= s; q++) { const k = kl(Math.floor((x0 + (x1 - x0) * q / s) / B), Math.floor((z0 + (z1 - z0) * q / s) / B)); if (k !== p) { const a = G.get(k); a ? a[a.length - 1] !== i && a.push(i) : G.set(k, [i]); p = k; } } }
    this.K = new Map(); return this;
  }
  // kruhové překážky: [{x, z, r, h}]
  kruhy(L) { for (const o of L) { const k = kl(Math.floor(o.x / B), Math.floor(o.z / B)), a = this.K.get(k); a ? a.push(o) : this.K.set(k, [o]); } }
  /* Vytlačí kruh o poloměru r z překážek. y = výška nohou, vys = výška těla, krok = co se dá překročit. Vrací [x, z, narazil]. */
  vytlac(x, z, r, y, vys = 1.75, krok = .45, auta = null) {
    const D = this.D, n = this.n; let nar = false;
    for (let it = 0; it < 4; it++) {
      let mx = 0, mz = 0, mp = 0; const i0 = Math.floor((x - r) / B) - (it ? 0 : 0), i1 = Math.floor((x + r) / B), j0 = Math.floor((z - r) / B), j1 = Math.floor((z + r) / B);
      const zkus = (dx, dz, d, R) => { const p = R - d; if (p > mp) { mp = p; if (d > 1e-5) { mx = dx / d * p; mz = dz / d * p; } else { mx = p; mz = 0; } } };
      for (let i = i0 - 1; i <= i1 + 1; i++) for (let j = j0 - 1; j <= j1 + 1; j++) {
        const k = kl(i, j), a = this.G.get(k); if (a) for (const q of a) { if (D[5 * n + q] / 50 < y + krok || D[4 * n + q] / 50 > y + vys) continue; const x0 = D[q] / 50, z0 = D[n + q] / 50, ux = D[2 * n + q] / 50 - x0, uz = D[3 * n + q] / 50 - z0, t = Math.max(0, Math.min(1, ((x - x0) * ux + (z - z0) * uz) / (ux * ux + uz * uz))), dx = x - x0 - ux * t, dz = z - z0 - uz * t; if (dx * dx + dz * dz < r * r) zkus(dx, dz, Math.hypot(dx, dz), r); }
        const b = this.K.get(k); if (b) for (const o of b) { if (o.h !== undefined && (o.y ?? y) + o.h < y + krok) continue; const dx = x - o.x, dz = z - o.z, R = r + o.r; if (dx * dx + dz * dz < R * R) zkus(dx, dz, Math.hypot(dx, dz), R); }
      }
      if (auta) for (const o of auta) { const dx = x - o.x, dz = z - o.z; if (dx * dx + dz * dz > (o.l / 2 + 3) ** 2) continue; if (o.y + o.h < y + krok || o.y > y + vys) continue; const c = Math.cos(o.a), s = Math.sin(o.a), u = dx * c - dz * s, v = dx * s + dz * c, a = o.l / 2 + r - Math.abs(u), b = o.w / 2 + r - Math.abs(v); if (a <= 0 || b <= 0) continue; if (a < b) { const g = Math.sign(u) || 1; if (a > mp) { mp = a; mx = c * g * a; mz = -s * g * a; } } else { const g = Math.sign(v) || 1; if (b > mp) { mp = b; mx = s * g * b; mz = c * g * b; } } }
      if (mp <= 1e-4) break; x += mx; z += mz; nar = true;
    }
    return [x, z, nar];
  }
  // je v okolí volno?
  volno(x, z, y, r = .4) { const [a, b] = this.vytlac(x, z, r, y); return Math.hypot(a - x, b - z) < .02; }
}
