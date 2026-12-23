// Kolik volání kreslení a trojúhelníků stojí jednotlivé části scény: node volani.mjs kvalita soubor.json jméno,jméno
import { open, shot } from './h.mjs'; import fs from 'fs';
const S = JSON.parse(fs.readFileSync(process.argv[3])), o = await open({ w: 640, h: 400, q: process.argv[2] || 'stredni' });
for (const n of process.argv[4].split(',')) {
  const s = { ...S[n] }; if (s.eye) { const h = await o.pg.evaluate(([x, z]) => __B.world.hAt(x, z), [s.eye[0], s.eye[1]]); s.pos = [s.eye[0], h + s.eye[2], s.eye[1]]; const l = await o.pg.evaluate(([x, z]) => __B.world.hAt(x, z), [s.look[0], s.look[2]]); s.look = [s.look[0], l + s.look[1], s.look[2]]; } await shot(o.pg, '/tmp/v_vol.jpg', s);
  console.log(n, await o.pg.evaluate(TRI => {
    const B = __B, R = B.r, p = R.renderBufferDirect, M = new Map(), jm = new Map(); let pr = '';
    const naz = m => { if (m.name) return m.name; const f = (m.fragmentShader || '') + (m.vertexShader || ''); let h = 0; for (let i = 0; i < f.length; i++) h = (h * 31 + f.charCodeAt(i)) | 0; return (m.type || '') + ' ' + (h >>> 0).toString(16) + ' ' + Object.keys(m.uniforms || {}).filter(k => !/^u(Time|Exp|Night|Fog|Wet|Pud|Snow|Sea|Lamp|Sh|Cl|Hour|Fl|Amb|Bat|Sun|Cam|Wind|Rect|Tu)|^t(Sky|Amb|Lamp|AO|H|Cov|Sh)$/.test(k)).slice(0, 5).join(','); };
    R.renderBufferDirect = function (cam, sc, g, m, ob, gr) { const c0 = R.info.render.calls, t0 = R.info.render.triangles; p.call(this, cam, sc, g, m, ob, gr); const k = (cam === B.cam ? 'obraz ' : 'jiný ') + naz(m), e = M.get(k) || M.set(k, [0, 0]).get(k); e[0] += R.info.render.calls - c0; e[1] += R.info.render.triangles - t0; };
    B.frame(.016, 0); R.renderBufferDirect = p; return [...M].sort((a, b) => b[1][TRI] - a[1][TRI]).slice(0, 22).map(([k, v]) => `\n  ${String(v[0]).padStart(5)} ${String(v[1]).padStart(8)}  ${k}`).join('');
  }, process.env.TRI ? 1 : 0));
}
await o.close();
