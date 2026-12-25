// Technická mapa: vnitřky bytových domů. Schodiště, výtahy, byty a místnosti po patrech, sklepy a podzemní garáže; všechno je odhad, proto nejsvětlejší šedá
import { rozvrzeni } from '../dispozice.js';
import { Sberac } from './cary.js';
import { KE_MNE, LEZI, Popisky } from './popisky.js';

/** Sjednotí osově rovnoběžné úsečky: { vodorovné: Map y → úseky, svislé: Map x → úseky }. */
class Zdi {
  constructor() { this.h = new Map(); this.v = new Map(); }
  usek(M, k, a, b) { const q = Math.round(k * 50); (M.get(q) || M.set(q, []).get(q)).push([Math.min(a, b), Math.max(a, b)]); }
  obd(x0, y0, x1, y1) { this.usek(this.h, y0, x0, x1); this.usek(this.h, y1, x0, x1); this.usek(this.v, x0, y0, y1); this.usek(this.v, x1, y0, y1); }
  *cary() { for (const [M, h] of [[this.h, 1], [this.v, 0]]) for (const [q, L] of M) { L.sort((a, b) => a[0] - b[0]); let c = null; for (const u of [...L, [1e9, 1e9]]) { if (c && u[0] <= c[1] + .03) { c[1] = Math.max(c[1], u[1]); continue; } if (c && c[1] - c[0] > .05) yield h ? [c[0], q / 50, c[1], q / 50] : [q / 50, c[0], q / 50, c[1]]; c = [...u]; } } }
}

export class Vnitrek {
  constructor(St) { this.S = St; this.site = []; this.shora = []; }
  postav() {
    const { sc, vr, V, R, MD, MG, pop } = this.S, S = new Sberac(), H = new Sberac(), G = new Sberac(), id = k => vr.id.get(k), lj = id('ujad'), lb = id('ubyt'), ls = id('uskl'), lg = id('ugar'); let bytu = 0;
    const p2 = this.pop = new Popisky(this.S.U, sc, vr); p2.L = pop.L; p2.zn = pop.zn; p2.sm = pop.sm;
    for (const [dum, cx, cz, a, W, D, sx, yT, P, nk, zem, vyt] of R.sekce) {
      const o = R.domy[dum][8], r = rozvrzeni(o, !!vyt, W, D, sx); if (!r) continue; const c = Math.cos(a), s = Math.sin(a), px = (u, v) => cx + c * (u - W / 2) - s * (v - D / 2), pz = (u, v) => cz + s * (u - W / 2) + c * (v - D / 2), top = R.domy[dum][4] + .12;
      const byty = new Zdi(), jad = new Zdi(), pri = []; for (const b of r.byty) { byty.obd(b.x0, b.y0, b.x1, b.y1); for (const [, x0, y0, x1, y1] of b.mist) byty.obd(x0, y0, x1, y1); } for (const [x, y, w, h] of r.lodzie) byty.obd(x, y, x + w, y + h);
      const [jx, jy, jw, jh] = r.jadro, sw = vyt ? jw - 1.75 : jw - .2, n = Math.max(6, Math.min(11, Math.floor((jh - 2.3) / .29))), y0 = jy + (jh - n * .29) / 2; jad.obd(jx, jy, jx + jw, jy + jh); if (r.chodba) jad.obd(r.chodba[0], r.chodba[1], r.chodba[0] + r.chodba[2], r.chodba[1] + r.chodba[3]);
      for (let i = 0; i <= n; i++) pri.push([jx + .1, y0 + i * .29, jx + .1 + sw, y0 + i * .29]); pri.push([jx + .1 + sw / 2, y0, jx + .1 + sw / 2, y0 + n * .29]); if (vyt) { const vx = jx + jw - 1.5, vy = jy + jh * .28; jad.obd(vx, vy, vx + 1.35, vy + 1.9); pri.push([vx, vy, vx + 1.35, vy + 1.9], [vx + 1.35, vy, vx, vy + 1.9]); }
      const LB = [...byty.cary()], LJ = [...jad.cary(), ...pri], kr = (K, L, y, l) => { for (const [x0, v0, x1, v1] of L) K.usecka(px(x0, v0), y, pz(x0, v0), px(x1, v1), y, pz(x1, v1), l, 3, dum); };
      const ob = Math.max(1, nk - (o.prizemi || 0)); bytu += r.byty.length * Math.min(ob, nk);
      const sk = this.sklepy(r, W, D, Math.max(4, o.na_patre * (o.obytnych || ob)));
      for (let k = 0; k < nk; k++) { const y = yT - k * P + .03; if (k < ob) kr(S, LB, y, lb); else kr(S, sk, y, ls); kr(S, LJ, y, lj); }
      if (!o.prizemi) { kr(G, sk, zem - 2.7, ls); kr(G, LJ, zem - 2.7, lj); }
      // schodiště v prostoru: dvě ramena na patro, šachta výtahu
      const u1 = jx + .1 + sw * .25, u2 = jx + .1 + sw * .75, va = y0, vb = y0 + n * .29, kus = (u, v, y, u_, v_, w) => S.usecka(px(u, v), y, pz(u, v), px(u_, v_), w, pz(u_, v_), lj, 3, dum); for (let k = 1; k < nk; k++) { const y = yT - k * P; for (const d of [-sw * .22, sw * .22]) { kus(u1 + d, va, y, u1 + d, vb, y + P / 2); kus(u2 + d, vb, y + P / 2, u2 + d, va, y + P); } }
      if (vyt) { const vx = jx + jw - 1.5, vy = jy + jh * .28, yd = yT - (nk - 1) * P; for (const [q, w] of [[0, 0], [1.35, 0], [0, 1.9], [1.35, 1.9]]) kus(vx + q, vy + w, yd, vx + q, vy + w, yT + P); }
      // typické patro přes střechu: jen při pohledu shora
      if (r.byty.length) { kr(H, LB, top, lb); kr(H, LJ, top, lj); const T = (t, u, v, vel, dy = -.36, jist = 3) => p2.text(t, px(u, v), top + .1, pz(u, v), { vrstva: 'ubyt', vel, uhel: a, rezim: LEZI, jist, dum, max: 22, dal: vel / 6.8, dy });
        for (const b of r.byty) for (const [m, q0, w0, q1, w1] of b.mist) { const u = (q0 + q1) / 2, v = (w0 + w1) / 2, w = q1 - q0; if (m.startsWith('před')) { T(b.typ, u, v, Math.min(1.15, w * .3), .1); T(b.plocha + ' m²', u, v, Math.min(.72, w * .2), -1.15); } else { const j = w < 2.9 && m === 'obývací pokoj' ? 'obývák' : m === 'pokoj s kuchyní' && w < 4 ? 'pokoj + kk' : m; T(j, u, v, Math.min(.62, (w - .3) / j.length / .52), .1); T(((q1 - q0) * (w1 - w0)).toFixed(0) + ' m²', u, v, Math.min(.46, w * .13), -1.3); } } }
    }
    for (const [dum, cx, cz, a, L, D, n, y, jiste] of R.garaze) this.garaz(G, lg, cx, cz, a, L, D, n, y, jiste, dum);
    const m1 = S.hotovo(sc, MD, .55, 6), m2 = H.hotovo(sc, MD, .42, 7), m3 = G.hotovo(sc, MG, 1, 5), m4 = p2.hotovo(); this.site.push(...m1); this.shora.push(...m2, ...m4); this.bytu = bytu; return [...m1, ...m2, ...m3, ...m4];
  }
  /** Sklepní kóje ve dvou až čtyřech řadách podél chodeb kolem jádra. */
  sklepy(r, W, D, n) {
    const Z = new Zdi(), [jx, jy, jw] = r.jadro, h = 2.3, b = 1.55; let zb = n; Z.obd(0, 0, W, D); for (const v of [0, h + 1.4, h * 2 + 1.4, h * 3 + 2.8]) { if (v + h > D) break; for (let u = 0; u + b <= W + .01 && zb > 0; u += b) { if (v + h > jy - .1 && u + b > jx - .1 && u < jx + jw + .1) continue; Z.obd(u, v, u + b, v + h); zb--; } }
    return [...Z.cary()];
  }
  /** Garáž pod domem: stání 2,5 × 5 m po obou stranách jízdního pruhu 6 m. */
  garaz(G, l, cx, cz, a, L, D, n, y, jiste, dum) {
    const c = Math.cos(a), s = Math.sin(a), k = (u, v, u_, v_) => { const m = Math.max(1, Math.ceil(Math.hypot(u_ - u, v_ - v) / 12)); for (let i = 0; i < m; i++) { const A = u + (u_ - u) * i / m, B = v + (v_ - v) * i / m, C = u + (u_ - u) * (i + 1) / m, E = v + (v_ - v) * (i + 1) / m; G.usecka(cx + c * A - s * B, y, cz + s * A + c * B, cx + c * C - s * E, y, cz + s * C + c * E, l, 3, 0); } };
    const X = L / 2 - .4, Y = D / 2 - .4; k(-X, -Y, X, -Y); k(X, -Y, X, Y); k(X, Y, -X, Y); k(-X, Y, -X, -Y); let zb = n; const rady = D > 15 ? [[-Y, -Y + 5], [Y - 5, Y]] : [[-Y, Math.min(Y, -Y + 5)]]; for (const [p, q] of rady) { let u = -X; for (; u + 2.5 <= X && zb > 0; u += 2.5, zb--) k(u, p, u, q); k(u, p, u, q); }
    this.S.pop.text(`garáž, asi ${n} stání`, cx, this.S.V.at(cx, cz) + .3, cz, { vrstva: 'ugar', vel: 1.6, rezim: KE_MNE, jist: jiste ? 2 : 3, max: 12, dal: .24, dy: 1.6 });
  }
  /** Které části se mají kreslit: vnitřek při Rentgenu nebo u rozloženého domu, typické patro přes střechu jen shora. */
  krok(shora, rtg) { for (const m of this.site) m.skryto = !rtg; for (const m of this.shora) m.skryto = !shora; }
}
