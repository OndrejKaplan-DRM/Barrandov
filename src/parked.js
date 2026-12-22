// Zaparkovaná auta na skutečných místech (z ortofota); barva a typ z obrazu, zbytek losem
import * as THREE from 'three';
import * as A from './assets.js';
import { typ, AUTA } from './vehicles.js';
export class Parked {
  constructor(B) { this.B = B; }
  async load() {
    const dv = new DataView(await A.bin('auta.bin')), n = dv.byteLength / 10, W = this.B.world, C = this.C = []; const G = this.G = new Map(); const rn = i => { const x = Math.sin(i * 91.7 + 1.3) * 15731.743; return x - Math.floor(x); };
    const g = [0, 0, 0]; for (let i = 0; i < n; i++) for (let c = 0; c < 3; c++) g[c] += Math.pow(dv.getUint8(i * 10 + 7 + c) / 255, 2.2) / n; const gm = (g[0] + g[1] + g[2]) / 3, wb = g.map(v => gm / v); // vyvážení bílé podle průměru všech aut
    for (let i = 0; i < n; i++) {
      const o = i * 10, x = dv.getInt16(o, true) / 10, z = -dv.getInt16(o + 2, true) / 10; let a = dv.getUint8(o + 4) / 255 * Math.PI * 2; const L = dv.getUint8(o + 5) / 20, ca = Math.cos(a) * L / 2, sa = Math.sin(a) * L / 2, roh = (u, v) => W.uzly.zakaz(x + ca * u + sa * v, z - sa * u + ca * v); // zakázaná místa hlídat i rohy vozu
      if (this.B.props.onTrack(x, z, 1.9) || W.uzly.podMostem(x, z) || roh(0, 0) || roh(1, .4) || roh(1, -.4) || roh(-1, .4) || roh(-1, -.4)) continue; let c = [dv.getUint8(o + 7), dv.getUint8(o + 8), dv.getUint8(o + 9)].map((v, q) => Math.pow(v / 255, 2.2) * wb[q]);
      // barva: posílit sytost, srovnat jas s běžnými laky
      const l = c[0] * .3 + c[1] * .6 + c[2] * .1; const mx = Math.max(...c), s = (mx - Math.min(...c)) / Math.max(mx, .02); const k = s > .62 ? 1.35 : s > .42 ? .95 : .28; c = c.map(v => Math.max(.012, l + (v - l) * k)); const l2 = l > .42 ? .70 / l : l < .05 ? .5 : 1; c = c.map(v => Math.min(.82, v * l2));
      if (rn(i) < .5) a += Math.PI; const r = rn(i + .5), k2 = L > 5.35 ? 'van' : L > 4.95 && r < .45 ? 'van' : L < 4.05 ? 'hatch' : L > 4.62 ? (r < .5 ? 'kombi' : r < .72 ? 'sedan' : 'suv') : typ(r); const T = AUTA[k2], q = (T ? T.L : 5.5) * .36, y0 = W.hAt(x + Math.cos(a) * q, z - Math.sin(a) * q), y1 = W.hAt(x - Math.cos(a) * q, z + Math.sin(a) * q); const t = { x, z, y: (y0 + y1) / 2 + .015, a, p: Math.atan2(y0 - y1, 2 * q), c, k: k2, s: rn(i + .25) }; C.push(t); const key = Math.floor(x / 64) * 4096 + Math.floor(z / 64); let e = G.get(key); if (!e) G.set(key, e = { x: Math.floor(x / 64) * 64 + 32, z: Math.floor(z / 64) * 64 + 32, i: [] }); e.i.push(t); e.lo = Math.min(e.lo ?? 1e9, t.y); e.hi = Math.max(e.hi ?? -1e9, t.y);
    } const V = A3 => new THREE.Vector3(...A3); for (const e of G.values()) e.box = new THREE.Box3(V([e.x - 36, e.lo - 1, e.z - 36]), V([e.x + 36, e.hi + 3, e.z + 36])); return this;
  }
  draw(F, fr, far) { const P = F.P; for (const e of this.G.values()) { const d = Math.hypot(P.x - e.x, P.z - e.z); if (d > far + 45) continue; const vis = !fr || fr.intersectsBox(e.box); if (!vis && d > F.ds + 45) continue; for (const t of e.i) F.add(t.k, t.x, t.y, t.z, t.a, t.c, 0, t.p, t.s, 0, vis); } }
}
