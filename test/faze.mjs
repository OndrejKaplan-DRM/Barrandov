// Snímky pevných míst pro měřidlo fází (tools/sondy/faze.py): node test/faze.mjs kvalita '[{k,pos,smer|cil,fov,time,w}]' → /tmp/faze_<k>.jpg a poslední řádek JSON
import { open } from './h.mjs'; import fs from 'fs';
const q = process.argv[2], L = JSON.parse(process.argv[3]), o = await open({ w: 1024, h: 768, q, page: 'index.html', init: q => { window.requestAnimationFrame = f => { window.__dal = f; return 1; }; try { localStorage.setItem('barrandov.v1', JSON.stringify({ kval: q, dyn: false })); } catch { /* bez úložiště */ } }, iarg: q, cekej: () => window.__B?.ui && window.__dal }), M = [];
for (const s of L) {
  const r = await o.pg.evaluate(async s => {
    const B = __B, K = B.kam, W = B.world, h = (x, z) => W.hAt(x, z); B.env.setLocal(...s.time); B.env.set(s.w, true); B.env.jump = true; K.set('let');
    // přichycení k ose: trať (kabina tramvaje), jízdní pruh (palubní kamera), chodník; směr se vezme z osy, když se liší o méně než 35°
    if (s.osa) {
      const [x, , z] = s.pos, L = Math.hypot(s.smer[0], s.smer[2]), ux = s.smer[0] / L, uz = s.smer[2] / L; let n = null; const dej = (X, Z, dx, dz, mez, Y) => { const l = Math.hypot(dx, dz) || 1, c = (dx * ux + dz * uz) / l, d = Math.hypot(X - x, Z - z) + (1 - Math.abs(c)) * 12; if (d < mez && (!n || d < n.d)) n = { d, X, Z, Y, dx: dx / l * Math.sign(c), dz: dz / l * Math.sign(c), c: Math.abs(c) }; };
      if (s.osa === 'trat') for (const k of ['A', 'B']) { const P = B.trams.P[k]; for (let q = 1; q < P.L - 1; q += .5) { const a = B.trams.at(k, q), b = B.trams.at(k, q + .5); if (a && b) dej(a.x, a.z, b.x - a.x, b.z - a.z, 14, a.y); } }
      if (s.osa === 'auto') for (const l of B.traffic.lanes) if (l) for (let i = 0; i < l.n - 1; i++) { const dx = l.X[i + 1] - l.X[i], dz = l.Z[i + 1] - l.Z[i], t = Math.max(0, Math.min(1, ((x - l.X[i]) * dx + (z - l.Z[i]) * dz) / (dx * dx + dz * dz || 1))); if (dx * ux + dz * uz > 0) dej(l.X[i] + dx * t, l.Z[i] + dz * t, dx, dz, 12); }
      if (s.osa === 'pesi') for (const e of B.walkers.E) if (e.ty !== 3 && Math.hypot(e.mx - x, e.mz - z) < 30 + e.L) for (let q = 0; q < e.L; q += .5) { const p = B.walkers.at(e, q); dej(p[0], p[1], p[2], p[3], 9); }
      if (n) { s.pos[0] = n.X; s.pos[2] = n.Z; s.y = n.Y; if (n.c > .82 && s.osa !== 'pesi') { s.smer[0] = n.dx; s.smer[2] = n.dz; } s.posun = +Math.hypot(n.X - x, n.Z - z).toFixed(1); }
    }
    const p = [s.pos[0], (s.y ?? h(s.pos[0], s.pos[2])) + s.pos[1], s.pos[2]], d = s.smer ?? [s.cil[0] - p[0], h(s.cil[0], s.cil[2]) + s.cil[1] - p[1], s.cil[2] - p[2]], yaw = Math.atan2(-d[2], d[0]), pitch = Math.atan2(d[1], Math.hypot(d[0], d[2]));
    const dej = () => { K.p.set(...p); K.yaw = yaw; K.pitch = pitch; if (B.cam.fov !== s.fov) { B.cam.fov = s.fov; B.cam.updateProjectionMatrix(); } };
    const r0 = B.r.render; B.r.render = () => {}; for (let i = 0; i < 30; i++) { dej(); B.step(.1); } for (let i = 0; i < 14; i++) { dej(); B.step(.02); await new Promise(r => setTimeout(r, 120)); } const t = performance.now(); for (let i = 0; i < 12; i++) { dej(); B.step(.016); } const cpu = (performance.now() - t) / 12; B.r.render = r0;
    const I = B.r.info; I.autoReset = false; for (let i = 0; i < 2; i++) { dej(); I.reset(); B.step(.001); } const u = B.r.domElement.toDataURL('image/jpeg', .9), v = { k: s.k, posun: s.posun, volani: I.render.calls, troj: I.render.triangles, cpu: +cpu.toFixed(1), geometrie: I.memory.geometries, textury: I.memory.textures }; I.autoReset = true; return { v, u };
  }, s); fs.writeFileSync(`/tmp/faze_${s.k}.jpg`, Buffer.from(r.u.split(',')[1], 'base64')); M.push(r.v);
}
const chyby = o.errs.length; if (chyby) console.log(o.errs.slice(0, 5).join('\n')); await o.close(); console.log(JSON.stringify({ kvalita: q, chyby, cpu: Math.max(...M.map(m => m.cpu)), mista: M }));
