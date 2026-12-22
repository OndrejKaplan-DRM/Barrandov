// Projde chodcem uzly: schody nahoru i dolů, podchody a průchody domy (trasy z tools/uzly/trasy.py): node uzly.mjs [schody,podchody,pruchody]
import { open } from './h.mjs'; import fs from 'fs'; import path from 'path';
const co = (process.argv[2] || 'schody,podchody,pruchody').split(','), T = JSON.parse(fs.readFileSync(path.join(import.meta.dirname, 'uzly_trasy.json')));
const o = await open({ w: 320, h: 200, page: 'index.html', q: 'usporna', init: () => { window.requestAnimationFrame = f => { window.__dal = f; return 1; }; try { localStorage.setItem('barrandov.v1', JSON.stringify({ kval: 'usporna', dyn: false })); } catch { /* bez úložiště */ } }, cekej: () => window.__B?.ui && window.__dal });
await o.pg.evaluate(() => {
  const B = window.__B; let t = performance.now(); B.r.render = () => {};
  window.tik = (n = 1) => { for (let i = 0; i < n; i++) { t += 16; window.__dal(t); } };
  window.k = (c, dolu = 1) => dispatchEvent(new KeyboardEvent(dolu ? 'keydown' : 'keyup', { code: c, key: c, bubbles: true }));
  B.env.setLocal(2026, 5, 17, 3.2); B.env.jump = true; tik(3); k('Digit3'); k('Digit3', 0);
  // co chodce drží: blízké překážky a výšky ve směru chůze
  window.proc = () => { const K = B.kam, P = K.p, y = K.nohy, D = B.kolize.D, n = B.kolize.n, o = []; for (let q = 0; q < n; q++) { const x0 = D[q] / 50, z0 = D[n + q] / 50, ux = D[2 * n + q] / 50 - x0, uz = D[3 * n + q] / 50 - z0; if (Math.abs(x0 - P.x) > 30 || Math.abs(z0 - P.z) > 30) continue; const t = Math.max(0, Math.min(1, ((P.x - x0) * ux + (P.z - z0) * uz) / (ux * ux + uz * uz + 1e-9))), d = Math.hypot(P.x - x0 - ux * t, P.z - z0 - uz * t), a = D[4 * n + q] / 50, b = D[5 * n + q] / 50; if (d < .45 && b > y + .42 && a < y + 1.72) o.push(`zeď ${d.toFixed(2)} m ${(a - y).toFixed(1)}..${(b - y).toFixed(1)} [${x0.toFixed(1)},${z0.toFixed(1)} → ${(x0 + ux).toFixed(1)},${(z0 + uz).toFixed(1)}]`); } const g = [.3, .6, 1].map(e => { const x = P.x + Math.cos(K.yaw) * e, z = P.z - Math.sin(K.yaw) * e; return (B.world.hAt(x, z, y) - y).toFixed(2); }); return `překážky [${o.slice(0, 4).join('; ')}] výšky před ním ${g.join(' ')}`; };
  // jde po bodech; vrátí, kam až došel, výšky nohou a čas
  window.jdi = async (body, y0) => {
    const K = B.kam; K.goto(body[0][0], body[0][1], 1.7, { yaw: 0, pitch: 0 }); if (y0 !== undefined) { K.nohy = y0; K.p.y = y0 + 1.7; }
    for (let i = 0; i < 250; i++) { K.goto(body[0][0], body[0][1], 1.7, { yaw: 0, pitch: 0 }); if (y0 !== undefined) { K.nohy = y0; K.p.y = y0 + 1.7; } tik(1); if (body.every(([x, z]) => B.world.pov.presne(x, z) !== null) && B.world.loading === 0) break; await new Promise(r => setTimeout(r, 25)); }   // síť povrchu zblízka se načítá na pozadí
    if (y0 !== undefined) { K.nohy = y0; K.p.y = y0 + 1.7; } tik(4); const Y = [K.p.y - 1.7], zac = K.p.y - 1.7; k('KeyW'); let i = 1, n = 0, nej = 1e9, stoji = 0;
    while (i < body.length && n < 3500) { const [x, z] = body[i], d = Math.hypot(x - K.p.x, z - K.p.z); if (d < .75) { i++; nej = 1e9; continue; } K.yaw = Math.atan2(-(z - K.p.z), x - K.p.x); tik(4); n += 4; Y.push(K.p.y - 1.7); if (d < nej - .03) { nej = d; stoji = 0; } else if (++stoji > 45) break; }
    const proc = i >= body.length ? '' : window.proc(); k('KeyW', 0); tik(2); return { proc, hotovo: i >= body.length, bod: i, z: body.length, zac, kon: K.p.y - 1.7, min: Math.min(...Y), max: Math.max(...Y), skok: Math.max(...Y.slice(1).map((v, j) => Math.abs(v - Y[j]))), cas: +(n * .016).toFixed(1), p: [K.p.x, K.p.z].map(v => +v.toFixed(1)) };
  };
});
const V = []; const zk = (jm, ok, d) => { V.push(ok); if (!ok || process.env.VSE) console.log(ok ? '✓' : '✗', jm, d); };
const jdi = (b, y) => o.pg.evaluate(([b, y]) => window.jdi(b, y), [b, y]);
if (co.includes('schody')) { let n = 0; for (const s of T.schody) for (const [b, y0, y1, sm] of [[[s.z, s.do], s.y0, s.y1, 'od a k b'], [[s.do, s.z], s.y1, s.y0, 'od b k a']]) { const r = await jdi(b, y0); n++; zk(`schody ${s.z} ${sm}`, r.hotovo && Math.abs((r.kon - r.zac) - (y1 - y0)) < .6, `výškový rozdíl ${(r.kon - r.zac).toFixed(2)} místo ${(y1 - y0).toFixed(2)}, ${r.hotovo ? 'došel' : 'uvízl u ' + r.p + ' ' + r.proc}`); } console.log('schodišť oběma směry', n, 'v pořádku', V.filter(Boolean).length); }
for (const d of ['podchody', 'pruchody']) if (co.includes(d)) { const a = V.length; for (const s of T[d]) { const r = await jdi(s.body, s.y); zk(`${d} ${s.id || s.j}`, r.hotovo && r.max - r.min < 9 && r.skok < .7, `${r.hotovo ? 'prošel' : 'uvízl u ' + r.p + ' bod ' + r.bod + '/' + r.z + ' ' + r.proc} za ${r.cas} s, nejvyšší skok ${r.skok.toFixed(2)} m, převýšení ${(r.max - r.min).toFixed(1)} m`); } console.log(d, V.length - a, 'v pořádku', V.slice(a).filter(Boolean).length); }
console.log([...new Set(o.errs)].slice(0, 4).join('\n')); console.log(V.filter(Boolean).length, '/', V.length); await o.close(); process.exit(V.filter(Boolean).length > V.length * .93 ? 0 : 1);
