import { open, shot } from './h.mjs';
const o = await open({ w: 1280, h: 720, q: process.argv[2] || 'stredni' }); const S = [
 ['a', { pos: [-160, 75, 130], look: [60, 5, -150], time: [2026, 5, 18, 17.5], w: 'polojasno', n: 5 }],
 ['b', { pos: [70, 24, -196], look: [-40, 16, -150], time: [2026, 5, 18, 16.5], n: 5 }],
 ['c', { pos: [-330, 21.5, 60], look: [-250, 24, -20], time: [2026, 5, 18, 10.5], w: 'jasno', n: 4 }]];
for (const [n, s] of S) { try { await shot(o.pg, `/tmp/s_${n}.jpg`, s); } catch (e) { console.log(n, String(e).slice(0, 500)); } } console.log(JSON.stringify(await o.pg.evaluate(() => ({ stat: __B.veg?.stat, near: __B.world.near.size, exp: __B.env.exp, tex: __B.r.info.memory })))); console.log([...new Set(o.errs)].slice(0, 6).join('\n').slice(0, 4000)); await o.close();
