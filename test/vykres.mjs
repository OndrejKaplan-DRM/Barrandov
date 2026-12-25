// Snímky technické mapy bez uživatelského rozhraní: W=1280 H=800 node test/vykres.mjs pohledy.json jm1,jm2 → /tmp/k_*.jpg
// pohled: { x, z, roz, az, sk, m: persp|axo|pudorys, rtg, pod, vrstvy: { klíč: 0|1 } }, úhly ve stupních
import fs from 'fs'; import { open } from './h.mjs';
const [soubor, jmena] = process.argv.slice(2), P = JSON.parse(fs.readFileSync(soubor, 'utf8')), J = jmena ? jmena.split(',') : Object.keys(P), t0 = Date.now(), W = +process.env.W || 1280, H = +process.env.H || 800;
const { pg, errs, close } = await open({ w: W, h: H, page: 'index.html#struktura', holy: true, cekej: () => window.__S?.ready || document.querySelector('#vykres .stav')?.textContent.startsWith('Technickou') });
const ch = await pg.evaluate(() => !window.__S?.ready && document.querySelector('#vykres .stav').textContent); if (ch) { console.log(ch); await close(); process.exit(1); } console.log('načteno', ((Date.now() - t0) / 1000).toFixed(1), 's');
for (const j of J) {
  const t = Date.now(), d = await pg.evaluate(p => { const S = window.__S, K = S.kam; if (p.m) K.pohled(p.m, true); const R = Math.PI / 180; Object.assign(K.c, { x: p.x, z: p.z, roz: p.roz }); if (p.az !== undefined) K.c.az = p.az * R; if (p.sk !== undefined) K.c.sk = p.sk * R; K.skoc(); K.poloz(); S.U.uRtg.value = p.rtg || 0; S.U.uPod.value = p.pod || 0; S.U.uVyb.value = p.vyb ?? -1; for (const [k, v] of Object.entries(p.vrstvy || {})) S.vr.ukaz(k, !!v); S.pripravSnimek?.(p); S.kresli(); const i = { calls: S.info.volani, triangles: S.info.troj }; return { u: S.el.toDataURL('image/jpeg', .92), c: i.calls, t: i.triangles }; }, P[j]);
  fs.writeFileSync(`/tmp/k_${j}.jpg`, Buffer.from(d.u.split(',')[1], 'base64')); console.log(j, ((Date.now() - t) / 1000).toFixed(1) + ' s', 'volání', d.c, '△', d.t);
}
console.log('chyby', errs.length, errs.slice(0, 6).join('\n').slice(0, 1500)); await close();
