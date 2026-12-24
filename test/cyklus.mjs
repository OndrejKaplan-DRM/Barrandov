// Test cyklu: opakovaná cesta po celé mapě a střídání režimů, počasí a dne nesmí nechávat v paměti ani na grafice nic navíc.
// node cyklus.mjs [cyklů] [kvalita]     → nárůst v % proti stavu po zahřátí (std attest D2)
import { open } from './h.mjs';
const N = +(process.argv[2] || 4), q = process.argv[3] || 'usporna', MISTA = [[-263, 61], [560, -420], [-1500, 600], [1100, 700], [-600, 300], [900, 350], [-1900, -900]], REZ = ['pesky', 'let', 'tram', 'film'], POC = ['jasno', 'dest', 'snih', 'mlha'];
const o = await open({ w: 320, h: 180, page: 'index.html', q, init: () => { window.requestAnimationFrame = f => { window.__dal = f; return 1; }; }, cekej: () => window.__B?.ready && window.__dal });
const cdp = await o.pg.context().newCDPSession(o.pg);
const cyklus = c => o.pg.evaluate(async ([M, R, W, c]) => {
  const B = window.__B, U = B.ui, ceka = t => new Promise(r => setTimeout(r, t)); let t = window.__t ||= performance.now(); const krok = n => { for (let i = 0; i < n; i++) { t = window.__t += 33; const f = window.__dal; window.__dal = null; f && f(t); } };
  for (const [i, [x, z]] of M.entries()) {
    U.mode(R[(i + c) % R.length]); krok(2); U.mode('let'); B.env.set(W[(i + c) % W.length], true); B.env.setLocal(2026, 11, 23, (i * 5 + c * 3) % 24); B.env.jump = true;
    B.kam.p.set(x, B.world.hAt(x, z) + 14, z); for (let k = 0; k < 4; k++) { B.kam.yaw = k * Math.PI / 2; krok(2); for (let j = 0; j < 200 && B.world.loading > 0; j++) { await ceka(40); krok(1); } }
  }
}, [MISTA, REZ, POC, c]);
const stav = async () => { await cdp.send('HeapProfiler.collectGarbage'); const h = await cdp.send('Runtime.getHeapUsage'), i = await o.pg.evaluate(() => { const m = window.__B.r.info; return { geometrie: m.memory.geometries, textury: m.memory.textures, programy: m.programs.length, uzly: document.getElementsByTagName('*').length }; }); return { ...i, halda: +(h.usedSize / 1048576).toFixed(1) }; };
let t0 = Date.now(); for (let c = 0; c < 4; c++) await cyklus(c); /* každé místo ve všech režimech a počasích */ const a = await stav(); console.log('po zahřátí', JSON.stringify(a), ((Date.now() - t0) / 1000).toFixed(0) + ' s');
let b; for (let c = 0; c < N; c++) { await cyklus(c + 4); b = await stav(); console.log('cyklus', c + 1, JSON.stringify(b)); }
const r = Object.fromEntries(Object.keys(a).map(k => [k, +((b[k] / a[k] - 1) * 100).toFixed(1)])), mx = Math.max(...Object.values(r)), er = [...new Set(o.errs)];
console.log('nárůst %', JSON.stringify(r)); console.log(mx <= 10 ? '✓' : '✗ CHYBA', 'největší nárůst', mx, '%'); console.log(er.length ? '✗ CHYBA ' + er.slice(0, 3).join('\n').slice(0, 600) : '✓ bez chyb v konzoli');
await o.close(); process.exit(mx <= 10 && !er.length ? 0 : 1);
