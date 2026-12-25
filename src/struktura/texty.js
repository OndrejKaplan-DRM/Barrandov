// Technická mapa: které popisky kam patří (vrstevnice, parcely, ulice, čísla domů, území, zastávky)
import { KE_MNE, LEZI, STALY } from './popisky.js';
const cislo = (v, d = 0) => v.toFixed(d).replace('.', ',');

/** Základní popisky z vykres_texty.bin. */
export function mapa(P, T, V) {
  const M = T.mapa;
  for (const [x, z, a, b, h] of M.vrs) P.text(String(h), x, V.at(x, z) + .05, z, { vrstva: 'vrs5', vel: 3.4, uhel: Math.atan2(b, a), rezim: LEZI, jist: 1, max: 12, dal: 1.6 });
  for (const [x, z, r, c] of M.parcely) P.text(c, x, V.at(x, z) + .05, z, { vrstva: 'pcis', vel: Math.max(.9, Math.min(5.5, r * .95 / Math.max(2, c.length * .5))), rezim: KE_MNE, max: 12, dal: 1.1 });
  for (const [x, z, r, n] of M.ku) P.text(n.toUpperCase(), x, V.at(x, z) + 3, z, { vrstva: 'kuze', vel: Math.max(26, Math.min(74, r * .22)), rezim: KE_MNE, max: 26, ro: .34, daleko: true });
  const vid = new Set(); for (const [x, z, r, n, d] of M.chr) { if (vid.has(n)) continue; vid.add(n); P.text(n, x, V.at(x, z) + 2, z, { vrstva: 'chra', vel: Math.max(13, Math.min(34, r * .2)), rezim: KE_MNE, max: 17, ro: .05, jist: 0 }); P.text(d, x, V.at(x, z) + 2, z, { vrstva: 'chra', vel: Math.max(8, Math.min(20, r * .12)), rezim: KE_MNE, max: 11, dy: -2.1, jist: 1 }); }
}

/** Názvy ulic podél jejich os: na nejrovnější místo zhruba po 240 m. */
export function ulice(P, T, V) {
  const po = new Map(); for (const [n, p] of T.mapa.ulice) (po.get(n) || po.set(n, []).get(n)).push(p);
  for (const [n, L] of po) {
    L.sort((a, b) => delka(b) - delka(a)); const vse = L.reduce((s, p) => s + delka(p), 0); let dano = 0; const uz = [];
    for (const p of L) {
      const D = delka(p), vel = vse > 700 ? 6.4 : vse > 260 ? 4.8 : 3.8, w = n.length * vel * .56; if (D < 34 && dano) continue; const k = Math.max(1, Math.round(D / 260)); let s0 = 0; const s = [0]; for (let i = 1; i < p.length; i++) s.push(s0 += Math.hypot(p[i][0] - p[i - 1][0], p[i][1] - p[i - 1][1]));
      const na = d => { let i = 1; while (i < p.length - 1 && s[i] < d) i++; const f = (d - s[i - 1]) / Math.max(.01, s[i] - s[i - 1]); return [p[i - 1][0] + (p[i][0] - p[i - 1][0]) * f, p[i - 1][1] + (p[i][1] - p[i - 1][1]) * f]; };
      for (let q = 0; q < k; q++) {
        const a = D * q / k, b = D * (q + 1) / k; let nej = null; for (let d = a + 6; d <= b - 6 || !nej; d += 9) { const m = Math.min(D, Math.max(0, d)), A = na(Math.max(0, m - w / 2)), B = na(Math.min(D, m + w / 2)), l = Math.hypot(B[0] - A[0], B[1] - A[1]), o = l / Math.min(w, D) - Math.abs(m - (a + b) / 2) / D * .12; if (!nej || o > nej[0]) nej = [o, (A[0] + B[0]) / 2, (A[1] + B[1]) / 2, Math.atan2(B[1] - A[1], B[0] - A[0])]; if (d > b) break; }
        if (nej && !uz.some(a => Math.hypot(a[0] - nej[1], a[1] - nej[2]) < 70)) { uz.push([nej[1], nej[2]]); P.text(n, nej[1], V.at(nej[1], nej[2]) + .15, nej[2], { vrstva: 'ulna', vel, uhel: nej[3], rezim: LEZI, max: 19, ro: .06, dal: vse > 700 ? 2.4 : 1.2 }); dano++; }
      }
    }
  }
}
const delka = p => { let s = 0; for (let i = 1; i < p.length; i++) s += Math.hypot(p[i][0] - p[i - 1][0], p[i][1] - p[i - 1][1]); return s; };

/** Čísla domů: na střeše číslo popisné, u vchodu orientační; počet podlaží v závorce jako v technické mapě. */
export function domy(P, R, V, vchody) {
  for (const o of R.obj) {
    const [x, z, pl, typ] = o, d = o[o.length - 1], n = R.domy[d], y = n ? n[4] + .4 : V.at(x, z) + 4, dum = d < 0 ? 65535 : d, c = o[17].replace(/\s+/g, ''); if (!c) continue;
    const vel = Math.max(1.7, Math.min(5.2, Math.sqrt(pl) * .26 / Math.max(1, c.length * .27))); P.text(typ === 2 ? 'ev. ' + c : c, x, y, z, { vrstva: 'cpco', vel, rezim: KE_MNE, max: 16, dal: .8, dum }); if (o[8]) P.text('(' + o[8] + ')', x, y, z, { vrstva: 'cpco', vel: vel * .62, rezim: KE_MNE, max: 11, dal: .4, dy: -2.3, jist: 1, dum });
  }
  for (const v of vchody) if (v[6]) { const n = [Math.sin(v[3]), Math.cos(v[3])], x = v[0] + n[0] * 2.4, z = v[1] + n[1] * 2.4; P.text(v[6], x, V.at(x, z) + .1, z, { vrstva: 'cpco', vel: 1.9, rezim: KE_MNE, max: 14, dal: .28 }); }
}

export function zastavky(P, S, bus, V) {
  const vid = []; for (const [n, x, y, z] of S) { if (vid.some(a => a[0] === n && Math.hypot(a[1] - x, a[2] - z) < 160)) continue; const d = S.filter(a => a[0] === n), mx = d.reduce((s, a) => s + a[1], 0) / d.length, mz = d.reduce((s, a) => s + a[3], 0) / d.length; vid.push([n, x, z]); P.text(n, mx, Math.max(y, V.at(mx, mz)) + 7, mz, { vrstva: 'zast', vel: 15, rezim: STALY, dal: 5, daleko: true }); P.text('tramvaj', mx, Math.max(y, V.at(mx, mz)) + 7, mz, { vrstva: 'zast', vel: 10, rezim: STALY, dal: 2.6, dy: -1.75, jist: 1, daleko: true }); }
  for (const [x, z, n] of bus) { if (vid.some(a => a[0] === n && Math.hypot(a[1] - x, a[2] - z) < 190)) continue; vid.push([n, x, z]); P.text(n, x, V.at(x, z) + 4, z, { vrstva: 'zast', vel: 12, rezim: STALY, dal: 1.5, daleko: true }); P.text('autobus', x, V.at(x, z) + 4, z, { vrstva: 'zast', vel: 9, rezim: STALY, dal: 1.1, dy: -1.8, jist: 1, daleko: true }); }
}
export { cislo };
