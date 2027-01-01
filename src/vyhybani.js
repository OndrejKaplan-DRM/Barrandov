// Vyhýbání chodců: komu jdu vstříc nebo koho dojdu, toho obejdu, když není kam, zpomalím; volný pruh cesty mezi lampami, lavičkami, stromy a auty
import { AUTA } from './vehicles.js';
const cl = (x, a, b) => Math.max(a, Math.min(b, x)), KROK = .6, DIL = .15, UHYB = .38;   // vzorek podél cesty, napříč [m], nejvýš o kolik se na metr cesty uhne
export class Vyhybani {
  constructor(B, W) { this.B = B; this.W = W; this.G = new Map(); this.fronta = []; this.zedi = 0; }
  /** Rozdělí chodce i hráče do čtverců 4 m. */
  mrizka(A) {
    const G = this.G; G.clear(); const dej = w => { const k = Math.floor(w.x / 4) * 8192 + Math.floor(w.z / 4), a = G.get(k); a ? a.push(w) : G.set(k, [w]); }; for (const w of A) if (!w.dead) dej(w); if (this.B.venceni) for (const o of this.B.venceni.tela()) dej(o);
    const K = this.B.kam; if (K?.mode === 'pesky' && !K.pad && !K.dash) { const v = Math.hypot(K.v.x, K.v.z); dej({ x: K.p.x, y: K.nohy, z: K.p.z, a: v > .2 ? Math.atan2(-K.v.z, K.v.x) : K.yaw, v, id: 0 }); }
  }
  // lidé v okolí 3 × 3 čtverců
  * kolem(x, z) { const i = Math.floor(x / 4), j = Math.floor(z / 4); for (let a = -1; a < 2; a++) for (let b = -1; b < 2; b++) { const L = this.G.get((i + a) * 8192 + j + b); if (L) yield* L; } }
  /** Kdo mi stojí v cestě? Posune cíl do strany (w.tl) a vrátí rychlost, kterou se dá jít. f = směr po cestě (1, −1). */
  krok(w, e, v, dt, f) {
    const px = Math.cos(w.a), pz = -Math.sin(w.a); let nej = 0, str = 0, lim = v;
    for (const o of this.kolem(w.x, w.z)) {
      if (o === w || o.sr || o.vud === w || Math.abs(o.y - w.y) > 1.4) continue; const dx = o.x - w.x, dz = o.z - w.z, fr = dx * px + dz * pz; if (fr < -.15 || fr > 5) continue; const bok = dz * px - dx * pz, ab = Math.abs(bok); if (ab > .8) continue;
      const vo = (o.v || 0) * (Math.cos(o.a) * px - Math.sin(o.a) * pz), rel = v - vo, t = fr / Math.max(rel, .15);
      if (fr < .8 && ab < .5) lim = Math.min(lim, Math.max(0, vo) * .9 + Math.max(0, fr - .54) * 2.2);
      if (rel < .1 && fr > .8 || t > 3 && fr > 1) continue; const n = (1 - ab / .8) / (t + .3); if (n > nej) { nej = n; str = ab < .07 ? 1 : bok > 0 ? -1 : 1; }                 // přímo proti sobě: oba doprava
    }
    if (nej) { const c = e.hw + (w.blok > 1 ? .5 : 0); w.tl = cl(w.tl + str * f * dt * Math.min(1.7, .5 + nej * 1.3), -c, c); w.uhyb = .5; } else if (w.uhyb > 0) w.uhyb -= dt;
    w.blok = lim < .15 ? (w.blok || 0) + dt : Math.max(0, (w.blok || 0) - dt); return w.blok > 3.2 ? v * .6 : lim;                      // kdo stojí přes tři vteřiny proti sobě, ten se protáhne
  }
  /** Kdo čeká u přechodu na stejném místě jako jiný, popojde vedle. */
  rozestup(w, e, dt, f) { const px = Math.cos(w.a), pz = -Math.sin(w.a); for (const o of this.kolem(w.x, w.z)) { if (o === w || o.sr || o.vud === w) continue; const dx = o.x - w.x, dz = o.z - w.z; if (dx * dx + dz * dz > .36 || Math.abs(o.y - w.y) > 1) continue; const b = dz * px - dx * pz; w.tl = cl(w.tl + (Math.abs(b) < .02 ? (w.id > o.id ? 1 : -1) : b > 0 ? -1 : 1) * f * dt * .7, -e.hw - .4, e.hw + .4); w.uhyb = .3; return; } }
  /** Udrží cíl do strany ve volném pruhu cesty; dokud pruh není spočítaný, zařadí cestu do fronty. */
  omez(w, e) {
    const P = e.vp ?? (e.V ? this.hned(e) : null); if (!P) { if (!e.vf) { e.vf = true; this.fronta.push(e); } return; }
    const k = cl(Math.round(w.s / e.L * (P.n - 1)), 0, P.n - 1), m = w.koc ? Math.min(.10, (P.hi[k] - P.lo[k]) / 2) : 0, lo = P.lo[k] + m, hi = P.hi[k] - m; if (w.tl < lo) w.tl = lo; else if (w.tl > hi) w.tl = hi; if (w.lat < lo - .03 || w.lat > hi + .03) w.uhyb = .3;
  }
  /** Volný pruh hned: na lávkách, schodech a v podchodech by krok vedle okraje znamenal krok do vzduchu. */
  hned(e) { if (e.V && !e.vp) { while (!this.vzorek(e)); } return e.vp; }
  /** Počítá pruhy po malých kouscích, aby nezdržely snímek. */
  priprav(ms) { const t = performance.now(); while (this.fronta.length && performance.now() - t < ms) if (this.fronta[0].vp || this.vzorek(this.fronta[0])) this.fronta.shift(); }
  // zaparkovaná auta u místa jako obdélníky
  auta(x, z) { const G = this.B.parked?.G, o = []; if (!G) return o; for (let i = Math.floor((x - 6) / 64); i <= Math.floor((x + 6) / 64); i++) for (let j = Math.floor((z - 6) / 64); j <= Math.floor((z + 6) / 64); j++) for (const c of G.get(i * 4096 + j)?.i || []) if (Math.abs(c.x - x) < 6 && Math.abs(c.z - z) < 6) o.push({ x: c.x, y: c.y, z: c.z, a: c.a, l: AUTA[c.k]?.L ?? 5.4, w: 1.84, h: 1.5 }); return o; }
  vzorek(e) {
    const q = e.vq ??= { k: 0, n: Math.max(2, Math.ceil(e.L / KROK) + 1) }, n = q.n; q.lo ??= new Float32Array(n); q.hi ??= new Float32Array(n);
    const s = q.k / (n - 1) * e.L, p = this.W.at(e, s), y = this.W.vyska(e, s, p[0], p[1]), h = Math.max(.3, e.hw), A = this.auta(p[0], p[1]), volno = l => { const x = p[0] - p[3] * l, z = p[1] + p[2] * l; if (l && Math.abs(this.B.world.hAt(x, z, y + .3) - y) > .3 + Math.abs(l) * (e.V ? .12 : .25)) return false; /* za hranou zdi už cesta není */ const r = this.B.kolize.vytlac(x, z, .24, y, 1.7, .3, A); return Math.abs(r[0] - x) + Math.abs(r[1] - z) < .02; };
    let o = 0, je = volno(0); for (let d = DIL; !je && d <= h + .3; d += DIL) { if (volno(d)) { o = d; je = true; } else if (volno(-d)) { o = -d; je = true; } }
    let a = o, b = o; if (je) { while (a - DIL >= -h && volno(a - DIL)) a -= DIL; while (b + DIL <= h && volno(b + DIL)) b += DIL; }
    else { /* cesta je celá zatarasená (auto, kontejnery, závora): obejde se kus vedle, ale ne vozovkou; u dveří na konci cesty se nic neobchází */
      const T = this.B.world, voz = T.vozovka(p[0], p[1]), kraj = Math.min(s, e.L - s) < .8; if (!kraj) for (let d = h + .45; !je && d <= 3.3; d += DIL) for (const l of [d, -d]) if ((voz || !T.vozovka(p[0] - p[3] * l, p[1] + p[2] * l)) && volno(l)) { a = b = l; je = true; for (let i = 0; i < 3 && volno(l + Math.sign(l) * DIL * (i + 1)); i++) l > 0 ? b += DIL : a -= DIL; break; }
      if (!je) this.zedi++; } q.lo[q.k] = a; q.hi[q.k] = b; if (++q.k < n) return false;
    const m = e.L / (n - 1) * UHYB, { lo, hi } = q; for (let i = 1; i < n; i++) { lo[i] = Math.max(lo[i], lo[i - 1] - m); hi[i] = Math.min(hi[i], hi[i - 1] + m); } for (let i = n - 2; i >= 0; i--) { lo[i] = Math.max(lo[i], lo[i + 1] - m); hi[i] = Math.min(hi[i], hi[i + 1] + m); }
    for (let i = 0; i < n; i++) if (lo[i] > hi[i]) lo[i] = hi[i] = (lo[i] + hi[i]) / 2;
    if (e.V) { const L = lo.slice(), H = hi.slice(); for (let i = 0; i < n; i++) { const a = Math.max(0, i - 1), b = Math.min(n - 1, i + 1); lo[i] = Math.max(L[a], L[i], L[b]); hi[i] = Math.min(H[a], H[i], H[b]); if (lo[i] > hi[i]) lo[i] = hi[i] = (L[i] + H[i]) / 2; } }      /* hrana zdi leží i mezi vzorky */
    e.vp = q; e.vq = null; return true;
  }
  /** Nejbližší místo na síti cest, kam se dá z bodu dojít rovně a volně: { e, s, x, z } nebo null. */
  naSit(x, z, y, R = 26) {
    const L = []; for (const [i] of this.W.near || []) { const e = this.W.E[i]; if (e.ty === 3 || Math.hypot(e.mx - x, e.mz - z) > R + e.L / 2 + 4) continue; for (let k = 0; k < e.P.length - 1; k++) { const [ax, az] = e.P[k], ux = e.P[k + 1][0] - ax, uz = e.P[k + 1][1] - az, t = cl(((x - ax) * ux + (z - az) * uz) / (ux * ux + uz * uz || 1), 0, 1), qx = ax + ux * t, qz = az + uz * t, d = Math.hypot(qx - x, qz - z); if (d < R) L.push([d, e, e.s[k] + (e.s[k + 1] - e.s[k]) * t, qx, qz]); } }
    L.sort((a, b) => a[0] - b[0]); let n = 0; for (const [d, e, s, qx, qz] of L) { if (++n > 14) break; let ok = true, h = y; for (let t = .4; t < d && ok; t += .4) { const X = x + (qx - x) * t / d, Z = z + (qz - z) * t / d, g = this.B.world.hAt(X, Z, h + .3); if (Math.abs(g - h) > .5 || t > .8 && !this.B.kolize.volno(X, Z, g, .2)) ok = false; h = g; } if (ok) return { e, s, x: qx, z: qz }; }
    return null;
  }
}
