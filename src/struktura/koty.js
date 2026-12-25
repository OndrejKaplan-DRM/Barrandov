// Technická mapa: kóty domů a ulic, výškové kóty, schody, mosty, značené trasy, místa a křížky souřadnicové sítě
import { Sberac } from './cary.js';
import { KE_MNE, LEZI, STALY } from './popisky.js';
const cz = (v, d = 1) => v.toFixed(d).replace('.', ','), tis = v => String(v).replace(/\B(?=(\d{3})+$)/g, '\u00a0');

export function koty(St, K, znacka) {
  const { V, vr, pop: P, R, sc, MC, ME } = St, G = new Sberac(), D = new Sberac(), D2 = new Sberac(), id = k => vr.id.get(k), ld = id('kdom'), lu = id('kuli');
  const zem = (S, x0, z0, x1, z1, l, j, d = .06) => { const L = Math.hypot(x1 - x0, z1 - z0), m = Math.max(1, Math.ceil(L / 6)); let a = x0, c = z0, y = V.at(a, c) + d; for (let i = 1; i <= m; i++) { const e = x0 + (x1 - x0) * i / m, f = z0 + (z1 - z0) * i / m, w = V.at(e, f) + d; S.usecka(a, y, c, e, w, f, l, j, (i - 1) * L / m * 10); a = e; c = f; y = w; } };
  // kóta: čára, dvě vynášecí a šikmé značky na koncích
  const kota = (mx, mz, ux, uz, nx, nz, del, od, l, text, vel) => {
    const x = mx + nx * (od + 2.2), z = mz + nz * (od + 2.2), h = del / 2; zem(G, x - ux * (h + .5), z - uz * (h + .5), x + ux * (h + .5), z + uz * (h + .5), l, 1); for (const s of [-h, h]) { zem(G, mx + ux * s + nx * (od + .5), mz + uz * s + nz * (od + .5), x + ux * s + nx * .7, z + uz * s + nz * .7, l, 1); zem(G, x + ux * (s - .45) - nx * .45, z + uz * (s - .45) - nz * .45, x + ux * (s + .45) + nx * .45, z + uz * (s + .45) + nz * .45, l, 0); }
    const tx = x + nx * (vel * .62), tz = z + nz * (vel * .62); P.text(text, tx, V.at(tx, tz) + .1, tz, { vrstva: vr.sez[l].k, vel, uhel: Math.atan2(uz, ux), rezim: LEZI, jist: 1, max: 14, dal: .2 });
  };
  for (const [n, x, z, a, L, H, su, sv] of K.domy) {
    const c = Math.cos(a), s = Math.sin(a), d = R.domy[n], vel = L > 18 ? 1.55 : 1.05; if (su) kota(x, z, c, s, -s * su, c * su, L, H / 2, ld, cz(L), vel); if (sv) kota(x, z, -s, c, -c * sv, -s * sv, H, L / 2, ld, cz(H), vel);
    const px = x + c * (L / 2 + 1.3) - s * (su || 1) * (H / 2), pz = z + s * (L / 2 + 1.3) + c * (su || 1) * (H / 2), y0 = V.at(px, pz), y1 = d[4]; if (y1 - y0 > 2.2) { D.usecka(px, y0, pz, px, y1, pz, ld, 1, 0); for (const y of [y0 + .03, y1]) { D.usecka(px - c * 1.2, y, pz - s * 1.2, px + c * .5, y, pz + s * .5, ld, 1, 0); } P.text(cz(y1 - y0), px + c * .9, (y0 + y1) / 2, pz + s * .9, { vrstva: 'kdom', vel, rezim: KE_MNE, jist: 1, max: 14, dal: .2 }); }
  }
  for (const [x, z, a, w] of K.ulice) { const c = Math.cos(a), s = Math.sin(a), h = w / 2; zem(G, x - c * h, z - s * h, x + c * h, z + s * h, lu, 1); for (const q of [-1, 1]) for (const t of [-1, 1]) zem(G, x + c * h * q, z + s * h * q, x + c * (h - .8) * q - s * .28 * t, z + s * (h - .8) * q + c * .28 * t, lu, 1); P.text(cz(w, 2), x - s * .9, V.at(x, z) + .1, z + c * .9, { vrstva: 'kuli', vel: 1.35, uhel: a, rezim: LEZI, jist: 1, max: 13, dal: .19 }); }
  const lv = id('vkot'); for (const [x, z, h] of K.vys) { zem(G, x - 1.1, z, x + 1.1, z, lv, 1); zem(G, x, z - 1.1, x, z + 1.1, lv, 1); P.text(cz(h, 2), x, V.at(x, z) + .1, z, { vrstva: 'vkot', vel: 2.5, rezim: KE_MNE, jist: 1, max: 12, dal: .7, zar: -.18 }); }
  for (const [x, z, a, n, v, s, w, y] of K.schody) P.text(`${n}×${v}/${s}`, x, Math.max(y, V.at(x, z)) + .35, z, { vrstva: 'scho', vel: Math.min(.95, w * .3), uhel: a, rezim: KE_MNE, jist: 1, max: 12, dal: .13 });
  for (const [x, z, d, s] of K.mosty) P.text(`most ${cz(d)} × ${cz(s)} m`, x, V.at(x, z) + 5.5, z, { vrstva: 'most', vel: 1.7, rezim: KE_MNE, jist: 1, max: 12, dal: .24 });
  // značené trasy: čára po cestě a značka po 170 m
  const lt = id('tzna'), lc = id('cykl'); let km = 0; for (const [t, pis, , C] of K.trasy) for (const p of C) { let e = 60, L = 0; for (let i = 1; i < p.length; i++) { const [a, b] = p[i - 1], [c, d] = p[i], q = Math.hypot(c - a, d - b); if (!q) continue; zem(G, a, b, c, d, t ? lc : lt, 0, .1); for (; e < L + q; e += t ? 420 : 170) { const f = (e - L) / q, x = a + (c - a) * f, z = b + (d - b) * f; if (!pis) continue; if (!t) { znacka(x, V.at(x, z) + .4, z, 460, pis === 'NS' ? 12 : 11, lt); P.text(pis, x, V.at(x, z) + .4, z, { vrstva: 'tzna', vel: 11, rezim: STALY, dal: 1.5, zar: -.85 }); } else P.text(pis, x, V.at(x, z) + .3, z, { vrstva: 'cykl', vel: 10, rezim: STALY, dal: 1.3 }); } L += q; } if (!t) km += L; }
  for (const [t, x, z, n] of K.mista) { const y = V.at(x, z) + 2.2, dul = /skola|urad|zdrav|kostel|namesti|muzeum|knih/.test(t); znacka(x, y, z, 190, 6, id('mist')); P.text(n, x, y, z, { vrstva: 'mist', vel: dul ? 12 : 10.5, rezim: STALY, dal: dul ? 1.4 : .5, zar: -.06 }); }
  // vchody: rám dveří na stěně
  const ld2 = id('dvch'); for (const [x, z, y, u, , , , , dum, , , si] of St.vch.v) { const h = Math.min(1.4, (si || 1.2) / 2), c = Math.cos(u), s = -Math.sin(u), a = x + Math.sin(u) * .06, b = z + Math.cos(u) * .06, L = (x0, y0, x1, y1) => D2.usecka(a + c * x0, y + y0, b + s * x0, a + c * x1, y + y1, b + s * x1, ld2, 0, 65535); L(-h, 0, -h, 2.15); L(h, 0, h, 2.15); L(-h, 2.15, h, 2.15); L(-h, 0, h, 0); L(h * .5, 0, h * .5, 2.15); }
  const lj = id('jtsk'), a = K.jtsk.uhel, c = Math.cos(a), s = Math.sin(a); for (const [x, z, y, X] of K.jtsk.body) { const pet = y % 500 === 0 && X % 500 === 0, h = pet ? 9 : 5; zem(G, x - c * h, z - s * h, x + c * h, z + s * h, lj, 0); zem(G, x + s * h, z - c * h, x - s * h, z + c * h, lj, 0); if (pet) { P.text(`Y ${tis(y)}`, x + 3, V.at(x, z) + .3, z - 4, { vrstva: 'jtsk', vel: 5, rezim: LEZI, uhel: a, max: 11, dal: 2.4, zar: 0 }); P.text(`X ${tis(X)}`, x + 3, V.at(x, z) + .3, z - 4, { vrstva: 'jtsk', vel: 5, rezim: LEZI, uhel: a, max: 11, dal: 2.4, zar: 0, dy: 2.4 }); } }
  St.trasKm = km / 1000; return [...G.hotovo(sc, MC, 9, 4), ...D.hotovo(sc, ME, .34, 6), ...D2.hotovo(sc, ME, .62, 6)];
}
