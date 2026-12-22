import { open, shot } from './h.mjs';
const o = await open({ w: 1280, h: 720 }); try { await shot(o.pg, '/tmp/s1.jpg', { pos: [-160, 75, 130], look: [60, 5, -150], time: [2026, 5, 18, 17.5], w: 'polojasno', n: 2 }); } catch (e) { console.log(String(e).slice(0, 600)); } console.log([...new Set(o.errs)].slice(0, 8).join('\n').slice(0, 5000)); await o.close();
