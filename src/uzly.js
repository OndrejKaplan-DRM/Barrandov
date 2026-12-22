// Víceúrovňová místa z tools/uzly: kde nesmí stát strom ani auto, výšky chodců na lávkách a v podchodech, světla podchodů
import * as A from './assets.js';
const K = 16, kl = (i, j) => (i + 4096) * 8192 + j + 4096;
const uvnitr = (P, x, z) => { let c = false; for (let i = 0, j = P.length - 2; i < P.length; j = i, i += 2) if ((P[i + 1] > z) !== (P[j + 1] > z) && x < (P[j] - P[i]) * (z - P[i + 1]) / (P[j + 1] - P[i + 1]) + P[i]) c = !c; return c; };
export class Uzly {
  async load() {
    const D = await A.json('uzly.json'); this.z = this.mriz(D.zakaz); this.m = this.mriz(D.mosty); return this;
  }
  mriz(L) {
    const G = new Map();
    for (const P of L) { let x0 = 1e9, x1 = -1e9, z0 = 1e9, z1 = -1e9; for (let i = 0; i < P.length; i += 2) { x0 = Math.min(x0, P[i]); x1 = Math.max(x1, P[i]); z0 = Math.min(z0, P[i + 1]); z1 = Math.max(z1, P[i + 1]); }
      for (let i = Math.floor(x0 / K); i <= Math.floor(x1 / K); i++) for (let j = Math.floor(z0 / K); j <= Math.floor(z1 / K); j++) { const k = kl(i, j); (G.get(k) || G.set(k, []).get(k)).push(P); } }
    return G;
  }
  v(G, x, z) { const c = G.get(kl(Math.floor(x / K), Math.floor(z / K))); return !!c && c.some(P => uvnitr(P, x, z)); }
  // schodiště, rampy podchodů a průchody: nic tu nestojí
  zakaz(x, z) { return this.v(this.z, x, z); }
  podMostem(x, z) { return this.v(this.m, x, z); }
}
// nejbližší podchody pro shader: místa 2–5 za dvěma tunely tramvaje
export function svetla(U, L, P) {
  const o = L.map(t => [Math.min(Math.hypot(P.x - t[0], P.z - t[1]), Math.hypot(P.x - t[2], P.z - t[3])), t]).sort((a, b) => a[0] - b[0]);
  for (let i = 0; i < 4; i++) { const q = o[i], t = q && q[0] < 170 ? q[1] : null; if (t) { U.uTuA.value[i + 2].set(t[0], t[1], t[2], t[3]); U.uTuB.value[i + 2].set(t[4], t[5], 0, t[7]); U.uTuC.value[i + 2].set(t[6] + .2, 2.4, .5, 0); } else U.uTuA.value[i + 2].set(1e6, 1e6, 1e6 + 1, 1e6); }
  return o.length ? o[0][0] : 1e9;
}
