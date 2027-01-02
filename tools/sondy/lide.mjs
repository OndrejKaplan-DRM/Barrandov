// Nejbližší chodec u daného místa zblízka (stojí nohama na zemi?): node tools/sondy/lide.mjs kvalita '[{x,z,time,w,svah}]' → /tmp/sk_<i>.jpg
import { open } from '../../test/h.mjs'; import fs from 'fs';
const o = await open({ w: 960, h: 600, q: process.argv[2] || 'vysoka' }), M = JSON.parse(process.argv[3]); let i = 0;
for (const m of M) {
  const r = await o.pg.evaluate(async m => { const B = __B, K = B.kam, W = B.world, h = (x, z) => W.hAt(x, z); B.env.setLocal(...m.time); B.env.set(m.w, true); B.env.jump = true; if (K) { K.set('let'); K.p.set(m.x, h(m.x, m.z) + 2, m.z); } B.cam.position.set(m.x, h(m.x, m.z) + 2, m.z); const r0 = B.r.render; B.r.render = () => {};
    for (let i = 0; i < 400; i++) { B.cam.position.set(m.x, h(m.x, m.z) + 2, m.z); B.simulate(.1); } B.r.render = r0; let n = null; const sk = (x, z) => Math.hypot(h(x + .5, z) - h(x - .5, z), h(x, z + .5) - h(x, z - .5));
    for (const w of B.walkers.A) { const p = w.p ?? w; if (p?.x === undefined || w.koc) continue; const d = Math.hypot(p.x - m.x, p.z - m.z), s = sk(p.x, p.z); if (Math.abs(h(p.x, p.z) - p.y) > .15 || d > 60) continue; const q = (m.svah ? Math.min(s, .35) * 100 : 0) - d * .1; if (!n || q > n.q) n = { q, x: p.x, y: p.y, z: p.z, s, a: w.a, d }; }
    if (!n) return { zadny: B.walkers.A.length, kl: Object.keys(B.walkers.A[0] || {}) }; return n; }, m);
  console.log(JSON.stringify(r)); if (r.x === undefined) continue;
  const g = await o.pg.evaluate(async ([m, n]) => { const B = __B, W = B.world, c = B.cam, a = m.uhel ?? .8, d = m.dal ?? 3.4; const x = n.x + Math.cos(a) * d, z = n.z + Math.sin(a) * d; c.position.set(x, Math.max(W.hAt(x, z) + .9, n.y + .7), z); c.lookAt(n.x, n.y + .75, n.z); c.fov = m.fov ?? 52; c.updateProjectionMatrix(); c.updateMatrixWorld(); B.scale = 1; B.frame(0, 0); for (let k = 0; k < 14; k++) B.frame(0, 0); return B.r.domElement.toDataURL('image/jpeg', .9); }, [m, r]);
  fs.writeFileSync(`/tmp/sk_${i++}.jpg`, Buffer.from(g.split(',')[1], 'base64'));
}
if (o.errs.length) console.log('CHYBY', o.errs.slice(0, 5)); await o.close();
