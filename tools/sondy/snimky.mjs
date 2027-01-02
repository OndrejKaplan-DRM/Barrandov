// Snímky z libovolných míst: node tools/sondy/snimky.mjs kvalita předpona '[{pos,look,fov,time,w,abs}]' → /tmp/<předpona>_<i>.jpg; pos a look jsou [x, výška nad zemí, z], s abs výška scény
import { open, shot } from '../../test/h.mjs';
const [, , q, pre, J] = process.argv, L = JSON.parse(J); const o = await open({ w: +(process.env.W || 960), h: +(process.env.H || 600), q });
if (process.env.BEZ) await o.pg.evaluate(() => { __B.veg.cells.clear(); __B.veg.kc.clear(); });
let i = 0; for (const s of L) { if (!s.abs) { const r = await o.pg.evaluate(([a, b]) => [__B.world.hAt(a[0], a[2]), __B.world.hAt(b[0], b[2])], [s.pos, s.look]); s.pos[1] += r[0]; s.look[1] += r[1]; } s.time ??= [2026, 5, 17, 13.5]; s.w ??= 'jasno'; s.eval ??= 'for(let i=0;i<3000;i++)__B.skaly?.update(__B.cam.position);for(let i=0;i<450;i++)__B.sut?.update(__B.cam.position)'; await shot(o.pg, `/tmp/${pre}_${i++}.jpg`, s); }
if (o.errs.length) console.log('CHYBY', o.errs.slice(0, 5)); await o.close();
