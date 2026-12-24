// Každá kvalita se musí načíst a kreslit bez chyb v konzoli, i když se začíná v noci (stínová mapa ještě neexistuje). node test/kvality.mjs [usporna,stredni,vysoka,ultra]
import { open } from './h.mjs';
const Q = (process.argv[2] || 'usporna,stredni,vysoka,ultra').split(','); let zle = 0; const zk = (jm, ok, d = '') => { zle += !ok; console.log(ok ? '✓' : '✗ CHYBA', jm, d); };
const P = [['noc hned po startu', [2026, 10, 12, 18.4], 'zatazeno', 2], ['jasné poledne', [2026, 5, 18, 13], 'jasno', 40], ['polojasno', [2026, 5, 18, 17.6], 'polojasno', 40], ['déšť', [2026, 9, 3, 15], 'dest', 20], ['mlha v noci', [2026, 10, 12, 19], 'mlha', 2], ['sníh', [2026, 0, 12, 12], 'snih', 40]];
for (const q of Q) {
  let o; try { o = await open({ w: 640, h: 360, q }); } catch (e) { zk(q + ': načtení', false, String(e).slice(0, 200)); continue; }
  for (const [jm, cas, w, mez] of P) {
    const n = o.errs.length, r = await o.pg.evaluate(async ([cas, w]) => { const B = __B; B.autosim = false; const x = -156, z = 300; B.cam.position.set(x, B.world.hAt(x, z) + 1.65, z); B.cam.lookAt(-176, B.world.hAt(-176, 266) + 4, 266); B.env.setLocal(...cas); B.env.set(w, true); B.env.jump = true; B.world.update(B.cam); for (let i = 0; i < 200 && B.world.loading > 0; i++) { await new Promise(r => setTimeout(r, 50)); B.world.update(B.cam); } const t = performance.now(); for (let i = 0; i < 2; i++) B.frame(.033, .033); const c = document.createElement('canvas'); c.width = 80; c.height = 45; const g = c.getContext('2d'); g.drawImage(B.r.domElement, 0, 0, 80, 45); const d = g.getImageData(0, 0, 80, 45).data; let s = 0, m = 0; for (let i = 0; i < d.length; i += 4) { const v = (d[i] + d[i + 1] + d[i + 2]) / 3; s += v; m = Math.max(m, v); } return { s: s / (d.length / 4), m, ms: performance.now() - t }; }, [cas, w]);
    zk(`${q}: ${jm}`, r.s > mez && r.m > 90 && o.errs.length === n, `průměrný jas ${r.s.toFixed(1)}, nejvíc ${r.m.toFixed(0)}${o.errs.length > n ? ' | ' + [...new Set(o.errs.slice(n))].slice(0, 2).join(' | ').slice(0, 500) : ''}`);
  }
  await o.close();
}
process.exit(zle ? 1 : 0);
