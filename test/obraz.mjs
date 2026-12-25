// Techniky obrazu: každá musí obraz viditelně změnit a obloha se musí otáčet s pohledem. Ukládá dvojice bez / s do /tmp/obraz.
// node obraz.mjs [kvalita] [jména technik přes čárku]
import { open, shot } from './h.mjs'; import fs from 'fs';
const q = process.argv[2] || 'vysoka', jen = process.argv[3]?.split(','), DIR = '/tmp/obraz/'; fs.mkdirSync(DIR, { recursive: true });
// eye = [x, z, výška nad zemí], look = [x, výška nad zemí, z], čas [rok, měsíc od nuly, den, hodina]; mez = nejmenší průměrný rozdíl obrazu (0–255)
const S = {
  gSum: { eye: [-246, 14, 1.6], look: [-252, .0, 22], fov: 62, time: [2026, 5, 18, 12.6], w: 'jasno', mez: 1.5 },
  gNorm: { pos: [36, 11.6, -214], look: [32, 9.4, -216.5], fov: 58, time: [2026, 5, 18, 12.5], w: 'jasno', mez: .8 },
  gDrsn: { eye: [-374, 62, 1.5], look: [-388, -.3, 76], fov: 52, time: [2026, 8, 22, 17.2], w: 'jasno', mez: 1. },
  gAo: { eye: [-374, 62, 1.6], look: [-392, .5, 80], fov: 34, time: [2026, 5, 18, 12.5], w: 'zatazeno', mez: 2. },
  gStin: { eye: [-549.9, 233.8, 1.75], look: [-548.5, -.2, 242.4], fov: 58, time: [2026, 2, 28, 15.5], w: 'jasno', mez: .4 },
  gSss: { eye: [-299, 123, 1.65], look: [-328, 11, 131], fov: 60, time: [2026, 5, 18, 17], w: 'jasno', mez: .8 },
  gZrc: { eye: [585, -961, 1.9], look: [650, .2, -960], fov: 62, time: [2026, 5, 18, 16.5], w: 'polojasno', mez: 1. },
  gKaus: { eye: [1074, -358, 2.2], look: [1081, .0, -352], fov: 58, time: [2026, 5, 18, 13.2], w: 'jasno', mez: 1. },
  gLem: { eye: [-83, 211, 1.6], look: [-111, 1.4, 221], fov: 48, time: [2026, 8, 22, 17.2], w: 'jasno', mez: .05, lidi: 1 },
  gMlha: { pos: [1150, 60, -420], look: [1900, -90, -760], fov: 58, time: [2026, 9, 10, 7.9], w: 'jasno', mez: 6. },
  gZare: { eye: [330, -118, 1.7], look: [356, 2.4, -140], fov: 62, time: [2026, 10, 12, 17.6], w: 'dest', mez: .6 },
  gAces: { eye: [-156, 300, 1.6], look: [-176, 4, 266], fov: 57, time: [2026, 5, 18, 16.], w: 'polojasno', mez: 2. }
};
const POHLEDY = process.env.POHLEDY ? JSON.parse(fs.readFileSync(process.env.POHLEDY)) : S; // jiné pohledy při hledání názorného záběru: { jméno: { klic: 'gStin', eye, look, … } }
const o = await open({ w: +(process.env.W || 960), h: +(process.env.H || 600), q }), pg = o.pg; let zle = 0; const zk = (jm, ok, d) => { zle += !ok; console.log(ok ? '✓' : '✗ CHYBA', jm, d); };
const E = (x, z, h) => pg.evaluate(([x, z, h]) => __B.world.hAt(x, z) + h, [x, z, h]);
// obloha za jasna: proti slunci musí být jasná, na opačné straně modrá (bez mraků se dřív neotáčela)
if (!jen || jen.includes('obloha')) {
  const n = await pg.evaluate(async () => { const B = __B; B.env.setLocal(2026, 2, 28, 15.8); B.env.jump = true; B.env.set('jasno', true); B.cam.position.set(0, 160, 0); const S = B.U.uSunTrue.value, cti = () => { const p = B.post.main, rt = new p.constructor(8, 8, { type: 1015, format: 1023, depthBuffer: false }); B.post.uC.syr.value = 1; B.post.pC.render(B.r, rt); B.post.uC.syr.value = 0; const a = new Float32Array(4 * 64); B.r.readRenderTargetPixels(rt, 0, 0, 8, 8, a); rt.dispose(); const i = (4 * 8 + 4) * 4; return [a[i], a[i + 1], a[i + 2]]; }, out = []; for (let i = 0; i < 3; i++) B.frame(.05, 0); for (const k of [1, -1]) { B.cam.lookAt(S.x * k * 100, 160 + 45, S.z * k * 100); B.frame(.05, 0); out.push(cti()); } return out; });
  const j = v => (v[0] + v[1] + v[2]) / 3; zk('obloha se za jasna otáčí s pohledem', j(n[0]) > 1.8 * j(n[1]) && n[1][2] > 1.25 * n[1][0], n.map(v => v.map(x => x.toFixed(2)).join('/')).join(' × '));
}
for (const [jm, s0] of Object.entries(POHLEDY)) {
  const k = s0.klic || jm; if (jen && !jen.includes(k)) continue; const s = { n: 3, ...s0 }; if (s.eye) { const [x, z, h] = s.eye; s.pos = [x, await E(x, z, h), z]; s.look = [s.look[0], await E(s.look[0], s.look[2], s.look[1]), s.look[2]]; }
  try { await shot(pg, DIR + jm + '_s.jpg', s); const d = await pg.evaluate(async ([k, lidi]) => { const B = __B, T = await import('./js/techniky.js'), c = document.createElement('canvas'), W = 320, H = 200; c.width = W; c.height = H; const g = c.getContext('2d', { willReadFrequently: true }), cti = () => { B.frame(0, 0); g.drawImage(B.r.domElement, 0, 0, W, H); return g.getImageData(0, 0, W, H).data; }; if (lidi) { const A = B.walkers.A, P = B.cam.position, f = new P.constructor(); B.cam.getWorldDirection(f); A.filter(w => w.st === 'walk').slice(0, 5).forEach((w, i) => { const d = 2.6 + i * 1.5, o = [-.55, .75, -1.5, 1.9, .1][i]; w.x = P.x + f.x * d - f.z * o; w.z = P.z + f.z * d + f.x * o; w.y = B.world.hAt(w.x, w.z); w.a = i % 2 ? w.a : -Math.atan2(f.z, f.x); }); B.autosim = false; } const a0 = cti(), a = cti(), us = B.r.domElement.toDataURL('image/jpeg', .92); let sum = 0; for (let i = 0; i < a.length; i++) sum += Math.abs(a[i] - a0[i]); T.pouzij(B, { [k]: false }); const b = cti(), u = B.r.domElement.toDataURL('image/jpeg', .92); T.pouzij(B, {}); B.autosim = true; let r = 0, m = 0; for (let i = 0; i < a.length; i++) { const e = Math.abs(a[i] - b[i]); r += e; if (e > 14) m++; } B.frame(0, 0); return { r: r / (a.length * .75), sum: sum / (a.length * .75), m: m / (a.length * .75), u, us, t: T.TECHNIKY[k][0], zr: B.zrcadlo?.kreslilo }; }, [k, s.lidi]);
    fs.writeFileSync(DIR + jm + '_s.jpg', Buffer.from(d.us.split(',')[1], 'base64')); fs.writeFileSync(DIR + jm + '_bez.jpg', Buffer.from(d.u.split(',')[1], 'base64')); zk(d.t, d.r - d.sum > s0.mez, `rozdíl ${d.r.toFixed(2)}, šum ${d.sum.toFixed(2)}, výrazně jiných bodů ${(d.m * 100).toFixed(1)} %` + (k === 'gZrc' ? ', zrcadlo ' + d.zr : '')); } catch (e) { zk(k, false, String(e.message).slice(0, 300)); }
}
zk('bez chyb v konzoli', !o.errs.length, [...new Set(o.errs)].slice(0, 3).join(' | ').slice(0, 900)); await o.close(); process.exit(zle ? 1 : 0);
