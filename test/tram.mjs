// Tramvaje zblízka vedle předloh: node test/tram.mjs [kvalita] [15t|t3|oba] → /tmp/tram_*.jpg
import { open, shot } from './h.mjs';
const q = process.argv[2] || 'vysoka', co = process.argv[3] || 'oba', o = await open({ w: +(process.env.W || 1280), h: +(process.env.H || 720), q });
const POHLEDY = { celo: [6.2, 1.7, -4.4, 3.0, 1.7, 0], bok: [-7, 1.7, -13, -8, 1.8, 0], dvere: [1.5, 1.7, 7.5, -4, 1.7, 0], strecha: [2, 7.5, -9, -8, 3, 0] };   // [dopředu, výška, do strany] oka a cíle od čela vozu; + je vpravo
for (const old of co === 'oba' ? [0, 1] : [co === 't3' ? 1 : 0]) for (const [jm, [f, h, b, lf, lh, lb]] of Object.entries(POHLEDY)) {
  if (process.env.JEN && !process.env.JEN.split(',').includes(jm)) continue;
  const p = await o.pg.evaluate(async ([old, f, h, b, lf, lh, lb]) => {
    const B = __B; if (!B.trams.list.length) { B.env.setLocal(2026, 5, 18, 13); B.env.set('polojasno', true); B.env.jump = true; B.cam.position.set(-200, 40, -80); for (let i = 0; i < 3; i++) B.frame(.033, .033); } const naj = () => B.trams.list.filter((v, i, A) => !!v.old === !!old && v.s > 40 && !v.loop && v.pos && !A.some(u => u !== v && u.pos && Math.hypot(u.pos.x - v.pos.x, u.pos.z - v.pos.z) < 34)).map(v => ({ v, a: B.trams.at(v.k, v.s), c: B.trams.at(v.k, v.s - 8) })).filter(q => q.a && q.c && q.a.t !== 'T' && q.a.x > -1500 && q.a.x < 1100).sort((x, y) => (y.v.dwell ? 1 : 0) - (x.v.dwell ? 1 : 0))[0];
    const n = naj(); if (!n) return null; const { a, c } = n, d = Math.hypot(a.x - c.x, a.z - c.z), t = [(a.x - c.x) / d, (a.z - c.z) / d], r = [-t[1], t[0]], bod = (u, y, w) => [a.x + t[0] * u + r[0] * w, a.y + y, a.z + t[1] * u + r[1] * w];
    return { pos: bod(f, h, b), look: bod(lf, lh, lb), kde: [a.x | 0, a.z | 0, n.v.trip.l] };
  }, [old, f, h, b, lf, lh, lb]);
  if (!p) { console.log(old ? 't3' : '15t', 'žádná v oblasti'); break; }
  await shot(o.pg, `/tmp/tram_${old ? 't3' : '15t'}_${jm}.jpg`, { pos: p.pos, look: p.look, n: 2, stoj: 1 }); console.log(jm, p.kde);
}
console.log([...new Set(o.errs)].slice(0, 4).join('\n').slice(0, 1500)); await o.close();
