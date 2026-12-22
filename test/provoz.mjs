// Dráhy vozidel pro sondu auto: nechá provoz běžet a zapíše jízdní pruhy, skutečně použité oblouky křižovatek a vozidla, která uvázla.
// node provoz.mjs [minuty] [výstup]
import fs from 'fs'; import { open } from './h.mjs';
const min = +(process.argv[2] || 20), ven = process.argv[3] || '/home/claude/barrandov/v2/sondy/drahy.json';
const { pg, errs, close } = await open({ w: 320, h: 180, q: 'usporna' });
const d = await pg.evaluate(async min => {
  const B = window.__B, T = B.traffic; B.env.set?.({ time: [2026, 5, 18, 7.6] }); B.q.cars = 220; const r = v => Math.round(v * 100) / 100, stoji = [], b = [0, 0, 0];
  for (let i = 0; i < min * 6; i++) { B.skip(10, .2); for (const c of T.cars) if (c.wait > 120 && !c.zap) { c.zap = 1; T.at(c, 0, b); stoji.push([r(b[0]), r(b[2]), c.bus ? 1 : 0, r(c.wait)]); } if (i % 6 === 0) await new Promise(f => setTimeout(f)); }
  const cr = p => { const o = []; for (let i = 0; i < p.n; i++) o.push([r(p.X[i]), r(p.Z[i]), r(p.Y[i])]); return o; };
  return { pruhy: T.lanes.filter(Boolean).map(l => ({ id: l.id, tr: l.rank, a: l.a, b: l.b, w: l.w ?? 0, b_: cr(l) })), oblouky: [...T.conn].map(([k, c]) => ({ z: Math.floor(k / 65536), do: k % 65536, b_: cr(c) })), stoji, aut: T.cars.length, busu: T.cars.filter(c => c.bus).length };
}, min);
fs.mkdirSync(ven.replace(/[^/]*$/, ''), { recursive: true }); fs.writeFileSync(ven, JSON.stringify(d)); console.log('pruhů', d.pruhy.length, 'oblouků', d.oblouky.length, 'uvázlo', d.stoji.length, 'aut', d.aut, 'autobusů', d.busu, errs.length ? errs.slice(0, 3) : 'bez chyb'); await close();
