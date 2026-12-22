// volné pohledy: node v.mjs [kvalita] jméno[,jméno]  – výšky očí se počítají z terénu
import { open, shot } from './h.mjs'; import fs from 'fs';
const q = process.argv[2] || 'stredni', want = (process.argv[3] || 'a,b,c,d').split(','); const extra = process.argv[4] ? JSON.parse(fs.readFileSync(process.argv[4])) : {};
const o = await open({ w: +(process.env.W || 1280), h: +(process.env.H || 720), q }); if (process.env.BEZ) await o.pg.evaluate(() => { __B.veg.cells.clear(); __B.veg.kc.clear(); }); // BEZ=1: bez stromů a keřů, na kontrolu staveb
const E = (x, z, h) => o.pg.evaluate(([x, z, h]) => __B.world.hAt(x, z) + h, [x, z, h]);
const S = { a: { pos: [-160, 75, 130], look: [60, 5, -150], time: [2026, 5, 18, 17.5], w: 'polojasno', n: 5 }, b: { eye: [70, -196, 1.7], look: [-40, 1.5, -150], time: [2026, 5, 18, 16.5], n: 4 }, c: { eye: [-330, 60, 1.7], look: [-250, 2, -20], time: [2026, 5, 18, 10.5], w: 'jasno', n: 4 }, d: { eye: [-60, 40, 1.7], look: [60, 6, 10], time: [2026, 5, 18, 15.5], n: 4 }, ...extra };
for (const n of want) { const s = { ...S[n] }; if (s.eye) { const [x, z, h] = s.eye; s.pos = [x, await E(x, z, h), z]; s.look = [s.look[0], await E(s.look[0], s.look[2], s.look[1]), s.look[2]]; } try { await shot(o.pg, `/tmp/v_${n}.jpg`, s); } catch (e) { console.log(n, String(e).slice(0, 700)); } }
console.log([...new Set(o.errs)].slice(0, 6).join('\n').slice(0, 5000)); await o.close();
