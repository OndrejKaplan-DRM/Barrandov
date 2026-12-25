// Projde celou síť cest jako chodec: po 10 cm v ose a 45 cm po stranách, i po mostech a lávkách. Výšvih přes půl metru ho zastaví, díra v síti povrchu shodí.
// Rozhoduje osa; kde přes zeď sahá jen kraj cesty, vrátí se chodec k ose sám (walkers.js) a místo se jen vypíše.
// node hroty.mjs [nejvýš kolik smí být míst]
import { open } from './h.mjs'; import fs from 'fs';
const MEZ = +(process.argv[2] || 40), o = await open({ w: 320, h: 200, q: 'usporna', jen: 'svet' });
const r = await o.pg.evaluate(async () => {
  const B = __B, W = B.world, P = W.pov, A = await import('./js/assets.js'), S = await A.json('site.json'), kl = (x, z) => Math.floor(x / 128) + ',' + Math.floor(z / 128), E = S.pe.filter(e => e[2] !== 1 && e[2] !== 2);
  const K = new Set(); for (const e of E) for (const [x, n] of e[3]) for (const a of [-1, 1]) for (const b of [-1, 1]) K.add(kl(x + a, -n + b));
  for (const k of K) { const c = P.cells.get(k); if (!c) continue; const kb = (c.i >> 1) + ',' + (c.j >> 1); if (!c.b) { P.bl.set(kb, undefined); await P.blok(kb); } if (c.b && !c.tin) await P.jemna(c); }
  const N = [], K2 = [], D = []; let km = 0;
  for (const e of E) { const c = e[3], zc = i => [c[i][0], -c[i][1]]; for (const st of [-.45, 0, .45]) for (const sm of [1, -1]) {
    const I = c.map((_, i) => sm > 0 ? i : c.length - 1 - i); let pr = e[5] ? e[5][I[0]] + .1 : null;
    for (let q = 0; q + 1 < I.length; q++) { const [x0, z0] = zc(I[q]), [x1, z1] = zc(I[q + 1]), L = Math.hypot(x1 - x0, z1 - z0); if (L < .05) continue; const ux = (x1 - x0) / L, uz = (z1 - z0) / L; if (sm > 0 && !st) km += L / 1000;
      for (let t = 0; t < L; t += .1) { const a = x0 + ux * t - uz * st, b = z0 + uz * t + ux * st, g = P.presne(a, b); if (g === null) { if (P.cells.get(kl(a, b))?.tin) D.push([a, b]); pr = null; continue; } const y = W.hAt(a, b, pr ?? undefined); if (pr !== null && y - pr > .5) (st ? K2 : N).push([+a.toFixed(1), +b.toFixed(1), +(y - pr).toFixed(2)]); pr = y; } } } }
  const sluc = L => { const O = []; for (const q of L) if (!O.some(p => Math.hypot(p[0] - q[0], p[1] - q[1]) < 2.5)) O.push(q); return O; };
  return { km, bunek: K.size, hroty: sluc(N), kraje: sluc(K2), diry: sluc(D).map(q => q.map(v => +v.toFixed(1))) };
});
fs.writeFileSync('/tmp/hroty.json', JSON.stringify(r)); const uz = r.hroty.filter(q => Math.abs(q[0]) < 1250 && q[1] > -750 && q[1] < 900);
console.log('cest', r.km.toFixed(0) + ' km', 'buněk', r.bunek, 'míst, kde chodec v ose narazí', r.hroty.length, 'z toho na sídlišti', uz.length, 'na kraji cesty', r.kraje.length, 'děr', r.diry.length); console.log(r.hroty.slice(0, 60).map(q => q.slice(0, 3).join(' ')).join(' | ')); console.log('díry', r.diry.slice(0, 20).map(q => q.join(' ')).join(' | '));
const ok = r.hroty.length <= MEZ && r.diry.length <= 12; console.log(ok ? '✓' : '✗', 'chodec projde síť cest'); if (o.errs.length) console.log(o.errs.slice(0, 2)); await o.close(); process.exit(ok ? 0 : 1);
