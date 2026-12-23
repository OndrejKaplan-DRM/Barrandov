// Díry ve stěnách: rub stěny nebo střechy viditelný zvenku znamená, že před ním chybí kus domu. Obchází domy ve výšce a hlásí místa ve světových souřadnicích.
// node diry.mjs místa.json výstup.json [kvalita]     místa: [[x, z, výška nad zemí], …] mimo domy (připraví tools/sondy/diry.py)
import { open } from './h.mjs'; import fs from 'fs';
const M = JSON.parse(fs.readFileSync(process.argv[2])), o = await open({ w: 720, h: 460, q: process.argv[4] || 'usporna' }), T0 = Date.now();
await o.pg.evaluate(async () => {
  const B = window.__B, m = B.world.domy.m, a = 'void main(){ vec3 V=uCam-vP;'; if (!m.fragmentShader.includes(a)) throw new Error('shader domů se změnil'); B.world.domy.dr = -1;
  m.fragmentShader = m.fragmentShader.replace(a, 'void main(){ if(!gl_FrontFacing){ oCol=vec4(vP,-777.); return; } vec3 V=uCam-vP;'); m.side = 2; m.needsUpdate = true; B.veg.cells.clear(); B.veg.kc.clear(); B.env.setLocal(2026, 5, 18, 12); B.env.jump = true;
  const f16 = h => { const s = h & 32768 ? -1 : 1, e = h >> 10 & 31, f = h & 1023; return e === 0 ? s * f * 2 ** -24 : e === 31 ? NaN : s * (1 + f / 1024) * 2 ** (e - 15); };
  window.pohled = async (x, z, h, az) => { const c = B.cam, y = B.world.hAt(x, z) + h; c.position.set(x, y, z); c.fov = 72; c.updateProjectionMatrix(); c.lookAt(x + Math.sin(az) * 30, y - 12, z - Math.cos(az) * 30); B.world.update(c); for (let i = 0; i < 80 && B.world.loading > 0; i++) { await new Promise(r => setTimeout(r, 25)); B.world.update(c); } B.frame(.016, .016);
    const t = B.post.main, W = t.width, H = t.height, b = new Uint16Array(W * H * 4); B.r.readRenderTargetPixels(t, 0, 0, W, H, b); const N = {}; for (let i = 0; i < W * H; i++) { const w = f16(b[i * 4 + 3]); if (w > -776 || w < -778) continue; const p = [f16(b[i * 4]), f16(b[i * 4 + 1]), f16(b[i * 4 + 2])]; if (Math.hypot(p[0] - x, p[2] - z) < 9) continue; const k = p.map(v => Math.round(v / 2) * 2).join(','); N[k] = (N[k] || 0) + 1; } return N; };
});
// místo → [bodů, pohledů, nejvíc bodů, pohled x, z, výška, směr]
const S = {}; let n = 0; for (const [x, z, h] of M) for (let a = 0; a < 5; a++) { const N = await o.pg.evaluate(q => window.pohled(...q), [x, z, h, a * 1.2566]); n++; for (const k in N) { const e = S[k] ||= [0, 0, 0]; e[0] += N[k]; e[1]++; if (N[k] > e[2]) e.splice(2, 5, N[k], x, z, h, a * 1.2566); } if (n % 60 === 0) console.log(n, 'pohledů', Object.keys(S).length, 'míst', ((Date.now() - T0) / 1000).toFixed(0) + ' s'); }
fs.writeFileSync(process.argv[3], JSON.stringify(S)); console.log('pohledů', n, 'míst', Object.keys(S).length); console.log([...new Set(o.errs)].slice(0, 3).join('\n').slice(0, 500)); await o.close();
